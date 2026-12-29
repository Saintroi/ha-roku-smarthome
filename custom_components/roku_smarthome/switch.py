"""Switch platform for the Roku Smart Home integration."""

from __future__ import annotations

from typing import Any

from roku_smarthome import Device

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import RokuConfigEntry
from .entity import RokuEntity


def _is_switch(device: Device) -> bool:
    return device.type != "light" and "power" in device.supported_commands


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RokuConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        new = [
            d for d in coordinator.data.values() if _is_switch(d) and d.id not in known
        ]
        known.update(d.id for d in new)
        async_add_entities(RokuSwitch(coordinator, d.id) for d in new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class RokuSwitch(RokuEntity, SwitchEntity):
    """A Roku Smart Plug."""

    _attr_device_class = SwitchDeviceClass.OUTLET

    @property
    def is_on(self) -> bool | None:
        device = self.device
        return None if device is None else device.is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_command(self.device.turn_on)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_command(self.device.turn_off)
