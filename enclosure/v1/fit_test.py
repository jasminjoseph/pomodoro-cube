#!/usr/bin/env python3
"""Two quick prints that check the fit before the real enclosure is designed.

Run:  .venv/bin/python enclosure/fit_test.py    (needs: pip install "manifold3d>=4" numpy)
Out:  enclosure/stl/fit_plate.stl, enclosure/stl/coupon.stl

fit_plate: the PyBadge sits in it face down, pegs through its mounting holes.
coupon:    threaded-insert holes, LED window thicknesses and a speaker pocket.
"""
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

import pybadge as pb

SEGMENTS = 64
PLATE_T = 1.2
STANDOFF = 2.0        # plate to PCB; less than the screen's 3 mm, so it pokes through
Z0 = PLATE_T + STANDOFF  # height of the PCB's front face in the print
MARGIN = 2.9          # plate beyond the PCB edge
GAP = 0.5             # PCB edge to the inside of the top wall
CLEAR = 0.4           # around the screen and buttons
PEG_D = 2.7           # in 3.0 mm holes
WALL = 2.4
USB_PLUG = (12.5, 8.5)   # opening for the cable's plastic grip
SWITCH_SLOT = (10.5, 5.0)

INSERT_HOLES = (4.0, 4.2, 4.4)    # for M3 threaded inserts
WINDOWS = (0.4, 0.6, 0.8)         # LED diffuser thicknesses
SPEAKER = (30.0, 20.0)


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(x, y, z0, z1, d, d_top=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d_top or d) / 2, SEGMENTS).translate([x, y, z0])


def rounded(x0, y0, x1, y1, r, z0, z1):
    core = CrossSection.square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]).translate([x0 + r, y0 + r])
    return core.offset(r, JoinType.Round, quality=SEGMENTS).extrude(z1 - z0).translate([0, 0, z0])


def fit_plate():
    top = pb.HEIGHT + GAP + WALL
    part = rounded(-MARGIN, -MARGIN, pb.WIDTH + MARGIN, top, pb.CORNER_R + MARGIN, 0, PLATE_T)

    for x0, y0, _, x1, y1, _ in pb.FRONT.values():
        part -= box(x0 - CLEAR, y0 - CLEAR, -1, x1 + CLEAR, y1 + CLEAR, PLATE_T + 1)

    for x, y in pb.HOLES:
        part += cyl(x, y, 0, Z0, 5.0)
        part += cyl(x, y, Z0 - 0.1, Z0 + pb.THICKNESS, PEG_D)
        part += cyl(x, y, Z0 + pb.THICKNESS, Z0 + pb.THICKNESS + 0.8, PEG_D, PEG_D - 1.0)

    # A piece of the real top wall, with the USB and power switch openings
    wall_y = pb.HEIGHT + GAP
    part += box(32.0, wall_y, 0, 68.5, top, Z0 + 9.5)
    for name, (w, h) in (("usb", USB_PLUG), ("switch", SWITCH_SLOT)):
        x0, _, z0, x1, _, z1 = pb.BACK[name]
        cx, cz = (x0 + x1) / 2, Z0 + (z0 + z1) / 2
        part -= box(cx - w / 2, wall_y - 1, max(cz - h / 2, PLATE_T), cx + w / 2, top + 1, cz + h / 2)
    return part


def coupon():
    part = rounded(0, 0, 72, 26, 2, 0, 2.0)
    for i, d in enumerate(INSERT_HOLES):
        x, y = 6.5, 5 + 8 * i
        part += cyl(x, y, 0, 7.5, 8.0)
        part -= cyl(x, y, 1.0, 8, d)
        for dot in range(i + 1):               # 1, 2, 3 dots = smallest to largest
            part += cyl(12.5 + 2 * dot, y, 1.9, 2.6, 1.2)
    for i, t in enumerate(WINDOWS):
        x, y = 23, 5 + 8 * i
        part -= box(x - 3, y - 3, t, x + 3, y + 3, 3)
        for dot in range(i + 1):
            part += cyl(28 + 2 * dot, y, 1.9, 2.6, 1.2)
    # Speaker pocket, 0.3 mm bigger all round
    w, h = SPEAKER[0] + 0.6, SPEAKER[1] + 0.6
    x0, y0 = 72 - 3.4 - w, 13 - h / 2
    rim = rounded(x0 - 1.6, y0 - 1.6, x0 + w + 1.6, y0 + h + 1.6, h / 2, 0, 5.0)
    part += rim
    part -= rounded(x0, y0, x0 + w, y0 + h, h / 2 - 0.01, 1.2, 6)
    part -= box(x0 + w / 2 - 4, y0 + h - 1, 1.2, x0 + w / 2 + 4, 30, 6)  # wire exit
    for i in range(-3, 4):                                               # grille
        part -= rounded(x0 + w / 2 + i * 3 - 0.75, 13 - 5, x0 + w / 2 + i * 3 + 0.75, 13 + 5,
                        0.74, -1, 2)
    return part


def board_boxes():
    """Simple solid stand-in for the PyBadge, placed as it sits in the plate."""
    solid = rounded(0, 0, pb.WIDTH, pb.HEIGHT, pb.CORNER_R, 0, pb.THICKNESS)
    for x, y in pb.HOLES:
        solid -= cyl(x, y, -1, 3, pb.HOLE_D)
    for b in list(pb.FRONT.values()) + list(pb.BACK.values()):
        solid += box(*b)
    return solid.translate([0, 0, Z0])


def triangles(part):
    mesh = part.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]


def write_stl(part, path):
    t = triangles(part).astype("<f4")
    record = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    record["n"] = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    record["n"] /= np.maximum(np.linalg.norm(record["n"], axis=1, keepdims=True), 1e-9)
    record["v"] = t
    path.write_bytes(b"pomodoro-cube".ljust(80) + np.uint32(len(t)).tobytes() + record.tobytes())


def main():
    out = Path(__file__).resolve().parent / "stl"
    out.mkdir(exist_ok=True)
    parts = {"fit_plate": fit_plate(), "coupon": coupon()}
    for name, part in parts.items():
        b = part.bounding_box()
        size = " x ".join(f"{b[i + 3] - b[i]:.1f}" for i in range(3))
        print(f"{name}: {part.status().name}, {len(part.decompose())} piece, {size} mm, "
              f"{part.volume() / 1000:.1f} cm3")
        write_stl(part, out / f"{name}.stl")
    clash = (parts["fit_plate"] ^ board_boxes()).volume()
    print(f"plate / board overlap: {clash:.3f} mm3")
    if clash > 0.01:
        raise SystemExit("The plate collides with the board")


if __name__ == "__main__":
    main()
