import unittest
from math import hypot

from ego2rollout.replay import DATA, evaluate, examples, read_trace
from ego2rollout.study import paired_fits, rows, smolvla, summarize, teaching_geometry


class RecordedPairsTest(unittest.TestCase):
    def test_two_successful_lessons(self):
        pair = examples("teacher")
        a, b = pair["teacher_early"], pair["teacher_after"]
        self.assertTrue(a["passed"] and b["passed"])
        self.assertEqual((a["alert"], a["contact"], a["goal"]), (None, 27, 78))
        self.assertEqual((b["alert"], b["contact"], b["goal"]), (13, 52, 103))
        # The simulator's joint coordinates and the policy observations
        # are distinct arrays in the original recording.
        slot = next(r for r in rows(DATA / "teaching_states.csv") if r["slot"] == "0")
        self.assertAlmostEqual(float(slot["initial_gap_mm"]), 1.835785, places=6)
        for lesson in pair:
            initial = read_trace(lesson)[0]
            self.assertFalse(initial["left"] or initial["right"])
            self.assertAlmostEqual(abs(initial["finger_a_m"] - initial["finger_b_m"]) * 1000,
                                   1.839007, places=6)

    def test_same_initial_miss_with_and_without_an_alarm_handoff(self):
        pair = examples("direct")
        for k in ("early", "after"):
            self.assertEqual(read_trace("direct_" + k)[0], read_trace("miss_" + k)[0])
            self.assertIsNone(pair["direct_" + k]["alert"])
            self.assertTrue(pair["direct_" + k]["passed"])
        self.assertEqual(pair["direct_early"]["goal"], 82)
        self.assertFalse(examples("miss")["miss_early"]["passed"])

    def test_miss_distances_follow_the_recorded_clock(self):
        trace = rows(DATA / "miss_distance.csv")
        self.assertEqual([int(x["step"]) for x in trace], list(range(127)))
        self.assertTrue(all(r["early_mm"] == r["after_mm"] for r in trace[:14]))
        point = next(r for r in rows(DATA / "alert_states.csv") if r["trial"] == "event-012")
        self.assertAlmostEqual(float(trace[13]["early_mm"]),
                               hypot(float(point["x_mm"]), float(point["y_mm"])), places=5)
        for k, cm in (("early", 25.16), ("after", 9.90)):
            self.assertEqual(trace[23][k+"_mm"], point[k+"_xy_10_mm"])
            self.assertEqual(round(float(point[k+"_xy_10_mm"])/10, 2), cm)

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
    def test_duplicated_or_mismatched_training_positions_are_rejected(self):
        lessons = rows(DATA / "teaching.csv")
        points = rows(DATA / "teaching_states.csv")
        with self.assertRaises(ValueError):
            teaching_geometry(lessons, points[:-1] + points[:1])
        points[0]["prior_finger_contact"] = "1"
        with self.assertRaises(ValueError):
            teaching_geometry(lessons, points)

    def test_direct_pairs_must_share_the_same_layout(self):
        direct = rows(DATA / "direct.csv")
        direct[0]["layout"] = "different"
        with self.assertRaises(ValueError):
            paired_fits(direct, ("reset", "repair"))

    def test_missing_direct_fit_is_rejected(self):
        with self.assertRaises(ValueError):
            paired_fits(rows(DATA / "direct.csv")[:-2], ("reset", "repair"))

    def test_two_distinct_position_metrics(self):
        data = summarize()
        g, p = data["geometry"], data["positions"]
        self.assertEqual((g["pairs"], g["delay_steps"]), (41, 13))
        self.assertAlmostEqual(g["median_shift_mm"], 124.715, places=3)
        self.assertEqual(p["alerts"], 72)
        self.assertAlmostEqual(p["early"]["nearest_median_mm"], 90.4, places=1)
        self.assertAlmostEqual(p["after"]["nearest_median_mm"], 12.7, places=1)
        self.assertEqual((p["early"]["closer"], p["after"]["closer"]), (0, 64))
        self.assertEqual(p["after"]["recovered_farther"], 8)

    def test_direct_tests_and_matched_alert_subsets(self):
        data = summarize()
        direct = data["direct"]
        for mode, passes in (("reset", (36, 36)), ("repair", (32, 34))):
            d = direct[mode]
            self.assertEqual((d["starts"], d["trials"]), (12, 36))
            self.assertEqual((sum(d["early"]), sum(d["after"])), passes)
        matched = data["matched_alerts"]
        self.assertEqual(matched["repeat"], dict(trials=36, early=0, after=36))
        self.assertEqual(matched["ordinary"], dict(trials=36, early=0, after=35))
        self.assertEqual(data["screen"]["alerts"] - sum(x["trials"] for x in matched.values()), 5)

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
