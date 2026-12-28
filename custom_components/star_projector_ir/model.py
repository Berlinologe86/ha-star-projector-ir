"""What the projector does when a key is pressed.

The projector never reports anything, so its state has to be derived from the
keys. This module knows nothing about Home Assistant; the same rules are used
for keys that were sent and for keys received from the original remote.
"""

from dataclasses import dataclass, field
from enum import Enum

# All keys are plain NEC with this 8-bit address.
NEC_ADDRESS = 0x00


class Key(Enum):
    """Keys of the 21-key remote with their NEC command."""

    LED = 0x45
    LASER = 0x46
    RED = 0x07
    GREEN = 0x47
    BLUE = 0x19
    WHITE = 0x0D
    FADE_1 = 0x18
    FADE_2 = 0x1C
    SPEED_UP = 0x0C
    SPEED_DOWN = 0x08
    BRIGHTNESS = 0x5E
    LASER_MODE = 0x5A
    SOUND_MODE = 0x44
    MUSIC = 0x16
    VOLUME_UP = 0x09
    VOLUME_DOWN = 0x15
    PREVIOUS = 0x40
    NEXT = 0x43
    TIMER_OFF = 0x42
    TIMER_1H = 0x52
    TIMER_2H = 0x4A


COLORS = {
    Key.RED: "red",
    Key.GREEN: "green",
    Key.BLUE: "blue",
    Key.WHITE: "white",
}

FADES = {Key.FADE_1: "fade_single", Key.FADE_2: "fade_dual"}

TIMERS = {Key.TIMER_OFF: 0, Key.TIMER_1H: 1, Key.TIMER_2H: 2}

# Keys to press, starting from any state in which the nebula is lit. A fade key
# clears the colours, so what was shown before does not matter.
EFFECTS: dict[str, tuple[Key, ...]] = {
    "fade_single": (Key.FADE_1,),
    "fade_dual": (Key.FADE_2,),
    "red": (Key.FADE_1, Key.RED),
    "green": (Key.FADE_1, Key.GREEN),
    "blue": (Key.FADE_1, Key.BLUE),
    "white": (Key.FADE_1, Key.WHITE),
    "red_green": (Key.FADE_1, Key.RED, Key.GREEN),
    "red_blue": (Key.FADE_1, Key.RED, Key.BLUE),
    "red_white": (Key.FADE_1, Key.RED, Key.WHITE),
    "green_blue": (Key.FADE_1, Key.GREEN, Key.BLUE),
    "green_white": (Key.FADE_1, Key.GREEN, Key.WHITE),
    "blue_white": (Key.FADE_1, Key.BLUE, Key.WHITE),
}


@dataclass
class ProjectorState:
    """Assumed state of the projector."""

    nebula: bool = True
    laser: bool = True
    laser_pulse: bool = True
    fade: str | None = None
    colors: list[Key] = field(default_factory=list)

    @property
    def is_dark(self) -> bool:
        """Return True if neither the nebula nor the laser is lit."""
        return not self.nebula and not self.laser

    @property
    def effect(self) -> str | None:
        """Return the name of the shown effect, None if it is not known."""
        if self.fade is not None:
            return self.fade
        shown = [name for key, name in COLORS.items() if key in self.colors]
        return "_".join(shown) or None

    def press(self, key: Key) -> None:
        """Apply the effect of a key press."""
        if key is Key.LED:
            self.nebula = not self.nebula
        elif key is Key.LASER:
            self.laser = not self.laser
        elif key is Key.LASER_MODE:
            if self.laser:
                self.laser_pulse = not self.laser_pulse
        elif not self.nebula:
            # Colour and fade keys are ignored while the nebula is off.
            return
        elif key in FADES:
            self.fade = FADES[key]
            self.colors = []
            self.laser_pulse = True
        elif key is Key.SOUND_MODE:
            self.fade = None
            self.colors = []
        elif key in COLORS:
            self._press_color(key)

    def _press_color(self, key: Key) -> None:
        self.fade = None
        if key in self.colors:
            self.colors.remove(key)
            return
        # At most two colours are lit; a third one replaces the oldest.
        self.colors = [*self.colors, key][-2:]

    def power_restored(self) -> None:
        """Projector got power: nebula and laser start on their own."""
        self.nebula = self.laser = self.laser_pulse = True
        self.fade = None
        self.colors = []

    def all_off(self) -> None:
        """Projector lost power or its timer ran out."""
        self.nebula = self.laser = False

    def keys_for_nebula(self, on: bool, effect: str | None = None) -> list[Key]:
        """Return the keys that lead to the wanted nebula state."""
        if not on:
            return [Key.LED] if self.nebula else []
        keys = [] if self.nebula else [Key.LED]
        if effect is not None:
            keys.extend(EFFECTS[effect])
            # Fade keys also make the laser pulse; undo that if it was steady.
            if self.laser and not self.laser_pulse:
                keys.append(Key.LASER_MODE)
        return keys

    def as_dict(self) -> dict:
        """Return a JSON serializable copy."""
        return {
            "nebula": self.nebula,
            "laser": self.laser,
            "laser_pulse": self.laser_pulse,
            "fade": self.fade,
            "colors": [key.name for key in self.colors],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ProjectorState:
        """Restore a state written by as_dict."""
        return cls(
            nebula=data["nebula"],
            laser=data["laser"],
            laser_pulse=data["laser_pulse"],
            fade=data["fade"],
            colors=[Key[name] for name in data["colors"]],
        )
