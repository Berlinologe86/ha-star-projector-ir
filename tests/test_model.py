"""Tests for the key rules, checked against a real BL-XK01."""

import importlib.util
from pathlib import Path
import sys

import pytest

_PATH = Path(__file__).parents[1] / "custom_components/star_projector_ir/model.py"
_SPEC = importlib.util.spec_from_file_location("star_projector_model", _PATH)
model = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = model
_SPEC.loader.exec_module(model)

Key = model.Key
State = model.ProjectorState


def press(state, *keys):
    for key in keys:
        state.press(key)
    return state


def test_all_keys_have_their_own_command():
    assert len(Key) == 21
    assert len({key.value for key in Key}) == 21


def test_led_and_laser_are_independent_toggles():
    state = press(State(), Key.LED)
    assert (state.nebula, state.laser) == (False, True)
    press(state, Key.LASER)
    assert state.is_dark
    press(state, Key.LED, Key.LASER)
    assert (state.nebula, state.laser) == (True, True)


def test_color_after_fade_shows_only_that_color():
    assert press(State(), Key.FADE_1, Key.RED).effect == "red"


def test_second_color_mixes_and_third_replaces_the_oldest():
    state = press(State(), Key.FADE_1, Key.RED, Key.BLUE)
    assert state.effect == "red_blue"
    assert press(state, Key.GREEN).effect == "green_blue"


def test_same_color_again_switches_it_off():
    state = press(State(), Key.FADE_1, Key.RED, Key.BLUE, Key.RED)
    assert state.effect == "blue"


@pytest.mark.parametrize("key", [Key.FADE_1, Key.FADE_2, Key.RED])
def test_color_keys_do_nothing_while_the_nebula_is_off(key):
    state = press(State(), Key.FADE_1, Key.BLUE, Key.LED, key)
    assert not state.nebula
    assert state.effect == "blue"


def test_laser_mode_does_not_switch_the_laser_on():
    state = press(State(laser=False), Key.LASER_MODE)
    assert not state.laser
    assert state.laser_pulse


@pytest.mark.parametrize("effect", list(model.EFFECTS))
@pytest.mark.parametrize("nebula", [True, False])
@pytest.mark.parametrize("pulse", [True, False])
@pytest.mark.parametrize(
    "before", [(), (Key.FADE_2,), (Key.RED,), (Key.WHITE, Key.BLUE)]
)
def test_every_effect_is_reached_from_every_state(effect, nebula, pulse, before):
    state = press(State(), *before)
    state.nebula, state.laser_pulse = nebula, pulse
    press(state, *state.keys_for_nebula(True, effect))
    assert state.nebula
    assert state.effect == effect
    assert state.laser_pulse is pulse


def test_no_keys_when_already_in_the_wanted_state():
    assert State().keys_for_nebula(True) == []
    assert State(nebula=False).keys_for_nebula(False) == []


def test_state_survives_saving():
    state = press(State(), Key.FADE_1, Key.RED, Key.BLUE, Key.LASER)
    assert State.from_dict(state.as_dict()) == state
