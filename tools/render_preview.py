#!/usr/bin/env python3
"""Draw preview.png by running the real firmware in the simulator.

Run:  .venv/bin/python tools/render_preview.py      (needs: pip install Pillow)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools")]
from simulator import A, FLAT, HOLD_A, LONG_A, LONG_B, SHORT_A, SHORT_B, Simulator

GEIST = ROOT.parent / "my-page/node_modules/next/dist/next-devtools/server/font/geist-latin.woff2"
SCALE = 3


def shot(*script, index=-1, **kw):
    sim = Simulator(list(script), **kw)
    sim.run()
    width, height, pixels = sim.shots[index]
    image = Image.new("RGB", (width, height))
    image.putdata([(p >> 16, p >> 8 & 255, p & 255) for p in pixels])
    return image


FRAMES = [
    ("Home", shot((2, FLAT, None))),
    ("Focus", shot((60 * 7 + 13, LONG_A, None))),
    ("Paused", shot((60 * 7 + 13, LONG_A, None), (3, FLAT, None))),
    ("Finished", shot((25 * 60 + 5, LONG_A, None))),
    ("Long break", shot((60 * 4 + 40, LONG_B, None))),
    ("Break", shot((60 * 1 + 25, SHORT_A, None))),
    ("Deep work", shot((60 * 31 + 8, SHORT_B, None))),
    ("Charging", shot((2, FLAT, None), usb=True)),
    ("Low battery (blinks)", shot((4.2, SHORT_A, None), battery=34000)),
    ("Volume (press A)", shot((3, FLAT, None), (1, FLAT, A), index=-1)),
    ("Muted (hold A)", shot((3, FLAT, None), (1.5, FLAT, HOLD_A))),
    ("First-time setup", shot((2, FLAT, None), nvm=bytes(16))),
]

caption = ImageFont.truetype(str(GEIST), 26)
caption.set_variation_by_axes([500])
cell_w, cell_h, pad = 160 * SCALE + 90, 160 * SCALE + 110, 40
sheet = Image.new("RGB", (cell_w * 6 + pad * 2, cell_h * 2 + pad * 2), "#F5F5F7")
draw = ImageDraw.Draw(sheet)
for i, (name, image) in enumerate(FRAMES):
    big = image.resize((image.width * SCALE, image.height * SCALE), Image.NEAREST)
    cx = pad + cell_w * (i % 6) + cell_w // 2
    cy = pad + cell_h * (i // 6) + 160 * SCALE // 2 + 20
    x, y = cx - big.width // 2, cy - big.height // 2
    draw.rounded_rectangle([x - 16, y - 16, x + big.width + 15, y + big.height + 15], 24, fill="#000000")
    sheet.paste(big, (x, y))
    draw.text((cx, pad + cell_h * (i // 6) + 160 * SCALE + 70), name, font=caption, fill="#1D1D1F", anchor="mm")
sheet.save(ROOT / "preview.png")
