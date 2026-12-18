# Watch the handoff

[中文录像说明](videos.zh-CN.md) · [Overview](../README.md) · [Study design](study.md) · [Scoring](study.md#scoring)

Follow one question through the first three comparisons. Where is the gripper when the teacher or the learned policy takes control?

The original MP4s show the desk camera on the left and the wrist camera on the right at 20 frames per second. Each trace includes the last observation. The GIFs sample the desk camera at real speed. Time zero is the start of each recording.

<a name="training"></a>
## Two successful demonstrations

![Above, the teacher starts as soon as the gripper misses on the left and at the alert on the right. Below, only the right policy recovers in a separate test.](../media/comparison.gif)

The top row shows two versions of **training start 0**. At frame zero the fingers have already closed without touching the bowl. A scripted teacher starts immediately on the left. On the right the old policy moves for 13 steps, then the teacher takes over. Only the teacher’s commands enter the training targets.

The bottom row shows the separate test `event-012`. Both policies take over at **0.65 s**. A training panel holds its final frame once marked **END**. The comparison stops at the end of the shorter test clip.

| Training start 0 | Teacher starts | First two-finger grip | Original | Trace |
| --- | ---: | ---: | --- | --- |
| A · Immediate | 0.00 s | 1.35 s | [4.95 s](../media/teacher_early.mp4) | [99 frames](../data/traces/teacher_early.csv) |
| B · At alert | 0.65 s | 2.60 s | [6.20 s](../media/teacher_after.mp4) | [124 frames](../data/traces/teacher_after.csv) |

[Training inputs and action targets](../data/README.md#training-examples) · `python3 -m ego2rollout --example teacher`

<a name="timing"></a>
## Can the same policy recover if it takes over sooner?

![Policy A recovers from a missed grasp when given control at the start. With the same weights it fails when the old controller moves first.](../media/timing.gif)

**Both panels use the same trained A model.** On the left, A controls the arm from the first frame and grips the bowl at 1.30 s. On the right, an old policy moves the empty gripper away before handing over to A at 0.65 s. The starting miss, `repair-00`, is identical. The arm state at takeover differs.

| Model taking control immediately | First goal observation | Original | Trace |
| --- | ---: | --- | --- |
| A · Fit 1 | 4.10 s | [5.15 s](../media/direct_early.mp4) | [103 frames](../data/traces/direct_early.csv) |
| B · Fit 1 | 5.25 s | [6.30 s](../media/direct_after.mp4) | [126 frames](../data/traces/direct_after.csv) |

The timing GIF pairs the **first row above** with the **first row below**. The other immediate recording shows B succeeding from the same miss. [All direct tests](../data/direct.csv) · `python3 -m ego2rollout --example direct`

<a name="miss"></a>
## What happens when both policies wait for the same alert?

![From identical histories up to the alert, only B returns, grasps the bowl and places it on the stove.](../media/miss.gif)

At **0.65 s**, both tools are 18.36 cm from the bowl in the horizontal plane. At **1.15 s**, A is 25.16 cm away and B is 9.90 cm away. B makes two-finger contact at **2.55 s**, lifts the bowl more than 4 cm at **3.20 s**, and first reaches the goal at **5.30 s**. A never grasps with both fingers.

| Test `event-012` | Original | Trace |
| --- | --- | --- |
| A · Taught immediately | [15.05 s](../media/miss_early.mp4) | [301 frames](../data/traces/miss_early.csv) |
| B · Taught at the alert | [6.35 s](../media/miss_after.mp4) | [127 frames](../data/traces/miss_after.csv) |

[Horizontal distances by frame](../data/miss_distance.csv) · `python3 -m ego2rollout --example miss`

<a name="slip"></a>
## Can the robot recover after dropping the bowl?

![The original and replacement policies face the same slip. Only the replacement recovers.](../media/slip.gif)

The robot starts without an injected miss. The last two-finger contact before the slip is at **2.50 s**. The alert arrives at **2.85 s**, seven control steps later. Only the right arm switches policies. It grasps the bowl again at **6.55 s** and reaches the stove at **8.10 s**. In the 576-attempt analysis, eight alerts came after a lift. The replacement saved two of these.

| Test `cold-251` | Original | Trace |
| --- | --- | --- |
| Original policy continues | [15.05 s](../media/slip_original.mp4) | [301 frames](../data/traces/slip_original.csv) |
| B takes over at the alert | [9.15 s](../media/slip_after.mp4) | [183 frames](../data/traces/slip_after.csv) |

[Full-task analysis](study.md#full-task) · `python3 -m ego2rollout --example slip`

<a name="placement"></a>
## Why does only one placement count?

![Both SmolVLA runs place the bowl. On the left the bottle moves beyond the allowed limit.](../media/placement.gif)

Watch the black bottle. At **2.10 s** its displacement on the left crosses 10 mm. It reaches **38.586 mm**, compared with at most **1.705 mm** on the right. Both arms place the bowl. These are two training runs of **the same SmolVLA condition**, with different random seeds. Both clips start at takeover.

| Test `repair-02` | Original | Trace |
| --- | --- | --- |
| Training run 1 | [4.80 s](../media/placement_fit1.mp4) | [96 frames](../data/traces/placement_fit1.csv) |
| Training run 3 | [4.30 s](../media/placement_fit3.mp4) | [86 frames](../data/traces/placement_fit3.csv) |

[All SmolVLA trials](../data/smolvla.csv) · `python3 -m ego2rollout --example placement`

Run the commands above from the repository root. These recordings illustrate individual outcomes. The [trial tables](../data/README.md) include successes, failures and the attempts without an alert.
