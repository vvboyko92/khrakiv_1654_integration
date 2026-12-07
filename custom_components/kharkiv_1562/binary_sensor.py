"""Binary indicator for active 1562 electricity notices."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from .const import DOMAIN
from .entity import KharkivEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([KharkivOutageSensor(coordinator)])


class KharkivOutageSensor(KharkivEntity, BinarySensorEntity):
    _attr_name = "Активне відключення"
    _attr_icon = "mdi:power-plug-off"

    def __init__(self, coordinator):
        super().__init__(coordinator, "active_outage")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data["active_count"] > 0
