"""Everything drawn on the screen: home, timer, finished and setup pages.

Positions are relative to the centre of the screen, so one layout works in all
four rotations. Graphics come from /ui, made by tools/make_ui_assets.py.
"""
import json

import bitmaptools
import displayio

WHITE, GREY, RED, GREEN = 0xFFFFFF, 0x98989D, 0xFF453A, 0x30D158
CHECK, PAUSE = "C", "P"
CHARGING, LOW, MUTED = "+", "-", "m"  # corner symbols
SPEAKER, SPEAKER_OFF = "S", "M"
VOLUME_PAGE = 3
BAR_OFF = 0x3A3A3C
BADGE_W, BADGE_H, BADGE_MARGIN = 26, 14, 4
TRACK = 0.2         # brightness of the unlit part of the ring
PAUSED_RING = 0.45


def mix(a, b, amount):
    """Blend two 0xRRGGBB colours; 0 gives a, 1 gives b."""
    out = 0
    for shift in (16, 8, 0):
        ca, cb = (a >> shift) & 255, (b >> shift) & 255
        out |= int(ca + (cb - ca) * amount + 0.5) << shift
    return out


def load(name, info, colors):
    bitmap = displayio.Bitmap(info["width"], info["height"], colors)
    with open("/ui/" + name + ".raw", "rb") as handle:
        bitmaptools.arrayblit(bitmap, handle.read())
    return bitmap


def ramp(palette, low, high):
    for i in range(1, 16):
        palette[i] = mix(low, high, i / 15)


class Font:
    def __init__(self, name, info):
        self.sheet = load(name, info, 16)
        self.glyphs = info["glyphs"]
        self.height = info["height"]

    def width(self, text):
        return sum(self.glyphs[c][2] for c in text)

    def fit(self, text, width):
        """Drop unsupported characters and shorten text that is too wide."""
        text = "".join(c for c in text if c in self.glyphs)
        if self.width(text) <= width:
            return text
        dots = "..." if "." in self.glyphs else ""
        while text and self.width(text + dots) > width:
            text = text[:-1]
        return text + dots


class Text:
    """One line of smooth text, centred on (cx, cy)."""

    def __init__(self, font, width, cx, cy, color=WHITE):
        self._font, self._width, self._text, self._color = font, width, "", None
        self._bitmap = displayio.Bitmap(width, font.height, 16)
        self._palette = displayio.Palette(16)
        self._palette.make_transparent(0)
        self.grid = displayio.TileGrid(self._bitmap, pixel_shader=self._palette,
                                       x=cx - width // 2, y=cy - font.height // 2)
        self.set("", color)

    def set(self, text, color):
        if color != self._color:
            self._color = color
            ramp(self._palette, 0, color)
        if text == self._text:
            return
        self._text = text
        font = self._font
        text = font.fit(text, self._width)
        self._bitmap.fill(0)
        x = (self._width - font.width(text)) // 2
        for char in text:
            start, width, advance, left = font.glyphs[char]
            at = max(0, x - left)
            bitmaptools.blit(self._bitmap, font.sheet, at, 0, x1=start, y1=0,
                             x2=start + min(width, self._width - at), y2=font.height,
                             skip_source_index=0)
            x += advance


class Ring:
    def __init__(self, group, index):
        info, caps = index["ring"], index["caps"]
        self.segments = info["segments"]
        self.places = caps["places"]
        self.offset = -info["width"] // 2
        self.palette = displayio.Palette(1 + self.segments * 4)
        self.palette.make_transparent(0)
        group.append(displayio.TileGrid(load("ring", info, 256), pixel_shader=self.palette,
                                        x=self.offset, y=self.offset))
        sheet = load("caps", caps, 16)
        self.caps = []
        for _ in range(2):
            palette = displayio.Palette(16)
            palette.make_transparent(0)
            cap = displayio.TileGrid(sheet, pixel_shader=palette,
                                     tile_width=caps["size"], tile_height=caps["size"])
            self.caps.append((cap, palette))
            group.append(cap)
        self._theme = None
        self._lit = [None] * self.segments
        self._count = None

    def set(self, start, end, fraction, strength=1):
        count = min(self.segments, int(fraction * self.segments + 0.999))
        theme = (start, end, strength)
        if theme != self._theme:
            self._theme = theme
            self._lit = [None] * self.segments
            self._count = None
        if count == self._count:
            return
        self._count = count
        for i in range(self.segments):
            lit = i < count
            if lit != self._lit[i]:
                self._lit[i] = lit
                color = self._color(i, lit)
                for level in range(4):
                    self.palette[1 + i * 4 + level] = mix(0, color, (level + 1) / 4)
        # A full ring keeps its start cap, so the two ends overlap with no seam
        full = count == self.segments
        under = self._color(self.segments - 1, full)
        for (cap, palette), tile, segment, visible in (
                (self.caps[0], 0, 0, count > 0),
                (self.caps[1], count, count - 1, 0 < count and not full)):
            cap.hidden = not visible
            if visible:
                cap[0] = tile
                cap.x = self.offset + self.places[tile][0]
                cap.y = self.offset + self.places[tile][1]
                ramp(palette, under, self._color(segment, True))

    def _color(self, segment, lit):
        start, end, strength = self._theme
        if not lit:
            return mix(0, start, TRACK * strength)
        return mix(0, mix(start, end, segment / (self.segments - 1)), strength)


class Screen:
    def __init__(self, display, modes):
        self.display = display
        display.auto_refresh = False
        with open("/ui/index.json") as handle:
            index = json.load(handle)
        time_font, number, text, icons = (
            Font(name, index[name]) for name in ("time", "number", "text", "icons"))

        # Timer and finished pages
        self.timer_page = displayio.Group()
        self.ring = Ring(self.timer_page, index)
        self.name = Text(text, 74, 0, -23)
        self.clock = Text(time_font, 92, 0, 1)
        self.status = Text(icons, 44, 0, 28)
        self.check = Text(icons, 44, 0, -4)
        self.done_name = Text(text, 80, 0, 30)
        for item in (self.name, self.clock, self.status, self.check, self.done_name):
            self.timer_page.append(item.grid)

        # Home page: each duration sits by the edge to stand the cube on
        self.home_page = displayio.Group()
        for edge, x, y, bar_x, bar_y, bar_w, bar_h in (
                ("long_a", 0, 44, -18, 59, 36, 3), ("long_b", 0, -44, -18, -62, 36, 3),
                ("short_a", -54, 0, -78, -18, 3, 36), ("short_b", 54, 0, 75, -18, 3, 36)):
            mode = modes[edge]
            label = Text(number, 44, x, y)
            label.set(mode["label"], mode["color"])
            self.home_page.append(label.grid)
            palette = displayio.Palette(2)
            palette[0] = mode["color"]
            palette.make_transparent(1)
            bar = displayio.Bitmap(bar_w, bar_h, 2)
            for corner in ((0, 0), (bar_w - 1, 0), (0, bar_h - 1), (bar_w - 1, bar_h - 1)):
                bar[corner] = 1  # rounded ends
            self.home_page.append(displayio.TileGrid(
                bar, pixel_shader=palette, x=bar_x, y=bar_y))
        self.home_lines = [Text(text, 70, 0, -8), Text(text, 70, 0, 9)]
        for item in self.home_lines:
            self.home_page.append(item.grid)

        # Setup page
        self.setup_page = displayio.Group()
        self.setup_lines = [Text(text, 126, 0, y) for y in (-44, -10, 8, 46)]
        for item in self.setup_lines:
            self.setup_page.append(item.grid)

        # Volume page: a speaker over four bars
        self.volume_page = displayio.Group()
        self.volume_icon = Text(icons, 44, 0, -20)
        self.volume_name = Text(text, 126, 0, 34)
        self.volume_hint = Text(text, 126, 0, 52)
        for item in (self.volume_icon, self.volume_name, self.volume_hint):
            self.volume_page.append(item.grid)
        self.volume_bars = []
        for number in range(4):
            palette = displayio.Palette(2)
            palette.make_transparent(1)
            bar = displayio.Bitmap(18, 6, 2)
            for corner in ((0, 0), (17, 0), (0, 5), (17, 5)):
                bar[corner] = 1  # rounded ends
            self.volume_page.append(displayio.TileGrid(
                bar, pixel_shader=palette, x=-42 + number * 22, y=10))
            self.volume_bars.append(palette)

        self.pages = (self.timer_page, self.home_page, self.setup_page, self.volume_page)
        self.root = displayio.Group()
        for page in self.pages:
            page.hidden = True
            self.root.append(page)
        # Battery symbol, in the top right corner of every page
        badges = Font("badges", index["badges"])
        self.badge = Text(badges, BADGE_W, 0, 0)
        self.root.append(self.badge.grid)
        self._badge = ""
        # Muted symbol, in the top left corner
        self.mute_badge = Text(badges, BADGE_W, 0, 0)
        self.root.append(self.mute_badge.grid)
        self._muted = False
        display.root_group = self.root
        self._shown = None
        self._level = 0
        display.brightness = 0

    def _changed(self, page, rotation, content):
        """Switch page and rotation if needed; False if nothing is different."""
        content = (page, rotation) + content
        if content == self._shown:
            return False
        if self._shown is None or self._shown[:2] != content[:2]:
            same_way_up = self._shown is not None and self._shown[1] == rotation
            if not (same_way_up and VOLUME_PAGE in (page, self._shown[0])):
                self._level = 0  # hide the switch, then fade back in
                self.display.brightness = 0
            self.display.rotation = rotation
            self.root.x = 80 if rotation % 180 == 0 else 64
            self.root.y = 64 if rotation % 180 == 0 else 80
            self.badge.grid.x = self.root.x - BADGE_MARGIN - BADGE_W
            self.badge.grid.y = BADGE_MARGIN - self.root.y
            self.mute_badge.grid.x = BADGE_MARGIN - self.root.x
            self.mute_badge.grid.y = BADGE_MARGIN - self.root.y
            for number, item in enumerate(self.pages):
                item.hidden = number != page
        self._shown = content
        return True

    def timer(self, rotation, mode, clock, fraction, paused=False):
        # Compare whole ring steps, so tiny changes don't cause a redraw
        fraction = int(fraction * self.ring.segments + 0.999) / self.ring.segments
        if not self._changed(0, rotation, (mode["name"], clock, fraction, paused)):
            return
        self.ring.set(mode["color"], mode["color2"], fraction, PAUSED_RING if paused else 1)
        self.name.set(mode["name"], mode["color"])
        self.clock.set(clock, GREY if paused else WHITE)
        self.status.set(PAUSE if paused else "", WHITE)
        self.check.set("", WHITE)
        self.done_name.set("", WHITE)
        self.display.refresh()

    def done(self, rotation, mode):
        if not self._changed(0, rotation, (mode["name"], "done")):
            return
        self.ring.set(mode["color"], mode["color2"], 1)
        for item in (self.name, self.clock, self.status):
            item.set("", WHITE)
        self.check.set(CHECK, mode["color"])
        self.done_name.set("Done", WHITE)
        self.display.refresh()

    def home(self):
        if not self._changed(1, 0, ()):
            return
        for item, line in zip(self.home_lines, ("Turn", "to start")):
            item.set(line, GREY)
        self.display.refresh()

    def setup(self, rotation, title, lines, hint):
        if not self._changed(2, rotation, (title, lines, hint)):
            return
        for item, line, color in zip(self.setup_lines, (title,) + lines + (hint,),
                                     (GREY, WHITE, WHITE, 0x0A84FF)):
            item.set(line, color)
        self.display.refresh()

    def volume(self, rotation, step, muted):
        """Shown for a moment after the sound is changed."""
        if not self._changed(VOLUME_PAGE, rotation, (step, muted)):
            return
        self.volume_icon.set(SPEAKER_OFF if muted else SPEAKER, GREY if muted else WHITE)
        for number, palette in enumerate(self.volume_bars):
            palette[0] = WHITE if number <= step and not muted else BAR_OFF
        self.volume_name.set("Muted" if muted else "Volume", WHITE)
        self.volume_hint.set("Press A for sound" if muted else "Hold A to mute", GREY)
        self.display.refresh()

    def mute_symbol(self, muted):
        if muted != self._muted:
            self._muted = muted
            self.mute_badge.set(MUTED if muted else "", GREY)
            self.display.refresh()

    def battery(self, charging, low, now):
        """Corner symbol: steady green while charging, blinking red when low."""
        badge = CHARGING if charging else LOW if low and now % 1000 < 500 else ""
        if badge != self._badge:
            self._badge = badge
            self.badge.set(badge, GREEN if charging else RED)
            self.display.refresh()

    def fade_to(self, target):
        """Move brightness part of the way to target; call this often."""
        if self._level == target:
            return
        self._level += (target - self._level) * 0.3
        if abs(self._level - target) < 0.01:
            self._level = target
        self.display.brightness = self._level
