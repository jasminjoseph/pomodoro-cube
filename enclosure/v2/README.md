# Enclosure v2

![v2](v2.png)

91.5 x 60.7 x 23.5 mm; v1 was 36.3 mm thick. Checked against Adafruit's 3D model of the
board, then printed and assembled.

## What changed from v1

- **Power switch:** a ribbed slider in the top edge moves the small switch for you.
- **Screen window:** 36.2 x 29.4 mm, sized from the screen's datasheet, so the ribbon
  cable is covered.
- **Nut slots:** 5.55 mm wide with a tapered mouth (5.3 mm in v1).
- **Clips:** wider, tapered and supported at the base ([before and after](clips.png)).
- **Thickness:** the battery and speaker sit just above the board. No battery strap.

## Measure first

The slimmer case has less room to spare. The battery must be no bigger than about
**36 x 26 x 6 mm** and the speaker no thicker than **6 mm**. If yours are bigger, change
`BATTERY` or `SPEAKER` at the top of `case.py` and run it again. The case must never
press on the battery. If the battery looks puffy or swollen, don't use it.

## Print

The six `stl/v2_*.stl` files, as they load: 0.2 mm layers, 0.4 mm nozzle, no supports.
Print the back (`v2_back.stl`) in **PETG** if you have it, with 4 walls. PETG bends further
than PLA before it cracks, and layers that stick well make the clips stronger.

The slider is tiny: print it as it loads, lying flat, with a brim. It was redesigned after
the first v2 print, because the real switch is shorter than in the 3D model. The other
five parts didn't change.

Nothing from v1 can be reused except the paper; the button caps and LED frame differ.

## Assemble

You need 4 M2.5 x 8 mm screws, 4 M2.5 nuts, double-sided tape and the LED paper
(41.6 x 6.7 mm, up to 0.2 mm thick). Switch the PyBadge off and unplug the battery.

1. Slide a nut into each front post, corner first, until its hole lines up.
2. Lay the front face down. Drop in the button caps, wide side up, then the LED paper
   and its frame.
3. **Switch the PyBadge off** at its own switch. Push the slider into its slot in the top
   wall from the inside, ribs outwards, fingers pointing in, flat side facing up.
   Move it to the OFF end (towards the USB opening).
   It also fits in the wrong way round, and then it jams the switch: check it against the
   picture.

   ![Fitting the slider](slider_fitting.png)

4. Lower the PyBadge in, screen down. The slider's two fingers pass through the small
   cutout in the board's edge, one on each side of the switch ([picture](slider.png)). If
   the board stops short, nudge the slider; don't force it. Check that the slider moves
   the switch both ways before going on.
5. Put the tray on and fasten it with the four screws. Stop when snug.
6. Tape the speaker beside its opening, cone facing you, and the battery beside it with
   its wires towards the battery plug. Plug both in. Keep wires off the top of the battery.
   It can sit wherever its wire reaches, as long as it lies flat on the tray and stays at
   least 5 mm from the long walls, where the clips are. (The first v2 back had low walls
   around the battery. They pinched it and have been removed; if yours has them, cut them
   off flush, with the battery out of the case.)
7. Press the back on evenly until all four clips click. If it doesn't close easily, stop
   and check for a trapped wire or a battery that is too thick.

To open it, push a fingernail or plastic card into the notch on the short side.

## Change it

Edit the numbers at the top of `case.py`, then run it:

```bash
.venv/bin/python enclosure/v2/case.py
```
