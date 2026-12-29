"""Light platform for the Roku Smart Home integration."""

from __future__ import annotations

from typing import Any

from roku_smarthome import Device

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.color import brightness_to_value, value_to_brightness

from .coordinator import RokuConfigEntry, RokuCoordinator
from .entity import RokuEntity

BRIGHTNESS_SCALE = (1, 100)


def _is_light(device: Device) -> bool:
    return device.type == "light"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RokuConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        new = [d for d in coordinator.data.values() if _is_light(d) and d.id not in known]
        known.update(d.id for d in new)
        async_add_entities(RokuLight(coordinator, d.id) for d in new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


def _apply(device: Device, kwargs: dict[str, Any]) -> None:
    """Blocking: turn the light on and apply any requested color/brightness."""
    if not device.is_on or not kwargs:
        device.turn_on()
    if ATTR_RGB_COLOR in kwargs:
        device.set_color_rgb(*kwargs[ATTR_RGB_COLOR])
    elif ATTR_COLOR_TEMP_KELVIN in kwargs:
        device.set_color_temp(int(kwargs[ATTR_COLOR_TEMP_KELVIN]))
    if ATTR_BRIGHTNESS in kwargs:
        device.set_brightness(
            round(brightness_to_value(BRIGHTNESS_SCALE, kwargs[ATTR_BRIGHTNESS]))
        )


class RokuLight(RokuEntity, LightEntity):
    """A Roku Smart Bulb."""

    # Range of the tested bulb; the library accepts 1800-6500 K.
    _attr_min_color_temp_kelvin = 2700
    _attr_max_color_temp_kelvin = 6500

    def __init__(self, coordinator: RokuCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        device = coordinator.data[device_id]
        modes: set[ColorMode] = set()
        if "color" in device.supported_commands:
            modes.add(ColorMode.COLOR_TEMP)
            # Roku doesn't advertise RGB support; infer it from the reported state.
            if device.color_type == "rgb" or device.color_rgb:
                modes.add(ColorMode.RGB)
        elif "brightness" in device.supported_commands:
            modes.add(ColorMode.BRIGHTNESS)
        else:
            modes.add(ColorMode.ONOFF)
        self._attr_supported_color_modes = modes

    @property
    def is_on(self) -> bool | None:
        device = self.device
        return None if device is None else device.is_on

    @property
    def color_mode(self) -> ColorMode:
        modes = self._attr_supported_color_modes
        device = self.device
        if ColorMode.RGB in modes and device and device.color_type == "rgb":
            return ColorMode.RGB
        if ColorMode.COLOR_TEMP in modes:
            return ColorMode.COLOR_TEMP
        return next(iter(modes))

    @property
    def brightness(self) -> int | None:
        device = self.device
        if device is None or device.brightness is None:
            return None
        if device.brightness <= 0:
            return 0
        return value_to_brightness(BRIGHTNESS_SCALE, device.brightness)

    @property
    def color_temp_kelvin(self) -> int | None:
        device = self.device
        return device.color_temp if device else None

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        device = self.device
        if device and isinstance(device.color_rgb, list) and len(device.color_rgb) == 3:
            return tuple(device.color_rgb)  # type: ignore[return-value]
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_command(_apply, self.device, kwargs)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_command(self.device.turn_off)
