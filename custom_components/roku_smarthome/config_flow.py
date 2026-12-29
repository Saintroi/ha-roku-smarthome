"""Config flow for the Roku Smart Home integration."""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any

from roku_smarthome import RokuSmartHome, RokuUnavailable, SessionExpired
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import CONF_COOKIE, DOMAIN, cookie_file

PLACEHOLDERS = {"url": "https://my.roku.com/smarthome"}

STEP_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_COOKIE): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
    }
)


class RokuSmartHomeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Sign in by pasting the my.roku.com session cookie."""

    VERSION = 1

    async def _import_cookie(self, header: str) -> str | None:
        """Verify and save the cookie; return an error key, or None on success."""
        client = RokuSmartHome(cookie_file(self.hass))
        try:
            await self.hass.async_add_executor_job(
                partial(client.import_cookie_header, header, verify=True)
            )
        except ValueError:
            return "invalid_cookie"
        except SessionExpired:
            return "invalid_auth"
        except RokuUnavailable:
            return "cannot_connect"
        finally:
            await self.hass.async_add_executor_job(client.close)
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if error := await self._import_cookie(user_input[CONF_COOKIE]):
                errors["base"] = error
            else:
                return self.async_create_entry(title="Roku Smart Home", data={})
        return self.async_show_form(
            step_id="user",
            data_schema=STEP_SCHEMA,
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if error := await self._import_cookie(user_input[CONF_COOKIE]):
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(self._get_reauth_entry())
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_SCHEMA,
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )
