"""KMtronic Serial integration."""
import asyncio
from datetime import timedelta
import logging

from homeassistant.const import Platform
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .ports import open_port
from .transport import RelayBoard, RelayError

DOMAIN = "kmtronic_serial"


class RelayCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), name="KMtronic Serial",
                         update_interval=timedelta(seconds=10), config_entry=entry)
        self.board = RelayBoard(entry.data["port"], open_port)
        self.lock = asyncio.Lock()

    async def _async_update_data(self):
        async with self.lock:
            try:
                return await self.hass.async_add_executor_job(self.board.transact)
            except RelayError as err:
                raise UpdateFailed(str(err)) from err

    async def switch(self, channel, state):
        async with self.lock:
            try:
                states = await self.hass.async_add_executor_job(self.board.transact, channel, state)
            except RelayError as err:
                self.async_set_update_error(UpdateFailed(str(err)))
                raise HomeAssistantError(str(err)) from err
            self.async_set_updated_data(states)


async def async_setup_entry(hass, entry):
    coordinator = RelayCoordinator(hass, entry)
    try:
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = coordinator
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.SWITCH])
    except BaseException:
        await hass.async_add_executor_job(coordinator.board.close)
        raise
    return True


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, [Platform.SWITCH]):
        await hass.async_add_executor_job(entry.runtime_data.board.close)
        return True
    return False
