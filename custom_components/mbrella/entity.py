"""Base Mbrella entity."""

from __future__ import annotations

from datetime import datetime
import logging

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.entity import DeviceInfo, EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MbrellaDataUpdateCoordinator
from .const import ATTRIBUTION, DOMAIN, NAME, VERSION
from .models import MbrellaItem

_LOGGER = logging.getLogger(__name__)


class MbrellaEntity(CoordinatorEntity[MbrellaDataUpdateCoordinator]):
    """Base Mbrella entity."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self, coordinator, description: EntityDescription, item: MbrellaItem
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._item = item
        self._key = item.key
        self._attr_unique_id = f"{DOMAIN}_{item.key}"
        if not description.translation_key:
            self._attr_name = item.name
        self.last_synced = datetime.now()
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(item.device_key))},
            name=item.device_name,
            manufacturer=NAME,
            entry_type=DeviceEntryType.SERVICE,
            model=item.device_model,
            sw_version=VERSION,
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        if self.coordinator.data:
            for item in self.coordinator.data.values():
                if self._key == item.key:
                    self.last_synced = datetime.now()
                    self._item = item
                    self.async_write_ha_state()
                    return

    @property
    def item(self) -> MbrellaItem:
        """Return the Mbrella item."""
        return self._item

    @property
    def available(self) -> bool:
        """Return entity availability."""
        return self._item is not None
