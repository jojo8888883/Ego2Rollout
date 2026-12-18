# Ego2Rollout

[简体中文](README.zh-CN.md) · [Videos](docs/videos.md) · [Study design](docs/study.md) · [Data and code](data/README.md)

## If the teacher succeeds more often, does the robot learn to recover better?

A robot reaches for a bowl, closes its fingers on air and starts to move away. When should a demonstration of recovery begin?

In this [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO) simulation, the same scripted teacher succeeded **49 out of 50** times when it intervened immediately after a miss, and **41 out of 50** times when it took over at an alert. Yet the second set of demonstrations produced the better recovery policy when the robot had already moved away.

![Top row, the same controller demonstrates two successful recoveries, starting immediately on the left and at the alert on the right. Bottom row, both learned policies take over at the alert. Only the right arm returns for the bowl.](media/comparison.gif)

*Top row — training example. Bottom row — a separate test. At 0.65 s, look at how far the empty gripper has travelled. [Watch the original recordings](docs/videos.md) or [inspect the distance at each frame](data/miss_distance.csv).*

## What each policy learned

Both groups started from the same missed grasps. **A** saw a demonstration while the gripper was still near the bowl. **B** saw one after the previous policy had continued for 13 control steps (0.65 s). Across the [41 paired starts](data/teaching_states.csv), the median change in tool position relative to the bowl was **12.47 cm**.

We kept the 41 starts where both demonstrations succeeded and added the same 48 public demonstrations to each set. In the new recordings, only the teacher’s actions served as training targets. At test time, a rule using the gripper command and finger positions triggered the switch. The learned policy then controlled the arm using two cameras and robot state.

## Where the difference appears

The robot must lift the bowl, put it on the stove, let go and leave nearby objects within 1 cm of their starting positions. The columns describe **training**. Within each row, A and B take control at the same point.

| Test condition | A · Taught immediately | B · Taught at the alert |
| --- | ---: | ---: |
| Compact policy · normal start | 36/36 | 36/36 |
| Compact policy · just after the miss | 32/36 | 34/36 |
| Compact policy · at the alert | 0/77 | **74/77** |
| SmolVLA · normal start | 30/36 | 35/36 |
| SmolVLA · at the alert | 0/36 | **32/36** |

Each row with 36 tests uses 12 starting states and three training runs per condition. The 77 alerts came from 13 starts across 360 attempts. Of those alerts, 76 came from deliberately offset starts. SmolVLA reused 12 of the alert states. [See the matched starts and scoring rules](docs/study.md).

**How much did this help over a full task?** In a separate retrospective analysis of 576 attempts without an induced miss, the rule flagged 15 of 34 failures. B recovered 7. Keeping the other 561 outcomes unchanged, success rose from **542/576 to 549/576** (+1.22 percentage points). [Watch a bowl slip and get picked up again](docs/videos.md#slip).

## Research insights and limitations

- **What made the harder demonstrations useful?** Their [starting positions](docs/study.md#positions) were closer to those encountered at the alert. The arm’s motion and the amount of training footage also changed. The comparison cannot isolate the effect of waiting 0.65 s.
- **Could A recover at all?** Yes. [Watch the same policy on the same miss](docs/videos.md#timing). It succeeds when given control immediately and fails when the previous policy first carries the empty gripper away.
- **Did B learn to adapt?** Forcing A to open its fingers rescued just 3/77. A familiar wrist motion could still explain much of B’s advantage. The next test would put the bowl on the opposite side of the gripper and check whether the correction reverses.

Ego2Rollout began with a question about learning from first-person video. In a [separate grasp-selection test](docs/study.md#human-video), using human hand motion succeeded 22/25 times, compared with 23/25 for always grasping the rim. The recovery demonstrations above came from a simulation program. The contribution of human recovery examples, transfer to new failure types and physical robot performance remain open.

## Check the results

Python 3.9+ is enough to recompute the tables and replay the alert rule on 936 recorded attempts.

```sh
git clone https://github.com/jojo8888883/Ego2Rollout.git
cd Ego2Rollout
python3 -m ego2rollout
python3 -m ego2rollout --example miss
python3 -m unittest discover -s tests
```

[Controller](ego2rollout/control.py) · [Scoring](ego2rollout/study.py) · [Training examples](data/README.md#training-examples) · [Compact policy](ego2rollout/policy.py)

This development release includes selected simulation recordings, data and analysis code. The full training system, checkpoints and original human footage are outside its scope.
