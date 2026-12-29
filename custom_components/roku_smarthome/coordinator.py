"""Coordinator for the Roku Smart Home integration."""

from __future__ import annotations

import inspect
import logging

from roku_smarthome import Device, RokuSmartHome, RokuUnavailable, SessionExpired

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type RokuConfigEntry = ConfigEntry[RokuCoordinator]


class RokuCoordinator(DataUpdateCoordinator[dict[str, Device]]):
    """Fetches the device list and applies live pushes from Roku."""

    config_entry: RokuConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: RokuConfigEntry, client: RokuSmartHome
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client
        self._unsub_live = None

    async def _async_update_data(self) -> dict[str, Device]:
        try:
            devices = await self.hass.async_add_executor_job(self._fetch_devices)
        except SessionExpired as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except RokuUnavailable as err:
            raise UpdateFailed(str(err)) from err
        # Rooms are Roku-side groups; their members are exposed individually.
        return {
            d.id: d
            for d in devices
            if not getattr(d, "is_group", False) and d.type != "camera"
        }

    def _fetch_devices(self) -> list[Device]:
        # Library releases after 0.3.2 nest devices in room groups.
        if "include_members" in inspect.signature(self.client.devices).parameters:
            return self.client.devices(0, include_members=True)
        return self.client.devices(0)

    async def async_start_live(self) -> None:
        """Subscribe to Roku's push updates; polling covers for a failure."""

        def _on_change(device: Device) -> None:
            self.hass.loop.call_soon_threadsafe(self._handle_push, device)

        try:
            self._unsub_live = await self.hass.async_add_executor_job(
                self.client.on_change, _on_change
            )
        except (SessionExpired, RokuUnavailable) as err:
            _LOGGER.warning("Live updates unavailable, falling back to polling: %s", err)

    @callback
    def _handle_push(self, device: Device) -> None:
        if self.data is None or device.id not in self.data:
            return
        self.async_set_updated_data({**self.data, device.id: device})

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        if self._unsub_live is not None:
            await self.hass.async_add_executor_job(self._unsub_live)
            self._unsub_live = None
        await self.hass.async_add_executor_job(self.client.close)
