"""The first-grasp selector and the switch used for recovery.

This small port keeps the original control clock. It takes no simulator object
poses, task scores or future observations. Start a fresh switch per episode.
"""
from dataclasses import dataclass
from math import isfinite
from random import Random
from statistics import median

HZ = 20
CHUNK = 10
DESCENT_MM = {"rim": 78, "inward": 52, "outward": 29}


def descent_mm(midpoint_y_m):
    """Measure one manually selected approach, with the vertical axis pointing up.

    Each input is the world Y of the thumb/index midpoint in metres. Compare
    the highest three-frame median to the median at the end of the approach.
    """
    y = tuple(midpoint_y_m)
    if len(y) < 3 or not all(map(isfinite, y)):
        raise ValueError("Expected at least three finite hand heights")
    high = max(median(y[j:j+3]) for j in range(len(y)-2))
    return round(1000 * (high - median(y[-3:])), 3)


def grasp_choices(slot, cue_mm):
    """Return (seeded first choice, nearest nominal descent), before seeing outcomes."""
    if slot < 0 or not isfinite(cue_mm) or cue_mm < 0:
        raise ValueError("Expected a nonnegative slot and finite downward travel")
    order = list(DESCENT_MM)
    Random(16408180 + slot).shuffle(order)
    return order[0], min(order, key=lambda k: abs(DESCENT_MM[k] - cue_mm))


@dataclass(frozen=True)
class Alert:
    step: int
    width_mm: float
    closing_steps: int


class FirstPinch:
    """A one-shot alarm for a very narrow *first* closure.

    Action t-1 is already out. Read the two measured finger joints at t before
    issuing action t. The aperture is a proxy for an empty grasp, not contact
    ground truth. A new opening ends the first closure permanently.
    """
    def __init__(self):
        self.step = 0
        self.closed = 0
        self.narrow = 0
        self.finished = False

    def update(self, previous_grip, finger_a_m, finger_b_m):
        """The first call has previous_grip=None. Positive commands mean close."""
        t = self.step
        if (previous_grip is None) != (t == 0):
            raise ValueError("Only step zero has no previous command")
        if not all(map(isfinite, (finger_a_m, finger_b_m))):
            raise ValueError("Non-finite finger position")
        if t and not isfinite(previous_grip):
            raise ValueError("Non-finite grip command")
        self.step += 1
        if not t or self.finished:
            return None
        if previous_grip <= 0:
            self.finished = self.closed > 0
            return None
        self.closed += 1
        if self.closed > 40:
            self.finished = True
            return None
        width = abs(float(finger_a_m) - float(finger_b_m)) * 1000
        self.narrow = self.narrow + 1 if self.closed >= 12 and width <= 2.8 else 0
        if self.narrow < 2:
            return None
        self.finished = True
        return Alert(t, width, self.closed)


class Handoff:
    """Route observations to two callables returning 10 x 7 action sequences.

    Each policy receives (views, arm_state). The switch discards any unexecuted
    commands immediately at the trigger. The caller supplies both policies.
    """
    def __init__(self, initial, recovery):
        self.initial = initial
        self.recovery = recovery
        self.detector = FirstPinch()
        self.alert = None
        self.previous_grip = None
        self.step = 0
        self.commands = ()

    def act(self, views, arm_state):
        if len(arm_state) != 8:
            raise ValueError("Expected a 6D tool pose and two finger positions")
        if self.alert is None:
            self.alert = self.detector.update(self.previous_grip, *arm_state[-2:])
        origin = self.alert.step if self.alert else 0
        index = (self.step - origin) % CHUNK
        if index == 0:
            policy = self.recovery if self.alert else self.initial
            commands = tuple(tuple(row) for row in policy(views, arm_state))
            if len(commands) != CHUNK or any(len(row) != 7 for row in commands):
                raise ValueError("Each policy must return 10 actions, each of length 7")
            if any(not -1 <= x <= 1 for row in commands for x in row):
                raise ValueError("Commands must be finite and normalized to [-1, 1]")
            self.commands = commands
        action = self.commands[index]
        self.previous_grip = action[-1]
        self.step += 1
        return action


def replace_grip(actions, donor=None):
    """Keep all six arm commands for 0.5 s. Force open or borrow finger commands."""
    if len(actions) != CHUNK or (donor is not None and len(donor) != CHUNK):
        raise ValueError("Expected one 10-command block per policy")
    result = []
    for i, action in enumerate(actions):
        if len(action) != 7 or (donor is not None and len(donor[i]) != 7):
            raise ValueError("Expected 7 values per action")
        finger = -1.0 if donor is None else donor[i][-1]
        result.append(tuple(action[:6]) + (finger,))
    return result
