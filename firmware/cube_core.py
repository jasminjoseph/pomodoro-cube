"""Orientation and timer logic. No hardware imports, so it also runs on a computer.

Times are integer milliseconds. A "direction" is 0-5 for +x, -x, +y, -y, +z, -z,
so flipping the lowest bit gives the opposite direction.
"""

EDGES = ("long_a", "short_a", "long_b", "short_b")
ROTATIONS = {"long_a": 0, "short_a": 90, "long_b": 180, "short_b": 270}
FLAT_UP = "flat_up"      # screen facing the ceiling
FLAT_DOWN = "flat_down"  # screen facing the table

IDLE, RUNNING, PAUSED, DONE = "idle", "running", "paused", "done"

GRAVITY = 9.81
MIN_AXIS = 0.8 * GRAVITY  # accepts a lean of up to about 37 degrees
MIN_TOTAL, MAX_TOTAL = 0.8 * GRAVITY, 1.2 * GRAVITY  # outside this it is being moved


def direction(accel):
    """Return which way is up (0-5), or None if tilted or moving."""
    total_sq = sum(a * a for a in accel)
    if not MIN_TOTAL * MIN_TOTAL <= total_sq <= MAX_TOTAL * MAX_TOTAL:
        return None
    for axis, value in enumerate(accel):
        if abs(value) >= MIN_AXIS:
            return axis * 2 + (1 if value < 0 else 0)
    return None


def build_pose_map(long_a, short_a, flat_up):
    """Work out all six poses from three calibrated directions."""
    dirs = (long_a, short_a, flat_up)
    if any(not 0 <= d <= 5 for d in dirs) or len({d // 2 for d in dirs}) != 3:
        raise ValueError("calibration poses must use three different axes")
    return {
        long_a: "long_a", long_a ^ 1: "long_b",
        short_a: "short_a", short_a ^ 1: "short_b",
        flat_up: FLAT_UP, flat_up ^ 1: FLAT_DOWN,
    }


class PoseTracker:
    """Reports a pose once it has been held for settle_ms."""

    def __init__(self, settle_ms):
        self.settle_ms = settle_ms
        self.settled = None
        self.moving = True
        self._candidate = None
        self._since = 0

    def update(self, pose, now):
        self.moving = pose is None or pose != self.settled
        if pose != self._candidate:
            self._candidate = pose
            self._since = now
        if pose is None or pose == self.settled or now - self._since < self.settle_ms:
            return None
        self.settled = pose
        self.moving = False
        return pose


class PomodoroTimer:
    def __init__(self, modes):
        self.modes = modes
        self.state = IDLE
        self.edge = None
        self._ends_at = 0
        self._left = 0

    @property
    def mode(self):
        return self.modes.get(self.edge)

    def on_pose(self, pose, now):
        """Apply a newly settled pose. Returns start/resume/pause/stop or None."""
        if pose == FLAT_DOWN:
            return self.cancel()
        if pose == FLAT_UP:
            if self.state == RUNNING:
                self._left = self.remaining_ms(now)
                self.state = PAUSED
                return "pause"
            if self.state == DONE:
                self._reset()
            return None
        if pose == self.edge and self.state == RUNNING:
            return None
        event = "resume"
        if pose != self.edge or self.state != PAUSED:
            event = "start"
            self.edge = pose
            self._left = self.mode["duration_ms"]
        self._ends_at = now + self._left
        self.state = RUNNING
        return event

    def cancel(self):
        """Drop any timer and go back to idle. Returns stop, or None if already idle."""
        was_active = self.state != IDLE
        self._reset()
        return "stop" if was_active else None

    def tick(self, now):
        """Returns "done" once, when the running timer reaches zero."""
        if self.state == RUNNING and now >= self._ends_at:
            self.state = DONE
            return "done"
        return None

    def remaining_ms(self, now):
        if self.state == RUNNING:
            return max(0, self._ends_at - now)
        return self._left if self.state == PAUSED else 0

    def fraction_left(self, now):
        return self.remaining_ms(now) / self.mode["duration_ms"] if self.mode else 0

    def save(self):
        """Five bytes describing a paused timer, or None if it isn't paused."""
        if self.state != PAUSED:
            return None
        return bytes((EDGES.index(self.edge),)) + self._left.to_bytes(4, "big")

    def restore(self, data):
        """Undo save(). Ignores data that doesn't fit the current settings."""
        left = int.from_bytes(data[1:5], "big")
        if data[0] < len(EDGES) and 0 < left <= self.modes[EDGES[data[0]]]["duration_ms"]:
            self.edge = EDGES[data[0]]
            self._left = left
            self.state = PAUSED

    def _reset(self):
        self.state = IDLE
        self.edge = None
        self._left = 0


class Volume:
    """Four loudness steps plus mute. Muting keeps the step for later."""

    LEVELS = (0.1, 0.25, 0.5, 1.0)  # each step sounds about as big as the last

    def __init__(self, default):
        self.muted = default == 0
        wanted = default or 0.5
        self.step = min(range(len(self.LEVELS)), key=lambda i: abs(self.LEVELS[i] - wanted))

    @property
    def level(self):
        return 0 if self.muted else self.LEVELS[self.step]

    def tap(self):
        """One step louder, then back to quietest. When muted, only turns sound back on."""
        if self.muted:
            self.muted = False
        else:
            self.step = (self.step + 1) % len(self.LEVELS)

    def toggle_mute(self):
        self.muted = not self.muted

    def save(self):
        return self.step | (0x80 if self.muted else 0)

    def restore(self, value):
        """Undo save(). Ignores a value that makes no sense."""
        if value & 0x7F < len(self.LEVELS):
            self.step = value & 0x7F
            self.muted = value >= 0x80


def format_time(ms):
    seconds = (ms + 999) // 1000
    return "{}:{:02d}".format(seconds // 60, seconds % 60)


def parse_color(edge, text):
    try:
        if len(text) == 7 and text[0] == "#":
            return int(text[1:], 16)
    except (TypeError, ValueError):
        pass
    raise ValueError("settings: {} color must look like #FF4030".format(edge))


def parse_settings(raw):
    """Check settings.json contents and convert units; errors name the bad entry."""
    out = {}
    for key, low, high in (
        ("volume", 0, 1), ("brightness", 0.05, 1), ("dim_brightness", 0, 1),
        ("led_brightness", 0, 1), ("dim_after_seconds", 1, 86400),
        ("screen_off_after_seconds", 1, 86400),
        ("deep_sleep_after_seconds", 60, 86400),
        ("settle_seconds", 0.2, 10), ("alarm_repeats", 1, 100),
    ):
        value = raw.get(key)
        if not isinstance(value, (int, float)) or not low <= value <= high:
            raise ValueError("settings: {} must be {} to {}".format(key, low, high))
        out[key] = value
    out["modes"] = {}
    for edge in EDGES:
        mode = raw.get("modes", {}).get(edge)
        if mode is None:
            raise ValueError("settings: missing mode " + edge)
        minutes = mode.get("minutes")
        if not isinstance(minutes, (int, float)) or not 0 < minutes <= 99:
            raise ValueError("settings: {} minutes must be above 0, up to 99".format(edge))
        color = parse_color(edge, mode.get("color"))
        duration_ms = max(1000, int(minutes * 60000))
        out["modes"][edge] = {
            "name": mode.get("name", edge),
            "duration_ms": duration_ms,
            "label": str(duration_ms // 60000) if minutes >= 1 else str(duration_ms // 1000) + "s",
            "color": color,
            "color2": parse_color(edge, mode["color2"]) if "color2" in mode else color,
            "sound": mode.get("sound"),
        }
    return out
