#!/usr/bin/env python3
"""PyBadge timer case, version 2: slimmer, with a slider for the power switch.

Run:  .venv/bin/python enclosure/v2/case.py    (needs: pip install "manifold3d>=4" numpy)
Out:  enclosure/v2/stl/v2_*.stl, each already turned the right way up for printing

Coordinates are those of v1/pybadge.py: seen from the back, USB edge up, z = 0 at
the front face of the PCB, front of the case at negative z.

From front to back: front shell, PyBadge, tray (battery and speaker), back shell.
M2.5 x 8 screws go through the tray and board into nuts held in the front posts,
and the back clips on with four tabs.
"""
import sys
from pathlib import Path

from manifold3d import Manifold, OpType

sys.path.append(str(Path(__file__).resolve().parents[1] / "v1"))
import pybadge as pb
from fit_test import box, cyl, rounded, write_stl

# --- Measure these and change them if yours differ ---------------------------
PAPER_T = 0.2                 # paper or film behind the LED slot
BATTERY = (35.0, 25.0, 5.5)   # LP552535, 420 mAh
SPEAKER = (20.0, 30.0, 5.0)
# Lit area from the JD-T1800 screen datasheet: 35.04 x 28.03 mm, starting 2.79 mm from
# the end away from the flex. The window shows a little of the black border around it.
SCREEN_LIT = (25.20, 14.72, 60.24, 42.75)
SCREEN_MARGIN = (0.5, 0.7, 0.7, 0.7)   # low x (the flex end), low y, high x, high y
BUTTON_TOP = 5.0              # button height above the board

# --- Case --------------------------------------------------------------------
WALL, FACE = 2.4, 1.8
GAP, GAP_TOP = 0.5, 1.3       # the USB socket and switch stick out past the PCB's top edge
FLANGE, PLAY = 0.8, 0.3       # button cap flange, and its free movement
IN_FRONT = -(BUTTON_TOP + FLANGE + PLAY)
OUT_FRONT = IN_FRONT - FACE
TRAY_Z, TRAY_T = 5.9, 1.2     # just above the 5.6 mm headers; taller sockets pass through it
TRAY_TOP = TRAY_Z + TRAY_T
SPARE = 1.0                   # above the battery, which can swell a little with age
IN_BACK = TRAY_TOP + BATTERY[2] + SPARE
OUT_BACK = IN_BACK + 2.0
SPLIT, LIP = 9.4, 2.0
X0, X1 = -GAP, pb.WIDTH + GAP
Y0, Y1 = -GAP, pb.HEIGHT + GAP_TOP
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

# --- Screws and clips ----------------------------------------------------------
POST = 8.0
SEAT, SCREW = 3.8, 8.0        # screw head, recessed into the tray's legs
NUT_AF, NUT_Z = 5.55, (-4.1, -1.3)    # M2.5 nut: 5.0 across flats, 5.8 across corners, 2.0 thick
NUT_LEAD = 0.5                # the slot's mouth widens by this much on each side
TAB_ROOT, TAB_TIP = 1.5, 1.0  # clips taper, so they bend along their length and not just at the base
TAB_GAP, GUSSET = 0.4, 1.0    # gap to the case wall; extra support where they meet the back
HOOK, HOOK_Z = 0.5, (2.7, 3.9, 4.8)   # reach into the wall; tip, peak and shoulder heights
POCKET_TOP = 4.5              # the hook's shoulder meets this with about 0.1 mm of play
TABS = [(69.4, 77.2, 0), (8.5, 18.5, 0), (66.6, 76.6, 1), (25.8, 35.6, 1)]  # low x, high x, on top wall?

# --- Power switch slider --------------------------------------------------------
# A ribbed pad in the top wall. Two fingers reach through the cutout in the PCB's edge
# and hold the switch's nub between them. The nub is shorter than in Adafruit's CAD
# model: it ends at y = 53.9, level with the PCB's edge (seen on the real board).
NUB_X, NUB_Z = 57.72, 2.2     # middle of the slot
PAD_W, PAD_H = 7.0, 5.0
TRAVEL = 1.2                  # each way: the nub's 0.7 mm plus the slack in the fork
SLOT = (NUB_X - PAD_W / 2 - TRAVEL, NUB_Z - PAD_H / 2 - 0.2,
        NUB_X + PAD_W / 2 + TRAVEL, NUB_Z + PAD_H / 2 + 0.2)       # x, z, x, z
SCOOP, SCOOP_D = (2.0, 1.2), 1.2      # finger recess: extra width, extra height, depth
PAD_TOP = Y1 + WALL - 0.3     # below the surface, so standing on this edge can't move it
FL_W, FL_Z = SLOT[2] - SLOT[0] + 2 * TRAVEL + 1.8, (-1.4, NUB_Z + PAD_H / 2)
FL_Y = (54.3, Y1 - 0.15)
NUB_W, NUB_OFF, NUB_ON = 1.3, 57.135, 58.635    # nub width, and its middle when off and on
NUB = (52.42, 53.92, 1.63, 2.78)                # y and z range of the nub
FORK_SLACK = 0.2              # each side of the nub
FINGER_Y, FINGER_Z = 53.1, 1.95       # how far in they reach; just above the 1.6 mm PCB
NOTCH = (56.07, 59.37, 52.578)        # PCB cutout: straight part, then 45 degree sides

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


def front():
    part = outer(OUT_FRONT, SPLIT, bevel_low=True) - inner(IN_FRONT, SPLIT + 1)
    part -= inner(SPLIT - LIP, SPLIT + 1, 1.2)               # rebate for the back's lip

    # Screen window: bevelled outside, with a frame inside that hides the gap
    sz = pb.FRONT["screen"][2]
    a, m = SCREEN_LIT, SCREEN_MARGIN
    w = (a[0] - m[0], a[1] - m[1], a[2] + m[2], a[3] + m[3])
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
        part += cyl(x, y, IN_FRONT - 0.1, 0, POST)
        part -= cyl(x, y, IN_FRONT, 1, 2.9)
        s = 1 if x < pb.WIDTH / 2 else -1                    # nuts slide in from the middle
        nut = Manifold.cylinder(NUT_Z[1] - NUT_Z[0], NUT_AF / 3 ** 0.5, NUT_AF / 3 ** 0.5, 6)
        part -= nut.translate([x, y, NUT_Z[0]])
        def slot(d, g):
            return box(min(x + s * d, x + s * 6), y - NUT_AF / 2 - g, NUT_Z[0] - g,
                       max(x + s * d, x + s * 6), y + NUT_AF / 2 + g, NUT_Z[1] + g)
        part -= slot(0, 0)
        for k in range(5):                                   # tapered mouth
            part -= slot(2.0 + k * 0.4, NUT_LEAD * (k + 1) / 5)
    for x0, x1, top in TABS:                                 # pockets the hooks click into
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
    x0, z0, x1, z1 = SLOT
    part -= box(x0, Y1 - 1, z0, x1, Y1 + WALL + 1, z1)
    y, (gx, gz) = Y1 + WALL, SCOOP
    part -= Manifold.batch_hull([box(x0, y - SCOOP_D, z0, x1, y - SCOOP_D + 0.01, z1),
                                 box(x0 - gx, y, z0 - gz, x1 + gx, y + 0.01, z1 + gz)])
    return part


def tab(x0, x1, top):
    """A springy clip that grows from the back wall and hooks into the front shell."""
    out = Y1 if top else Y0
    s = 1 if top else -1
    face = out - s * TAB_GAP
    z0, zp, z1 = HOOK_Z
    def bar(a, b, za, zb):
        return box(x0, min(a, b), za, x1, max(a, b), zb)
    def slab(t, z):
        return bar(face, face - s * t, z, z + 0.01)
    arm = Manifold.batch_hull([slab(TAB_TIP, z0), slab(TAB_ROOT, IN_BACK)])
    root = Manifold.batch_hull([slab(TAB_ROOT - 0.1, IN_BACK - 0.8),
                                bar(out, face - s * (TAB_ROOT + GUSSET), IN_BACK - 0.01, IN_BACK + 0.1)])
    peak = bar(out + s * HOOK, face, zp - 0.05, zp + 0.05)
    return (arm + root
            + Manifold.batch_hull([bar(face, face - s * 0.1, z0, z0 + 0.1), peak])
            + Manifold.batch_hull([peak, bar(face, face - s * 0.1, z1 - 0.1, z1)]))


def back():
    part = outer(SPLIT, OUT_BACK) - inner(SPLIT - 1, IN_BACK)
    part += inner(SPLIT - LIP + 0.2, SPLIT + 2, 1.0) - inner(SPLIT - LIP, SPLIT + 3, -0.2)
    for x0, x1, top in TABS:
        lip = (Y1 - 0.3, Y1 + 1.1) if top else (Y0 - 1.1, Y0 + 0.3)
        part -= box(x0 - 1.0, lip[0], SPLIT - LIP - 1, x1 + 1.0, lip[1], SPLIT)
        part += tab(x0, x1, top)
    cx, cy = SPK[0] + SPEAKER[0] / 2, SPK[1] + SPEAKER[1] / 2
    for i in range(-3, 4):                                   # speaker grille
        half = 5.5 if abs(i) == 3 else 7.5
        part -= rounded(cx - half, cy + i * 3.4 - 0.8, cx + half, cy + i * 3.4 + 0.8, 0.79,
                        IN_BACK - 1, OUT_BACK + 1)
    part -= cyl(*RESET, IN_BACK - 1, OUT_BACK + 1, 2.4)      # paperclip hole
    return part


def tray():
    part = rounded(X0 + 0.4, Y0 + 0.4, X1 - 0.4, Y1 - 0.4, CORNER - 0.4, TRAY_Z, TRAY_TOP)
    for x, y in pb.HOLES:
        part += cyl(x, y, pb.THICKNESS, TRAY_TOP, 8.0) ^ inner(0, 99, -0.4)
    part -= box(5.9, 45.3, 0, 14.4, 53.8, 4.8)               # buzzer
    for x, y in pb.HOLES:
        part -= cyl(x, y, 0, TRAY_TOP + 1, 2.9)
        part -= cyl(x, y, SEAT, TRAY_TOP + 1, 6.0)
    part -= box(76.2, 48.1, 0, 78.6, 52.0, 2.6)              # small part beside the top right leg
    for x0, x1, top in TABS:                                 # room for the tabs to flex
        a, b = (Y1 - TAB_GAP - TAB_ROOT - 0.9, Y1) if top else (Y0, Y0 + TAB_GAP + TAB_ROOT + 0.9)
        part -= box(x0 - 0.8, a, 0, x1 + 0.8, b, TRAY_TOP + 1)
    for x0, x1 in ((19.2, 30.1), (36.4, 49.3), (55.6, 66.5)):     # sockets along the bottom edge
        part -= rounded(x0, 1.6, x1, 9.4, 1.0, 0, TRAY_TOP + 1) + box(x0, -0.3, 0, x1, 9.0, 6.6)
    part -= rounded(10, 38.6, 26, 46.4, 1.5, 0, TRAY_TOP + 1)     # speaker plug
    part -= rounded(48.8, 38.2, 72, 48.4, 1.5, 0, TRAY_TOP + 1)   # battery socket and plug
    part -= cyl(*RESET, 0, TRAY_TOP + 1, 5.0)
    return part


def slider(nub=(NUB_OFF + NUB_ON) / 2):
    """Drops into the front from inside; the board then keeps it in place.

    The board only goes on with the switch off: the fingers then pass through the
    cutout. After that they sit above the PCB and can slide over it.
    """
    x0, x1 = NUB_X - PAD_W / 2, NUB_X + PAD_W / 2
    z0, z1 = NUB_Z - PAD_H / 2, FL_Z[1]
    pad = box(x0, FL_Y[1] - 0.1, z0, x1, PAD_TOP, z1 - 0.3)
    pad += Manifold.batch_hull([box(x0, FL_Y[1] - 0.1, z1 - 0.31, x1, PAD_TOP, z1 - 0.3),
                                box(x0 + 0.3, FL_Y[1] - 0.1, z1 - 0.01, x1 - 0.3, PAD_TOP - 0.3, z1)])
    for i in (-2, -1, 0, 1, 2):                              # grip ribs
        x = NUB_X + i * 1.3
        pad -= Manifold.batch_hull([box(x - 0.05, PAD_TOP - 0.45, z0 - 1, x + 0.05, PAD_TOP - 0.44, z1 + 1),
                                    box(x - 0.45, PAD_TOP, z0 - 1, x + 0.45, PAD_TOP + 0.01, z1 + 1)])
    part = pad + box(NUB_X - FL_W / 2, FL_Y[0], FL_Z[0], NUB_X + FL_W / 2, FL_Y[1], z1)
    # Fingers, worked out for the switch being off, with sides that follow the cutout
    half, reach, clear = NUB_W / 2 + FORK_SLACK, FINGER_Y - NOTCH[2], 0.2
    base = FL_Y[0] + 0.1
    lo, hi = NOTCH[0] - reach + clear, NOTCH[1] + reach - clear - 0.1
    mid = (NUB_OFF + NUB_ON) / 2 - NUB_OFF                   # drawn with the switch half way
    for inner_x, tip_x in ((NUB_OFF - half, lo), (NUB_OFF + half, hi)):
        s = 1 if tip_x > inner_x else -1
        def edge(tip, y):
            return box(min(inner_x, tip), y, FINGER_Z, max(inner_x, tip), y + 0.01, z1)
        finger = Manifold.batch_hull([edge(tip_x, FINGER_Y), edge(tip_x + s * 0.8, FINGER_Y + 0.8),
                                      edge(tip_x + s * 0.8, base)])
        part += finger.translate([mid, 0, 0])
    return part.translate([nub - (NUB_OFF + NUB_ON) / 2, 0, 0])


def cap(x, y):
    top = -(BUTTON_TOP + 0.05)
    return cyl(x, y, top - FLANGE, top, CAP_FLANGE) + cyl(x, y, OUT_FRONT + 0.2, top, CAP_D)


def led_frame():
    """Holds the paper on its ledge."""
    x0, y0, x1, y1 = LED_WELL
    z0, g, t = OUT_FRONT + LEDGE_T + PAPER_T, 0.12, 1.2
    return (box(x0 + g, y0 + g, z0, x1 - g, y1 - g, LED_TOP)
            - box(x0 + g + t, y0 + g + t, z0 - 1, x1 - g - t, y1 - g - t, 0))


def contents():
    """Stand-ins for everything that isn't the PyBadge."""
    screws = [cyl(x, y, SEAT - SCREW, SEAT, 2.5) + cyl(x, y, SEAT, SEAT + 2.2, 5.2)
              + Manifold.cylinder(2.0, 5 / 3 ** 0.5, 5 / 3 ** 0.5, 6).translate([x, y, NUT_Z[1] - 2.0])
              for x, y in pb.HOLES]
    return {
        "battery": box(*BAT, TRAY_TOP, BAT[0] + BATTERY[0], BAT[1] + BATTERY[1], TRAY_TOP + BATTERY[2]),
        "speaker": box(*SPK, TRAY_TOP, SPK[0] + SPEAKER[0], SPK[1] + SPEAKER[1], TRAY_TOP + SPEAKER[2]),
        "battery plug": box(56.9, 39.4, 1.6, 65.0, 47.3, 6.4),
        "speaker plug": box(13.5, 38.9, 1.6, 19.4, 44.3, 5.0),
        "screws": Manifold.batch_boolean(screws, OpType.Add),
    }


def parts():
    return {"front": front(), "back": back(), "tray": tray(), "cap_start": cap(*START),
            "cap_a": cap(*BUTTON_A), "led_frame": led_frame(), "slider": slider()}


def for_printing(made):
    """Flat side down. The two caps are the same shape, so they share one file."""
    out = {"front": made["front"], "back": made["back"].rotate([180, 0, 0]),
           "tray": made["tray"].rotate([180, 0, 0]),
           "buttons": made["cap_start"].rotate([180, 0, 0]),
           "led_frame": made["led_frame"], "slider": made["slider"].rotate([180, 0, 0])}
    out["buttons"] = out["buttons"] + out["buttons"].translate([14, 0, 0])
    for name, part in out.items():
        b = part.bounding_box()
        out[name] = part.translate([-b[0], -b[1], -b[2]])
    return out


def main():
    out = Path(__file__).resolve().parent / "stl"
    out.mkdir(exist_ok=True)
    made = parts()
    solids = dict(made, **contents())
    names = list(solids)
    clashes = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = (solids[a] ^ solids[b]).volume()
            if v > 0.01:
                clashes.append(f"{a} / {b}: {v:.2f} mm3")
    b = (made["front"] + made["back"]).bounding_box()
    print("v2: " + " x ".join(f"{b[i + 3] - b[i]:.1f}" for i in range(3)) + " mm")
    print(f"LED paper: cut {LED_WELL[2] - LED_WELL[0] - 0.4:.1f} x {LED_WELL[3] - LED_WELL[1] - 0.4:.1f} mm")
    for name, part in for_printing(made).items():
        b = part.bounding_box()
        print(f"  {name}: {part.status().name}, {len(part.decompose())} piece(s), "
              + " x ".join(f"{b[i + 3]:.1f}" for i in range(3)) + f" mm, {part.volume() / 1000:.1f} cm3")
        write_stl(part, out / f"v2_{name}.stl")
    print("  clashes:", clashes or "none")
    if clashes:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
