"""Capteurs pour Synology Router (SRM)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DATA_COORDINATOR, DOMAIN


@dataclass(frozen=True, kw_only=True)
class SrmSensorDescription(SensorEntityDescription):
    """Description d'un capteur SRM avec sa fonction d'extraction."""

    value_fn: Callable[[dict], object]


SENSORS: tuple[SrmSensorDescription, ...] = (
    SrmSensorDescription(
        key="device_count",
        name="Appareils connectés",
        icon="mdi:lan-connect",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("device_count"),
    ),
    SrmSensorDescription(
        key="public_ip",
        name="IP publique",
        icon="mdi:ip-network",
        value_fn=lambda d: d.get("public_ip"),
    ),
    SrmSensorDescription(
        key="wan_status",
        name="Statut WAN",
        icon="mdi:wan",
        value_fn=lambda d: d.get("wan_status"),
    ),
    SrmSensorDescription(
        key="cpu_load",
        name="Charge CPU",
        icon="mdi:cpu-32-bit",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("cpu_load"),
    ),
    SrmSensorDescription(
        key="memory_usage",
        name="Utilisation mémoire",
        icon="mdi:memory",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("memory_usage"),
    ),
    SrmSensorDescription(
        key="net_rx_kb",
        name="Débit descendant",
        icon="mdi:download-network",
        native_unit_of_measurement="kB/s",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("net_rx_kb"),
    ),
    SrmSensorDescription(
        key="net_tx_kb",
        name="Débit montant",
        icon="mdi:upload-network",
        native_unit_of_measurement="kB/s",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("net_tx_kb"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configuration des capteurs depuis la config entry."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data[DATA_COORDINATOR]
    device_info = data["device_info"]
    host = data["host"]
    async_add_entities(
        SrmSensor(coordinator, desc, device_info, host) for desc in SENSORS
    )


class SrmSensor(CoordinatorEntity, SensorEntity):
    """Capteur générique basé sur le coordinator."""

    entity_description: SrmSensorDescription
    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({"devices"})

    def __init__(self, coordinator, description, device_info, host) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{host}_{description.key}"
        self._attr_device_info = device_info

    @property
    def native_value(self):
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        """Expose la liste complète des appareils sur le capteur de comptage."""
        if self.entity_description.key != "device_count" or not self.coordinator.data:
            return None
        return {"devices": self.coordinator.data.get("devices", [])}
