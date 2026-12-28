"""Sends keys to the projector and keeps track of its assumed state."""

import asyncio
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
import logging
from typing import Any

from infrared_protocols.commands.nec import NECCommand

from homeassistant.components.infrared import (
    InfraredReceivedSignal,
    async_send_command,
    async_subscribe_receiver,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import (
    CALLBACK_TYPE,
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_track_point_in_utc_time,
    async_track_state_change_event,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AUTO_OFF,
    CONF_EMITTER,
    CONF_LASER_ON,
    CONF_NEBULA_ON,
    CONF_POWER,
    CONF_RECEIVER,
    DEFAULT_AUTO_OFF,
    DOMAIN,
)
from .model import NEC_ADDRESS, TIMERS, Key, ProjectorState

_LOGGER = logging.getLogger(__name__)

# Pause after each key, so that the projector sees separate key presses.
KEY_GAP = 0.5
# A receiver near the emitter also sees the keys Home Assistant sends.
ECHO_WINDOW = 1.5
SAVE_DELAY = 2
# The library reports the address together with its inverted copy.
RECEIVED_ADDRESS = NEC_ADDRESS | (~NEC_ADDRESS & 0xFF) << 8


def key_command(key: Key) -> NECCommand:
    """Return the infrared command of a key."""
    return NECCommand(address=NEC_ADDRESS, command=key.value)


def _store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    return Store(hass, 1, f"{DOMAIN}.{entry_id}")


async def async_remove_store(hass: HomeAssistant, entry_id: str) -> None:
    """Delete the saved state."""
    await _store(hass, entry_id).async_remove()


class Projector:
    """One projector, controlled through an infrared emitter."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the projector."""
        self.hass = hass
        self.entry = entry
        self.emitter: str = entry.data[CONF_EMITTER]
        self.receiver: str | None = entry.data.get(CONF_RECEIVER)
        self.power: str | None = entry.data.get(CONF_POWER)
        self.auto_off: float = entry.data.get(CONF_AUTO_OFF, DEFAULT_AUTO_OFF)
        self.state = ProjectorState(
            nebula=entry.data.get(CONF_NEBULA_ON, True),
            laser=entry.data.get(CONF_LASER_ON, True),
        )
        self.off_at: datetime | None = None
        self._powered = True
        self._store = _store(hass, entry.entry_id)
        self._lock = asyncio.Lock()
        self._sent: dict[Key, float] = {}
        self._state_listeners: list[Callable[[], None]] = []
        self._key_listeners: list[Callable[[Key], None]] = []
        self._unsubscribe: list[CALLBACK_TYPE] = []
        self._cancel_off: CALLBACK_TYPE | None = None
        self._cancel_receiver: CALLBACK_TYPE | None = None

    async def async_start(self) -> None:
        """Restore the saved state and start listening."""
        if saved := await self._store.async_load():
            self.state = ProjectorState.from_dict(saved["state"])
            self._powered = saved["powered"]
            self._schedule_off(dt_util.parse_datetime(saved["off_at"] or ""))
        elif not self.state.is_dark:
            self._start_auto_off()

        # The plug may have been switched while Home Assistant was not running.
        self._check_power()

        watched = [
            entity for entity in (self.emitter, self.receiver, self.power) if entity
        ]
        self._unsubscribe.append(
            async_track_state_change_event(self.hass, watched, self._entity_changed)
        )
        self._update_receiver()

    async def async_stop(self) -> None:
        """Stop listening and save the state."""
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe.clear()
        if self._cancel_receiver:
            self._cancel_receiver()
            self._cancel_receiver = None
        if self._cancel_off:
            self._cancel_off()
            self._cancel_off = None
        await self._store.async_save(self._data_to_save())

    # --- What entities use -------------------------------------------------

    @property
    def available(self) -> bool:
        """Return True if keys can reach a powered projector."""
        state = self.hass.states.get(self.emitter)
        if state is None or state.state == STATE_UNAVAILABLE:
            return False
        return not self.power or not self._is_state(self.power, STATE_OFF)

    @callback
    def async_add_state_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Call listener whenever the state or the availability changed."""
        self._state_listeners.append(listener)
        return lambda: self._state_listeners.remove(listener)

    @callback
    def async_add_key_listener(self, listener: Callable[[Key], None]) -> CALLBACK_TYPE:
        """Call listener for every key received from the original remote."""
        self._key_listeners.append(listener)
        return lambda: self._key_listeners.remove(listener)

    async def async_press(self, key: Key, context: Context | None = None) -> None:
        """Press one key."""
        async with self._lock:
            await self._send([key], context)

    async def async_set_nebula(
        self, on: bool, effect: str | None = None, context: Context | None = None
    ) -> None:
        """Switch the nebula and optionally select an effect."""
        async with self._lock:
            await self._send(self.state.keys_for_nebula(on, effect), context)

    async def async_set_laser(self, on: bool, context: Context | None = None) -> None:
        """Switch the laser."""
        async with self._lock:
            if self.state.laser != on:
                await self._send([Key.LASER], context)

    async def async_set_laser_pulse(
        self, on: bool, context: Context | None = None
    ) -> None:
        """Let the laser pulse or shine steadily."""
        async with self._lock:
            if self.state.laser_pulse != on:
                await self._send([Key.LASER_MODE], context)

    @callback
    def async_correct(self, *, nebula: bool = False, laser: bool = False) -> None:
        """Flip the assumed state without sending anything."""
        was_dark = self.state.is_dark
        if nebula:
            self.state.nebula = not self.state.nebula
        if laser:
            self.state.laser = not self.state.laser
        self._after_change(was_dark)

    # --- Keys ----------------------------------------------------------------

    async def _send(self, keys: Iterable[Key], context: Context | None) -> None:
        for key in keys:
            self._sent[key] = self.hass.loop.time()
            await async_send_command(self.hass, self.emitter, key_command(key), context)
            self._sent[key] = self.hass.loop.time()
            self._apply(key)
            await asyncio.sleep(KEY_GAP)

    @callback
    def _apply(self, key: Key) -> None:
        was_dark = self.state.is_dark
        self.state.press(key)
        if key in TIMERS:
            hours = TIMERS[key]
            self._schedule_off(
                dt_util.utcnow() + timedelta(hours=hours) if hours else None
            )
        self._after_change(was_dark)

    @callback
    def _after_change(self, was_dark: bool) -> None:
        if self.state.is_dark:
            self._schedule_off(None)
        elif was_dark:
            self._start_auto_off()
        self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        self._notify()

    @callback
    def _notify(self) -> None:
        for listener in tuple(self._state_listeners):
            listener()

    def _data_to_save(self) -> dict[str, Any]:
        return {
            "state": self.state.as_dict(),
            "powered": self._powered,
            "off_at": self.off_at.isoformat() if self.off_at else None,
        }

    # --- Automatic shut-off ----------------------------------------------------

    @callback
    def _start_auto_off(self) -> None:
        if self.auto_off:
            self._schedule_off(dt_util.utcnow() + timedelta(hours=self.auto_off))

    @callback
    def _schedule_off(self, when: datetime | None) -> None:
        if self._cancel_off:
            self._cancel_off()
            self._cancel_off = None
        self.off_at = when
        if when is not None:
            self._cancel_off = async_track_point_in_utc_time(
                self.hass, self._timer_elapsed, when
            )

    @callback
    def _timer_elapsed(self, _now: datetime) -> None:
        self._cancel_off = None
        was_dark = self.state.is_dark
        self.state.all_off()
        self._after_change(was_dark)

    # --- Other entities --------------------------------------------------------

    def _is_state(self, entity_id: str, wanted: str) -> bool:
        state = self.hass.states.get(entity_id)
        return state is not None and state.state == wanted

    @callback
    def _entity_changed(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        if entity_id == self.receiver:
            self._update_receiver()
        if entity_id == self.power:
            self._check_power()
        self._notify()

    @callback
    def _check_power(self) -> None:
        """Follow the smart plug. An unavailable plug changes nothing."""
        if self.power is None:
            return
        was_dark = self.state.is_dark
        if self._powered and self._is_state(self.power, STATE_OFF):
            self._powered = False
            self.state.all_off()
        elif not self._powered and self._is_state(self.power, STATE_ON):
            self._powered = True
            self.state.power_restored()
        else:
            return
        self._after_change(was_dark)

    @callback
    def _update_receiver(self) -> None:
        """Follow the receiver, which may appear later or be replaced."""
        if self.receiver is None:
            return
        state = self.hass.states.get(self.receiver)
        usable = state is not None and state.state != STATE_UNAVAILABLE
        if usable and self._cancel_receiver is None:
            try:
                self._cancel_receiver = async_subscribe_receiver(
                    self.hass, self.receiver, self._signal_received
                )
            except HomeAssistantError as err:
                _LOGGER.debug("Receiver %s not ready: %s", self.receiver, err)
        elif not usable and self._cancel_receiver is not None:
            self._cancel_receiver()
            self._cancel_receiver = None

    @callback
    def _signal_received(self, signal: InfraredReceivedSignal) -> None:
        command = NECCommand.from_raw_timings(signal.timings)
        if command is None or command.address != RECEIVED_ADDRESS:
            return
        try:
            key = Key(command.command)
        except ValueError:
            return
        sent = self._sent.get(key)
        if sent is not None and self.hass.loop.time() - sent < ECHO_WINDOW:
            _LOGGER.debug("Ignoring echo of %s", key.name)
            return
        self._apply(key)
        for listener in tuple(self._key_listeners):
            listener(key)
