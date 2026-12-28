"""The Star Projector Infrared integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .projector import Projector, async_remove_store

PLATFORMS = [Platform.BUTTON, Platform.EVENT, Platform.LIGHT, Platform.SWITCH]

type ProjectorConfigEntry = ConfigEntry[Projector]


async def async_setup_entry(hass: HomeAssistant, entry: ProjectorConfigEntry) -> bool:
    """Set up a projector from a config entry."""
    projector = Projector(hass, entry)
    await projector.async_start()
    entry.runtime_data = projector
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ProjectorConfigEntry) -> bool:
    """Unload a config entry."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_stop()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ProjectorConfigEntry) -> None:
    """Delete the saved state of a removed projector."""
    await async_remove_store(hass, entry.entry_id)
