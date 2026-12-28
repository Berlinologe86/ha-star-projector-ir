"""Base entity for the Star Projector Infrared integration."""

from typing import override

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .projector import Projector


class ProjectorEntity(Entity):
    """An entity of the projector."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, projector: Projector, key: str) -> None:
        """Initialize the entity."""
        self.projector = projector
        self._attr_translation_key = key
        self._attr_unique_id = f"{projector.entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, projector.entry.entry_id)},
            name=projector.entry.title,
            model="BL-XK01",
        )

    @property
    @override
    def available(self) -> bool:
        """Return True if the projector can be reached."""
        return self.projector.available

    @override
    async def async_added_to_hass(self) -> None:
        """Follow the projector."""
        self.async_on_remove(
            self.projector.async_add_state_listener(self.async_write_ha_state)
        )
