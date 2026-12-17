# How the bowl study worked

[Overview](../README.md) · [中文说明](../README.zh-CN.md) · [Recordings](videos.md) · [Data and code](../data/README.md)

The task is “put the bowl on the stove” from [LIBERO-Goal](https://github.com/Lifelong-Robot-Learning/LIBERO). We used custom starting conditions, training mixtures, interventions and stricter completion checks. The results describe this simulation study only.

## 1. Does a hand movement help choose a grasp?

We marked the first approach in three bowl-stacking clips from the training split of [Apple EgoDex](https://github.com/apple-aiml-research/ml-egodex). For each frame we took the vertical midpoint of the right thumb and index fingertips. We measured the drop from the highest three-frame median to the median of the last three frames. The task in the videos differs from moving a single bowl to a stove.

| Measured drop | Closest programmed descent | First approach | Assigned starts |
| ---: | ---: | --- | ---: |
| 51.825 mm | 52 mm | Inward | 9 |
| 55.924 mm | 52 mm | Inward | 8 |
| 70.292 mm | 78 mm | Rim | 8 |

The three available programs had nominal descents of 78, 52 and 29 mm. The cue selected a whole program. The program could change lateral position as well as vertical travel and used simulated object poses to compute actions. Only the initial choice came from the cue.

On 25 training starts, the original seeded choice produced 17 qualifying trajectories. The cue changed six failures into passes and one pass into a failure, giving 22. A follow-up check evaluated every remaining choice at each start. The rim worked on 23, the inward grasp on 21 and the outward grasp on 3. All three failed on the same two starts. That leaves no room in this set to beat the best fixed program by choosing among those three.

[Selector](../ego2rollout/control.py) · [All 25 starts](../data/first_grasp.csv)

## 2. What state should a recovery demonstration begin in?

For a separate training comparison, we deliberately moved the gripper off target. Each of 50 simulated starts produced an early and a delayed teaching attempt.

- In the **early** condition, a scripted teacher could correct the offset immediately, using object poses from the simulator.
- In the **delayed** condition, the old policy acted first. When the fingers closed too narrowly, the same teacher took over from the resulting state.

Only teacher commands were used as training targets. The early teacher generated 49 valid examples and the delayed teacher generated 41. Both learners used the same 41 jointly successful starts and the same 48 [public LIBERO demonstrations](https://huggingface.co/datasets/lerobot/libero). For the compact policy we matched the initial weights, public samples, training seeds, update count and number of supplemental draws. The teacher suffixes contained 4,026 and 4,442 actions respectively. Where the correction started, what the learner saw, and the number of distinct training frames all differed.

The compact policy took two 24 × 24 grayscale views and the arm state, then predicted ten seven-dimensional commands. Each update drew 32 public and 32 generated examples. Each of the three paired fits ran for 1,200 updates. The recovery data came from a program. No human regrasp footage entered this comparison.

[Training pairs](../data/teaching.csv) · [Target construction](../ego2rollout/lessons.py)

## 3. Who decides when to switch?

At 20 Hz, a hand-written rule checks the last gripper command and the measured finger positions. It monitors only the first positive closure. From closing steps 12 through 40, two consecutive readings at or below 2.8 mm trigger an alert. Reopening ends that first closure. The detector cannot see object poses, contacts, task scores or future observations.

The switch interrupts a block of ten actions immediately. In the [first video](videos.md), the old policy requested actions at steps 0 and 10. At step 13 the switch discarded the remaining seven commands and queried the recovery policy. In both arms of the comparison, execution histories matched up to that alert.

We screened 360 compact-policy attempts, half from deliberately offset starts. The 77 alerts came from 13 distinct starts, with 76 alerts in the offset group. At those alerts the early learner completed 0 of 77 and the delayed learner completed 74 of 77 under the recovery checks below.

### Would simply opening the gripper suffice?

For each alert we changed only the gripper component of the first ten commands. The arm retained its own six motion components, then resumed its own observation-driven control. These are recorded intervention runs.

| Recipient policy | First 0.5 s of gripper commands | Recoveries |
| --- | --- | ---: |
| Early | Own | 0/77 |
| Early | Always open | 3/77 |
| Early | Borrowed from delayed | 0/77 |
| Delayed | Borrowed from early | 73/77 |
| Delayed | Own | 74/77 |

Forcing an immediate opening explained little of the gap. These checks leave the effects of later gripper commands, wrist motion and visual feedback entangled.

[Switch and command replacement](../ego2rollout/control.py) · [Matched handoffs](../data/handoffs.csv) · [231 intervention outcomes](../data/gripper_swap.csv)

## 4. How much does recovery change the complete task?

A separate retrospective analysis covered 16 compact policies × 36 starts on 12 layouts. No scripted miss was inserted. Among 576 attempts, 542 passed initially. All 15 alerts were on failures. Of the remaining 19 failures, ten failed the final placement or release checks, six disturbed neighbouring objects, two missed the grasp and one failed during transport.

For each alert, the original policy ran to the trigger and the replacement acted from there. We kept all 561 non-alert outcomes. Thirteen alerts used the matching training seed. For the two alerts from a shared public starting policy, all three replacement fits agreed within each condition. Each alert therefore counts once.

| Response | Rescued among 15 alerts | Combined passes |
| --- | ---: | ---: |
| Original outcomes | — | 542/576 |
| Early learner | 0/15 | 542/576 |
| Delayed learner | 7/15 | 549/576 |

The observed change was 7/576, about 1.2 percentage points. This is a reconstruction from earlier attempts and matched continuations. The 576 attempts share starts and policies. Treating them as 576 independent scenes would overstate the evidence.

[Original attempts](../data/attempts.csv) · [Continuation records](../data/handoffs.csv)

## 5. Does the pattern appear with a second policy?

We fine-tuned [LeRobot’s SmolVLA LIBERO checkpoint](https://huggingface.co/lerobot/smolvla_libero) on the same early and delayed example sets, with three matched training runs of 1,200 updates per condition. Each fit used twelve common alarm states and twelve separate starts from reset. The alarm states came from a fixed previous policy after a scripted offset and 13 additional controls. SmolVLA took over after that history.

| Starting condition | Early, by fit | Delayed, by fit | Total, early → delayed |
| --- | --- | --- | --- |
| At the alert | 0, 0, 0 | 11, 11, 10 | 0/36 → 32/36 |
| From reset | 9, 11, 10 | 12, 12, 11 | 30/36 → 35/36 |

The two model families used different starting populations. Their success fractions cannot rank them against one another.

[SmolVLA trials](../data/smolvla.csv) · [Two successful placements with different scores](videos.md)

## What counts as a pass?

The robot must lift the bowl over 4 cm with both fingers in contact. In the last five observations the task goal must hold, the bowl must touch the stove and the fingers must be clear. None of the other three tracked objects may move more than 10 mm from its starting point at any time. The two non-target drawers must also stay within their opening limit. For recovery, a two-finger lift must occur after the handoff.

The simulator supplies these measurements to the evaluator. The learned recovery policy receives camera views and robot state. The examples show the effect of teaching at different states within a narrow development setting. Independent generalization, a benefit specific to human recovery demonstrations and physical robot performance remain open.
