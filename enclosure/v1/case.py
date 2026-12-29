#!/usr/bin/env python3
"""The PyBadge timer case: front, back, tray, two button caps and an LED paper frame.

Run:  .venv/bin/python enclosure/case.py    (needs: pip install "manifold3d>=4" numpy)
Out:  enclosure/stl/case_*.stl and enclosure/stl/snap_*.stl, each already turned the
      right way up for printing

Coordinates are those of pybadge.py: seen from the back, USB edge up, z = 0 at
the front face of the PCB, front of the case at negative z.

From front to back: front shell, PyBadge, tray (battery and speaker), back shell.
Four M3 x 30 screws go in from the back, through the board's own mounting holes,
into threaded inserts in the front shell.

The snap_ version is for test prints and needs no inserts or M3 screws. M2.5 x 8
screws through the tray and board go into nuts held in the front posts, and the
back clips on with four tabs. The button caps and LED frame are the same in both.
"""
from pathlib import Path

from manifold3d import Manifold, OpType

import pybadge as pb
from fit_test import box, cyl, rounded, write_stl

# --- Measure these and change them if yours differ ---------------------------
INSERT_HOLE = 4.2             # best hole on the coupon
PAPER_T = 0.2                 # paper or film behind the LED slot
BATTERY = (35.0, 25.0, 5.5)   # LP552535, 420 mAh
SPEAKER = (20.0, 30.0, 5.0)
SCREEN_BORDER = (1.5, 1.5, 1.5, 1.5)  # screen module hidden: low x, low y, high x, high y
BUTTON_TOP = 5.0              # button height above the board

# --- Case --------------------------------------------------------------------
WALL, FACE = 2.4, 2.0
GAP, GAP_TOP = 0.5, 1.3       # the USB socket and switch stick out past the PCB's top edge
FLANGE, PLAY = 1.1, 0.3       # button cap flange, and its free movement
SCREW = 30.0
IN_FRONT = -(BUTTON_TOP + FLANGE + PLAY)
OUT_FRONT = IN_FRONT - FACE
SEAT = SCREW - 5.5            # screw head; leaves the tip 5.5 mm into the front post
OUT_BACK = SEAT + 3.4         # heads sit below the surface
IN_BACK = OUT_BACK - WALL
SPLIT, LIP = 10.5, 2.0
X0, X1 = -GAP, pb.WIDTH + GAP
Y0, Y1 = -GAP, pb.HEIGHT + GAP_TOP
POST_D = 7.0
TRAY_Z, TRAY_T = 7.4, 1.8     # tallest part on the back of the board reaches 6.4
TRAY_TOP = TRAY_Z + TRAY_T
CORNER = 3.6                  # inside corner radius

# LED slot: a well inside the front, open through the face but for a ledge. The
# paper lies on the ledge and a frame pushed into the well holds it there.
_led = pb.FRONT["leds"]
LED_SLOT = (_led[0] - 0.4, _led[1] - 0.4, _led[3] + 0.4, _led[4] + 0.4)
LEDGE, LEDGE_T = 1.4, 1.0
LED_WELL = (LED_SLOT[0] - LEDGE, LED_SLOT[1] - LEDGE, LED_SLOT[2] + LEDGE, LED_SLOT[3] + LEDGE)
LED_TOP = _led[2] - 0.5       # stay clear of the LEDs

START, BUTTON_A = (12.76, 50.42), (5.14, 34.92)
CAP_D, CAP_HOLE, CAP_FLANGE = 7.0, 7.6, 9.0
RESET = (22.48, 50.36)

# --- Snap version --------------------------------------------------------------
SNAP_POST = 8.0
SNAP_SEAT = 3.8               # screw head, recessed into the tray's legs
SNAP_SCREW = 8.0
NUT_AF, NUT_Z = 5.3, (-3.9, -1.4)     # slot for an M2.5 nut: 5.0 across flats, 2.0 thick
TAB_T, TAB_GAP = 1.7, 0.4     # tab thickness, and its gap to the case wall
HOOK, HOOK_Z = 0.7, (3.4, 5.4, 6.4)   # reach into the wall; tip, peak and shoulder heights
POCKET_TOP = 6.12             # the hook's shoulder meets this with about 0.1 mm of play
TABS = [(68, 76, 0), (9.5, 17.5, 0), (67, 75, 1), (27, 35, 1)]  # low x, high x, on top wall?

SPK = (4.0, 7.8)              # low corner of the speaker on the tray
BAT = (28.5, 10.0)            # low corner of the battery on the tray


def outer(z0, z1, bevel_low=False):
    """Solid block with rounded corners and a bevel on one end."""
    r, b = CORNER + WALL, 1.4
    def layer(inset, a, c):
        return rounded(X0 - WALL + inset, Y0 - WALL + inset, X1 + WALL - inset, Y1 + WALL - inset,
                       r - inset, a, c)
    if bevel_low:
        end = Manifold.batch_hull([layer(b, z0, z0 + 0.01), layer(0, z0 + b, z0 + b + 0.01)])
        return end + layer(0, z0 + b, z1)
    end = Manifold.batch_hull([layer(0, z1 - b - 0.01, z1 - b), layer(b, z1 - 0.01, z1)])
    return end + layer(0, z0, z1 - b)


def inner(z0, z1, grow=0.0):
    return rounded(X0 - grow, Y0 - grow, X1 + grow, Y1 + grow, CORNER + grow, z0, z1)


def flare(x0, y0, x1, y1, grow, z_small, z_big):
    """A rectangular hole that widens by grow between the two heights."""
    lo, hi = min(z_small, z_big), max(z_small, z_big)
    small = box(x0, y0, z_small - 0.005, x1, y1, z_small + 0.005)
    big = box(x0 - grow, y0 - grow, z_big - 0.005, x1 + grow, y1 + grow, z_big + 0.005)
    return Manifold.batch_hull([small, big]) if hi > lo else small


def front(snap=False):
    part = outer(OUT_FRONT, SPLIT, bevel_low=True) - inner(IN_FRONT, SPLIT + 1)
    part -= inner(SPLIT - LIP, SPLIT + 1, 1.2)               # rebate for the back's lip

    # Screen window: bevelled outside, with a frame inside that hides the gap
    sx0, sy0, sz, sx1, sy1, _ = pb.FRONT["screen"]
    b = SCREEN_BORDER
    w = (sx0 + b[0], sy0 + b[1], sx1 - b[2], sy1 - b[3])
    t = 1.4
    part += box(w[0] - t, w[1] - t, IN_FRONT - 0.1, w[2] + t, w[3] + t, sz - 0.4)
    part -= box(w[0], w[1], OUT_FRONT - 1, w[2], w[3], 0)
    part -= flare(*w, 1.6, OUT_FRONT + 1.6, OUT_FRONT)

    # LED slot; the walls of the well also keep the light off the screen
    lx0, ly0, lx1, ly1 = LED_WELL
    part += box(lx0 - 1.0, ly0 - 1.0, IN_FRONT - 0.1, lx1 + 1.0, ly1 + 1.0, LED_TOP)
    part -= box(lx0, ly0, OUT_FRONT + LEDGE_T, lx1, ly1, 0)
    lx0, ly0, lx1, ly1 = LED_SLOT
    part -= box(lx0, ly0, OUT_FRONT - 1, lx1, ly1, 0)
    part -= flare(lx0, ly0, lx1, ly1, 0.6, OUT_FRONT + 0.6, OUT_FRONT)

    for x, y in pb.HOLES:
        part += cyl(x, y, IN_FRONT - 0.1, 0, SNAP_POST if snap else POST_D)
        if not snap:
            part -= cyl(x, y, IN_FRONT + 0.2, 1, INSERT_HOLE)
            continue
        part -= cyl(x, y, IN_FRONT, 1, 2.9)
        inward = 1 if x < pb.WIDTH / 2 else -1               # nuts slide in from the middle
        nut = Manifold.cylinder(NUT_Z[1] - NUT_Z[0], NUT_AF / 3 ** 0.5, NUT_AF / 3 ** 0.5, 6)
        part -= nut.translate([x, y, NUT_Z[0]])
        part -= box(min(x, x + inward * 6), y - NUT_AF / 2, NUT_Z[0],
                    max(x, x + inward * 6), y + NUT_AF / 2, NUT_Z[1])
    if snap:
        for x0, x1, top in TABS:                             # pockets the hooks click into
            a, b = (Y1 - 0.1, Y1 + HOOK + 0.2) if top else (Y0 - HOOK - 0.2, Y0 + 0.1)
            part -= box(x0 - 0.5, a, HOOK_Z[0], x1 + 0.5, b, POCKET_TOP)
        part -= box(X1 + 1.0, 22, SPLIT - 1.0, X1 + WALL + 1, 32, SPLIT + 1)  # to pry it open
    for x, y in (START, BUTTON_A):
        part -= cyl(x, y, OUT_FRONT - 1, IN_FRONT + 1, CAP_HOLE)
        part -= cyl(x, y, OUT_FRONT - 0.01, OUT_FRONT + 0.8, CAP_HOLE + 1.6, CAP_HOLE)

    # USB and power switch, in the top wall
    ux = (pb.BACK["usb"][0] + pb.BACK["usb"][3]) / 2
    uz = (pb.BACK["usb"][2] + pb.BACK["usb"][5]) / 2
    part -= box(ux - 6.25, Y1 - 1, uz - 4.25, ux + 6.25, Y1 + WALL + 1, uz + 4.25)
    kx = (pb.BACK["switch"][0] + pb.BACK["switch"][3]) / 2
    kz = (pb.BACK["switch"][2] + pb.BACK["switch"][5]) / 2
    part -= box(kx - 5.25, Y1 - 1, kz - 2.5, kx + 5.25, Y1 + WALL + 1, kz + 2.5)
    part -= Manifold.batch_hull([                            # room for a fingertip
        box(kx - 5.25, Y1 + 0.6, kz - 2.5, kx + 5.25, Y1 + 0.61, kz + 2.5),
        box(kx - 7.0, Y1 + WALL, kz - 4.5, kx + 7.0, Y1 + WALL + 0.01, kz + 4.5)])
    return part


def tab(x0, x1, top):
    """A springy clip that grows from the back wall and hooks into the front shell."""
    out = Y1 if top else Y0
    s = 1 if top else -1
    face = out - s * TAB_GAP
    z0, zp, z1 = HOOK_Z
    def bar(a, b, za, zb):
        return box(x0, min(a, b), za, x1, max(a, b), zb)
    root = bar(face, face - s * (TAB_T + 0.8), IN_BACK - 1.5, IN_BACK + 0.1)
    peak = bar(out + s * HOOK, face, zp - 0.05, zp + 0.05)
    return (bar(face, face - s * TAB_T, z0, IN_BACK + 0.1) + root
            + Manifold.batch_hull([bar(face, face - s * 0.1, z0, z0 + 0.1), peak])
            + Manifold.batch_hull([peak, bar(face, face - s * 0.1, z1 - 0.1, z1)]))


def back(snap=False):
    part = outer(SPLIT, OUT_BACK) - inner(SPLIT - 1, IN_BACK)
    part += inner(SPLIT - LIP + 0.2, SPLIT + 2, 1.0) - inner(SPLIT - LIP, SPLIT + 3, -0.2)
    room = inner(SPLIT - LIP, OUT_BACK, 1.0)                 # keep the posts inside the walls
    for x, y in [] if snap else pb.HOLES:
        part += (cyl(x, y, TRAY_TOP, IN_BACK + 0.1, POST_D)
                 + cyl(x, y, SEAT - 4.4, SEAT - 2.4, POST_D, 11.0)
                 + cyl(x, y, SEAT - 2.4, IN_BACK + 0.1, 11.0)) ^ room
    for x0, x1, top in TABS if snap else []:
        lip = (Y1 - 0.3, Y1 + 1.1) if top else (Y0 - 1.1, Y0 + 0.3)
        part -= box(x0 - 1.0, lip[0], SPLIT - LIP - 1, x1 + 1.0, lip[1], SPLIT)
        part += tab(x0, x1, top)
    for x, y in [] if snap else pb.HOLES:
        part -= cyl(x, y, 0, OUT_BACK + 1, 3.5)
        part -= cyl(x, y, SEAT, OUT_BACK + 1, 7.2)
    cx, cy = SPK[0] + SPEAKER[0] / 2, SPK[1] + SPEAKER[1] / 2
    for i in range(-3, 4):                                   # speaker grille
        half = 5.5 if abs(i) == 3 else 7.5
        part -= rounded(cx - half, cy + i * 3.4 - 0.8, cx + half, cy + i * 3.4 + 0.8, 0.79,
                        IN_BACK - 1, OUT_BACK + 1)
    part -= cyl(*RESET, IN_BACK - 1, OUT_BACK + 1, 2.4)      # paperclip hole
    return part


def tray(snap=False):
    part = rounded(X0 + 0.4, Y0 + 0.4, X1 - 0.4, Y1 - 0.4, CORNER - 0.4, TRAY_Z, TRAY_TOP)
    for x, y in pb.HOLES:
        part += cyl(x, y, pb.THICKNESS, TRAY_Z + 0.1, 8.0 if snap else 6.4)
    part -= box(5.9, 45.3, 0, 14.4, 53.8, 4.8)               # buzzer
    for x, y in pb.HOLES:
        part -= cyl(x, y, 0, TRAY_TOP + 1, 2.9 if snap else 3.5)
        if snap:
            part -= cyl(x, y, SNAP_SEAT, TRAY_TOP + 1, 6.0)
    part -= box(76.2, 48.1, 0, 78.6, 52.0, 2.6)              # small part beside the top right leg
    for x0, x1, top in TABS if snap else []:                 # room for the tabs to flex
        a, b = (Y1 - TAB_GAP - TAB_T - 1.0, Y1) if top else (Y0, Y0 + TAB_GAP + TAB_T + 1.0)
        part -= box(x0 - 0.8, a, 0, x1 + 0.8, b, TRAY_TOP + 1)
    part -= rounded(10, 38.6, 26, 46.4, 1.5, 0, TRAY_TOP + 1)     # speaker plug
    part -= rounded(54.0, 38.2, 72, 48.4, 1.5, 0, TRAY_TOP + 1)   # battery plug
    part -= cyl(*RESET, 0, TRAY_TOP + 1, 5.0)
    mid = BAT[0] + BATTERY[0] / 2
    for y in (BAT[1] - 3.0, BAT[1] + BATTERY[1] + 0.4):           # strap around the battery
        part -= box(mid - 5.5, y, 0, mid + 5.5, y + 2.0, TRAY_TOP + 1)
    return part


def cap(x, y):
    top = -(BUTTON_TOP + 0.05)
    return cyl(x, y, top - FLANGE, top, CAP_FLANGE) + cyl(x, y, OUT_FRONT + 0.2, top, CAP_D)


def led_frame():
    """Holds the paper on its ledge."""
    x0, y0, x1, y1 = LED_WELL
    z0, g, t = OUT_FRONT + LEDGE_T + PAPER_T, 0.12, 1.2
    return (box(x0 + g, y0 + g, z0, x1 - g, y1 - g, LED_TOP)
            - box(x0 + g + t, y0 + g + t, z0 - 1, x1 - g - t, y1 - g - t, 0))


def contents(snap=False):
    """Stand-ins for everything that isn't the PyBadge."""
    if snap:
        screws = [cyl(x, y, SNAP_SEAT - SNAP_SCREW, SNAP_SEAT, 2.5)
                  + cyl(x, y, SNAP_SEAT, SNAP_SEAT + 2.2, 5.2)
                  + Manifold.cylinder(2.0, 5 / 3 ** 0.5, 5 / 3 ** 0.5, 6).translate([x, y, NUT_Z[1] - 2.0])
                  for x, y in pb.HOLES]
    else:
        screws = [cyl(x, y, SEAT - SCREW, SEAT, 3.0) + cyl(x, y, SEAT, SEAT + 3.0, 5.6)
                  for x, y in pb.HOLES]
    return {
        "battery": box(*BAT, TRAY_TOP, BAT[0] + BATTERY[0], BAT[1] + BATTERY[1], TRAY_TOP + BATTERY[2]),
        "speaker": box(*SPK, TRAY_TOP, SPK[0] + SPEAKER[0], SPK[1] + SPEAKER[1], TRAY_TOP + SPEAKER[2]),
        "battery plug": box(56.9, 39.4, 1.6, 65.0, 47.3, 6.4),
        "speaker plug": box(13.5, 38.9, 1.6, 19.4, 44.3, 5.0),
        "screws": Manifold.batch_boolean(screws, OpType.Add),
    }


def parts(snap=False):
    return {"front": front(snap), "back": back(snap), "tray": tray(snap),
            "cap_start": cap(*START), "cap_a": cap(*BUTTON_A),
            "led_frame": led_frame()}


def for_printing(made):
    """Flat side down. The two caps are the same shape, so they share one file."""
    out = {"front": made["front"], "back": made["back"].rotate([180, 0, 0]),
           "tray": made["tray"].rotate([180, 0, 0]),
           "buttons": made["cap_start"].rotate([180, 0, 0]),
           "led_frame": made["led_frame"]}
    out["buttons"] = out["buttons"] + out["buttons"].translate([14, 0, 0])
    for name, part in out.items():
        b = part.bounding_box()
        out[name] = part.translate([-b[0], -b[1], -b[2]])
    return out


def build(snap, out):
    prefix = "snap" if snap else "case"
    made = parts(snap)
    solids = dict(made, **contents(snap))
    names = list(solids)
    clashes = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = (solids[a] ^ solids[b]).volume()
            if v > 0.01 and (snap or {a, b} != {"front", "screws"}):  # M3 screws end in inserts
                clashes.append(f"{a} / {b}: {v:.2f} mm3")
    b = (made["front"] + made["back"]).bounding_box()
    print(f"{prefix}: " + " x ".join(f"{b[i + 3] - b[i]:.1f}" for i in range(3)) + " mm")
    for name, part in for_printing(made).items():
        b = part.bounding_box()
        print(f"  {name}: {part.status().name}, {len(part.decompose())} piece(s), "
              + " x ".join(f"{b[i + 3]:.1f}" for i in range(3)) + f" mm, {part.volume() / 1000:.1f} cm3")
        write_stl(part, out / f"{prefix}_{name}.stl")
    print("  clashes:", clashes or "none")
    return clashes


def main():
    out = Path(__file__).resolve().parent / "stl"
    print(f"LED paper: cut {LED_WELL[2] - LED_WELL[0] - 0.4:.1f} x {LED_WELL[3] - LED_WELL[1] - 0.4:.1f} mm")
    if build(False, out) + build(True, out):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
