"""Mbrella API Client."""

from __future__ import annotations

import base64
from datetime import date
import json
import logging
import time

from requests import Session

from .const import API_URL, AUTH0_CLIENT_ID, REQUEST_TIMEOUT, TOKEN_URL
from .dpop import generate_dpop_keypair, generate_dpop_proof
from .exceptions import (
    BadCredentialsException,
    MbrellaAuthExpiredException,
    MbrellaServiceException,
)
from .models import MbrellaItem

_LOGGER = logging.getLogger(__name__)


def _decode_jwt(token: str) -> dict:
    payload = token.split(".")[1]
    payload += "=" * (4 - len(payload) % 4)
    return json.loads(base64.b64decode(payload))


def _format_key(value: str) -> str:
    return (
        value.lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("@", "_")
        .replace(".", "_")
    )


class MbrellaClient:
    """Mbrella client."""

    def __init__(
        self,
        refresh_token: str,
        access_token: str | None = None,
        auth0_cookie: str | None = None,
        did_cookie: str | None = None,
        dpop_private_key: str | None = None,
        dpop_public_jwk: str | None = None,
        auth_service: dict | None = None,
    ) -> None:
        """Initialize MbrellaClient."""
        self.refresh_token = refresh_token
        self._access_token: str | None = access_token
        self._auth0_cookie = auth0_cookie
        self._did_cookie = did_cookie
        self.auth_service = auth_service
        # DPoP keypair — generate once and reuse
        if dpop_private_key and dpop_public_jwk:
            self._dpop_private_key = dpop_private_key
            self._dpop_public_jwk = dpop_public_jwk
        else:
            self._dpop_private_key, self._dpop_public_jwk = generate_dpop_keypair()
            _LOGGER.debug("[mbrella|init] generated new DPoP keypair")
        self._dpop_nonce: str | None = None
        self._new_token_data: dict | None = None
        self.session = Session()
        self.session.headers.update(
            {
                "Accept": "application/json; version=1.0",
                "Origin": "https://app.mbrella.io",
                "Referer": "https://app.mbrella.io/",
            }
        )
        if access_token:
            self.session.headers.update({"Authorization": f"Bearer {access_token}"})
        _LOGGER.debug(
            "[mbrella|init] has_access_token=%s has_cookies=%s has_auth_service=%s",
            bool(access_token),
            bool(auth0_cookie and did_cookie),
            bool(auth_service),
        )

    def _dpop_proof(
        self, method: str, url: str, access_token: str | None = None
    ) -> str:
        return generate_dpop_proof(
            self._dpop_private_key,
            self._dpop_public_jwk,
            method,
            url,
            access_token,
            self._dpop_nonce,
        )

    def _do_token_post(self) -> object:
        """POST to token endpoint with DPoP, retrying indefinitely on connection error."""
        from requests.exceptions import ConnectionError as RequestsConnectionError

        attempt = 0
        while True:
            try:
                dpop = self._dpop_proof("POST", TOKEN_URL)
                return self.session.post(
                    TOKEN_URL,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "DPoP": dpop,
                    },
                    data={
                        "grant_type": "refresh_token",
                        "client_id": AUTH0_CLIENT_ID,
                        "refresh_token": self.refresh_token,
                    },
                    timeout=REQUEST_TIMEOUT,
                )
            except RequestsConnectionError:
                attempt += 1
                delay = min(60 * attempt, 300)
                _LOGGER.debug(
                    "[MbrellaClient|_refresh_access_token] connection error (attempt %d), retrying in %ds",
                    attempt,
                    delay,
                )
                time.sleep(delay)

    def _refresh_access_token(self) -> None:
        """Refresh with the refresh token, then fall back to cookies, then to the auth-service."""
        _LOGGER.debug(
            "[mbrella|refresh] start, has_cookies=%s, has_auth_service=%s",
            bool(self._auth0_cookie and self._did_cookie),
            bool(self.auth_service),
        )
        r = self._do_token_post()
        _LOGGER.debug("[mbrella|refresh] token endpoint status=%s", r.status_code)

        # Auth0 may require a DPoP nonce — retry once with the nonce
        if r.status_code == 400 and "use_dpop_nonce" in r.text:
            self._dpop_nonce = r.headers.get("DPoP-Nonce")
            _LOGGER.debug("[mbrella|refresh] Auth0 asked for DPoP nonce, retrying")
            r = self._do_token_post()
            _LOGGER.debug("[mbrella|refresh] retry status=%s", r.status_code)

        if r.status_code in (401, 403):
            _LOGGER.info(
                "[mbrella|refresh] refresh token rejected (HTTP %s), starting fallbacks",
                r.status_code,
            )
            if self._auth0_cookie and self._did_cookie and self._try_cookie_login():
                return
            if self.auth_service and self._try_auth_service_login():
                return
            _LOGGER.warning(
                "[mbrella|refresh] all re-auth methods failed, Home Assistant reauth needed"
            )
            raise MbrellaAuthExpiredException(
                "Refresh token invalid or expired and no fallback worked"
            )

        if r.status_code != 200:
            _LOGGER.warning("[mbrella|refresh] token endpoint HTTP %s", r.status_code)
            raise MbrellaServiceException(f"Token refresh HTTP {r.status_code}")

        data = r.json()
        if "access_token" not in data:
            _LOGGER.warning("[mbrella|refresh] token response has no access_token")
            raise BadCredentialsException("No access_token in token response")

        self._access_token = data["access_token"]
        if "refresh_token" in data:
            self.refresh_token = data["refresh_token"]
        if "DPoP-Nonce" in r.headers:
            self._dpop_nonce = r.headers["DPoP-Nonce"]

        self.session.headers.update({"Authorization": f"Bearer {self._access_token}"})
        jwt = _decode_jwt(self._access_token)
        _LOGGER.debug(
            "[mbrella|refresh] refresh token OK, sub=%s exp=%s rotated=%s",
            jwt.get("sub"),
            jwt.get("exp"),
            "refresh_token" in data,
        )
        # Signal coordinator to persist the rotated refresh token + DPoP keypair
        self._new_token_data = {
            **data,
            "dpop_private_key": self._dpop_private_key,
            "dpop_public_jwk": self._dpop_public_jwk,
        }

    def _try_cookie_login(self) -> bool:
        """Fallback 1: Auth0 session cookies. Returns True on success."""
        from .config_flow import _get_token_via_cookies

        _LOGGER.info("[mbrella|cookie_login] trying Auth0 session cookies")
        try:
            token_data = _get_token_via_cookies(self._auth0_cookie, self._did_cookie)
            self._apply_fallback_tokens(token_data, "cookie_login")
        except Exception as e:  # noqa: BLE001
            _LOGGER.warning("[mbrella|cookie_login] failed: %s", e)
            return False
        return True

    def _try_auth_service_login(self) -> bool:
        """Fallback 2: log in again through the auth-service. Returns True on success."""
        from .config_flow import _get_token_via_auth_service

        creds = self.auth_service
        _LOGGER.info(
            "[mbrella|auth_service_login] logging in via auth-service at %s",
            creds["url"],
        )
        try:
            token_data = _get_token_via_auth_service(
                creds["url"], creds["api_key"], creds["email"], creds["password"]
            )
            self._apply_fallback_tokens(token_data, "auth_service_login")
        except Exception as e:  # noqa: BLE001
            _LOGGER.warning("[mbrella|auth_service_login] failed: %s", e)
            return False
        return True

    def _apply_fallback_tokens(self, token_data: dict, source: str) -> None:
        """Use the tokens from a fallback login and mark them for persisting."""
        self._access_token = token_data["access_token"]
        self.refresh_token = token_data["refresh_token"]
        self.session.headers.update({"Authorization": f"Bearer {self._access_token}"})
        if token_data.get("auth0_cookie"):
            self._auth0_cookie = token_data["auth0_cookie"]
        if token_data.get("did_cookie"):
            self._did_cookie = token_data["did_cookie"]
        jwt = _decode_jwt(self._access_token)
        _LOGGER.info(
            "[mbrella|%s] re-auth OK, sub=%s exp=%s, new tokens will be persisted",
            source,
            jwt.get("sub"),
            jwt.get("exp"),
        )
        self._new_token_data = {
            **token_data,
            "dpop_private_key": self._dpop_private_key,
            "dpop_public_jwk": self._dpop_public_jwk,
        }

    def login(self) -> dict:
        """Ensure we have a valid token and return user info."""
        if not self._access_token:
            self._refresh_access_token()
            return self._jwt_user_info()
        jwt = _decode_jwt(self._access_token)
        # Refresh proactively if token expires within 25 minutes
        if jwt.get("exp", 0) - time.time() < 1500:
            _LOGGER.debug("[MbrellaClient|login] token expiring soon, refreshing")
            self._refresh_access_token()
        return self._jwt_user_info()

    def _jwt_user_info(self) -> dict:
        jwt = _decode_jwt(self._access_token)
        return {
            "name": jwt.get("name", ""),
            "email": jwt.get("https://mbrella.eu/email", jwt.get("email", "")),
            "sub": jwt.get("sub", ""),
            "org_id": jwt.get("org_id", ""),
        }

    def _get(self, path: str, params: dict | None = None) -> dict | list:
        url = f"{API_URL}{path}"
        _LOGGER.debug("[MbrellaClient|_get] GET %s params=%s", url, params)
        r = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        _LOGGER.debug("[MbrellaClient|_get] status=%s", r.status_code)
        if r.status_code in (401, 403):
            _LOGGER.debug("[MbrellaClient|_get] %s, refreshing token", r.status_code)
            self._access_token = None
            self._refresh_access_token()
            r = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
            _LOGGER.debug("[MbrellaClient|_get] after refresh status=%s", r.status_code)
            if r.status_code in (401, 403):
                raise BadCredentialsException("Token refresh failed")
        if r.status_code != 200:
            raise MbrellaServiceException(f"HTTP {r.status_code} for {url}")
        return r.json()

    def fetch_data(self, stored_data: dict | None = None) -> dict:
        """Fetch all Mbrella data."""
        self.login()

        # Step 1: get user profile
        me = self._get("/public/users/me")
        user_id = me["id"]
        email = me["email"]
        _LOGGER.debug("[MbrellaClient|fetch_data] user_id=%s", user_id)

        device_key = _format_key(f"user_{email}")
        device_name = email
        device_model = "Mbrella Account"
        name_key = _format_key(email.split("@")[0])

        data = {}

        # Step 2: get organisation memberships → employee_id + org_id
        memberships = self._get("/public/users/me/organisation_memberships")
        membership_list = memberships.get("data", [])
        _LOGGER.debug(
            "[MbrellaClient|fetch_data] %d membership(s)", len(membership_list)
        )  # noqa: S105

        for membership in membership_list:
            employee_id = membership["id"]
            first_name = membership.get("firstName", "")
            last_name = membership.get("lastName", "")
            full_name = f"{first_name} {last_name}".strip() or email
            org = membership.get("organisation", {})
            org_id = org.get("id", "")
            org_name = org.get("name", "")

            device_name = full_name
            device_model = org_name

            emp_key = _format_key(f"{name_key}_{_format_key(org_name)}")

            # Trip stats this month
            today = date.today()
            month_start = today.replace(day=1).isoformat()
            year_start = today.replace(month=1, day=1).isoformat()
            try:
                trip_stats = self._get(
                    f"/public/employees/{employee_id}/trips/stats",
                    params={"dateFrom": month_start, "dateTo": today.isoformat()},
                )

                # Monthly breakdown from trips list — always rebuild from scratch for current year
                existing_monthly = {}
                if f"{emp_key}_trips_count" in (stored_data or {}):
                    existing_monthly = {
                        k: v
                        for k, v in stored_data[f"{emp_key}_trips_count"]
                        .extra_attributes.get("monthly", {})
                        .items()
                        if not k.startswith(
                            str(today.year)
                        )  # keep previous years, rebuild current year
                    }

                # Fetch all trips this year to build monthly breakdown
                trips_resp = self._get(
                    f"/public/employees/{employee_id}/trips",
                    params={
                        "limit": 200,
                        "dateFrom": year_start,
                        "dateTo": today.isoformat(),
                    },
                )
                monthly: dict[str, dict] = dict(existing_monthly)
                recent_trips_list = []
                for trip in trips_resp.get("data", []):
                    month = trip["tripDate"][:7]
                    if month not in monthly:
                        monthly[month] = {"km": 0.0, "amount": 0.0, "trips": 0}
                    monthly[month]["km"] = round(
                        monthly[month]["km"] + trip.get("totalDistance", 0) / 1000, 2
                    )
                    monthly[month]["amount"] = round(
                        monthly[month]["amount"] + trip.get("totalAmount", 0) / 100, 2
                    )
                    monthly[month]["trips"] += 1
                    if len(recent_trips_list) < 20:
                        recent_trips_list.append(
                            {
                                "date": trip["tripDate"],
                                "name": trip.get("name", ""),
                                "km": round(trip.get("totalDistance", 0) / 1000, 2),
                                "amount": round(trip.get("totalAmount", 0) / 100, 2),
                                "transport": trip.get("mainTransportMode", ""),
                                "round_trip": trip.get("isRoundTrip", False),
                            }
                        )

                key = f"{emp_key}_trips_count"
                data[key] = MbrellaItem(
                    name="Trips this month",
                    key=key,
                    type="trips",
                    translation_key="trips_count",
                    device_key=device_key,
                    device_name=device_name,
                    device_model=device_model,
                    state=trip_stats.get("tripsCount", 0),
                    extra_attributes={
                        "allowances_count": trip_stats.get("allowancesCount"),
                        "registered_km": trip_stats.get("registeredKilometersSum"),
                        "co2_emissions_g": trip_stats.get("co2EmissionsSum"),
                        "main_transport_mode": trip_stats.get("mainTransportMode"),
                        "homeworking_percentage": trip_stats.get(
                            "homeworkingPercentage"
                        ),
                        "month": month_start[:7],
                        "monthly": dict(sorted(monthly.items())),
                    },
                )

                key = f"{emp_key}_allowance_amount"
                data[key] = MbrellaItem(
                    name="Allowance this month",
                    key=key,
                    type="allowance",
                    translation_key="allowance_amount",
                    device_key=device_key,
                    device_name=device_name,
                    device_model=device_model,
                    state=round(trip_stats.get("allowanceAmountsSum", 0.0) / 100, 2),
                    extra_attributes={
                        "month": month_start[:7],
                        "registered_km": trip_stats.get("registeredKilometersSum"),
                        "main_transport_mode": trip_stats.get("mainTransportMode"),
                        "monthly": {m: v["amount"] for m, v in sorted(monthly.items())},
                    },
                )

                key = f"{emp_key}_km_this_month"
                data[key] = MbrellaItem(
                    name="Kilometers this month",
                    key=key,
                    type="kilometers",
                    translation_key="km_this_month",
                    device_key=device_key,
                    device_name=device_name,
                    device_model=device_model,
                    state=trip_stats.get("registeredKilometersSum", 0.0),
                    extra_attributes={
                        "month": month_start[:7],
                        "monthly": {m: v["km"] for m, v in sorted(monthly.items())},
                    },
                )

                key = f"{emp_key}_trips_recent"
                data[key] = MbrellaItem(
                    name="Recent trips",
                    key=key,
                    type="trips_recent",
                    translation_key="trips_recent",
                    device_key=device_key,
                    device_name=device_name,
                    device_model=device_model,
                    state=len(recent_trips_list),
                    extra_attributes={
                        "trips": recent_trips_list,
                        "monthly": dict(sorted(monthly.items())),
                    },
                )

            except MbrellaServiceException as e:
                _LOGGER.debug("[MbrellaClient|fetch_data] trip stats failed: %s", e)

            # Allowance status counts (pending/approved/refused)
            try:
                for status in ["pending", "approved", "refused"]:
                    allowances_resp = self._get(
                        f"/public/organisations/{org_id}/allowances",
                        params={
                            "employeeId": employee_id,
                            "limit": 50,
                            "validationStatus": status,
                        },
                    )
                    total_amount = round(
                        sum(a.get("amount", 0) for a in allowances_resp.get("data", []))
                        / 100,
                        2,
                    )
                    count = allowances_resp.get("total", 0)
                    recent = [
                        {
                            "date": a.get("expenseOn", "")[:10],
                            "title": a.get("title", ""),
                            "amount": round(a.get("amount", 0) / 100, 2),
                            "km": round(a.get("quantity", 0), 1),
                            "rate": round(a.get("unitAmount", 0) / 100, 4),
                            "category": a.get("category", ""),
                            "validation_status": status,
                            "payroll_status": a.get("payroll", {}).get("status", ""),
                        }
                        for a in allowances_resp.get("data", [])[:10]
                    ]
                    key = f"{emp_key}_allowances_{status}"
                    data[key] = MbrellaItem(
                        name=f"Allowances {status}",
                        key=key,
                        type="allowance_status",
                        translation_key=f"allowances_{status}",
                        device_key=device_key,
                        device_name=device_name,
                        device_model=device_model,
                        state=count,
                        extra_attributes={
                            "total_amount": total_amount,
                            "recent": recent,
                        },
                    )
            except MbrellaServiceException as e:
                _LOGGER.debug(
                    "[MbrellaClient|fetch_data] allowances status failed: %s", e
                )

            # Allowance distribution — current year + cached history
            try:
                today = date.today()
                # Load existing yearly data from stored attributes
                existing_key = f"{emp_key}_total_allowance"
                yearly_data = {}
                if existing_key in (stored_data or {}):
                    yearly_data = stored_data[existing_key].extra_attributes.get(
                        "yearly", {}
                    )

                # Always fetch current year
                dist = self._get(
                    f"/public/organisations/{org_id}/stats/transactions/distribution/category",
                    params={"employeeId": employee_id, "year": today.year},
                )
                yearly_data[str(today.year)] = round(
                    sum(d.get("totalAmount", 0) for d in dist.get("distribution", []))
                    / 100,
                    2,
                )

                key = f"{emp_key}_total_allowance"
                data[key] = MbrellaItem(
                    name="Total allowance",
                    key=key,
                    type="allowance_yearly",
                    translation_key="total_allowance_yearly",
                    device_key=device_key,
                    device_name=device_name,
                    device_model=device_model,
                    state=yearly_data[str(today.year)],
                    extra_attributes={
                        "year": today.year,
                        "yearly": yearly_data,
                        "distribution": [
                            {
                                **d,
                                "totalAmount": round(d.get("totalAmount", 0) / 100, 2),
                            }
                            for d in dist.get("distribution", [])
                        ],
                    },
                )
            except MbrellaServiceException as e:
                _LOGGER.debug("[MbrellaClient|fetch_data] allowance dist failed: %s", e)

        _LOGGER.debug("[MbrellaClient|fetch_data] %d items fetched", len(data))
        return data
