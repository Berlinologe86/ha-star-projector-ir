"""The laser of the star projector."""

from typing import Any, override

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ProjectorConfigEntry
from .entity import ProjectorEntity
from .projector import Projector

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProjectorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    async_add_entities(
        [LaserSwitch(entry.runtime_data), LaserPulseSwitch(entry.runtime_data)]
    )


class LaserSwitch(ProjectorEntity, SwitchEntity):
    """The laser stars."""

    _attr_assumed_state = True

    def __init__(self, projector: Projector) -> None:
        """Initialize the switch."""
        super().__init__(projector, "laser")

    @property
    @override
    def is_on(self) -> bool:
        """Return True if the laser should be lit."""
        return self.projector.state.laser

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch the laser on."""
        await self.projector.async_set_laser(True, self._context)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the laser off."""
        await self.projector.async_set_laser(False, self._context)


class LaserPulseSwitch(ProjectorEntity, SwitchEntity):
    """Whether the laser pulses or shines steadily."""

    _attr_assumed_state = True
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, projector: Projector) -> None:
        """Initialize the switch."""
        super().__init__(projector, "laser_pulse")

    @property
    @override
    def available(self) -> bool:
        """Return True while the laser is lit; it ignores the key otherwise."""
        return super().available and self.projector.state.laser

    @property
    @override
    def is_on(self) -> bool:
        """Return True if the laser should be pulsing."""
        return self.projector.state.laser_pulse

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Let the laser pulse."""
        await self.projector.async_set_laser_pulse(True, self._context)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Let the laser shine steadily."""
        await self.projector.async_set_laser_pulse(False, self._context)
