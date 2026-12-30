# Pomodoro cube

![Screens](preview.png)

A timer you control by turning it. Runs CircuitPython on an Adafruit PyBadge
(product 4200, also in starter kit 4623). The PyBadge LC won't work: it has no
motion sensor.

**3D-printed case:** [print files and assembly guide on MakerWorld](https://makerworld.com/en/models/3978573-pomodoro-cube-desk-timer-using-adafruit-pybadge)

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

Works on Windows and Mac, with no Terminal needed. Tested with CircuitPython 11.0.1.
You need a USB **data** cable; some cables only charge.

**1. Download three things**

- **CircuitPython:** the `.uf2` file from <https://circuitpython.org/board/pybadge/>.
- **Libraries:** the bundle from <https://circuitpython.org/libraries> whose number
  matches your CircuitPython version, such as "Version 11.x". Unzip it.
- **This project:** on [its GitHub page](https://github.com/jasminjoseph/pomodoro-cube),
  choose **Code**, then **Download ZIP**. Unzip it.

**2. Put CircuitPython on the PyBadge**

This replaces whatever program is on the board now.

1. Connect the PyBadge to your computer and switch it on.
2. Press its reset button twice, quickly. A drive whose name ends in `BOOT` appears.
3. Drag the `.uf2` file onto that drive. The board restarts, and a drive called
   `CIRCUITPY` appears.

**3. Copy the libraries**

Open the `lib` folder in the unzipped bundle. Copy these four items into the `lib`
folder on `CIRCUITPY`. If it has no `lib` folder, make one.

- `adafruit_bus_device` (a folder)
- `adafruit_lis3dh.mpy`
- `adafruit_pixelbuf.mpy`
- `neopixel.mpy`

**4. Copy the timer**

Open the `firmware` folder in the unzipped project. Copy everything **inside** it onto
`CIRCUITPY`, not the `firmware` folder itself. Choose Replace if asked. `CIRCUITPY`
should then show `code.py`, `cube_core.py`, `ui.py`, `settings.json`, and the folders
`lib`, `sounds` and `ui`.

**5. Set it up**

Wait for the copy to finish; the timer starts by itself. If it doesn't, press reset
once. Follow the three setup screens, pressing A for each. This teaches the board how
its sensor is mounted, and is saved. To redo it, hold **Start** while switching on.

**If the screen stays blank or shows an error,** check that all four libraries are in
`lib` and that the bundle's number matches your CircuitPython version. The version is
in `boot_out.txt` on `CIRCUITPY`.

<details>
<summary>Prefer the Terminal? (Mac)</summary>

After step 2, run these from the project folder instead of steps 3 and 4:

```bash
python3 -m venv .venv && .venv/bin/pip install circup
```
```bash
.venv/bin/circup --path /Volumes/CIRCUITPY install adafruit_lis3dh neopixel
```
```bash
cp -RX firmware/. /Volumes/CIRCUITPY/
```

</details>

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

## Not done yet

- Deep sleep and waking from it haven't been tried on the board yet.

## License

Copyright (c) 2026 Jasmin John Joseph. Everything in this repo is under the
[MIT license](LICENSE): use, change and share it, and keep the copyright notice. The
one exception is the Geist typeface in `firmware/ui/`, which is under the SIL Open Font
License.

The case design isn't part of this repo. It has its own license, shown on MakerWorld.
