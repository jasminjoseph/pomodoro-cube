"""Runs the real code.py on a fake PyBadge through scripted turns."""
import json
import unittest

from simulator import (A, FACE_DOWN, FIRMWARE, FLAT, HOLD_A, LONG_A, SHORT_A, SHORT_B, START,
                       Simulator)


def lit(shot):
    return sum(1 for p in shot[2] if p)


def corner(shot):
    """Colours in the top right corner, where the battery symbol goes."""
    width, _, pixels = shot
    return [pixels[y * width + x] for y in range(20) for x in range(width - 32, width)]


def reds(shot):
    return sum(1 for p in corner(shot) if p >> 16 > 200 and p >> 8 & 255 < 120)


def greens(shot):
    return sum(1 for p in corner(shot) if p >> 8 & 255 > 180 and p >> 16 < 100)


class CodeTest(unittest.TestCase):
    def test_first_boot_calibrates_then_runs(self):
        sim = Simulator([(1, LONG_A, None), (1, LONG_A, A), (1, SHORT_A, A), (1, FLAT, A),
                         (3, FLAT, None), (3, SHORT_A, None)], nvm=bytes(16))
        log = sim.run()
        self.assertEqual(bytes(sim.nvm[:6]), b"PC1" + bytes((2, 0, 4)))
        self.assertEqual(log[-1], "start short_a")
        self.assertEqual(sim.shots[-1][:2], (128, 160))

    def test_start_button_recalibrates(self):
        sim = Simulator([(1, LONG_A, START), (1, SHORT_B, A), (1, LONG_A, A), (1, FLAT, A)])
        sim.run()
        self.assertEqual(bytes(sim.nvm[3:6]), bytes((1, 2, 4)))

    def test_finds_sensor_at_either_address(self):
        for address in (0x18, 0x19):
            with self.subTest(address=hex(address)):
                sim = Simulator([(3, LONG_A, None)])
                sim.sensor_address = address
                self.assertEqual(sim.run(), ["start long_a"])

    def test_full_session(self):
        sim = Simulator([(300, LONG_A, None), (60, FLAT, None), (1210, LONG_A, None),
                         (3, FLAT, None), (3, SHORT_A, None), (3, FACE_DOWN, None)])
        self.assertEqual(sim.run(), [
            "start long_a", "pause long_a", "resume long_a", "done long_a",
            "start short_a", "stop None"])
        self.assertIn(0.15, sim.brightness, "dims while running")
        self.assertEqual(sim.brightness[-1], 0, "screen off face down")
        self.assertEqual(sim.opened.count("/sounds/done.wav"), 5)
        self.assertTrue(all(lit(shot) > 500 for shot in sim.shots))

    def test_start_button_cancels_to_home(self):
        sim = Simulator([(3, FLAT, None), (10, LONG_A, None), (30, LONG_A, START),
                         (3, FLAT, None), (3, LONG_A, None), (3, FLAT, None), (3, FLAT, START)])
        self.assertEqual(sim.run(), [
            "start long_a", "stop None", "start long_a", "pause long_a", "stop None"])
        home = sim.shots[0]
        self.assertNotEqual(sim.shots[1], home)
        self.assertEqual(sim.shots[2], home, "still home 30 s later on the same edge")
        self.assertEqual(sim.shots[-1], home)

    def test_start_button_silences_alarm(self):
        sim = Simulator([(1502, LONG_A, None), (30, LONG_A, START)])
        self.assertEqual(sim.run(), ["start long_a", "done long_a", "stop None"])
        self.assertEqual(sim.opened.count("/sounds/done.wav"), 1)

    def test_paused_screen_turns_off_then_resumes(self):
        sim = Simulator([(60, LONG_A, None), (110, FLAT, None)])
        sim.run()
        self.assertEqual(sim.brightness[-1], 0.15, "only dimmed before 2 minutes")
        sim = Simulator([(60, LONG_A, None), (600, FLAT, None), (3, LONG_A, None)])
        self.assertEqual(sim.run(), ["start long_a", "pause long_a", "resume long_a"])
        self.assertIn(0, sim.brightness[len(sim.brightness) // 2:])
        self.assertGreater(sim.brightness[-1], 0.5, "awake after being picked up")

    def test_button_wakes_paused_screen_without_cancelling(self):
        sim = Simulator([(60, LONG_A, None), (300, FLAT, None), (3, FLAT, START)])
        self.assertEqual(sim.run(), ["start long_a", "pause long_a"])
        self.assertGreater(sim.brightness[-1], 0.5)
        sim = Simulator([(60, LONG_A, None), (300, FLAT, None), (3, FLAT, START), (3, FLAT, START)])
        self.assertEqual(sim.run(), ["start long_a", "pause long_a", "stop None"])

    def test_home_screen_turns_off_then_wakes(self):
        for wake in ((3, FLAT, START), (3, LONG_A, None)):
            with self.subTest(wake=wake):
                asleep = Simulator([(130, FLAT, None)])
                asleep.run()
                self.assertEqual(asleep.brightness[-1], 0)
                sim = Simulator([(130, FLAT, None), wake])
                self.assertEqual(sim.run(), ["start long_a"] if wake[1] == LONG_A else [])
                self.assertGreater(sim.brightness[-1], 0.5)

    def test_finished_screen_turns_off_after_the_chimes(self):
        finished = (25 * 60 + 2, LONG_A, None)  # chimes last about 5 s
        for seconds, expected in ((115, 0.8), (135, 0)):
            sim = Simulator([finished, (seconds, LONG_A, None)])
            self.assertEqual(sim.run(), ["start long_a", "done long_a"])
            self.assertEqual(sim.brightness[-1], expected)
            self.assertEqual(sim.opened.count("/sounds/done.wav"), 5)
        for wake in ((3, LONG_A, START), (3, FLAT, None)):
            sim = Simulator([finished, (135, LONG_A, None), wake])
            self.assertEqual(sim.run(), ["start long_a", "done long_a"])
            self.assertGreater(sim.brightness[-1], 0.5)

    def sleepy(self, script, **kw):
        """Run with deep sleep after 5 minutes instead of an hour."""
        raw = json.loads((FIRMWARE / "settings.json").read_text())
        raw["deep_sleep_after_seconds"] = 300
        sim = Simulator(script, settings=json.dumps(raw), **kw)
        return sim, sim.run()

    def test_deep_sleep_keeps_a_paused_timer(self):
        sim, log = self.sleepy([(61, LONG_A, None), (400, FLAT, None)])
        self.assertTrue(sim.slept)
        self.assertEqual(log, ["start long_a", "pause long_a", "deep sleep"])
        saved = bytes(sim.nvm)
        self.assertEqual(saved[:6], Simulator([(1, FLAT, None)]).nvm[:6], "keeps the setup")

        woken, log = self.sleepy([(3, FLAT, None), (3, LONG_A, None)], nvm=saved)
        self.assertEqual(log, ["resume long_a"])
        self.assertGreater(lit(woken.shots[0]), 500)
        self.assertEqual(woken.nvm[6], 0, "restored only once")
        _, log = self.sleepy([(3, SHORT_A, None)], nvm=saved)
        self.assertEqual(log, ["start short_a"])

    def test_deep_sleep_from_home_and_finished(self):
        for script in ([(400, FLAT, None)], [(400, FACE_DOWN, None)],
                       [(25 * 60 + 2, LONG_A, None), (400, LONG_A, None)]):
            sim, log = self.sleepy(script)
            self.assertTrue(sim.slept)
            self.assertNotEqual(sim.nvm[6], ord("P"))

    def test_no_deep_sleep_when_running_touched_or_on_usb(self):
        for script, usb in (([(1000, LONG_A, None)], False), ([(1000, FLAT, None)], True),
                            ([(200, FLAT, None), (200, FLAT, A), (200, FLAT, A)], False)):
            sim, _ = self.sleepy(script, usb=usb)
            self.assertFalse(sim.slept)

    def test_running_timer_never_turns_off(self):
        sim = Simulator([(600, LONG_A, None)])
        sim.run()
        self.assertEqual(sim.brightness[-1], 0.15)

    def test_redraws_about_once_a_second(self):
        sim = Simulator([(60, LONG_A, None)])
        sim.run()
        self.assertLess(sim.display.refreshes, 110)  # includes the start sweep

    def test_ring_shrinks(self):
        sim = Simulator([(120, LONG_A, None), (1080, LONG_A, None)])
        sim.run()
        bright = [sum(1 for p in s[2] if (p >> 16) > 200) for s in sim.shots]
        self.assertGreater(bright[0], bright[1] * 1.5)

    def test_low_battery_blinks_in_every_position(self):
        for pose in (FLAT, LONG_A, SHORT_A, SHORT_B):
            with self.subTest(pose=pose):
                sim = Simulator([(3, pose, None)] + [(0.7, pose, None)] * 6, battery=34000)
                sim.run()
                seen = [reds(shot) for shot in sim.shots]
                self.assertEqual(min(seen), 0)
                self.assertGreater(max(seen), 30)

    def test_charging_symbol_is_steady_and_replaces_the_warning(self):
        for pose in (FLAT, LONG_A, SHORT_A):
            with self.subTest(pose=pose):
                sim = Simulator([(3, pose, None)] + [(0.7, pose, None)] * 4,
                                battery=34000, usb=True)
                sim.run()
                self.assertGreater(min(greens(shot) for shot in sim.shots), 80)
                self.assertEqual(max(reds(shot) for shot in sim.shots), 0)

    def test_no_symbol_on_a_good_battery(self):
        sim = Simulator([(3, FLAT, None), (3, LONG_A, None)])
        sim.run()
        self.assertFalse(any(any(corner(shot)) for shot in sim.shots))

    def test_tapping_a_changes_volume_then_returns(self):
        sim = Simulator([(3, FLAT, None), (1, FLAT, A), (4, FLAT, None)])
        self.assertEqual(sim.run(), [])
        home, page, after = sim.shots
        self.assertNotEqual(page, home)
        self.assertEqual(after, home)
        self.assertEqual(sim.voice.level, 1.0)
        self.assertEqual(sim.opened.count("/sounds/volume.wav"), 1)
        again = Simulator([(3, FLAT, None)], nvm=bytes(sim.nvm))
        again.run()
        self.assertEqual(again.voice.level, 1.0, "remembered after switching off")
        self.assertEqual(sim.nvm[:12], Simulator([(1, FLAT, None)]).nvm[:12])

    def test_volume_page_does_not_disturb_the_timer(self):
        for pose in (LONG_A, SHORT_A):
            with self.subTest(pose=pose):
                plain = Simulator([(10, pose, None), (1, pose, None), (9, pose, None)])
                sim = Simulator([(10, pose, None), (1, pose, A), (9, pose, None)])
                self.assertEqual(sim.run(), plain.run())
                self.assertNotEqual(sim.shots[1], plain.shots[1])
                self.assertEqual(sim.shots[2], plain.shots[2])
                self.assertGreater(sim.brightness[-1], 0.5)

    def test_holding_a_mutes_and_tapping_brings_sound_back(self):
        sim = Simulator([(3, FLAT, None), (5, FLAT, HOLD_A), (1502, LONG_A, None)])
        self.assertEqual(sim.run(), ["start long_a", "done long_a"])
        self.assertEqual((sim.voice.level, sim.amplifier.value), (0, False))
        width, _, pixels = sim.shots[1]
        self.assertTrue(any(pixels[y * width + x] for y in range(18) for x in range(30)),
                        "muted symbol in the corner")
        sim = Simulator([(3, FLAT, None), (5, FLAT, HOLD_A), (5, FLAT, A)])
        sim.run()
        self.assertEqual(sim.voice.level, 0.5)
        self.assertEqual(sim.shots[2], sim.shots[0])

    def test_muting_silences_a_ringing_alarm(self):
        sim = Simulator([(1502, LONG_A, None), (1.5, LONG_A, HOLD_A)])
        sim.run()
        self.assertFalse(sim.amplifier.value)
        self.assertNotIn("/sounds/volume.wav", sim.opened)

    def test_a_on_a_dark_screen_only_wakes_it(self):
        sim = Simulator([(130, FLAT, None), (3, FLAT, A)])
        sim.run()
        self.assertGreater(sim.brightness[-1], 0.5)
        self.assertEqual(sim.voice.level, 0.5)

    def test_turning_closes_the_volume_page(self):
        sim = Simulator([(3, FLAT, None), (0.2, FLAT, A), (1.5, LONG_A, None)])
        plain = Simulator([(3, FLAT, None), (0.2, FLAT, None), (1.5, LONG_A, None)])
        self.assertEqual(sim.run(), plain.run())
        self.assertEqual(sim.shots[2], plain.shots[2])

    def test_low_battery_and_awkward_names_draw(self):
        raw = json.loads((FIRMWARE / "settings.json").read_text())
        raw["modes"]["long_a"].update(name="A very long mode name \u00e9", minutes=99)
        sim = Simulator([(2, FLAT, None), (3, LONG_A, None)],
                        settings=json.dumps(raw), battery=33000)
        sim.run()
        self.assertEqual(len(sim.shots), 2)


if __name__ == "__main__":
    unittest.main()
