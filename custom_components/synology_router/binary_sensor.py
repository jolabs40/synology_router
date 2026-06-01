"""Binary sensor (connectivité WAN) pour Synology Router (SRM)."""
from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DATA_COORDINATOR, DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SrmWanBinarySensor(
                data[DATA_COORDINATOR], data["device_info"], data["host"]
            )
        ]
    )


class SrmWanBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Indique si la connexion WAN est active."""

    _attr_has_entity_name = True
    _attr_name = "WAN en ligne"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, device_info, host) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{host}_wan_online"
        self._attr_device_info = device_info

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get("wan_status") == "normal"
