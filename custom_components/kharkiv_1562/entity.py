"""Shared entity metadata."""
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, CONF_STREET, CONF_HOUSE


class KharkivEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, suffix: str):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{suffix}"
        address = f"{coordinator.entry.data[CONF_STREET]}, {coordinator.entry.data[CONF_HOUSE]}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=f"Kharkiv 1562 — {address}",
            manufacturer="1562 Kharkiv",
            model="Оголошення про електропостачання",
        )
