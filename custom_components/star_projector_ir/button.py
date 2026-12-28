"""Keys of the remote without a state of their own."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ProjectorConfigEntry
from .entity import ProjectorEntity
from .model import Key
from .projector import Projector

PARALLEL_UPDATES = 0

KEYS = (
    Key.BRIGHTNESS,
    Key.SPEED_UP,
    Key.SPEED_DOWN,
    Key.SOUND_MODE,
    Key.MUSIC,
    Key.VOLUME_UP,
    Key.VOLUME_DOWN,
    Key.PREVIOUS,
    Key.NEXT,
    Key.TIMER_OFF,
    Key.TIMER_1H,
    Key.TIMER_2H,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProjectorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    projector = entry.runtime_data
    async_add_entities(
        [
            *(KeyButton(projector, key) for key in KEYS),
            CorrectButton(projector, "nebula"),
            CorrectButton(projector, "laser"),
        ]
    )


class KeyButton(ProjectorEntity, ButtonEntity):
    """Presses a key of the remote."""

    def __init__(self, projector: Projector, key: Key) -> None:
        """Initialize the button."""
        super().__init__(projector, key.name.lower())
        self._key = key

    @override
    async def async_press(self) -> None:
        """Press the key."""
        await self.projector.async_press(self._key, self._context)


class CorrectButton(ProjectorEntity, ButtonEntity):
    """Flips the assumed state without sending anything."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, projector: Projector, part: str) -> None:
        """Initialize the button."""
        super().__init__(projector, f"correct_{part}")
        self._part = part

    @override
    async def async_press(self) -> None:
        """Correct the state."""
        self.projector.async_correct(**{self._part: True})
