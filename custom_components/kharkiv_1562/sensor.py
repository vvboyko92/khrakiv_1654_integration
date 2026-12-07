"""Kharkiv 1562 status and revision sensors."""
from homeassistant.components.sensor import SensorEntity
from .const import DOMAIN
from .entity import KharkivEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        KharkivStatusSensor(coordinator),
        KharkivRevisionSensor(coordinator),
    ])


class KharkivStatusSensor(KharkivEntity, SensorEntity):
    _attr_name = "Статус електропостачання"
    _attr_icon = "mdi:transmission-tower"

    def __init__(self, coordinator):
        super().__init__(coordinator, "status")

    @property
    def native_value(self):
        return self.coordinator.data["status"]

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {
            "active_count": data["active_count"],
            "upcoming_count": data["upcoming_count"],
            "checked_at": data["checked_at"],
            "events": data["events"],
        }


class KharkivRevisionSensor(KharkivEntity, SensorEntity):
    _attr_name = "Зміни оголошень"
    _attr_icon = "mdi:calendar-alert"

    def __init__(self, coordinator):
        super().__init__(coordinator, "revision")

    @property
    def native_value(self):
        return self.coordinator.data["revision"]

    @property
    def extra_state_attributes(self):
        return {"checked_at": self.coordinator.data["checked_at"]}
