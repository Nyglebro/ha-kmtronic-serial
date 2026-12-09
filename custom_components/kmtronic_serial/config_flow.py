from pathlib import Path

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from . import DOMAIN
from .ports import paths, probe
from .transport import RelayError


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            port = user_input["port"].strip()
            if not port.startswith("/dev/") or ".." in Path(port).parts:
                errors["port"] = "invalid_port"
            else:
                identity = await self.hass.async_add_executor_job(Path(port).resolve)
                for entry in self._async_current_entries():
                    other = await self.hass.async_add_executor_job(Path(entry.data["port"]).resolve)
                    if identity == other:
                        return self.async_abort(reason="already_configured")
                await self.async_set_unique_id(port)
                self._abort_if_unique_id_configured()
                try:
                    await self.hass.async_add_executor_job(probe, port)
                except (OSError, RelayError):
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title="KMtronic Serial", data={"port": port})
        options = await self.hass.async_add_executor_job(paths)
        field = selector.SelectSelector(selector.SelectSelectorConfig(
            options=options, custom_value=True, mode=selector.SelectSelectorMode.DROPDOWN))
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("port"): field}), errors=errors)
