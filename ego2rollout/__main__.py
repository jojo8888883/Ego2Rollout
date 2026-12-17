"""Run with python -m ego2rollout from the repository root."""
import argparse
import json

from .control import HZ
from .replay import EXAMPLES, examples
from .study import summarize


def report(d):
    g, p = d["first_grasp"], d["teaching"]
    a, b = d["screen"], d["ordinary"]
    print("Ego2Rollout  |  Recorded simulation trials")
    print(f"First grasp on {g['starts']} starts: seeded {g['baseline']}, "
          f"human cue {g['cue']}, fixed rim {g['fixed_rim']}, any candidate {g['feasible']}.")
    print(f"Matched training starts: {p['paired']}/{p['starts']} "
          f"(early valid {p['early']}, after valid {p['after']}).")
    print(f"Finger detector: all {d['detector_checks']} logs agree with the recorded decisions.")
    print(f"\nTriggered comparison: {a['alerts']} alerts in {a['attempts']} attempts, "
          f"{a['scripted_alerts']} from deliberately offset starts.")
    print(f"Recoveries: early {a['recovered']['early']}/{a['alerts']}, "
          f"after {a['recovered']['after']}/{a['alerts']} across {a['alarmed_starts']} starts.")
    print(f"\nFull runs: {b['attempts']} original attempts across {b['starts']} starts.")
    print(f"{b['attempts'] - b['original']} original failures, {b['alerts']} alerts, "
          f"{sum(b['silent_failures'].values())} silent failures, "
          f"{b['recovered']['after']} recovered.")
    print(f"Original {b['original']}/{b['attempts']} -> with handoff "
          f"{b['combined']['after']}/{b['attempts']} ({b['unchanged']} unchanged records).")
    swap = d["swap"]
    print(f"\nFirst 0.5 s at the {a['alerts']} comparison alerts: "
          f"forced opening {swap['early_open']}, "
          f"early + after grip {swap['early_after_grip']}, "
          f"after + early grip {swap['after_early_grip']}.")
    for mode, title in (("alarm", "from alarm"), ("cold", "from reset")):
        v = d["smolvla"][mode]
        print(f"\nSmolVLA {title}: early {sum(v['early'])}/{v['trials']}, "
              f"after {sum(v['after'])}/{v['trials']} "
              f"({v['starts']} starts x {len(v['after'])} fits).")


def timeline(data):
    print("Time from clip start, at 20 Hz. Contact and lift are counted from handoff.")
    for name, values in data.items():
        print(f"\n{name}")
        for field, label in (
            ("last_grasp_before_alert", "last two-finger contact before alert"),
            ("alert", "aperture alert"),
            ("contact", "two-finger contact"),
            ("lift", "two-finger lift above 4 cm"),
            ("goal", "first goal observation"),
        ):
            step = values[field]
            if step is not None:
                print(f"  {step/HZ:5.2f} s  {label}")
        print(f"  Maximum neighbour movement: {values['drift_mm']:.3f} mm")
        print(f"  Placement complete: {values['complete']}   Strict pass: {values['passed']}")


def main():
    cli = argparse.ArgumentParser(description="Check the recorded bowl experiments offline.")
    cli.add_argument("--example", choices=EXAMPLES, help="recompute a pair of video timelines")
    cli.add_argument("--json", action="store_true", help="print machine-readable output")
    args = cli.parse_args()
    results = examples(args.example) if args.example else summarize()
    if args.json:
        print(json.dumps(results, indent=2))
    elif args.example:
        timeline(results)
    else:
        report(results)


if __name__ == "__main__":
    main()
