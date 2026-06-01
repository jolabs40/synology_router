"""Switches pour Synology Router (SRM)."""
from __future__ import annotations

import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SrmApiError
from .const import DATA_API, DATA_COORDINATOR, DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SrmGuestWifiSwitch(
                data[DATA_COORDINATOR],
                data[DATA_API],
                data["device_info"],
                data["host"],
            )
        ]
    )


class SrmGuestWifiSwitch(CoordinatorEntity, SwitchEntity):
    """Active/désactive le réseau Wi-Fi invité."""

    _attr_has_entity_name = True
    _attr_name = "Wi-Fi invité"
    _attr_icon = "mdi:wifi-lock-open"

    def __init__(self, coordinator, api, device_info, host) -> None:
        super().__init__(coordinator)
        self._api = api
        self._attr_unique_id = f"{host}_guest_wifi"
        self._attr_device_info = device_info

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return bool(self.coordinator.data.get("guest_wifi"))

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)

    async def _set(self, enable: bool) -> None:
        try:
            await self._api.async_set_guest_wifi(enable)
        except SrmApiError as err:
            _LOGGER.error("Échec du changement Wi-Fi invité: %s", err)
            return
        await self.coordinator.async_request_refresh()
