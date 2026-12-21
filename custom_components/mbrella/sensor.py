"""Mbrella sensor platform."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import MbrellaDataUpdateCoordinator
from .const import DOMAIN
from .entity import MbrellaEntity
from .models import MbrellaItem

_LOGGER = logging.getLogger(__name__)


@dataclass
class MbrellaSensorDescription(SensorEntityDescription):
    """Class to describe a Mbrella sensor."""


SENSOR_DESCRIPTIONS: list[MbrellaSensorDescription] = [
    MbrellaSensorDescription(key="trips", icon="mdi:bike"),
    MbrellaSensorDescription(key="trips_recent", icon="mdi:bike-fast"),
    MbrellaSensorDescription(
        key="allowance", icon="mdi:cash", native_unit_of_measurement="EUR"
    ),
    MbrellaSensorDescription(
        key="allowance_yearly",
        icon="mdi:cash-multiple",
        native_unit_of_measurement="EUR",
    ),
    MbrellaSensorDescription(key="allowance_status", icon="mdi:cash-check"),
    MbrellaSensorDescription(
        key="kilometers",
        icon="mdi:map-marker-distance",
        native_unit_of_measurement="km",
    ),
    MbrellaSensorDescription(key="status", icon="mdi:check-circle"),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Mbrella sensors from a config entry."""
    coordinator: MbrellaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[MbrellaSensor] = []
    SUPPORTED_KEYS = {d.key: d for d in SENSOR_DESCRIPTIONS}

    if coordinator.data:
        for item in coordinator.data.values():
            if description := SUPPORTED_KEYS.get(item.type):
                sensor_description = MbrellaSensorDescription(
                    key=str(item.key),
                    translation_key=item.translation_key or None,
                    name=item.name if not item.translation_key else None,
                    icon=description.icon,
                    native_unit_of_measurement=description.native_unit_of_measurement,
                )
                entities.append(
                    MbrellaSensor(
                        coordinator=coordinator,
                        description=sensor_description,
                        item=item,
                    )
                )
        async_add_entities(entities)


class MbrellaSensor(MbrellaEntity, SensorEntity):
    """Representation of a Mbrella sensor."""

    entity_description: MbrellaSensorDescription
    _attr_should_poll = False

    def __init__(
        self, coordinator, description: EntityDescription, item: MbrellaItem
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description, item)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        if not self.coordinator.data:
            return {}
        return {"last_synced": self.last_synced, **self.item.extra_attributes}

    @property
    def native_value(self) -> StateType:
        """Return the sensor value."""
        return self.item.state
