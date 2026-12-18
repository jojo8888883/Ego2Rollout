# Working with the records

[中文数据说明](README.zh-CN.md) · [Project](../README.md) · [Methods](../docs/study.md) · [Videos](../docs/videos.md)

Run `python3 -m ego2rollout --json` at the repository root for all counts. The command uses the Python standard library. The data here are selected measurements and outcomes from recorded simulation runs. Each file below has a different unit of observation.

| File | One row represents | Rows |
| --- | --- | ---: |
| [first_grasp.csv](first_grasp.csv) | One start with all three grasp outcomes | 25 |
| [teaching.csv](teaching.csv) | One paired training start, including rejected attempts | 50 |
| [teaching_states.csv](teaching_states.csv) | Both teacher positions for one retained start | 41 |
| [direct.csv](direct.csv) | One compact-policy test from reset or the initial miss | 144 |
| [attempts.csv](attempts.csv) | One original policy execution | 936 |
| [gripper.csv.gz](gripper.csv.gz) | One control decision after step zero | 121,215 |
| [handoffs.csv](handoffs.csv) | One continuation at a measured alert, per lesson and fit | 192 |
| [alert_states.csv](alert_states.csv) | Tool position and subsequent motion at one screening alert | 77 |
| [miss_distance.csv](miss_distance.csv) | Horizontal distances for the shared duration of the two miss clips | 127 |
| [gripper_swap.csv](gripper_swap.csv) | One executed change to the first ten finger commands | 231 |
| [smolvla.csv](smolvla.csv) | One run per starting condition, lesson and training seed | 144 |
| [traces/](traces/) | One observation per video frame, including the terminal frame | 10 files |

## Match the comparisons

- **A** is `early`, taught immediately after the initial missed grasp. **B** is `after`, taught after the old policy moves to the alert. These names describe training. The test handoff is specified separately.
- In `direct.csv`, `reset` begins normally and `repair` begins with the empty grasp. Match by `start`, `layout` and `fit`. Each condition has 12 starts × 3 training runs × 2 lessons.
- To revisit a miss at the alert, match `repair` to `event-*` in `attempts.csv` using the same start, layout and training run. Use the suffix of `repeat-1` or `ordinary-1` for the fit. Join on `trial` in `handoffs.csv`. These 72 matches are part of the 77 alerts. [See the comparison](../docs/study.md#tests).
- In `teaching_states.csv`, `initial_gap_mm` uses the simulator joint coordinates at the end of the shared prefix. The video traces use the policy’s finger observations. For slot 0 the respective gaps are 1.836 and 1.839 mm. `prior_finger_contact` indicates whether either finger touched the bowl during that prefix. The two XYZ triplets give the tool position minus the bowl position at teacher takeover, in millimetres.
- In `alert_states.csv`, XYZ has the same convention. The last two fields give horizontal tool-to-bowl distances 10 commands (0.5 s) after the alert. The [position plot](../docs/study.md#positions) uses the 72 rows linked to an alarm at step 13. `miss_distance.csv` gives the two horizontal distances at each shared frame of `event-012`.
- In the JSON report, `geometry` compares the paired teacher positions. `positions` compares each matched test alert with its nearest training start in each group. `direct` and `matched_alerts` report the task outcomes.

## Follow a single example

Find `event-012` in [attempts.csv](attempts.csv). The original actor is `repeat-1`, its start is `repair-00` and it triggers at step 13. Divide steps by 20 for seconds. The [recorded finger positions](traces/miss_after.csv) give a separation of 1.037 mm at that step. The decision uses the first closure and two consecutive narrow measurements.

The [command excerpt](miss_commands.json) contains the first two original blocks and both recovery policies’ first blocks. The [switch test](../tests/test_control.py) checks that the controller uses original actions 0–12, drops the remaining seven commands, and uses recovery actions starting at step 13. The example uses recorded commands. It does not generate new actions with a trained network.

```sh
python3 -m ego2rollout --example teacher
python3 -m ego2rollout --example direct
python3 -m ego2rollout --example miss
python3 -m ego2rollout --example slip
python3 -m ego2rollout --example placement
```

Each MP4 and its matching trace share a filename stem. The desk camera is on the left, the wrist camera on the right. The comparison GIFs sample the desk tracks at their recorded times and add the event labels. The ten videos are illustrative examples, while the trial tables include the full denominators of the reported comparisons.

## Training examples

[teacher_early.npz](teacher_early.npz) and [teacher_after.npz](teacher_after.npz) contain the same initial training setup, slot 0. To assemble action targets, run the following from the repository root in a Python environment with NumPy.

```sh
python3 -m pip install -r requirements.txt
python3 -m ego2rollout.lessons
python3 -m ego2rollout.sampling
```

| Array | Shape | Meaning |
| --- | --- | --- |
| `views` | (N+1, 2, 24, 24) | Desk and wrist images, grayscale bytes |
| `state` | (N+1, 8) | Tool position, rotation vector and two finger joints |
| `action` | (N, 7) | Normalized translation, rotation and gripper commands |
| `teacher` | (N,) | Whether the scripted teacher issued each command |

[lessons.py](../ego2rollout/lessons.py) pairs the observation at step `t` with actions `t` through `t+9`. It excludes the old actor’s commands before takeover. There are 98 and 110 teacher actions in these two recordings, giving 89 and 101 valid windows. The latter starts at step 13. The terminal observation never becomes a target.

[sampling.py](../ego2rollout/sampling.py) rebuilds the 1,200 × 64 example indices for each of six compact-policy fits. It uses the 48 lengths in [sampling.json](sampling.json) and the 41 paired suffix lengths in [teaching.csv](teaching.csv). Each stored SHA-256 digest covers the episode indices followed by window offsets, encoded as little-endian 64-bit integers in row order. The digests come from the archived training draws.

## Compact policy

The optional [PyTorch module](../ego2rollout/policy.py) includes the original arm features, two image inputs, action prediction layers and imitation loss. It has 197,350 trainable parameters. Its background buffer stores the public training set’s mean image when fitted. This release omits trained parameters. The tests use shape-only tensors for the network.

```sh
python3 -m pip install -r requirements-policy.txt
python3 -m unittest discover -s tests
```

## Pairing and score fields

- `event-*` identifies the 360 initial screening runs. `cold-*` identifies the separate 576-attempt analysis. Both sets reuse starts across policies. A `layout` can produce multiple starts.
- `scripted` flags a deliberately offset start. `pre_alert` records whether the bowl had already been lifted with both fingers, merely touched by both, or missed. An empty field means there was no alarm.
- `policy` identifies the original model. The suffix is its training run. `public` is the shared starting model. The recovery comparison matches `fit` across `early` and `after`. The two alerts from `public` each have three replacement fits. [study.py](../ego2rollout/study.py) checks their agreement and counts each original trial once.
- `previous_close` is the sign test on the preceding gripper command. The original detector reads no command at step zero. Full sensor logs omit that step and the terminal observation. The per-video traces include both.
- `complete` requires the lift, goal and final release checks. `quiet` applies the 10 mm limit to other objects. `drawers_ok` checks that neither non-target drawer opened past 20 mm. A recovery also requires a new two-finger lift after takeover. Empty contact or lift fields mean the event never happened.
- `early_open` forces the early learner’s gripper open. `early_after_grip` gives it the delayed learner’s finger commands. `after_early_grip` performs the reverse swap. Each intervention lasts ten commands. The remaining six action dimensions always come from the recipient during that block.

## Source material

The simulated task is based on [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO). The original runs used [LeRobot’s LIBERO data](https://huggingface.co/datasets/lerobot/libero) and the [SmolVLA LIBERO checkpoint](https://huggingface.co/lerobot/smolvla_libero). The three first-approach measurements were computed from [EgoDex](https://github.com/apple-aiml-research/ml-egodex). No original human recordings, third-party demonstration archives, simulator assets or model weights are bundled.
