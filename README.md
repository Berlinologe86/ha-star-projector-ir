# Star Projector Infrared

[Deutsche Anleitung](README.de.md)

Home Assistant integration for the **BL-XK01** star projector: the black, bowl-shaped
one with a coloured LED nebula, laser stars and a Bluetooth speaker. It is sold under
different brand names. Its light can only be controlled with the infrared remote, and
that is what this integration takes over.

It builds on the infrared support of Home Assistant, so it works with any infrared
emitter Home Assistant knows, for example an ESPHome device.

## Is this your projector?

- The label on the bottom says `Model: BL-XK01`.
- The remote has 21 keys, among them LED, LASER, R, G, B, W, S+, S−, FADE 1, FADE 2,
  1H, 2H and MUSIC.

Other projectors with the same remote may work too. The setup sends a test key, so you
will see right away.

## What you need

- Home Assistant 2026.12 or newer
- An infrared emitter in Home Assistant with a clear line of sight to the projector.
  [esphome/ir-gateway.yaml](esphome/ir-gateway.yaml) is a starting point for an ESP32 of
  your own. If you use a BC7215 air conditioner controller, see
  [esphome/bc7215](esphome/bc7215/README.md).
- Optional: an infrared receiver, so Home Assistant notices when you use the original
  remote
- Optional: a smart plug for the projector

## Installation

1. In HACS, open the menu, choose **Custom repositories** and add
   `https://github.com/Berlinologe86/ha-star-projector-ir` as an **Integration**.
2. Download **Star Projector Infrared** and restart Home Assistant.
3. Go to **Settings > Devices & services > Add integration** and choose
   **Star Projector Infrared**.

## Entities

| Entity | What it does |
|---|---|
| Light *Nebula* | On and off, four single colours, six two-colour mixes and both colour changes as effects |
| Switch *Laser* | Laser stars on and off |
| Switch *Laser pulses* | Pulsing or steady stars |
| Buttons | Brightness, speed, sound mode, music, volume, tracks, timers |
| Event *Remote* | Keys pressed on the original remote (only with a receiver) |
| Buttons *Correct … state* | Flip the shown state without sending anything |

## Good to know

- **The projector never reports its state.** LED and LASER are toggle keys, so Home
  Assistant keeps count. If a key gets lost, the state is wrong until you press
  *Correct nebula state* or *Correct laser state*. A receiver and a smart plug make this
  much rarer.
- **Automatic shut-off:** according to its manual the projector switches itself off after
  4 hours. Home Assistant then shows it as off as well. Change the time in the
  integration if yours behaves differently, 0 turns it off.
- **Choosing a colour** briefly shows the colour change, because FADE 1 is the only way
  to start from a known state.
- **Other devices may react.** The remote uses the same codes as the common 21-key
  "Car MP3" remote for hobby electronics.
- The projector contains a class 2 laser. Do not look into the beam.

## Codes

NEC, address `0x00`, learned from an original remote:

| Key | Code | Key | Code | Key | Code |
|---|---|---|---|---|---|
| LED | `0x45` | FADE 1 | `0x18` | Volume + | `0x09` |
| LASER | `0x46` | FADE 2 | `0x1C` | Volume − | `0x15` |
| R | `0x07` | S+ | `0x0C` | Previous | `0x40` |
| G | `0x47` | S− | `0x08` | Next | `0x43` |
| B | `0x19` | Brightness | `0x5E` | Timer off | `0x42` |
| W | `0x0D` | LASER light | `0x5A` | 1H | `0x52` |
| Microphone | `0x44` | MUSIC | `0x16` | 2H | `0x4A` |

What the projector does with them: at most two colours are lit at once, a third one
replaces the oldest, and pressing a lit colour again removes it. Colour and fade keys do
nothing while the nebula is off.

## Tested with

One BL-XK01, with a BC7215 air conditioner controller as emitter and receiver, on Home
Assistant 2026.12.3. The ESPHome example for
an infrared LED follows the ESPHome documentation, but has not been tried with this
projector yet. Reports are welcome in the issues.

## License

[MIT](LICENSE)
