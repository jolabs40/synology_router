"""Boutons d'action pour Synology Router (SRM)."""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SrmApiError
from .const import DATA_API, DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [SrmRebootButton(data[DATA_API], data["device_info"], data["host"])]
    )


class SrmRebootButton(ButtonEntity):
    """Redémarre le routeur Synology."""

    _attr_has_entity_name = True
    _attr_name = "Redémarrer"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_icon = "mdi:restart"

    def __init__(self, api, device_info, host) -> None:
        self._api = api
        self._attr_unique_id = f"{host}_reboot"
        self._attr_device_info = device_info

    async def async_press(self) -> None:
        try:
            await self._api.async_reboot()
            _LOGGER.warning("Redémarrage du routeur Synology demandé")
        except SrmApiError as err:
            _LOGGER.error("Échec du redémarrage du routeur: %s", err)
