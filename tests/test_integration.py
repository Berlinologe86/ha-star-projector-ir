"""Tests against a real Home Assistant core."""

from datetime import timedelta
import json
from pathlib import Path

import pytest
from pytest_homeassistant.common import async_fire_time_changed

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.star_projector_ir.const import DOMAIN
from custom_components.star_projector_ir.model import EFFECTS, Key
from custom_components.star_projector_ir.projector import key_command

from .conftest import EMITTER, RECEIVER

LIGHT = "light.star_projector_nebula"
LASER = "switch.star_projector_laser"
PULSE = "switch.star_projector_laser_pulses"
REMOTE = "event.star_projector_remote"


async def call(hass, service, entity_id, **data):
    domain, name = service.split(".")
    await hass.services.async_call(
        domain, name, {"entity_id": entity_id, **data}, blocking=True
    )
    await hass.async_block_till_done()


def value(hass, entity_id):
    return hass.states.get(entity_id).state


async def test_entities(hass, add_projector):
    entry = await add_projector()
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert len(entries) == 18
    assert value(hass, LIGHT) == "on"
    assert value(hass, LASER) == "on"
    assert hass.states.get(LIGHT).attributes["assumed_state"] is True
    assert hass.states.get(LIGHT).attributes["effect_list"] == list(EFFECTS)


async def test_no_event_entity_without_receiver(hass, add_projector):
    await add_projector(infrared_receiver_entity_id=None)
    assert hass.states.get(REMOTE) is None
    assert value(hass, LIGHT) == "on"


async def test_light_sends_toggle_only_when_needed(hass, infrared, add_projector):
    emitter, _ = infrared
    await add_projector()
    await call(hass, "light.turn_on", LIGHT)
    assert emitter.take() == []
    await call(hass, "light.turn_off", LIGHT)
    assert emitter.take() == [Key.LED]
    assert value(hass, LIGHT) == "off"
    await call(hass, "light.turn_off", LIGHT)
    assert emitter.take() == []


async def test_laser_sends_toggle_only_when_needed(hass, infrared, add_projector):
    emitter, _ = infrared
    await add_projector()
    await call(hass, "switch.turn_on", LASER)
    assert emitter.take() == []
    await call(hass, "switch.turn_off", LASER)
    assert emitter.take() == [Key.LASER]
    assert value(hass, LASER) == "off"


async def test_effect_from_off(hass, infrared, add_projector):
    emitter, _ = infrared
    await add_projector(nebula_on=False)
    await call(hass, "light.turn_on", LIGHT, effect="red_blue")
    assert emitter.take() == [Key.LED, Key.FADE_1, Key.RED, Key.BLUE]
    assert hass.states.get(LIGHT).attributes["effect"] == "red_blue"


async def test_steady_laser_survives_effect_change(hass, infrared, add_projector):
    emitter, _ = infrared
    await add_projector()
    await call(hass, "switch.turn_off", PULSE)
    assert emitter.take() == [Key.LASER_MODE]
    await call(hass, "light.turn_on", LIGHT, effect="blue")
    assert emitter.take() == [Key.FADE_1, Key.BLUE, Key.LASER_MODE]
    assert value(hass, PULSE) == "off"
    await call(hass, "switch.turn_off", LASER)
    assert value(hass, PULSE) == STATE_UNAVAILABLE


async def test_buttons(hass, infrared, add_projector):
    emitter, _ = infrared
    await add_projector()
    await call(hass, "button.press", "button.star_projector_faster")
    assert emitter.take() == [Key.SPEED_UP]
    await call(hass, "button.press", "button.star_projector_correct_nebula_state")
    assert emitter.take() == []
    assert value(hass, LIGHT) == "off"


async def test_original_remote_is_followed(hass, infrared, add_projector):
    _, receiver = infrared
    await add_projector()
    receiver.receive(key_command(Key.LASER))
    await hass.async_block_till_done()
    assert value(hass, LASER) == "off"
    assert hass.states.get(REMOTE).attributes["event_type"] == "laser"


async def test_own_echo_and_foreign_remotes_are_ignored(hass, infrared, add_projector):
    from infrared_protocols.commands.nec import NECCommand

    _, receiver = infrared
    await add_projector()
    await call(hass, "light.turn_off", LIGHT)
    receiver.receive(key_command(Key.LED))
    receiver.receive(NECCommand(address=0x04, command=Key.LASER.value))
    receiver.receive(NECCommand(address=0x00, command=0xFE))
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == "off"
    assert value(hass, LASER) == "on"
    assert value(hass, REMOTE) == "unknown"


@pytest.mark.parametrize(
    ("button", "hours"), [(None, 4), ("timer_1_hour", 1), ("timer_2_hours", 2)]
)
async def test_shuts_off_by_itself(hass, add_projector, button, hours):
    await add_projector()
    if button:
        await call(hass, "button.press", f"button.star_projector_{button}")
    now = dt_util.utcnow()
    async_fire_time_changed(hass, now + timedelta(hours=hours, minutes=-5))
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == "on"
    async_fire_time_changed(hass, now + timedelta(hours=hours, minutes=1))
    await hass.async_block_till_done()
    assert (value(hass, LIGHT), value(hass, LASER)) == ("off", "off")


async def test_auto_off_starts_again_after_switching_on(hass, add_projector):
    await add_projector(nebula_on=False, laser_on=False)
    await call(hass, "light.turn_on", LIGHT)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=4, minutes=1))
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == "off"


async def test_auto_off_can_be_disabled(hass, add_projector):
    await add_projector(auto_off_hours=0)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(days=2))
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == "on"


async def test_smart_plug(hass, add_projector):
    hass.states.async_set("switch.plug", "on")
    await add_projector(power_entity_id="switch.plug")
    hass.states.async_set("switch.plug", "off")
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == STATE_UNAVAILABLE
    hass.states.async_set("switch.plug", "unavailable")
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == "off"
    hass.states.async_set("switch.plug", "on")
    await hass.async_block_till_done()
    assert (value(hass, LIGHT), value(hass, LASER)) == ("on", "on")


async def test_plug_switched_while_not_running(hass, add_projector):
    hass.states.async_set("switch.plug", "on")
    entry = await add_projector(power_entity_id="switch.plug")
    hass.states.async_set("switch.plug", "off")
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_set("switch.plug", "on")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert (value(hass, LIGHT), value(hass, LASER)) == ("on", "on")


async def test_failed_key_does_not_change_the_state(hass, infrared, add_projector):
    emitter, _ = infrared
    await add_projector()

    async def fail(command):
        raise HomeAssistantError("offline")

    emitter.async_send_command = fail
    with pytest.raises(HomeAssistantError):
        await call(hass, "light.turn_off", LIGHT)
    assert value(hass, LIGHT) == "on"


async def test_emitter_unavailable(hass, add_projector):
    await add_projector()
    hass.states.async_set(EMITTER, STATE_UNAVAILABLE)
    await hass.async_block_till_done()
    assert value(hass, LIGHT) == STATE_UNAVAILABLE


async def test_state_survives_reload_and_is_deleted(
    hass, hass_storage, infrared, add_projector
):
    entry = await add_projector()
    await call(hass, "light.turn_on", LIGHT, effect="green")
    await call(hass, "switch.turn_off", LASER)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).attributes["effect"] == "green"
    assert value(hass, LASER) == "off"
    assert f"{DOMAIN}.{entry.entry_id}" in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    assert f"{DOMAIN}.{entry.entry_id}" not in hass_storage


async def test_setup_flow(hass, infrared):
    emitter, _ = infrared
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await flow.async_configure(
        result["flow_id"],
        {
            "infrared_entity_id": EMITTER,
            "infrared_receiver_entity_id": RECEIVER,
            "auto_off_hours": 4,
        },
    )
    assert result["type"] is FlowResultType.MENU
    assert emitter.take() == [Key.LED, Key.LED]
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "test"})
    assert emitter.take() == [Key.LED, Key.LED]
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "state"})
    result = await flow.async_configure(
        result["flow_id"], {"nebula_on": True, "laser_on": False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert result["result"].state is ConfigEntryState.LOADED
    assert value(hass, LASER) == "off"

    result = await flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await flow.async_configure(
        result["flow_id"], {"infrared_entity_id": EMITTER, "auto_off_hours": 4}
    )
    assert result["reason"] == "already_configured"


async def test_flow_without_emitter(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["reason"] == "no_emitter"


async def test_reconfigure(hass, add_projector):
    entry = await add_projector()
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"infrared_entity_id": EMITTER, "auto_off_hours": 0}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data["auto_off_hours"] == 0
    assert "infrared_receiver_entity_id" not in entry.data


def test_translations_match():
    folder = Path(__file__).parents[1] / "custom_components/star_projector_ir"

    def keys(node, path=""):
        if not isinstance(node, dict):
            return {path}
        return set().union(*(keys(v, f"{path}/{k}") for k, v in node.items()))

    en, de = (
        json.loads((folder / f"translations/{lang}.json").read_text())
        for lang in ("en", "de")
    )
    assert keys(en) == keys(de)
    assert set(
        en["entity"]["light"]["nebula"]["state_attributes"]["effect"]["state"]
    ) == set(EFFECTS)
