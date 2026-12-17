import json
import math
import unittest

from ego2rollout.control import FirstPinch, Handoff, descent_mm, grasp_choices, replace_grip
from ego2rollout.replay import DATA, read_trace


class CueTest(unittest.TestCase):
    def test_highest_median_rejects_a_single_spike(self):
        self.assertAlmostEqual(descent_mm([1, 12, 1, .95, .95, .95]), 50)
        self.assertEqual(grasp_choices(0, 51.825), ("rim", "inward"))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            descent_mm([.2, .1])
        with self.assertRaises(ValueError):
            grasp_choices(1, math.nan)


class PinchTest(unittest.TestCase):
    def setUp(self):
        self.sensor = FirstPinch()
        self.sensor.update(None, 0, 0)

    def sample(self, width, grip=1):
        return self.sensor.update(grip, width / 1000, 0)

    def test_first_possible_trigger_and_no_second_alert(self):
        for _ in range(12):
            self.assertIsNone(self.sample(2.8))
        self.assertEqual(self.sample(2.8).step, 13)
        for _ in range(20):
            self.assertIsNone(self.sample(0))

    def test_wide_sample_resets_narrow_counter(self):
        for _ in range(12):
            self.sample(2)
        self.assertIsNone(self.sample(2.801))
        self.assertIsNone(self.sample(1))
        self.assertEqual(self.sample(1).step, 15)

    def test_opening_first_is_allowed_but_reopening_ends_monitoring(self):
        for _ in range(10):
            self.sample(30, -1)
        self.sample(3)
        self.sample(1, -1)
        for _ in range(50):
            self.assertIsNone(self.sample(1))

    def test_timeout(self):
        for _ in range(39):
            self.sample(5)
        self.assertIsNone(self.sample(1))
        self.assertIsNone(self.sample(1))

    def test_command_required(self):
        with self.assertRaises(ValueError):
            self.sensor.update(None, .01, .01)


class RecordedCommandsTest(unittest.TestCase):
    def setUp(self):
        self.cmd = json.loads((DATA / "miss_commands.json").read_text())

    def test_trigger_cancels_the_unfinished_block(self):
        # The archived initial policy issued blocks at 0 and 10. The next
        # seven commands from its second block must be discarded at step 13.
        for lesson in ("early", "after"):
            requests = []

            def original(_, state):
                start = len(requests) * 10
                requests.append("original")
                return self.cmd["initial"][start:start+10]

            def recovery(_, state):
                requests.append("recovery")
                return self.cmd[lesson]

            router = Handoff(original, recovery)
            trace = read_trace("miss_" + lesson)
            sent = []
            for frame in trace[:23]:
                joints = [frame["finger_a_m"], frame["finger_b_m"]]
                sent.append(list(router.act(None, [0] * 6 + joints)))
            self.assertEqual(requests, ["original", "original", "recovery"])
            self.assertEqual(router.alert.step, 13)
            self.assertEqual(sent, self.cmd["initial"][:13] + self.cmd[lesson])
            self.assertEqual([int(row[-1] > 0) for row in sent],
                             [r["previous_close"] for r in trace[1:24]])

    def test_two_grip_interventions_leave_arm_unchanged(self):
        old, new = self.cmd["early"], self.cmd["after"]
        for donor in (None, new):
            mixed = replace_grip(old, donor)
            self.assertEqual([list(m[:6]) for m in mixed], [x[:6] for x in old])
            expected = [-1] * 10 if donor is None else [x[6] for x in new]
            self.assertEqual([m[-1] for m in mixed], expected)
