"""The Roku Smart Home integration."""

from __future__ import annotations

from functools import partial

from roku_smarthome import RokuSmartHome

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import cookie_file
from .coordinator import RokuConfigEntry, RokuCoordinator

PLATFORMS = [Platform.LIGHT, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: RokuConfigEntry) -> bool:
    client = await hass.async_add_executor_job(
        partial(RokuSmartHome, cookie_file(hass), timeout=15.0)
    )
    coordinator = RokuCoordinator(hass, entry, client)
    try:
        await coordinator.async_config_entry_first_refresh()
    except BaseException:
        await hass.async_add_executor_job(client.close)
        raise

    entry.runtime_data = coordinator
    await coordinator.async_start_live()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: RokuConfigEntry) -> bool:
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_shutdown()
    return unloaded
