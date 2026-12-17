"""Reconstruct the recorded compact-policy sampling plans without any model."""
import hashlib
import json

import numpy as np

from .control import CHUNK
from .replay import DATA
from .study import LESSONS, rows


def schedule(public, generated, seed):
    """Match public slots and sample the same generated starts at shared quantiles."""
    if not public or not generated or min(public + generated) < CHUNK:
        raise ValueError("Need public and supplemental clips with ten or more actions")
    rng = np.random.default_rng(seed)
    # Preserve the original random-number consumption order across both lessons.
    episode = rng.integers(0, len(public), (1200, 64), dtype=np.int64)
    extra = rng.random((1200, 32))
    time = rng.random((1200, 64))
    episode[:, 32:] = len(public) + (extra * len(generated)).astype(np.int64)
    n_windows = np.asarray(public + generated)[episode] - CHUNK + 1
    offset = (time * n_windows).astype(np.int64)
    return episode, offset


def fingerprint(episode, offset):
    h = hashlib.sha256()
    for a in (episode, offset):
        h.update(a.astype("<i8").tobytes())
    return h.hexdigest()


def verify(root=DATA):
    data = json.loads((root / "sampling.json").read_text())
    public = data["public_lengths"]
    matched = [x for x in rows(root / "teaching.csv") if x["early_valid"] == x["after_valid"] == "1"]
    lengths = {k: [int(x[k+"_actions"]) for x in matched] for k in LESSONS}
    verified = 0
    for seed, expected in data["expected_sha256"].items():
        plans = {}
        for k in LESSONS:
            plans[k] = schedule(public, lengths[k], int(seed))
            if fingerprint(*plans[k]) != expected[k]:
                raise ValueError(f"Sampling mismatch for {seed} / {k}")
            verified += 1
        np.testing.assert_array_equal(plans["early"][0], plans["after"][0])
        np.testing.assert_array_equal(plans["early"][1][:, :32], plans["after"][1][:, :32])
    return verified


if __name__ == "__main__":
    print(f"Matched {verify()} recorded schedules, each with 1,200 batches of 64 targets.")
