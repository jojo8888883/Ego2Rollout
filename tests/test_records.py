import unittest

from ego2rollout.replay import DATA, evaluate, examples, read_trace
from ego2rollout.study import rows, smolvla, summarize


class RecordedPairsTest(unittest.TestCase):
    def test_missed_grasp(self):
        pair = examples("miss")
        early, after = pair["miss_early"], pair["miss_after"]
        self.assertEqual(early["alert"], after["alert"])
        self.assertEqual((after["alert"], after["contact"], after["lift"], after["goal"]),
                         (13, 51, 64, 106))
        self.assertFalse(early["passed"])
        self.assertTrue(after["passed"])

    def test_slip(self):
        pair = examples("slip")
        old, new = pair["slip_original"], pair["slip_after"]
        self.assertEqual(old["alert"], new["alert"])
        self.assertEqual(new["alert"] - new["last_grasp_before_alert"], 7)
        self.assertEqual((new["contact"], new["lift"], new["goal"]), (131, 145, 162))
        self.assertFalse(old["passed"])
        self.assertTrue(new["passed"])

    def test_settled_bowl_is_insufficient(self):
        pair = examples("placement")
        a, b = pair["placement_fit1"], pair["placement_fit3"]
        self.assertTrue(a["complete"] and b["complete"])
        self.assertEqual((a["drift_mm"], b["drift_mm"]), (38.586, 1.705))
        self.assertFalse(a["passed"])
        self.assertTrue(b["passed"])

    def test_threshold_precedes_rounding(self):
        f = read_trace("miss_after")
        f[30]["neighbour_mm"] = 10
        self.assertTrue(evaluate(f)["passed"])
        f[30]["neighbour_mm"] = 10.00001
        self.assertFalse(evaluate(f)["passed"])

    def test_release_and_stove_contact_required_through_last_five(self):
        f = read_trace("miss_after")
        f[-5]["stove"] = 0
        self.assertFalse(evaluate(f)["complete"])

    def test_incomplete_pair_raises(self):
        with self.assertRaises(ValueError):
            smolvla(rows(DATA / "smolvla.csv")[:-1])


class StudyTest(unittest.TestCase):
    def test_all_published_comparisons(self):
        data = summarize()
        g = data["first_grasp"]
        self.assertEqual([g[k] for k in ("starts", "baseline", "cue", "fixed_rim", "feasible")],
                         [25, 17, 22, 23, 23])
        self.assertEqual(data["teaching"], dict(starts=50, early=49, after=41, paired=41))
        self.assertEqual(data["detector_checks"], 936)
        a, b = data["screen"], data["ordinary"]
        self.assertEqual((a["attempts"], a["scripted_alerts"], a["alerts"], a["alarmed_starts"]),
                         (360, 76, 77, 13))
        self.assertEqual(a["recovered"], dict(early=0, after=74))
        self.assertEqual((b["attempts"], b["policies"], b["starts"], b["layouts"]), (576, 16, 36, 12))
        self.assertEqual((b["original"], b["alerts"], b["unchanged"]), (542, 15, 561))
        self.assertEqual(b["combined"], dict(early=542, after=549))
        self.assertEqual(sum(b["silent_failures"].values()), 19)
        self.assertEqual(b["prior_lift"], dict(alerts=8, recovered=2))
        self.assertEqual(data["swap"], dict(early_open=3, early_after_grip=0, after_early_grip=73))
        self.assertEqual(data["smolvla"]["alarm"]["early"], [0, 0, 0])
        self.assertEqual(data["smolvla"]["alarm"]["after"], [11, 11, 10])
        self.assertEqual(data["smolvla"]["cold"]["early"], [9, 11, 10])
        self.assertEqual(data["smolvla"]["cold"]["after"], [12, 12, 11])
