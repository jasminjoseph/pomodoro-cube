"""Pomodoro cube for the Adafruit PyBadge (product 4200), CircuitPython."""
import json
import time

import adafruit_lis3dh
import alarm
import analogio
import audiocore
import audioio
import audiomixer
import board
import digitalio
import keypad
import microcontroller
import neopixel
import supervisor

import cube_core as core
from ui import Screen, mix

BUTTON_A, BUTTON_START = 1, 2
NVM_MAGIC = b"PC1"  # calibration lives in nvm[0:6]: magic, then three directions
VOLUME_MAGIC = ord("V")  # the volume lives in nvm[12:14]: magic, then Volume.save()
HOLD_MS = 600  # holding A this long mutes
VOLUME_MS = 2000  # how long the volume page stays up
PAUSED_MAGIC = ord("P")  # a paused timer lives in nvm[6:12]: magic, then PomodoroTimer.save()
LED_COUNT = 5
SWEEP_MS = 700  # the ring fills up when a timer starts
LOW_VOLTS, RECOVERED_VOLTS = 3.5, 3.6  # the gap stops the warning flickering
NO_BATTERY_VOLTS = 3.0


def now_ms():
    return time.monotonic_ns() // 1000000


def find_sensor(i2c):
    """The motion sensor's address differs between PyBadge batches."""
    for address in (0x18, 0x19):
        try:
            return adafruit_lis3dh.LIS3DH_I2C(i2c, address=address)
        except ValueError:  # nothing answered at this address
            pass
    raise RuntimeError("No motion sensor found")


def battery_volts(pin):
    """Averaged, because single readings vary by about 0.1 V."""
    return sum(pin.value for _ in range(50)) / 50 * 3.3 * 2 / 65535


class Sound:
    """Plays WAV files; the amplifier is only powered while something plays."""

    def __init__(self, volume):
        self.file = None
        self.enable = digitalio.DigitalInOut(board.SPEAKER_ENABLE)
        self.enable.switch_to_output(False)
        self.mixer = audiomixer.Mixer(
            voice_count=1, sample_rate=22050, channel_count=1,
            bits_per_sample=16, samples_signed=True)
        self.set_level(volume)
        self.out = audioio.AudioOut(board.SPEAKER)
        self.out.play(self.mixer)
        self.name = None

    def set_level(self, level):
        """0 is mute: sounds still run for their usual time, but with the amplifier off."""
        self.level = self.mixer.voice[0].level = level
        self.enable.value = level > 0 and self.file is not None

    @property
    def playing(self):
        return self.mixer.voice[0].playing

    def play(self, name):
        self.stop()
        if not name:
            return
        try:
            self.file = open("/sounds/" + name, "rb")
        except OSError:
            print("Missing sound:", name)
            return
        self.name = name
        self.enable.value = self.level > 0
        self.mixer.voice[0].play(audiocore.WaveFile(self.file))

    def stop(self):
        self.mixer.voice[0].stop()
        self.enable.value = False
        if self.file:
            self.file.close()
            self.file = None

    def update(self):
        if self.file and not self.playing:
            self.stop()


class Leds:
    def __init__(self, brightness):
        self.pixels = neopixel.NeoPixel(
            board.NEOPIXEL, LED_COUNT, brightness=brightness, auto_write=False)
        self._shown = None

    def show(self, color, count):
        if (color, count) != self._shown:
            self._shown = (color, count)
            for i in range(LED_COUNT):
                self.pixels[i] = color if i < count else 0
            self.pixels.show()


def key_events(keys):
    """Every (button, is it pressed) change since the last call, oldest first."""
    found = []
    event = keys.events.get()
    while event:
        found.append((event.key_number, event.pressed))
        event = keys.events.get()
    return found


def pressed(keys, wanted):
    return (wanted, True) in key_events(keys)


def calibrate(sensor, screen, keys, brightness):
    """Learn which way the sensor is mounted, then save it to the board."""
    steps = (
        (0, "Setup 1 of 3", ("Stand me so this", "reads upright")),
        (90, "Setup 2 of 3", ("Turn me so this", "reads upright")),
        (0, "Setup 3 of 3", ("Lay me flat,", "screen up")),
    )
    while True:
        found = []
        for number, (rotation, title, lines) in enumerate(steps):
            hint = "Press A"
            keys.events.clear()
            while len(found) <= number:
                screen.setup(rotation, title, lines, hint)
                screen.fade_to(brightness)
                time.sleep(0.03)
                if pressed(keys, BUTTON_A):
                    reading = core.direction(sensor.acceleration)
                    if reading is None:
                        hint = "Hold still, press A"
                    else:
                        found.append(reading)
        try:
            poses = core.build_pose_map(*found)
        except ValueError:
            screen.setup(0, "Let's try again", ("Two positions", "were the same"), "")
            for _ in range(80):
                screen.fade_to(brightness)
                time.sleep(0.03)
            continue
        microcontroller.nvm[0:6] = NVM_MAGIC + bytes(found)
        print("Calibrated:", found)
        return poses


def load_calibration():
    saved = bytes(microcontroller.nvm[0:6])
    if saved[:3] != NVM_MAGIC:
        return None
    try:
        return core.build_pose_map(*saved[3:])
    except ValueError:
        return None


def load_paused(timer):
    """Bring back a timer that was paused when the board went to sleep."""
    if microcontroller.nvm[6] == PAUSED_MAGIC:
        timer.restore(bytes(microcontroller.nvm[7:12]))
        microcontroller.nvm[6] = 0


def load_volume(default):
    volume = core.Volume(default)
    if microcontroller.nvm[12] == VOLUME_MAGIC:
        volume.restore(microcontroller.nvm[13])
    return volume


def save_volume(volume):
    wanted = bytes((VOLUME_MAGIC, volume.save()))
    if bytes(microcontroller.nvm[12:14]) != wanted:
        microcontroller.nvm[12:14] = wanted


def deep_sleep(timer, sensor, leds, sound):
    """Shut down until the power switch or reset button restarts the board."""
    saved = timer.save()
    if saved:
        microcontroller.nvm[6:12] = bytes((PAUSED_MAGIC,)) + saved
    print("deep sleep")
    sound.stop()
    leds.show(0, 0)
    sensor.data_rate = adafruit_lis3dh.DATARATE_POWERDOWN
    board.DISPLAY.brightness = 0
    board.DISPLAY.bus.send(0x28, b"")  # screen off
    board.DISPLAY.bus.send(0x10, b"")  # screen controller asleep
    # No wake alarm: the motion sensor and buttons aren't on pins that can wake it
    alarm.exit_and_deep_sleep_until_alarms()


def main():
    with open("/settings.json") as handle:
        settings = core.parse_settings(json.load(handle))

    screen = Screen(board.DISPLAY, settings["modes"])
    sensor = find_sensor(board.I2C())
    keys = keypad.ShiftRegisterKeys(
        clock=board.BUTTON_CLOCK, data=board.BUTTON_OUT, latch=board.BUTTON_LATCH,
        key_count=8, value_when_pressed=True)
    battery = analogio.AnalogIn(board.A6)
    leds = Leds(settings["led_brightness"])
    volume = load_volume(settings["volume"])
    sound = Sound(volume.level)

    time.sleep(0.2)  # let the key scanner see a button held at power-on
    poses = None if pressed(keys, BUTTON_START) else load_calibration()
    if poses is None:
        poses = calibrate(sensor, screen, keys, settings["brightness"])

    tracker = core.PoseTracker(int(settings["settle_seconds"] * 1000))
    timer = core.PomodoroTimer(settings["modes"])
    load_paused(timer)
    rotation = core.ROTATIONS.get(timer.edge, 0)
    alarms_left = 0
    started_at = -SWEEP_MS
    awake_at = battery_at = usb_at = now_ms()
    low_battery = False
    a_down_at = None  # when A was pressed, until it counts as a tap or a hold
    volume_until = None  # when to close the volume page
    asleep = False  # left alone with no timer running: screen and LEDs off

    while True:
        now = now_ms()
        pose = tracker.update(poses.get(core.direction(sensor.acceleration)), now)
        event = timer.on_pose(pose, now) if pose else None
        event = event or timer.tick(now)
        buttons, volume_action = [], None
        for button, down in key_events(keys):
            if down:
                buttons.append(button)
            if button == BUTTON_A and not asleep:
                if down:
                    a_down_at = now
                elif a_down_at is not None:
                    a_down_at, volume_action = None, volume.tap
        if a_down_at is not None and now - a_down_at >= HOLD_MS:
            a_down_at, volume_action = None, volume.toggle_mute
        # While asleep, a button only wakes the screen, so a paused time is safe
        if BUTTON_START in buttons and not asleep:  # stays on the home screen until it is turned to another position
            event = timer.cancel()
        rotation = core.ROTATIONS.get(pose, rotation)

        if tracker.moving or event or buttons or alarms_left or sound.playing:
            awake_at = now
        asleep = (timer.state != core.RUNNING
                  and now - awake_at > settings["screen_off_after_seconds"] * 1000)
        if tracker.moving:
            alarms_left = 0  # picking it up silences the alarm
        if event:
            print(event, timer.edge)
            volume_until = now if volume_until else None  # make way for the timer
        if event == "start":
            started_at = now
        if event in ("start", "resume"):
            sound.play(timer.mode["sound"])
        elif event in ("pause", "stop"):
            sound.play(event + ".wav")
        elif event == "done":
            alarms_left = settings["alarm_repeats"]
        if timer.state != core.DONE:
            alarms_left = 0
        sound.update()
        if volume_action:
            volume_action()
            sound.set_level(volume.level)
            volume_until = now + VOLUME_MS
            if not sound.playing or sound.name == "volume.wav":  # don't cut off a chime
                sound.play("volume.wav")
        if volume_until is not None and now >= volume_until:
            volume_until = None
            save_volume(volume)  # once per change, to spare the memory
        if alarms_left and not sound.playing:
            alarms_left -= 1
            sound.play("done.wav")

        if now >= battery_at:
            limit = RECOVERED_VOLTS if low_battery else LOW_VOLTS
            low_battery = NO_BATTERY_VOLTS < battery_volts(battery) < limit
            battery_at = now + 30000

        mode = timer.mode
        if volume_until is not None:
            screen.volume(0 if timer.state == core.IDLE else rotation, volume.step, volume.muted)
        elif timer.state == core.IDLE:
            screen.home()
        elif timer.state == core.DONE:
            screen.done(rotation, mode)
        if timer.state == core.IDLE:
            leds.show(0, 0)
        elif timer.state == core.DONE:
            breath = abs(now % 2000 - 1000) // 50 / 20
            leds.show(mix(0, mode["color"], breath), 0 if asleep else LED_COUNT)
        else:
            fraction = timer.fraction_left(now)
            paused = timer.state == core.PAUSED
            leds.show(mode["color"], 0 if asleep else 1 if paused
                      else min(LED_COUNT, int(fraction * LED_COUNT) + 1))
            if now - started_at < SWEEP_MS:
                fraction *= 1 - (1 - (now - started_at) / SWEEP_MS) ** 3
            if volume_until is None:
                screen.timer(rotation, mode, core.format_time(timer.remaining_ms(now)),
                             fraction, paused)

        # Connected to a computer it can't truly sleep, and doesn't need to
        usb = supervisor.runtime.usb_connected
        if usb:
            usb_at = now
        if (timer.state != core.RUNNING
                and now - max(awake_at, usb_at) > settings["deep_sleep_after_seconds"] * 1000):
            deep_sleep(timer, sensor, leds, sound)

        # The charger's own status isn't wired to the processor, so this means
        # "connected to a computer"; a plain wall charger can't be detected.
        screen.battery(usb, low_battery, now)
        screen.mute_symbol(volume.muted)

        if asleep or (tracker.settled == core.FLAT_DOWN and not tracker.moving):
            screen.fade_to(0)
        elif timer.state != core.DONE and now - awake_at > settings["dim_after_seconds"] * 1000:
            screen.fade_to(min(settings["dim_brightness"], settings["brightness"]))
        else:
            screen.fade_to(settings["brightness"])
        time.sleep(0.03)


main()
