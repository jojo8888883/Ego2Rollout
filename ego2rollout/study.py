"""Rebuild the development comparisons from per-attempt records."""
import csv
import gzip
from collections import Counter, defaultdict
from itertools import groupby

from .control import FirstPinch, grasp_choices
from .replay import DATA

LESSONS = ("early", "after")


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def first_grasp(records):
    wins = Counter()
    layouts = set()
    for r in records:
        baseline, guided = grasp_choices(int(r["slot"]), float(r["descent_mm"]))
        require(r["baseline"] == baseline, "Seeded approach changed")
        a, b = int(r[baseline]), int(r[guided])
        layouts.add(r["layout"])
        wins.update(baseline=a, cue=b, fixed_rim=int(r["rim"]),
                    feasible=max(int(r[c]) for c in ("rim", "inward", "outward")),
                    gained=int(b > a), lost=int(b < a))
    return dict(wins, starts=len(records), layouts=len(layouts))


def match_teaching(records):
    slots = [int(r["slot"]) for r in records]
    require(len(set(slots)) == len(slots), "Duplicate teaching start")
    valid = {}
    for k in LESSONS:
        valid[k] = {
            int(r["slot"]) for r in records
            if r[k+"_valid"] == "1" and int(r[k+"_actions"]) >= 10
        }
    return dict(starts=len(records), early=len(valid["early"]), after=len(valid["after"]),
                paired=len(valid["early"] & valid["after"]))


def replay_alarms(path):
    """Run the detector on every control step, independent of recorded outcomes."""
    found = {}
    with gzip.open(path, "rt", encoding="ascii", newline="") as f:
        for trial, stream in groupby(csv.DictReader(f), lambda r: r["trial"]):
            require(trial not in found, "Non-contiguous trial in sensor log")
            sensor = FirstPinch()
            # At step 0 the detector has no previous command and ignores the joints.
            sensor.update(None, 0.0, 0.0)
            found[trial] = None
            for t, x in enumerate(stream, start=1):
                require(t == int(x["step"]), f"Sensor data gap in {trial}")
                event = sensor.update(int(x["previous_close"]),
                                      float(x["finger_a_m"]), float(x["finger_b_m"]))
                if event:
                    found[trial] = event.step
    return found


def clean(row):
    return all(row[field] == "1" for field in ("complete", "quiet", "drawers_ok"))


def pair_handoffs(records, attempts, alarms):
    """Match the same starting actor and trigger. Repeated fits are not new trials."""
    matched = defaultdict(dict)
    for r in records:
        trial, lesson, fit = r["trial"], r["lesson"], int(r["fit"])
        require(lesson in LESSONS and trial in alarms, f"Unknown continuation {trial}")
        trigger = int(r["alarm_step"])
        require(trigger == alarms[trial], f"Wrong takeover step in {trial}")
        k = lesson, fit
        require(k not in matched[trial], f"Duplicate continuation {trial}, {k}")
        if r["lift_step"]:
            require(r["contact_step"] and trigger <= int(r["contact_step"]) <= int(r["lift_step"]),
                    f"Lift without post-alarm contact in {trial}")
        matched[trial][k] = bool(r["lift_step"]) and clean(r)

    require(set(matched) == {t for t, step in alarms.items() if step is not None},
            "Every alarm must have matched continuations")
    outcomes = {}
    for trial, scores in matched.items():
        policy = attempts[trial]["policy"]
        fits = (1, 2, 3) if policy == "public" else (int(policy.split("-")[-1]),)
        require(set(scores) == {(k, i) for k in LESSONS for i in fits},
                f"Missing or mismatched fit in {trial}")
        outcomes[trial] = {}
        for k in LESSONS:
            results = {scores[k, i] for i in fits}
            # The two public-policy alerts have no matching fine-tuning seed.
            # In these records the three replacement fits agree on each outcome.
            require(len(results) == 1, f"Report the separate fit outcomes for {trial}")
            outcomes[trial][k] = results.pop()
    return outcomes


def cohort(prefix, attempts, outcomes):
    selected = {t: a for t, a in attempts.items() if t.startswith(prefix + "-")}
    alerts = set(selected) & set(outcomes)
    unchanged = set(selected) - alerts
    passed = {t for t, r in selected.items() if r["result"] == "success"}
    silent_failures = Counter(selected[t]["result"] for t in unchanged - passed)
    continued = {k: sum(outcomes[t][k] for t in alerts) for k in LESSONS}
    return {
        "attempts": len(selected),
        "starts": len({r["start"] for r in selected.values()}),
        "layouts": len({r["layout"] for r in selected.values()}),
        "policies": len({r["policy"] for r in selected.values()}),
        "original": len(passed),
        "alerts": len(alerts),
        "alarmed_starts": len({selected[t]["start"] for t in alerts}),
        "scripted_alerts": sum(int(selected[t]["scripted"]) for t in alerts),
        "alerts_on_success": len(alerts & passed),
        "unchanged": len(unchanged),
        "silent_failures": dict(sorted(silent_failures.items())),
        "recovered": continued,
        "prior_lift": {
            "alerts": sum(selected[t]["pre_alert"] == "lift" for t in alerts),
            "recovered": sum(outcomes[t]["after"] for t in alerts if selected[t]["pre_alert"] == "lift"),
        },
        "combined": {k: len(unchanged & passed) + v for k, v in continued.items()},
    }


def smolvla(records):
    scores = defaultdict(dict)
    for r in records:
        key = r["condition"], r["start"], int(r["fit"])
        require(r["lesson"] not in scores[key], f"Duplicate SmolVLA record {key}")
        scores[key][r["lesson"]] = clean(r) and r["lifted"] == "1"
    require(all(set(s) == set(LESSONS) for s in scores.values()), "Unpaired SmolVLA records")
    report = {}
    for condition in ("alarm", "cold"):
        paired = {(s, i): v for (c, s, i), v in scores.items() if c == condition}
        starts = {s for s, _ in paired}
        fits = (1, 2, 3)
        require(starts and set(paired) == {(s, i) for s in starts for i in fits},
                "Incomplete SmolVLA fits")
        report[condition] = dict(starts=len(starts), trials=len(paired))
        for k in LESSONS:
            report[condition][k] = [sum(paired[s, i][k] for s in starts) for i in fits]
    return report


def swaps(records, triggered):
    """Score actual continuations after changing only the first ten finger commands."""
    results = defaultdict(dict)
    for r in records:
        intervention, trial = r["intervention"], r["trial"]
        require(trial not in results[intervention], "Duplicate intervention")
        results[intervention][trial] = clean(r) and r["lifted"] == "1"
    require(set(results) == {"early_open", "early_after_grip", "after_early_grip"},
            "Missing intervention type")
    require(all(set(values) == triggered for values in results.values()),
            "Every intervention must cover the same alerts")
    return {name: sum(scores.values()) for name, scores in results.items()}


def summarize(root=DATA):
    raw = rows(root / "attempts.csv")
    attempts = {x["trial"]: x for x in raw}
    alarms = replay_alarms(root / "gripper.csv.gz")
    require(len(attempts) == len(raw) and set(attempts) == set(alarms), "Attempt inventory mismatch")
    for t, a in attempts.items():
        recorded = int(a["alarm_step"]) if a["alarm_step"] else None
        require(alarms[t] == recorded, f"Detector disagrees with recorded alarm in {t}")
    outcomes = pair_handoffs(rows(root / "handoffs.csv"), attempts, alarms)
    return {
        "first_grasp": first_grasp(rows(root / "first_grasp.csv")),
        "teaching": match_teaching(rows(root / "teaching.csv")),
        "detector_checks": len(alarms),
        "screen": cohort("event", attempts, outcomes),
        "ordinary": cohort("cold", attempts, outcomes),
        "swap": swaps(rows(root / "gripper_swap.csv"),
                      {t for t in outcomes if t.startswith("event-")}),
        "smolvla": smolvla(rows(root / "smolvla.csv")),
    }
