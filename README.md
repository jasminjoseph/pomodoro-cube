# Pomodoro cube

![Screens](preview.png)

A timer you control by turning it. Runs CircuitPython on an Adafruit PyBadge
(product 4200, also in starter kit 4623). The PyBadge LC won't work: it has no
motion sensor.

| Position | Action |
|---|---|
| Normal badge orientation (`long_a`) | Focus, 25 min |
| Upside down (`long_b`) | Long break, 15 min |
| Standing on its left side (`short_a`) | Break, 5 min |
| Standing on its right side (`short_b`) | Deep work, 50 min |
| Flat, screen up | Pause; go back to the same edge to resume |
| Flat, screen down | Stop, reset, screen off |
| **Start** button | Cancel any timer and show the home screen |
| **A** button, tap | Next volume step (four steps, then back to the quietest) |
| **A** button, hold | Mute, or unmute |

Micro USB is in the middle of the top edge, so the long break (upside down) can't
be used while a cable is plugged in.

After pressing Start, turn it to another edge to start that mode. To start the
same mode again, lay it flat for a second first.

Left paused, on the home screen, or finished (counted from the last chime) for 2
minutes, the screen and LEDs switch off. A paused time is kept. Pick it up or press any button to wake the screen. Change the
delay with `screen_off_after_seconds` in `settings.json`.

After an hour untouched with no timer running, it goes into deep sleep. Slide the
power switch off and on (or press reset) to wake it; a paused timer comes back.
Picking it up can't wake it from this, because the motion sensor and buttons aren't
wired to pins that can. It never deep sleeps while connected to a computer. The
delay is `deep_sleep_after_seconds`.

The top right corner shows a green battery while connected to a computer and a
blinking red one when the battery is low. A plain wall charger can't be detected;
check the board's orange CHG light instead.

While muted, a crossed-out speaker shows in the top left corner, and the LEDs and
screen still show when time is up. The volume is remembered when it is switched off.
`volume` in `settings.json` is only the starting volume, used until you first press A.
On a dark screen, the first press only wakes it.

A position counts after it is held still for 1 second. When time is up it chimes
up to 5 times; picking it up silences it.

## Install

1. Download the CircuitPython `.uf2` from <https://circuitpython.org/board/pybadge/>.
   Installing it replaces whatever program is on the board now.
2. Connect the PyBadge with a USB **data** cable, switch it on, and double-press
   reset. A drive whose name ends in `BOOT` appears. Drag the `.uf2` onto it. The
   board restarts as a drive called `CIRCUITPY`.
3. From this folder, install the libraries, then copy the firmware. The copy
   overwrites any `code.py` already on the board.

   ```bash
   python3 -m venv .venv && .venv/bin/pip install circup
   ```
   ```bash
   .venv/bin/circup --path /Volumes/CIRCUITPY install adafruit_lis3dh neopixel
   ```
   ```bash
   cp -RX firmware/. /Volumes/CIRCUITPY/
   ```
4. Follow the three setup screens, pressing A for each. This teaches the board how
   its sensor is mounted, and is saved. To redo it, hold **Start** while switching on.

## Try it on the bare board

Set `minutes` to `0.2` for each mode in `settings.json` on the `CIRCUITPY` drive
to get 12-second timers (99 minutes is the longest allowed). Saving a file restarts the program.

- [ ] Text is upright on all four edges
- [ ] Each edge starts the right mode, with its own colour and chime
- [ ] Flat pauses, same edge resumes, face down stops and turns the screen off
- [ ] The ring sweeps smoothly when a timer starts, and the text is sharp
- [ ] The alarm sounds, and stops when picked up
- [ ] Tapping A changes the volume, holding A mutes, and both survive switching off
- [ ] Oval speaker: switch off and unplug USB and battery, plug it in, compare volume

Leave the solder jumper beside the buzzer alone until the oval speaker works.

## Files

- `firmware/cube_core.py`: orientation and timer logic, no hardware needed
- `firmware/code.py`: screen, LEDs, sound, buttons, main loop
- `firmware/ui.py`: all the screens
- `firmware/ui/`: smooth fonts, icons and ring, made by `tools/make_ui_assets.py`
- `firmware/settings.json`: durations, names, colours, volume, brightness.
  `color` to `color2` is the ring's gradient
- `tools/render_preview.py`: redraws `preview.png` by running the real firmware
  in a simulator
- `tools/make_chimes.py`: regenerates the sounds

The two drawing tools need Pillow: `.venv/bin/pip install Pillow`. The typeface is
[Geist](https://github.com/vercel/geist-font), under the SIL Open Font License.

Run the tests with `python3 -m unittest discover -s tests`.

The printed case is in [enclosure/](enclosure/README.md); v2 is the current one.

## Not done yet

- Deep sleep and waking from it haven't been tried on the board yet.

## License

Copyright (c) 2026 Jasmin John Joseph.

| What | License | In short |
|---|---|---|
| Everything in `enclosure/`: the case design, print files and pictures | [CC BY-NC 4.0](enclosure/LICENSE) | Print it, change it and share it, with credit. No selling. |
| Everything else: the code, sounds and screens | [MIT](LICENSE) | Use, change and share it. Keep the copyright notice. |

Other people's work, under their own licenses:

- The Geist typeface in `firmware/ui/`, under the SIL Open Font License.
- Adafruit's PyBadge board model, shown in some pictures in `enclosure/`. It's
  [MIT licensed](https://github.com/adafruit/Adafruit_CAD_Parts/blob/main/LICENSE),
  copyright (c) 2016 Adafruit Industries. The board itself is Adafruit's design.
