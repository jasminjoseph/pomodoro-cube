# Enclosure v1

Kept for reference; see [v2](../v2/README.md) for the current design. The snap version was
printed and assembled: it fits, but the power switch is hard to reach, the screen window
shows the ribbon cable, and the nuts are a tight fit.

![Case](case.png)

The M3 version has not been printed. Board positions in `pybadge.py` come from Adafruit's
published [board](https://github.com/adafruit/Adafruit-PyBadge-PCB) and
[CAD](https://github.com/adafruit/Adafruit_CAD_Parts) files.

## Case (first version)

91.5 x 60.7 x 36.3 mm. Made by `case.py`; the sizes to change are at the top of it.

**Parts:** 4 M3 x 30 mm screws, 4 M3 x 5 mm threaded inserts, double-sided tape,
a piece of clear or frosted paper for the LEDs (41.6 x 6.7 mm, up to 0.2 mm thick), and
a soft hook-and-loop strap up to 10 mm wide for the battery.

**Before printing:** check that an M3 screw passes through one of the PyBadge's
corner holes. They are 3.0 mm, so it will be close. Don't force it. (The snap version doesn't need this.)

**Print** the five `stl/case_*.stl` files as they load: 0.2 mm layers, 0.4 mm nozzle,
no supports. Any colour works, because the LEDs shine through the paper.

**Assemble**, with the PyBadge switched off and the battery unplugged:

1. Melt the inserts into the four posts of the front, flush with the top. Let it cool.
2. Lay the front face down and drop the two button caps into their holes, wide side up.
   Lay the paper in the LED slot, then push the LED frame in on top of it. If the frame
   is loose, the board still stops it falling out; if it's tight, sand it a little.
3. Lower the PyBadge in, screen down, USB towards the wall with the openings.
4. Put the tray on, flat side up, posts on the board's corners.
5. Tape the speaker beside its opening, cone facing you, and plug it in.
6. Plug in the battery. Lay it flat, wires towards its plug, and strap it down snugly.
   Never squeeze, bend or puncture it, and keep screws and wires clear of it.
7. Fit the back without trapping a wire, then tighten the four screws gently.

The small hole in the back is for pressing reset with a paperclip.

## Snap version for test prints

![Snap version](snap.png)

Same case, no M3 screws or inserts. Print the five `stl/snap_*.stl` files, with the
settings above.

**Parts:** 4 M2.5 x 8 mm screws, 4 M2.5 nuts, plus the tape, paper and strap above.

Assemble as above, with these differences:

- Step 1: instead of inserts, slide a nut into the slot in the side of each post until
  its hole lines up. A dab of glue on the outside edge keeps it from sliding out.
- After step 4: put the four screws down through the tray's corners into the nuts.
  Stop when snug, especially with nylon screws.
- Step 7: line up the clips with the notches in the tray and press the back on evenly
  until all four click.

To open it, push a fingernail or plastic card into the small notch on the short side
and lift that end first. Open it gently; printed clips can snap.

## Print the fit tests

![Fit-test parts](fit_test.png)


Open both files from `stl/` in Bambu Studio: `fit_plate.stl` and `coupon.stl`.
Leave them as they load, flat side down.

- 0.2 mm layers, 0.4 mm nozzle, no supports, one colour
- Use the filament you want for the final case, so the insert holes give a true result

## Check the plate

Switch the PyBadge off and unplug it. With the plate's pegs facing up, lower the
board onto them screen side down. Don't force it. The buttons stick out through the
plate, so hold it in your hand and don't press it against a table.

- [ ] All four pegs go into the mounting holes
- [ ] The screen and buttons pass through without touching
- [ ] Your USB cable plugs in fully through the wall
- [ ] You can slide the power switch through its slot

## Check the coupon

One, two and three dots mark the options.

| Test | 1 dot | 2 dots | 3 dots | Best |
|---|---|---|---|---|
| M3 insert hole | 4.0 mm | 4.2 mm | 4.4 mm | |
| LED window | 0.4 mm | 0.6 mm | 0.8 mm | |

- Inserts: use M3 x 5 mm or shorter. Pick the hole where one melts in straight and
  doesn't pull out. The iron is hot enough to burn, so let the part cool first.
- LED window: only needed if you want a printed window instead of paper. Hold each over a lit LED and pick the one that glows evenly.
- Speaker: it should drop into the oval pocket, with the wire through the gap.

## Measure

| What | Expected | Yours |
|---|---|---|
| Black border around the lit screen: left, right, top, bottom | unknown | |
| Button top above the board | 5.0 mm | |
| Screen glass above the board | 3.0 mm | |
| Speaker: length, width, thickness | 30 x 20 x 5 mm | |
| Speaker cable length | 30 or 100 mm | |
| Battery: length, width, thickness | 35 x 25 x 5.5 mm | |
| M3 screw passes through a corner hole | yes | |

## Change it

Edit the numbers at the top of `case.py` or `fit_test.py`, then run it:

```bash
.venv/bin/pip install "manifold3d>=4" numpy
```
```bash
.venv/bin/python enclosure/v1/fit_test.py
```
```bash
.venv/bin/python enclosure/v1/case.py
```
