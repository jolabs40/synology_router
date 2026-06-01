"""Device tracker moderne (ScannerEntity) pour Synology Router (SRM).

Chaque appareil de la liste DHCP devient un ``device_tracker`` basé sur une
config entry (plus de plateforme legacy / async_see). Les entités sont
ajoutées dynamiquement au fur et à mesure que de nouveaux appareils
apparaissent. La présence (``is_connected``) suit la liste DHCP courante.
"""
from __future__ import annotations

from homeassistant.components.device_tracker import ScannerEntity, SourceType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import PRESENCE_CATEGORIES, categorize
from .const import DATA_COORDINATOR, DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Crée les device_tracker et suit l'apparition de nouveaux appareils."""
    coordinator = hass.data[DOMAIN][entry.entry_id][DATA_COORDINATOR]
    tracked: set[str] = set()

    @callback
    def _add_new_devices() -> None:
        if not coordinator.data:
            return
        new_entities = []
        for device in coordinator.data.get("devices", []):
            mac = device.get("mac")
            if mac and mac not in tracked:
                tracked.add(mac)
                new_entities.append(SrmDeviceTracker(coordinator, mac))
        if new_entities:
            async_add_entities(new_entities)

    entry.async_on_unload(coordinator.async_add_listener(_add_new_devices))
    _add_new_devices()


class SrmDeviceTracker(CoordinatorEntity, ScannerEntity):
    """Suivi de présence d'un appareil basé sur la liste DHCP du routeur."""

    _attr_has_entity_name = False

    def __init__(self, coordinator, mac: str) -> None:
        super().__init__(coordinator)
        self._mac = mac
        # Activé par défaut uniquement pour les appareils « personnes »
        device = self._device() or {}
        category = device.get("category") or categorize(device.get("hostname"))
        self._attr_entity_registry_enabled_default = category in PRESENCE_CATEGORIES

    def _device(self) -> dict | None:
        """Retourne l'enregistrement courant de l'appareil (ou None si absent)."""
        if not self.coordinator.data:
            return None
        for device in self.coordinator.data.get("devices", []):
            if device.get("mac") == self._mac:
                return device
        return None

    @property
    def unique_id(self) -> str:
        return self._mac

    @property
    def source_type(self) -> SourceType:
        return SourceType.ROUTER

    @property
    def is_connected(self) -> bool:
        device = self._device()
        return bool(device and device.get("is_online"))

    @property
    def mac_address(self) -> str:
        return self._mac

    @property
    def ip_address(self) -> str | None:
        device = self._device()
        return device.get("ip") if device else None

    @property
    def hostname(self) -> str | None:
        device = self._device()
        return device.get("hostname") if device else None

    @property
    def name(self) -> str:
        device = self._device()
        if device and device.get("hostname"):
            return device["hostname"]
        return self._mac

    @property
    def extra_state_attributes(self) -> dict:
        device = self._device() or {}
        return {
            "connection": device.get("connection"),
            "is_wireless": device.get("is_wireless"),
            "category": device.get("category"),
        }
