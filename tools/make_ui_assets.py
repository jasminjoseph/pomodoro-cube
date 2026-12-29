#!/usr/bin/env python3
"""Generate firmware/ui/: smooth fonts, icons and the progress ring.

Run:  .venv/bin/python tools/make_ui_assets.py      (needs: pip install Pillow)

Every .raw file is one byte per pixel. Fonts and caps hold 0-15 opacity. In
ring.raw, 0 is empty and 1 + segment * 4 + (0-3) is a segment at 25-100%
opacity, so the board animates the ring by changing palette colours only.
The typeface is Geist (SIL Open Font License), from the website's Next.js copy.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
GEIST = ROOT.parent / "my-page/node_modules/next/dist/next-devtools/server/font/geist-latin.woff2"
OUT = ROOT / "firmware" / "ui"

RING_SIZE, RING_WIDTH, SEGMENTS, CAP = 120, 9, 60, 13
SS = 8  # supersampling


def font(size, weight):
    f = ImageFont.truetype(str(GEIST), size)
    f.set_variation_by_axes([weight])
    return f


def save(name, image, index):
    """Store a greyscale image as 0-15 opacity and record its layout."""
    (OUT / (name + ".raw")).write_bytes(bytes((p * 15 + 127) // 255 for p in image.tobytes()))
    index[name] = dict(index.get(name, {}), width=image.width, height=image.height)


def make_font(name, size, weight, chars, index, tabular=False, tighten=0):
    f = font(size, weight)
    boxes = [f.getbbox(c, anchor="ls") for c in chars]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    digit = max(round(f.getlength(c) - tighten) for c in "0123456789")
    glyphs, x = {}, 0
    cells = []
    for c, box in zip(chars, boxes):
        advance = digit if tabular and c.isdigit() else round(f.getlength(c) - tighten)
        left = max(0, -box[0])
        width = max(advance, box[2]) + left
        offset = max(0, (advance - f.getlength(c)) / 2) if tabular else 0
        cells.append((c, x + left + offset))
        glyphs[c] = [x, width, advance, left]
        x += width + 1
    image = Image.new("L", (x, bottom - top))
    draw = ImageDraw.Draw(image)
    for c, at in cells:
        draw.text((at, -top), c, font=f, fill=255, anchor="ls")
    index[name] = {"glyphs": glyphs}
    save(name, image, index)


def draw_speaker(draw, x, y, scale, waves):
    """A speaker from x, centred on y: with sound waves, or a cross for muted."""
    def at(px, py):
        return ((x + px * scale) * SS, (y + py * scale) * SS)

    def line(points, width):
        r = width * scale * SS / 2
        draw.line([at(*p) for p in points], fill=255, width=round(r * 2))
        for p in (points[0], points[-1]):
            cx, cy = at(*p)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)

    draw.polygon([at(*p) for p in ((0, -5), (6, -5), (15, -12), (15, 12), (6, 5), (0, 5))], fill=255)
    if waves:
        for radius in (8, 15):
            line([(16 + radius * math.cos(a / 20), radius * math.sin(a / 20))
                  for a in range(-16, 17)], 3)
    else:
        line([(21, -5), (31, 5)], 3)
        line([(21, 5), (31, -5)], 3)


def make_icons(index):
    size = 44
    sheet = Image.new("L", (size * 4 * SS, size * SS))
    draw = ImageDraw.Draw(sheet)

    def rect(cell, x0, y0, x1, y1, r, **kw):
        draw.rounded_rectangle([(cell * size + x0) * SS, y0 * SS, (cell * size + x1) * SS - 1, y1 * SS - 1],
                               r * SS, **kw)

    points, width = [(8, 23), (18, 33), (37, 12)], 5       # check mark
    draw.line([(x * SS, y * SS) for x, y in points], fill=255, width=width * SS, joint="curve")
    for x, y in points:
        r = width / 2
        draw.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=255)
    rect(1, 16, 16, 20, 28, 1.5, fill=255)                 # pause
    rect(1, 24, 16, 28, 28, 1.5, fill=255)
    draw_speaker(draw, size * 2 + 5, 22, 1, waves=True)
    draw_speaker(draw, size * 3 + 5, 22, 1, waves=False)
    index["icons"] = {"glyphs": {c: [i * size, size, size, 0] for i, c in enumerate("CPSM")}}
    save("icons", sheet.resize((size * 4, size), Image.LANCZOS), index)


def make_badges(index):
    """Corner symbols: + is a battery with a bolt cut out, - is a nearly empty one,
    m is a muted speaker."""
    w, h = 26, 14
    sheet = Image.new("L", (w * 3 * SS, h * SS))
    draw = ImageDraw.Draw(sheet)

    def rect(x0, y0, x1, y1, r, **kw):
        draw.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1], r * SS, **kw)

    rect(0, 1, 23, 13, 3.5, fill=255)
    rect(24, 5, 26, 9, 1, fill=255)
    bolt = [(13.5, 1.8), (7, 7.8), (11, 7.8), (9.5, 12.2), (16, 6.2), (12, 6.2)]
    draw.polygon([(x * SS, y * SS) for x, y in bolt], fill=0)
    rect(w, 1, w + 23, 13, 3.5, outline=255, width=round(1.5 * SS))
    rect(w + 24, 5, w + 26, 9, 1, fill=255)
    rect(w + 3, 4, w + 7, 10, 1, fill=255)
    draw_speaker(draw, w * 2 + 1, 7, 0.55, waves=False)
    index["badges"] = {"glyphs": {"+": [0, w, w, 0], "-": [w, w, w, 0],
                                  "m": [w * 2, w, w, 0]}}
    save("badges", sheet.resize((w * 3, h), Image.LANCZOS), index)


def make_ring(index):
    centre, outer = RING_SIZE / 2, RING_SIZE / 2 - 1
    mid = outer - RING_WIDTH / 2
    pixels = bytearray()
    for y in range(RING_SIZE):
        for x in range(RING_SIZE):
            dx, dy = x + 0.5 - centre, y + 0.5 - centre
            opacity = max(0, min(1, RING_WIDTH / 2 + 0.5 - abs(math.hypot(dx, dy) - mid)))
            level = round(opacity * 4)
            segment = int(math.atan2(dx, -dy) % (2 * math.pi) / (2 * math.pi) * SEGMENTS) % SEGMENTS
            pixels.append(1 + segment * 4 + level - 1 if level else 0)
    (OUT / "ring.raw").write_bytes(pixels)

    # Rounded ends. Tile 0 caps the start of the arc (12 o'clock, facing back);
    # tile n caps an arc that is n segments long (facing forward).
    tiles, places = [], []
    for n in range(SEGMENTS):
        angle = 2 * math.pi * n / SEGMENTS
        cx, cy = centre + mid * math.sin(angle), centre - mid * math.cos(angle)
        left, top = round(cx - CAP / 2), round(cy - CAP / 2)
        facing = 1 if n else -1
        tile = Image.new("L", (CAP, CAP))
        for y in range(CAP):
            for x in range(CAP):
                dx, dy = left + x + 0.5 - cx, top + y + 0.5 - cy
                if (dx * math.cos(angle) + dy * math.sin(angle)) * facing > 0:
                    opacity = max(0, min(1, RING_WIDTH / 2 + 0.5 - math.hypot(dx, dy)))
                    tile.putpixel((x, y), round(opacity * 255))
        tiles.append(tile)
        places.append([left, top])
    strip = Image.new("L", (CAP * SEGMENTS, CAP))
    for n, tile in enumerate(tiles):
        strip.paste(tile, (n * CAP, 0))
    index["caps"] = {"places": places, "size": CAP}
    save("caps", strip, index)
    index["ring"] = {"width": RING_SIZE, "height": RING_SIZE, "segments": SEGMENTS}


OUT.mkdir(parents=True, exist_ok=True)
index = {}
make_font("time", 29, 500, "0123456789:", index, tabular=True, tighten=1)
make_font("number", 24, 600, "0123456789.s", index, tabular=True)
make_font("text", 13, 500, "".join(map(chr, range(32, 127))), index, tighten=0.3)
make_icons(index)
make_badges(index)
make_ring(index)
(OUT / "index.json").write_text(json.dumps(index, separators=(",", ":")))
