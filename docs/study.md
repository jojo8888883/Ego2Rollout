# How the bowl study worked

[中文实验设计](study.zh-CN.md) · [Overview](../README.md) · [Recordings](videos.md) · [Data and code](../data/README.md)

The task is “put the bowl on the stove” from [LIBERO-Goal](https://github.com/Lifelong-Robot-Learning/LIBERO). We used custom starting conditions, training mixtures, interventions and stricter completion checks. The results describe this simulation study only.

[Training](#training) · [Tests](#tests) · [Positions](#positions) · [Gripper control](#gripper) · [Full task](#full-task) · [SmolVLA](#smolvla) · [Human video](#human-video) · [Scoring](#scoring)

<a name="training"></a>
## 1. Two ways to demonstrate a recovery

We deliberately created a physical miss in simulation. A scripted movement closed the fingers above the rim and lifted the empty gripper a short distance. For all 41 retained pairs, the fingers were about 1.84 mm apart and neither finger had touched the bowl. The recording clock starts here.

- **A · Immediate (`early`).** A controller with access to simulated object poses demonstrated a recovery from this position.
- **B · At alert (`after`).** The old learned policy kept moving until an alert. The same controller then demonstrated a recovery from the resulting position.

Both conditions used the same 50 starting setups. A generated 49 valid demonstrations and B generated 41. We kept the 41 starts where both succeeded and combined each set with the same 48 [public LIBERO demonstrations](https://huggingface.co/datasets/lerobot/libero). This selection excludes the eight starts on which only A succeeded and the one on which neither did. The previous policy’s 13 commands in B were excluded from the training targets.

For the compact policy we matched initial weights, public samples, training seeds, update count and number of supplemental draws. The two sets of teacher actions contained 4,026 and 4,442 steps respectively. The arm pose, remaining time, observed images and number of distinct frames changed together.

The compact policy took two 24 × 24 grayscale views and the arm state, then predicted ten seven-dimensional commands. Each update drew 32 public and 32 generated examples. Each of the three paired fits ran for 1,200 updates. The recovery data came from a program. No human regrasp footage entered this comparison.

[Original demonstrations](videos.md#training) · [50 training pairs](../data/teaching.csv) · [41 retained starts](../data/teaching_states.csv) · [Target construction](../ego2rollout/lessons.py)

<a name="tests"></a>
## 2. When did the compact policy take over?

The two direct tests were specified before evaluation. Each used 12 starts and three paired training runs. With a normal start both groups passed **36/36**. When given control just after an induced miss, A passed **32/36** and B **34/36**. Four pairs changed from failure to success and two changed in the opposite direction.

### When the rule triggers

At 20 Hz, a hand-written rule checks the last gripper command and the measured finger positions. It monitors only the first positive closure. From closing steps 12 through 40, two consecutive readings at or below 2.8 mm trigger an alert. Reopening ends that first closure. The detector cannot see object poses, contacts, task scores or future observations.

The switch interrupts a block of ten actions immediately. In [the paired test](videos.md#miss), the old policy requested actions at steps 0 and 10. At step 13 the switch discarded the remaining seven commands and queried the recovery policy. In both arms of the comparison, execution histories matched up to that alert.

We screened 360 compact-policy attempts, half from deliberately offset starts. The 77 alerts came from 13 distinct starts, with 76 alerts in the offset group. At those alerts A passed 0/77 and B passed 74/77 under the recovery checks below.

### Revisit the same starting miss

A retrospective match isolates 72 of the 77 alerts. We can link them to the 12 original misses, three fits and two choices of previous policy. Each previous policy acted for 13 steps. The initial miss and recovery weights match across rows for a given start and fit. The state at takeover changes.

| Who acts before recovery? | A | B |
| --- | ---: | ---: |
| No previous policy, direct control | 32/36 | 34/36 |
| Previous policy trained with repeated public examples (`repeat`) | 0/36 | 36/36 |
| Previous policy trained with ordinary examples (`ordinary`) | 0/36 | 35/36 |

The first row reuses the direct test. The next two rows are subsets of the 77 alerts. The other five alerts came after two-finger contact. A passed 0/5 and B passed 3/5. Adding these rows to the full 77 would double-count observations.

[Same model at two handoff times](videos.md#timing) · [Direct tests](../data/direct.csv) · [Original attempts](../data/attempts.csv) · [Handoffs](../data/handoffs.csv)

<a name="positions"></a>
## 3. What changed in 0.65 seconds?

Across the 41 paired training starts, the median change in the tool’s 3D position relative to the bowl was **124.7 mm**. This is the displacement between the two teaching starts. The figure asks a different question. For each of the 72 matched test alerts, how close was the nearest demonstration in each group?

![Top-down tool positions relative to the bowl. A starts close to the rim. B overlaps the test alerts more closely.](../media/handoffs.svg)

Both panels show the same alerts as crosses. Circles mark teacher starts. Points can overlap. The plot shows X and Y, while the distances below it include height. For each alert we took the shortest Euclidean distance to any of the 41 teacher starts, then the median over alerts. This gave **90.4 mm for A and 12.7 mm for B**. The comparison ignores orientation, velocity and appearance.

In the next half-second, A moved closer horizontally in 0/72 cases and B in 64/72. B also succeeded in **all eight cases where it initially moved farther away**. A shorter distance at half a second would be an unreliable success criterion.

These measurements are exploratory. The 72 alerts all occurred on the same side of the bowl at the first possible step. An open test would move the bowl to the other side and compare the policy with a fixed wrist motion on new layouts.

[Teacher positions](../data/teaching_states.csv) · [Alert positions and motion](../data/alert_states.csv) · [Frame-by-frame example](../data/miss_distance.csv)

<a name="gripper"></a>
## 4. Would simply opening the gripper suffice?

For each alert we changed only the gripper component of the first ten commands. The arm retained its own six motion components, then resumed its own observation-driven control. These are recorded intervention runs.

| Recipient policy | First 0.5 s of gripper commands | Recoveries |
| --- | --- | ---: |
| A | Own | 0/77 |
| A | Always open | 3/77 |
| A | Borrowed from B | 0/77 |
| B | Borrowed from A | 73/77 |
| B | Own | 74/77 |

Forcing an immediate opening explained little of the gap. These checks leave the effects of later gripper commands, wrist motion and visual feedback entangled.

[Switch and command replacement](../ego2rollout/control.py) · [Matched handoffs](../data/handoffs.csv) · [231 intervention outcomes](../data/gripper_swap.csv)

<a name="full-task"></a>
## 5. How much does recovery change the complete task?

A separate retrospective analysis covered 16 compact policies × 36 starts on 12 layouts. No scripted miss was inserted. Among 576 attempts, 542 passed initially. All 15 alerts were on failures. Of the remaining 19 failures, ten failed the final placement or release checks, six disturbed neighbouring objects, two missed the grasp and one failed during transport.

For each alert, the original policy ran to the trigger and the replacement acted from there. We kept all 561 non-alert outcomes. Thirteen alerts used the matching training seed. For the two alerts from a shared public starting policy, all three replacement fits agreed within each condition. Each alert therefore counts once.

| Response | Rescued among 15 alerts | Combined passes |
| --- | ---: | ---: |
| Original outcomes | — | 542/576 |
| A | 0/15 | 542/576 |
| B | 7/15 | 549/576 |

The observed change was 7/576, about 1.22 percentage points. This is a reconstruction from earlier attempts and matched continuations. The 576 attempts share starts and policies. Treating them as 576 independent scenes would overstate the evidence.

[Original attempts](../data/attempts.csv) · [Continuation records](../data/handoffs.csv)

<a name="smolvla"></a>
## 6. Does the pattern appear with SmolVLA?

We fine-tuned [LeRobot’s SmolVLA LIBERO checkpoint](https://huggingface.co/lerobot/smolvla_libero) on the same A and B example sets, with three matched training runs of 1,200 updates per condition. Each fit used twelve common alarm states and twelve separate starts from reset. The alarm states came from a fixed previous policy after an induced miss and 13 additional controls. SmolVLA took over after that history.

| Starting condition | A by fit | B by fit | Total, A → B |
| --- | --- | --- | --- |
| At the alert | 0, 0, 0 | 11, 11, 10 | 0/36 → 32/36 |
| From reset | 9, 11, 10 | 12, 12, 11 | 30/36 → 35/36 |

The twelve alert states were reused from the compact-policy comparison. This tests a second model family on familiar cases. It does not establish transfer to unseen failures. The pretrained checkpoint had already seen LIBERO. The two model families were evaluated on different mixes of starts, so their fractions cannot rank them against each other.

[SmolVLA trials](../data/smolvla.csv) · [Two placements with different scores](videos.md#placement)

<a name="human-video"></a>
## 7. Where did the human video enter?

This was a separate first-grasp study. The hand measurement chose which program to run. It did not teach the recovery policies.

We marked the first approach in three bowl-stacking clips from the training split of [Apple EgoDex](https://github.com/apple-aiml-research/ml-egodex). For each frame we took the vertical midpoint of the right thumb and index fingertips. We measured the drop from the highest three-frame median to the median of the last three frames. The task in the videos differs from moving a single bowl to a stove.

| Measured drop | Closest programmed descent | First approach | Assigned starts |
| ---: | ---: | --- | ---: |
| 51.825 mm | 52 mm | Inward | 9 |
| 55.924 mm | 52 mm | Inward | 8 |
| 70.292 mm | 78 mm | Rim | 8 |

The three available programs had nominal descents of 78, 52 and 29 mm. The cue selected a whole program. The program could change lateral position as well as vertical travel and used simulated object poses to compute actions. Only the initial choice came from the cue.

On 25 training starts, the original seeded choice produced 17 qualifying trajectories. The cue changed six failures into passes and one pass into a failure, giving 22. A follow-up check evaluated every remaining choice at each start. The rim worked on 23, the inward grasp on 21 and the outward grasp on 3. All three failed on the same two starts. That leaves no room in this set to beat the best fixed program by choosing among those three.

[Selector](../ego2rollout/control.py) · [All 25 starts](../data/first_grasp.csv)

<a name="scoring"></a>
## What counts as a pass?

The robot must lift the bowl over 4 cm with both fingers in contact. In the last five observations the task goal must hold, the bowl must touch the stove and the fingers must be clear. None of the other three tracked objects may move more than 10 mm from its starting point at any time. The two non-target drawers must also stay within their 20 mm opening limit. For recovery, a two-finger lift must occur after the handoff.

The simulator supplies these measurements to the evaluator. The learned recovery policy receives camera views and robot state. The examples show the effect of teaching at different states within a narrow development setting. Independent generalization, a benefit specific to human recovery demonstrations and physical robot performance remain open.
