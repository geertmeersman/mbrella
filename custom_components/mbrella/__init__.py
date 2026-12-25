"""Mbrella integration."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace import DOMAIN as LOVELACE_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from requests.exceptions import ConnectionError

from .client import MbrellaClient
from .const import CONF_REFRESH_TOKEN, COORDINATOR_UPDATE_INTERVAL, DOMAIN, PLATFORMS
from .exceptions import (
    BadCredentialsException,
    MbrellaAuthExpiredException,
    MbrellaException,
    MbrellaServiceException,
)
from .models import MbrellaItem

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1
CARD_REGISTERED = "card_registered"
CARD_URL = "/mbrella/mbrella-card.js"
CARD_FILENAME = "mbrella-card.js"


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the bundled Lovelace card and register it as a resource."""
    if hass.data.setdefault(DOMAIN, {}).get(CARD_REGISTERED):
        return

    card_path = Path(__file__).parent / "frontend" / CARD_FILENAME
    if not await hass.async_add_executor_job(card_path.is_file):
        _LOGGER.warning("Lovelace card %s not found", card_path)
        return

    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(card_path), False)]
        )
    except (HomeAssistantError, RuntimeError, ValueError) as err:
        _LOGGER.error("Lovelace card could not be served: %s", err)
        return

    hass.data[DOMAIN][CARD_REGISTERED] = True

    from homeassistant.loader import async_get_integration

    integration = await async_get_integration(hass, DOMAIN)
    url = f"{CARD_URL}?v={integration.version}"

    data = hass.data.get(LOVELACE_DOMAIN)
    resources = (
        (
            data.get("resources")
            if isinstance(data, dict)
            else getattr(data, "resources", None)
        )
        if data
        else None
    )

    if resources is None or not hasattr(resources, "async_create_item"):
        _LOGGER.warning(
            "Add %s as a JavaScript module under Settings -> Dashboards -> Resources",
            url,
        )
        return

    try:
        await resources.async_get_info()
        existing = [
            item
            for item in (resources.async_items() or [])
            if str(item.get("url", "")).split("?", 1)[0] == CARD_URL
        ]
        if not existing:
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.debug("Lovelace card registered: %s", url)
        elif existing[0].get("url") != url:
            await resources.async_update_item(existing[0]["id"], {"url": url})
            _LOGGER.debug("Lovelace card updated: %s", url)
    except (HomeAssistantError, KeyError, TypeError, ValueError) as err:
        _LOGGER.warning(
            "Could not register Lovelace card (%s). Add %s manually.", err, url
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Mbrella from a config entry."""
    await _async_register_card(hass)
    _LOGGER.debug("[mbrella|async_setup_entry] setting up entry %s", entry.entry_id)
    hass.data.setdefault(DOMAIN, {})

    _LOGGER.debug(
        "[mbrella|async_setup_entry] auto re-login via auth-service: %s",
        bool(entry.data.get("auth_service")),
    )
    client = MbrellaClient(
        refresh_token=entry.data[CONF_REFRESH_TOKEN],
        access_token=entry.data.get("token", {}).get("access_token"),
        auth0_cookie=entry.data.get("auth0_cookie"),
        did_cookie=entry.data.get("did_cookie"),
        dpop_private_key=entry.data.get("dpop_private_key"),
        dpop_public_jwk=entry.data.get("dpop_public_jwk"),
        auth_service=entry.data.get("auth_service"),
    )

    dev_reg = dr.async_get(hass)
    hass.data[DOMAIN][entry.entry_id] = coordinator = MbrellaDataUpdateCoordinator(
        hass,
        config_entry=entry,
        dev_reg=dev_reg,
        client=client,
    )

    await coordinator.async_load_stored_data()

    # Persist DPoP keypair if not yet stored (first run or migration)
    if not entry.data.get("dpop_private_key"):
        hass.config_entries.async_update_entry(
            entry,
            data={
                **entry.data,
                "dpop_private_key": client._dpop_private_key,
                "dpop_public_jwk": client._dpop_public_jwk,
            },
        )
        _LOGGER.debug("[mbrella|async_setup_entry] persisted new DPoP keypair")

    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove a config entry and clean up stored data."""
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.data")
    await store.async_remove()


class MbrellaDataUpdateCoordinator(DataUpdateCoordinator):
    """Data update coordinator for Mbrella."""

    data: dict[str, MbrellaItem]
    config_entry: ConfigEntry

    def __init__(self, hass, config_entry, dev_reg, client: MbrellaClient) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=COORDINATOR_UPDATE_INTERVAL,
            config_entry=config_entry,
        )
        self._device_registry = dev_reg
        self.client = client
        self._store = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{config_entry.entry_id}.data"
        )

    async def async_load_stored_data(self) -> None:
        """Load persisted data from storage."""
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self.data = {k: MbrellaItem(**v) for k, v in stored.items()}
            _LOGGER.debug(
                "[MbrellaDataUpdateCoordinator|async_load_stored_data] loaded %d items",
                len(self.data),
            )
        else:
            _LOGGER.debug(
                "[MbrellaDataUpdateCoordinator|async_load_stored_data] no stored data found"
            )

    async def _async_update_data(self) -> dict | None:
        _LOGGER.debug("[MbrellaDataUpdateCoordinator|_async_update_data] fetching data")
        try:
            data = await self.hass.async_add_executor_job(
                self.client.fetch_data, self.data
            )
            # Persist new token if re-authenticated via cookies
            if getattr(self.client, "_new_token_data", None):
                new_token = self.client._new_token_data
                self.client._new_token_data = None
                updated = {
                    **self.config_entry.data,
                    "refresh_token": new_token["refresh_token"],
                    "token": new_token,
                }
                if new_token.get("auth0_cookie"):
                    updated["auth0_cookie"] = new_token["auth0_cookie"]
                    self.client._auth0_cookie = new_token["auth0_cookie"]
                if new_token.get("did_cookie"):
                    updated["did_cookie"] = new_token["did_cookie"]
                    self.client._did_cookie = new_token["did_cookie"]
                updated["dpop_private_key"] = self.client._dpop_private_key
                updated["dpop_public_jwk"] = self.client._dpop_public_jwk
                self.hass.config_entries.async_update_entry(
                    self.config_entry, data=updated
                )
                _LOGGER.debug(
                    "[MbrellaDataUpdateCoordinator] persisted new token+cookies+dpop after re-auth"
                )
            await self._store.async_save({k: vars(v) for k, v in data.items()})
            _LOGGER.debug(
                "[MbrellaDataUpdateCoordinator|_async_update_data] saved %d items",
                len(data),
            )
            return data
        except MbrellaAuthExpiredException as exception:
            _LOGGER.warning(
                "[mbrella|coordinator] all re-auth methods failed, starting reauth: %s",
                exception,
            )
            raise ConfigEntryAuthFailed(exception) from exception
        except BadCredentialsException as exception:
            _LOGGER.warning("[mbrella|coordinator] bad credentials: %s", exception)
            raise UpdateFailed(f"BadCredentialsException {exception}") from exception
        except ConnectionError as exception:
            _LOGGER.warning(
                "[mbrella|coordinator] connection error, retrying later: %s", exception
            )
            raise UpdateFailed(f"ConnectionError {exception}") from exception
        except MbrellaServiceException as exception:
            _LOGGER.warning("[mbrella|coordinator] service error: %s", exception)
            raise UpdateFailed(f"MbrellaServiceException {exception}") from exception
        except MbrellaException as exception:
            _LOGGER.warning("[mbrella|coordinator] Mbrella error: %s", exception)
            raise UpdateFailed(f"MbrellaException {exception}") from exception
        except Exception as exception:
            _LOGGER.exception("[mbrella|coordinator] unexpected error")
            raise UpdateFailed(f"Exception {exception}") from exception
