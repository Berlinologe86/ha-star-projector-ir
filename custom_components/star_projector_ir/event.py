"""Keys pressed on the original remote."""

from typing import override

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ProjectorConfigEntry
from .entity import ProjectorEntity
from .model import Key
from .projector import Projector

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProjectorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the event entity if there is a receiver."""
    if entry.runtime_data.receiver:
        async_add_entities([RemoteEvent(entry.runtime_data)])


class RemoteEvent(ProjectorEntity, EventEntity):
    """Fires when a key of the original remote was received."""

    _attr_event_types = [key.name.lower() for key in Key]

    def __init__(self, projector: Projector) -> None:
        """Initialize the event entity."""
        super().__init__(projector, "remote")

    @override
    async def async_added_to_hass(self) -> None:
        """Listen for keys."""
        await super().async_added_to_hass()
        self.async_on_remove(self.projector.async_add_key_listener(self._key_pressed))

    @callback
    def _key_pressed(self, key: Key) -> None:
        self._trigger_event(key.name.lower())
        self.async_write_ha_state()
