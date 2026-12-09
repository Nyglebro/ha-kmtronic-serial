from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(RelaySwitch(entry, channel) for channel in range(1, 9))


class RelaySwitch(CoordinatorEntity, SwitchEntity):
    _attr_has_entity_name = True

    def __init__(self, entry, channel):
        super().__init__(entry.runtime_data)
        self.channel = channel
        self._attr_name = f"Relay {channel}"
        self._attr_unique_id = f"{entry.unique_id}_{channel}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.unique_id)},
                                            name=entry.title, manufacturer="KMtronic",
                                            model="8-channel serial relay")

    @property
    def is_on(self):
        return self.coordinator.data[self.channel - 1]

    async def async_turn_on(self, **kwargs):
        await self.coordinator.switch(self.channel, True)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.switch(self.channel, False)
