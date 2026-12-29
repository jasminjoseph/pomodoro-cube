"""Fake PyBadge: runs the real code.py and draws the pixels it asks for.

Standard library only. Used by the tests and by tools/render_preview.py.
"""
import builtins
import io
import runpy
import sys
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

FIRMWARE = Path(__file__).resolve().parent.parent / "firmware"
if str(FIRMWARE) not in sys.path:
    sys.path.insert(0, str(FIRMWARE))
G = 9.81
LONG_A, LONG_B, SHORT_A, SHORT_B = (0, G, 0), (0, -G, 0), (G, 0, 0), (-G, 0, 0)
FLAT, FACE_DOWN = (0, 0, G), (0, 0, -G)
A, START = 1, 2
HOLD_A = "hold A"  # as a button: A held for a second instead of tapped
CALIBRATED = b"PC1" + bytes((2, 0, 4)) + bytes(20)
real_open = open


class Finished(Exception):
    pass


class Bitmap:
    def __init__(self, width, height, value_count):
        self.width, self.height, self.value_count = width, height, value_count
        self.data = bytearray(width * height)

    def __setitem__(self, at, value):
        self.data[at[1] * self.width + at[0]] = value

    def fill(self, value):
        self.data = bytearray([value]) * (self.width * self.height)


class Palette(list):
    def __init__(self, count):
        super().__init__([0] * count)
        self.clear_indexes = set()

    def make_transparent(self, index):
        self.clear_indexes.add(index)


class TileGrid:
    def __init__(self, bitmap, *, pixel_shader, x=0, y=0, tile_width=None, tile_height=None):
        self.bitmap, self.palette, self.x, self.y = bitmap, pixel_shader, x, y
        self.w, self.h = tile_width or bitmap.width, tile_height or bitmap.height
        if bitmap.width % self.w or bitmap.height % self.h:
            raise ValueError("tile size must divide the bitmap exactly")
        self.tile, self.hidden = 0, False

    def __setitem__(self, index, tile):
        if not 0 <= tile < (self.bitmap.width // self.w) * (self.bitmap.height // self.h):
            raise ValueError("tile out of range")
        self.tile = tile

    def draw(self, frame, width, height, ox, oy):
        columns = self.bitmap.width // self.w
        sx, sy = self.tile % columns * self.w, self.tile // columns * self.h
        for y in range(self.h):
            for x in range(self.w):
                value = self.bitmap.data[(sy + y) * self.bitmap.width + sx + x]
                px, py = ox + self.x + x, oy + self.y + y
                if value not in self.palette.clear_indexes and 0 <= px < width and 0 <= py < height:
                    frame[py * width + px] = self.palette[value]


class Group(list):
    def __init__(self):
        super().__init__()
        self.x = self.y = 0
        self.hidden = False

    def draw(self, frame, width, height, ox=0, oy=0):
        for item in self:
            if not item.hidden:
                item.draw(frame, width, height, ox + self.x, oy + self.y)


def arrayblit(bitmap, data):
    count = bitmap.width * bitmap.height
    if len(data) < count:
        raise IndexError("index out of range")
    bitmap.data = bytearray(v % bitmap.value_count for v in data[:count])


def blit(dest, source, x, y, *, x1, y1, x2, y2, skip_source_index):
    if not (0 <= x < dest.width and 0 <= y < dest.height and 0 <= x1 <= x2 <= source.width
            and 0 <= y1 <= y2 <= source.height):
        raise ValueError("out of range of target")
    for sy in range(y1, y2):
        for sx in range(x1, x2):
            value = source.data[sy * source.width + sx]
            tx, ty = x + sx - x1, y + sy - y1
            if value != skip_source_index and tx < dest.width and ty < dest.height:
                dest.data[ty * dest.width + tx] = value


class Display:
    def __init__(self):
        self.rotation, self.brightness, self.auto_refresh = 0, 1, True
        self.root_group, self.refreshes = None, 0
        self.bus = mock.MagicMock()

    def refresh(self):
        self.refreshes += 1

    def pixels(self):
        """(width, height, 0xRRGGBB list), upright, in the screen's 16-bit colour."""
        width, height = (160, 128) if self.rotation % 180 == 0 else (128, 160)
        frame = [0] * (width * height)
        self.root_group.draw(frame, width, height)
        out = []
        for c in frame:
            r, g, b = c >> 19 & 31, c >> 10 & 63, c >> 3 & 31
            out.append((r * 255 // 31) << 16 | (g * 255 // 63) << 8 | b * 255 // 31)
        return width, height, out


class Simulator:
    sensor_address = 0x18  # real boards use 0x18 or 0x19

    def __init__(self, script, nvm=CALIBRATED, settings=None, battery=40000, usb=False):
        """script: list of (seconds, acceleration, button or None)."""
        self.script, self.nvm = script, bytearray(nvm)
        self.settings, self.battery, self.usb = settings, battery, usb
        self.ms, self.step, self.left = 0, -1, 0
        self.events, self.opened, self.brightness = [], [], []
        self.display = Display()
        self.shots = []  # screen at the end of each step
        self.screen = None
        self.slept = False  # did it go into deep sleep?
        self.advance()

    def advance(self):
        if self.step >= 0:
            self.shots.append(self.display.pixels())
        self.step += 1
        if self.step == len(self.script):
            raise Finished
        seconds, self.accel, button = self.script[self.step]
        self.left = seconds * 1000
        if button is not None:
            held = 1000 if button == HOLD_A else 100
            key = A if button == HOLD_A else button
            self.events.append((self.ms, SimpleNamespace(pressed=True, key_number=key)))
            self.events.append((self.ms + held, SimpleNamespace(pressed=False, key_number=key)))

    def sleep(self, seconds):
        ms = round(seconds * 1000)
        self.ms += ms
        self.left -= ms
        if self.display.root_group is not None:
            self.brightness.append(self.display.brightness)
            if self.left <= 0:
                self.advance()

    def open(self, name, mode="r"):
        self.opened.append(name)
        if name == "/settings.json" and self.settings:
            return io.StringIO(self.settings)
        return real_open(str(FIRMWARE) + name, mode)

    def run(self):
        """Run to the end of the script; returns the lines the firmware printed."""
        sim = self

        class Sensor:
            acceleration = property(lambda _: sim.accel)

        class Voice:
            level, until = 1, 0
            playing = property(lambda self: sim.ms < self.until)

            def play(self, _):
                self.until = sim.ms + 1000  # every sound lasts a second

            def stop(self):
                self.until = 0

        keys = SimpleNamespace(events=SimpleNamespace(
            get=lambda: sim.events.pop(0)[1] if sim.events and sim.events[0][0] <= sim.ms else None, clear=lambda: None))
        mods = {n: mock.MagicMock() for n in (
            "adafruit_lis3dh analogio audiocore audioio audiomixer board digitalio "
            "keypad microcontroller neopixel").split()}
        mods["time"] = SimpleNamespace(sleep=self.sleep, monotonic_ns=lambda: sim.ms * 1000000)
        mods["displayio"] = SimpleNamespace(
            Bitmap=Bitmap, Palette=Palette, TileGrid=TileGrid, Group=Group)
        mods["bitmaptools"] = SimpleNamespace(arrayblit=arrayblit, blit=blit)
        def lis3dh(i2c, address=0x18):
            if address != sim.sensor_address:
                raise ValueError("No I2C device at address: " + hex(address))
            return Sensor()

        mods["adafruit_lis3dh"].LIS3DH_I2C = lis3dh
        def deep_sleep():
            sim.slept = True
            raise Finished

        mods["alarm"] = SimpleNamespace(exit_and_deep_sleep_until_alarms=deep_sleep)
        mods["analogio"].AnalogIn = lambda pin: SimpleNamespace(value=sim.battery)
        mods["supervisor"] = SimpleNamespace(runtime=SimpleNamespace(usb_connected=self.usb))
        self.voice = Voice()
        self.amplifier = SimpleNamespace(value=False, switch_to_output=lambda value: None)
        mods["digitalio"].DigitalInOut = lambda pin: self.amplifier
        mods["audiomixer"].Mixer = lambda **k: SimpleNamespace(voice=[self.voice])
        mods["board"].DISPLAY = self.display
        mods["keypad"].ShiftRegisterKeys = lambda **k: keys
        mods["microcontroller"].nvm = self.nvm
        out = io.StringIO()
        sys.modules.pop("ui", None)  # import it again with these fakes
        with mock.patch.dict(sys.modules, mods), \
                mock.patch.object(builtins, "open", self.open), redirect_stdout(out):
            try:
                runpy.run_path(str(FIRMWARE / "code.py"))
            except Finished:
                pass
        sys.modules.pop("ui", None)
        return out.getvalue().splitlines()
