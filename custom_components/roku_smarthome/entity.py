"""Base entity for the Roku Smart Home integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from roku_smarthome import (
    CommandFailed,
    Device,
    RokuUnavailable,
    SessionExpired,
    UnsupportedCommand,
)

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RokuCoordinator


class RokuEntity(CoordinatorEntity[RokuCoordinator]):
    """A Roku Smart Home device."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, coordinator: RokuCoordinator, device_id: str) -> None:
        super().__init__(coordinator)
        self._device_id = device_id
        device = coordinator.data[device_id]
        self._attr_unique_id = device_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=device.name,
            manufacturer="Roku",
            model=device.model or None,
        )

    @property
    def device(self) -> Device | None:
        return self.coordinator.data.get(self._device_id)

    @property
    def available(self) -> bool:
        device = self.device
        return (
            super().available and device is not None and device.online is not False
        )

    async def _async_command(self, func: Callable[..., Any], *args: Any) -> None:
        """Run a blocking command, then publish the device's updated state."""
        try:
            await self.hass.async_add_executor_job(func, *args)
        except SessionExpired as err:
            self.coordinator.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(f"Roku session expired: {err}") from err
        except (RokuUnavailable, CommandFailed, UnsupportedCommand, ValueError) as err:
            raise HomeAssistantError(f"Roku command failed: {err}") from err
        self.coordinator.async_set_updated_data(dict(self.coordinator.data))
