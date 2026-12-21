"""Config flow to configure the Mbrella integration."""

from abc import ABC, abstractmethod
import base64
import hashlib
import logging
import os
import re
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import AbortFlow, FlowHandler, FlowResult
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.typing import Undefined
import requests
import voluptuous as vol

from .client import MbrellaClient
from .const import (
    AUTH0_AUDIENCE,
    AUTH0_CLIENT_ID,
    AUTH0_ORG,
    AUTH0_REDIRECT_URI,
    DOMAIN,
    NAME,
    TOKEN_URL,
)
from .exceptions import BadCredentialsException, MbrellaServiceException
from .models import MbrellaConfigEntryData

_LOGGER = logging.getLogger(__name__)

OAUTH2_AUTHORIZE_URL = "https://login.mbrella.io/authorize"
CONF_AUTH0_COOKIE = "auth0_cookie"
CONF_DID_COOKIE = "did_cookie"

DEFAULT_ENTRY_DATA = MbrellaConfigEntryData(
    refresh_token=None, token=None, auth0_cookie=None, did_cookie=None
)


def _generate_pkce() -> tuple[str, str]:
    cv = base64.urlsafe_b64encode(os.urandom(96)).rstrip(b"=").decode()
    cc = (
        base64.urlsafe_b64encode(hashlib.sha256(cv.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    return cv, cc


def _get_token_via_cookies(auth0_cookie: str, did_cookie: str) -> dict:
    """Use Auth0 session cookies to silently get a code and exchange for tokens."""
    cv, cc = _generate_pkce()

    cookies = {
        "did": did_cookie,
        "did_compat": did_cookie,
        "auth0": auth0_cookie,
        "auth0_compat": auth0_cookie,
    }

    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
    )

    r = s.get(
        OAUTH2_AUTHORIZE_URL,
        params={
            "response_type": "code",
            "client_id": AUTH0_CLIENT_ID,
            "redirect_uri": AUTH0_REDIRECT_URI,
            "audience": AUTH0_AUDIENCE,
            "scope": "openid profile email offline_access",
            "organization": AUTH0_ORG,
            "code_challenge": cc,
            "code_challenge_method": "S256",
            "state": "mbrella_ha",
            "prompt": "none",
        },
        cookies=cookies,
        timeout=20,
        allow_redirects=False,
    )

    location = r.headers.get("location", "")
    _LOGGER.debug(
        "[mbrella|_get_token_via_cookies] status=%s location=%s",
        r.status_code,
        location[:100],
    )

    if "error=" in location:
        error = re.search(r"error=([^&]+)", location)
        error_desc = re.search(r"error_description=([^&]+)", location)
        _LOGGER.debug(
            "[mbrella|_get_token_via_cookies] auth error=%s desc=%s",
            error.group(1) if error else None,
            error_desc.group(1) if error_desc else None,
        )
        raise BadCredentialsException(
            f"Silent auth failed: {error.group(1) if error else 'unknown'}"
        )

    code_match = re.search(r"code=([^&]+)", location)
    if not code_match:
        raise MbrellaServiceException(f"No code in redirect: {location[:200]}")

    # Capture refreshed cookies from Auth0 response
    new_auth0 = r.cookies.get("auth0") or r.cookies.get("auth0_compat")
    new_did = r.cookies.get("did") or r.cookies.get("did_compat")

    r2 = requests.post(
        TOKEN_URL,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://app.mbrella.io",
        },
        data={
            "grant_type": "authorization_code",
            "client_id": AUTH0_CLIENT_ID,
            "code": code_match.group(1),
            "redirect_uri": AUTH0_REDIRECT_URI,
            "code_verifier": cv,
        },
        timeout=20,
    )

    if r2.status_code != 200:
        raise MbrellaServiceException(
            f"Token exchange failed: {r2.status_code} {r2.text[:200]}"
        )

    result = r2.json()
    if new_auth0:
        result["auth0_cookie"] = new_auth0
        _LOGGER.debug(
            "[mbrella|_get_token_via_cookies] captured refreshed auth0 cookie"
        )
    if new_did:
        result["did_cookie"] = new_did
    return result


_FORM_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_AUTH0_COOKIE): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
        vol.Required(CONF_DID_COOKIE): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


class MbrellaCommonFlow(ABC, FlowHandler):
    """Base class for Mbrella flows."""

    def __init__(self, initial_data: MbrellaConfigEntryData) -> None:
        """Initialize the flow."""
        self.initial_data = initial_data
        self.new_entry_data = MbrellaConfigEntryData()
        self.new_title: str | None = None

    @abstractmethod
    def finish_flow(self) -> FlowResult:
        """Finish the flow."""

    def new_data(self):
        """Return merged entry data."""
        return DEFAULT_ENTRY_DATA | self.initial_data | self.new_entry_data

    async def _async_validate_and_store(
        self, auth0_cookie: str, did_cookie: str
    ) -> dict:
        """Validate cookies, get token and user info."""
        token_data = await self.hass.async_add_executor_job(
            _get_token_via_cookies, auth0_cookie, did_cookie
        )
        _LOGGER.debug("[mbrella|validate] token OK, keys=%s", list(token_data.keys()))
        client = MbrellaClient(
            refresh_token=token_data["refresh_token"],
            access_token=token_data.get("access_token"),
        )
        user_info = await self.hass.async_add_executor_job(client.login)
        self.new_title = user_info.get("name") or user_info.get("email") or NAME
        # Prefer refreshed cookies returned by Auth0 over the raw input
        stored_auth0 = token_data.get("auth0_cookie") or auth0_cookie
        stored_did = token_data.get("did_cookie") or did_cookie
        self.new_entry_data |= MbrellaConfigEntryData(
            refresh_token=token_data["refresh_token"],
            token=token_data,
            auth0_cookie=stored_auth0,
            did_cookie=stored_did,
        )
        return user_info

    async def async_step_connection_init(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Ask for Auth0 session cookies (used by OptionsFlow)."""
        errors: dict = {}

        if user_input is not None:
            try:
                await self._async_validate_and_store(
                    user_input.get(CONF_AUTH0_COOKIE, "").strip(),
                    user_input.get(CONF_DID_COOKIE, "").strip(),
                )
                return self.finish_flow()
            except BadCredentialsException as e:
                _LOGGER.debug("[mbrella|connection_init] bad credentials: %s", e)
                errors["base"] = "invalid_auth"
            except MbrellaServiceException as e:
                _LOGGER.debug("[mbrella|connection_init] service error: %s", e)
                errors["base"] = "service_error"
            except Exception as e:  # noqa: BLE001
                _LOGGER.debug("[mbrella|connection_init] unknown: %s", e)
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="connection_init",
            data_schema=_FORM_SCHEMA,
            errors=errors,
            description_placeholders={
                "app_url": "https://app.mbrella.io",
                "authorize_url": "https://login.mbrella.io/authorize",
            },
        )


class MbrellaOptionsFlow(MbrellaCommonFlow, OptionsFlow):
    """Handle Mbrella options."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        super().__init__(initial_data=config_entry.data)

    @callback
    def finish_flow(self) -> FlowResult:
        """Finish the options flow by updating the config entry."""
        new_data = DEFAULT_ENTRY_DATA | self.initial_data | self.new_entry_data
        if self.config_entry:
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data=new_data,
                title=self.new_title or Undefined,
            )
            self.hass.async_create_task(
                self.hass.config_entries.async_reload(self._config_entry_id)
            )
        return self.async_create_entry(title="", data={})

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle options flow init."""
        return await self.async_step_connection_init(user_input)


class MbrellaConfigFlow(MbrellaCommonFlow, ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Mbrella."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize config flow."""
        super().__init__(initial_data=DEFAULT_ENTRY_DATA)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MbrellaOptionsFlow:
        """Return options flow."""
        return MbrellaOptionsFlow(config_entry)

    @callback
    def finish_flow(self) -> FlowResult:
        """Finish the config flow by creating a new entry."""
        return self.async_create_entry(
            title=self.new_title or NAME,
            data=DEFAULT_ENTRY_DATA | self.new_entry_data,
        )

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        """Handle user step."""
        return await self.async_step_connection_init(user_input)

    async def async_step_connection_init(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Handle connection — includes unique_id check."""
        errors: dict = {}

        if user_input is not None:
            try:
                user_info = await self._async_validate_and_store(
                    user_input.get(CONF_AUTH0_COOKIE, "").strip(),
                    user_input.get(CONF_DID_COOKIE, "").strip(),
                )
                await self.async_set_unique_id(f"{DOMAIN}_{user_info['sub']}")
                self._abort_if_unique_id_configured()
                return self.finish_flow()
            except AbortFlow:
                raise
            except BadCredentialsException as e:
                _LOGGER.debug("[mbrella|connection_init] bad credentials: %s", e)
                errors["base"] = "invalid_auth"
            except MbrellaServiceException as e:
                _LOGGER.debug("[mbrella|connection_init] service error: %s", e)
                errors["base"] = "service_error"
            except Exception as e:  # noqa: BLE001
                _LOGGER.debug("[mbrella|connection_init] unknown: %s", e)
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="connection_init",
            data_schema=_FORM_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict) -> FlowResult:
        """Handle re-auth."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Handle re-auth confirmation."""
        errors: dict = {}
        if user_input is not None:
            try:
                await self._async_validate_and_store(
                    user_input.get(CONF_AUTH0_COOKIE, "").strip(),
                    user_input.get(CONF_DID_COOKIE, "").strip(),
                )
                self.hass.config_entries.async_update_entry(
                    self._get_reauth_entry(),
                    data={**self._get_reauth_entry().data, **self.new_entry_data},
                )
                await self.hass.config_entries.async_reload(
                    self._get_reauth_entry().entry_id
                )
                return self.async_abort(reason="reauth_successful")
            except BadCredentialsException:
                errors["base"] = "invalid_auth"
            except MbrellaServiceException:
                errors["base"] = "service_error"
            except Exception:  # noqa: BLE001
                errors["base"] = "unknown"
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_FORM_SCHEMA,
            errors=errors,
            description_placeholders={
                "app_url": "https://app.mbrella.io",
                "authorize_url": "https://login.mbrella.io/authorize",
            },
        )
