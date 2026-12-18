"""Recompute the finger alarm and physical outcome from a recorded trial."""
import csv
from pathlib import Path

from .control import FirstPinch

DATA = Path(__file__).resolve().parents[1] / "data"

EXAMPLES = {
    "teacher": ("teacher_early", "teacher_after"),
    "direct": ("direct_early", "direct_after"),
    "miss": ("miss_early", "miss_after"),
    "slip": ("slip_original", "slip_after"),
    "placement": ("placement_fit1", "placement_fit3"),
}


def read_trace(name, root=DATA):
    with (root / "traces" / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return [
            {k: float(v) if v else None for k, v in row.items()}
            for row in csv.DictReader(f)
        ]


def evaluate(frames, *, monitor=True):
    """Only the detector has access to the two joints and last command at runtime.

    Contact, height and object motion below are evaluator signals. For the two
    SmolVLA clips the handoff already happened before frame zero.
    """
    if len(frames) < 5 or any(x["step"] != t for t, x in enumerate(frames)):
        raise ValueError("Expected consecutive observations starting at zero")
    alert = None
    if monitor:
        gate = FirstPinch()
        for x in frames[:-1]:  # The terminal observation issues no command.
            alert = gate.update(x["previous_close"], x["finger_a_m"], x["finger_b_m"])
            if alert:
                break

    def first(predicate, start=0):
        return next((t for t in range(start, len(frames)) if predicate(frames[t])), None)

    def grasped(x):
        return x["left"] and x["right"]

    def lifted(x):
        return grasped(x) and x["bowl_z_m"] - frames[0]["bowl_z_m"] > 0.04

    start = alert.step if alert else 0
    goal = first(lambda x: x["goal"])
    held = all(x["goal"] and x["stove"] and not (x["left"] or x["right"])
               for x in frames[-5:])
    drift = max(x["neighbour_mm"] for x in frames)
    drawers_ok = min(x["other_drawer_m"] for x in frames) >= -0.02
    up = first(lifted, start)
    complete = goal is not None and first(lifted) is not None and held
    return {
        "alert": alert.step if alert else None,
        "aperture_mm": round(alert.width_mm, 3) if alert else None,
        "last_grasp_before_alert": max(
            (t for t in range(start) if grasped(frames[t])), default=None
        ),
        "contact": first(grasped, start),
        "lift": up,
        "goal": goal,
        "complete": complete,
        "drift_mm": round(drift, 3),
        "passed": complete and up is not None and drift <= 10 and drawers_ok,
    }


def examples(scene, root=DATA):
    # Only these recordings ran the detector. In the direct tests the
    # recovery controller acts from frame zero, with no rule-based switch.
    monitored = {"teacher_after", "miss_early", "miss_after", "slip_original", "slip_after"}
    return {name: evaluate(read_trace(name, root), monitor=name in monitored)
            for name in EXAMPLES[scene]}
