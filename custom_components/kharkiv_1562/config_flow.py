"""UI configuration for Kharkiv 1562."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from .const import (
    DOMAIN, CONF_STREET_ID, CONF_HOUSE_ID, CONF_STREET, CONF_HOUSE,
)


class Kharkiv1562ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None):
        if user_input is not None:
            await self.async_set_unique_id(
                f"{user_input[CONF_STREET_ID]}_{user_input[CONF_HOUSE_ID]}"
            )
            self._abort_if_unique_id_configured()
            title = f"{user_input[CONF_STREET]}, {user_input[CONF_HOUSE]}"
            return self.async_create_entry(title=title, data=user_input)

        schema = vol.Schema({
            vol.Required(key): str
            for key in (CONF_STREET_ID, CONF_HOUSE_ID, CONF_STREET, CONF_HOUSE)
        })
        return self.async_show_form(step_id="user", data_schema=schema)
