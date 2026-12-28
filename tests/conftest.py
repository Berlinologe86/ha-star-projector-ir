"""Fixtures: a fake infrared emitter and receiver."""

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.infrared.common import (
    MockInfraredEmitterEntity,
    MockInfraredReceiverEntity,
    init_infrared_fixture_helper,
)

from homeassistant.components.infrared import DATA_COMPONENT, InfraredReceivedSignal

from custom_components.star_projector_ir import config_flow, projector
from custom_components.star_projector_ir.const import DOMAIN
from custom_components.star_projector_ir.model import Key

EMITTER = "infrared.test_ir_emitter"
RECEIVER = "infrared.test_ir_receiver"


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    """Do not wait between keys."""
    monkeypatch.setattr(projector, "KEY_GAP", 0)
    monkeypatch.setattr(config_flow, "TEST_GAP", 0)


class FakeEmitter(MockInfraredEmitterEntity):
    """Remembers the keys it was asked to send."""

    def take(self):
        """Return the keys sent since the last call."""
        commands, self.send_command_calls = self.send_command_calls, []
        assert all(command.address == 0 for command in commands)
        return [Key(command.command) for command in commands]


class FakeReceiver(MockInfraredReceiverEntity):
    """Delivers keys as if the original remote was used."""

    def receive(self, command):
        """Pretend that a command was received."""
        self._handle_received_signal(
            InfraredReceivedSignal(timings=command.get_raw_timings())
        )


@pytest.fixture
async def infrared(hass):
    """Set up the fake infrared hardware."""
    await init_infrared_fixture_helper(hass)
    emitter, receiver = FakeEmitter("emitter"), FakeReceiver("receiver")
    await hass.data[DATA_COMPONENT].async_add_entities([emitter, receiver])
    assert (emitter.entity_id, receiver.entity_id) == (EMITTER, RECEIVER)
    return emitter, receiver


@pytest.fixture
def add_projector(hass, infrared):
    """Return a function that sets up a projector."""

    async def add(**data):
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="Star projector",
            data={
                "infrared_entity_id": EMITTER,
                "infrared_receiver_entity_id": RECEIVER,
                "auto_off_hours": 4,
                "nebula_on": True,
                "laser_on": True,
                **data,
            },
        )
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return entry

    return add
