"""The nebula of the star projector."""

from typing import Any, override

from homeassistant.components.light import (
    ATTR_EFFECT,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ProjectorConfigEntry
from .entity import ProjectorEntity
from .model import EFFECTS
from .projector import Projector

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProjectorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the light."""
    async_add_entities([NebulaLight(entry.runtime_data)])


class NebulaLight(ProjectorEntity, LightEntity):
    """The coloured LED nebula."""

    _attr_assumed_state = True
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = list(EFFECTS)

    def __init__(self, projector: Projector) -> None:
        """Initialize the light."""
        super().__init__(projector, "nebula")

    @property
    @override
    def is_on(self) -> bool:
        """Return True if the nebula should be lit."""
        return self.projector.state.nebula

    @property
    @override
    def effect(self) -> str | None:
        """Return the shown colours or colour change."""
        effect = self.projector.state.effect
        return effect if effect in EFFECTS else None

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch the nebula on or select an effect."""
        await self.projector.async_set_nebula(
            True, kwargs.get(ATTR_EFFECT), self._context
        )

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the nebula off."""
        await self.projector.async_set_nebula(False, context=self._context)
