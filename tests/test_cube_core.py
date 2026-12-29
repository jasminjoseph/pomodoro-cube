import copy
import json
import sys
import unittest
from pathlib import Path

FIRMWARE = Path(__file__).resolve().parent.parent / "firmware"
sys.path.insert(0, str(FIRMWARE))
import cube_core as core

RAW = json.loads((FIRMWARE / "settings.json").read_text())
MIN = 60000


class VolumeTest(unittest.TestCase):
    def test_taps_cycle_and_mute_remembers(self):
        volume = core.Volume(0.5)
        seen = []
        for _ in range(5):
            seen.append(volume.level)
            volume.tap()
        self.assertEqual(seen, [0.5, 1.0, 0.1, 0.25, 0.5])
        volume.toggle_mute()
        self.assertEqual(volume.level, 0)
        volume.tap()
        self.assertEqual(volume.level, 1.0, "back to the step before muting")

    def test_save_and_restore(self):
        for muted in (False, True):
            volume, copy_ = core.Volume(0.1), core.Volume(0.5)
            volume.muted = muted
            copy_.restore(volume.save())
            self.assertEqual((copy_.step, copy_.muted), (0, muted))
        volume = core.Volume(0.5)
        volume.restore(0xFF)
        self.assertEqual(volume.level, 0.5, "ignores nonsense")

    def test_starting_volume(self):
        self.assertEqual(core.Volume(0.3).level, 0.25)
        self.assertEqual(core.Volume(0).level, 0)


class OrientationTest(unittest.TestCase):
    def test_direction(self):
        self.assertEqual(core.direction((9.8, 0, 0)), 0)
        self.assertEqual(core.direction((0, -9.8, 0)), 3)
        self.assertEqual(core.direction((0.5, 1, 9.6)), 4)
        self.assertIsNone(core.direction((6.9, 6.9, 0)), "45 degree tilt")
        self.assertIsNone(core.direction((0, 0, 20)), "being shaken")

    def test_pose_map_covers_all_six(self):
        poses = core.build_pose_map(3, 0, 4)
        self.assertEqual(set(poses), set(range(6)))
        self.assertEqual(poses[2], "long_b")
        self.assertEqual(poses[1], "short_b")
        self.assertEqual(poses[5], core.FLAT_DOWN)

    def test_pose_map_rejects_bad_calibration(self):
        for bad in ((0, 1, 4), (0, 0, 4), (0, 2, 255)):
            with self.assertRaises(ValueError):
                core.build_pose_map(*bad)

    def test_tracker_needs_a_steady_hold(self):
        t = core.PoseTracker(1000)
        self.assertIsNone(t.update("long_a", 0))
        self.assertIsNone(t.update(None, 500))
        self.assertIsNone(t.update("long_a", 600))
        self.assertIsNone(t.update("long_a", 1500))
        self.assertEqual(t.update("long_a", 1600), "long_a")
        self.assertIsNone(t.update("long_a", 5000), "reported once only")
        self.assertFalse(t.moving)
        t.update(None, 5100)
        self.assertTrue(t.moving)


class TimerTest(unittest.TestCase):
    def setUp(self):
        self.t = core.PomodoroTimer(core.parse_settings(RAW)["modes"])

    def test_pause_and_resume(self):
        self.assertEqual(self.t.on_pose("long_a", 0), "start")
        self.assertEqual(self.t.on_pose(core.FLAT_UP, 5 * MIN), "pause")
        self.assertEqual(self.t.remaining_ms(60 * MIN), 20 * MIN)
        self.assertEqual(self.t.on_pose("long_a", 60 * MIN), "resume")
        self.assertIsNone(self.t.tick(80 * MIN - 1))
        self.assertEqual(self.t.tick(80 * MIN), "done")
        self.assertIsNone(self.t.tick(81 * MIN))

    def test_other_edge_starts_new_timer(self):
        self.t.on_pose("long_a", 0)
        self.t.on_pose(core.FLAT_UP, MIN)
        self.assertEqual(self.t.on_pose("short_a", 2 * MIN), "start")
        self.assertEqual(self.t.remaining_ms(2 * MIN), 5 * MIN)

    def test_face_down_resets(self):
        self.t.on_pose("long_a", 0)
        self.assertEqual(self.t.on_pose(core.FLAT_DOWN, MIN), "stop")
        self.assertIsNone(self.t.on_pose(core.FLAT_DOWN, MIN))
        self.assertEqual(self.t.on_pose("long_a", 2 * MIN), "start")
        self.assertEqual(self.t.remaining_ms(2 * MIN), 25 * MIN)

    def test_done_then_flat_allows_same_mode_again(self):
        self.t.on_pose("short_a", 0)
        self.t.tick(5 * MIN)
        self.assertIsNone(self.t.on_pose(core.FLAT_UP, 6 * MIN))
        self.assertEqual(self.t.state, core.IDLE)
        self.assertEqual(self.t.on_pose("short_a", 7 * MIN), "start")

    def test_save_and_restore(self):
        self.assertIsNone(self.t.save())
        self.t.on_pose("long_a", 0)
        self.t.on_pose(core.FLAT_UP, 10 * MIN)
        data = self.t.save()
        fresh = core.PomodoroTimer(self.t.modes)
        fresh.restore(data)
        self.assertEqual((fresh.state, fresh.edge), (core.PAUSED, "long_a"))
        self.assertEqual(fresh.on_pose("long_a", 0), "resume")
        self.assertEqual(fresh.remaining_ms(0), 15 * MIN)
        for bad in (bytes((9,)) + data[1:], data[:1] + bytes(4), data[:1] + b"\xff" * 4):
            other = core.PomodoroTimer(self.t.modes)
            other.restore(bad)
            self.assertEqual(other.state, core.IDLE)

    def test_format(self):
        self.assertEqual(core.format_time(25 * MIN), "25:00")
        self.assertEqual(core.format_time(1), "0:01")
        self.assertEqual(core.format_time(0), "0:00")


class SettingsTest(unittest.TestCase):
    def test_labels_and_optional_second_color(self):
        raw = copy.deepcopy(RAW)
        raw["modes"]["long_a"]["minutes"] = 0.2
        del raw["modes"]["long_a"]["color2"]
        modes = core.parse_settings(raw)["modes"]
        self.assertEqual(modes["long_a"]["label"], "12s")
        self.assertEqual(modes["short_a"]["label"], "5")
        self.assertEqual(modes["long_a"]["color2"], modes["long_a"]["color"])

    def test_bad_values_are_named(self):
        for path, value in ((("volume",), 3), (("modes", "long_a", "minutes"), 0),
                            (("modes", "short_b", "color"), "red")):
            raw = copy.deepcopy(RAW)
            target = raw
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.assertRaisesRegex(ValueError, path[-1]):
                core.parse_settings(raw)


if __name__ == "__main__":
    unittest.main()
