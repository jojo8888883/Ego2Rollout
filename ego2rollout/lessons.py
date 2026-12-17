"""Extract teacher-only examples from the two recorded training trajectories.

Run python -m ego2rollout.lessons with NumPy installed. The main study report
does not import this module or need any third-party package.
"""
from pathlib import Path

import numpy as np

from .control import CHUNK, FirstPinch

DATA = Path(__file__).resolve().parents[1] / "data"


def aligned_examples(views, state, action, teacher):
    """Use the observation at t to supervise actions [t, t+10).

    An episode with N controls has N+1 observations. A command from the learner
    before the teacher takeover must never become a target, even at a boundary.
    """
    n = len(action)
    if action.shape != (n, 7) or state.shape != (n+1, 8) or views.shape != (n+1, 2, 24, 24):
        raise ValueError("Expected N controls and N+1 aligned observations")
    if teacher.shape != (n,) or teacher.dtype != np.bool_ or not teacher.any():
        raise ValueError("Expected one teacher mask value per control and a takeover")
    start = int(teacher.argmax())
    if not teacher[start:].all() or n - start < CHUNK:
        raise ValueError("Need a continuous teacher suffix of at least ten actions")
    if not np.isfinite(state).all() or not np.isfinite(action).all() or np.any(np.abs(action) > 1):
        raise ValueError("Invalid state or action")
    indices = np.arange(start, n - CHUNK + 1)
    return {
        "step": indices,
        "views": views[indices],
        "state": state[indices],
        "target": action[indices[:, None] + np.arange(CHUNK)],
    }


def load_pair(root=DATA):
    """Replay the takeover decision, then construct equal-format training examples."""
    result = {}
    for lesson in ("early", "after"):
        with np.load(root / f"teacher_{lesson}.npz", allow_pickle=False) as src:
            episode = dict(src)
        if lesson == "early":
            expected = 0
        else:
            gate = FirstPinch()
            for t, frame in enumerate(episode["state"][:-1]):
                last = episode["action"][t-1, -1] if t else None
                event = gate.update(last, *frame[-2:])
                if event:
                    expected = event.step
                    break
            else:
                raise ValueError("Missing alert in the delayed teaching example")
        result[lesson] = aligned_examples(**episode)
        if result[lesson]["step"][0] != expected:
            raise ValueError("Teacher mask disagrees with the handoff time")
    return result


if __name__ == "__main__":
    for name, batch in load_pair().items():
        print(f"{name:5}  first target at step {batch['step'][0]:2}  "
              f"views {batch['views'].shape}  state {batch['state'].shape}  "
              f"target {batch['target'].shape}")
