"""Constants for the Roku Smart Home integration."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from homeassistant.core import HomeAssistant

DOMAIN = "roku_smarthome"
CONF_COOKIE = "cookie"

# Live updates arrive by push; this poll is only a safety net.
SCAN_INTERVAL = timedelta(seconds=60)


def cookie_file(hass: HomeAssistant) -> Path:
    """Where the session cookie is kept. The library saves renewed cookies here."""
    return Path(hass.config.path(".storage", f"{DOMAIN}_cookies.json"))
