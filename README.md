# Ego2Rollout

[中文说明](README.zh-CN.md) · [Video pairs](docs/videos.md) · [Study design](docs/study.md) · [Data](data/README.md)

**What helps a robot try again after it misses a grasp?**

Ego2Rollout explores how to turn first-person demonstrations into robot training data. This research preview follows one simulated task in [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO). A robot has to put a bowl on the stove without moving the objects around it.

![Two recorded runs from the same missed grasp. Only the arm on the right comes back for the bowl and places it on the stove.](media/miss.gif)

*Same miss, same alert at 0.65 s. On the right, both fingers touch the bowl at 2.55 s and lift it more than 4 cm at 3.20 s.* [Left video](media/miss_early.mp4) · [Right video](media/miss_after.mp4) · [Frame data](data/traces/miss_after.csv)

## Where the lesson starts

During training, one set of demonstrations showed a scripted controller correcting an offset immediately. In the other set, a policy first acted on its own until the gripper closed empty. The same controller then showed how to recover. We trained on the controller’s actions from the moment it took over, keeping the 41 starts where both versions worked.

At test time, a rule based on finger position triggered the switch. Each learned policy then chose its own actions from two cameras and the robot’s state.

| Where the policy took over | Taught early | Taught at the alert |
| --- | ---: | ---: |
| Compact policy, 77 alerts across 13 starts | 0/77 | **74/77** |
| SmolVLA, 12 alert states × 3 training runs | 0/36 | **32/36** |

**How much did this help from the beginning of the task?** In the first comparison, 76 of 77 alerts came from deliberately offset starts. In a separate set of 576 attempts without that intervention, 34 failed. The detector flagged 15 of those failures and the recovery policy saved 7. Counting the 561 unchanged runs, successful placements rose from **542 to 549 out of 576**. [See a slip and a disturbed bottle](docs/videos.md)

## What came from human video?

In a separate check, the distance a person’s hand travelled downward helped select one of three scripted approaches. On 25 starts, a seeded shuffle worked 17 times, human cues worked 22 times, and always choosing the rim worked **23 times**. The fixed choice already solved every start that any of the three approaches could solve.

The recovery demonstrations came from simulation. Whether people teach recovery strategies that a simple controller misses remains an open question. [Controls and limitations](docs/study.md)

## Run the checks

Python 3.9+ is enough for the report. It replays the detector on 936 logs, checks the paired trials and recomputes the counts locally.

```sh
git clone https://github.com/jojo8888883/Ego2Rollout.git
cd Ego2Rollout
python3 -m ego2rollout
python3 -m ego2rollout --example miss
python3 -m unittest discover -s tests
```

The [control code](ego2rollout/control.py) includes the grasp selector, alarm and policy switch. The [NumPy example](data/README.md#training-examples) builds aligned training samples and verifies six recorded sampling schedules. The [compact policy](ego2rollout/policy.py) maps two camera views and arm state to ten actions.

This is a development snapshot. The release covers recorded trials and selected control and data code. Training infrastructure, checkpoints and human videos are outside its scope. No physical robot was evaluated.
