# Three ways to read a grasp

[English overview](../README.md) · [中文说明](../README.zh-CN.md) · [Scoring rules](study.md)

The comparisons below use the desk camera at real speed. Each stops when the shorter recording ends. The full MP4s include the wrist camera on the right and preserve the original 20 frames per second. Times refer to the start of each clip.

## 1. A miss · 夹空之后怎么办？

![Matched misses. The left arm leaves the bowl where it started. The right arm returns, lifts and places it.](../media/miss.gif)

At **0.65 s** both runs reach the same narrow closure. A rule interrupts the previous action sequence. On the right, both fingers touch the bowl at **2.55 s**, the lift clears 4 cm at **3.20 s**, and the simulator first registers the goal at **5.30 s**. The left run continues to 15.05 s without a two-finger grasp.

两组测试在同一时刻换模型。区别在训练时，左边学的是一开始纠偏，右边学的是夹空以后再回来抓。

| Training condition | Full video | Measurements |
| --- | --- | --- |
| Teacher takes over early | [15.05 s](../media/miss_early.mp4) | [301 frames](../data/traces/miss_early.csv) |
| Teacher takes over at the alert | [6.35 s](../media/miss_after.mp4) | [127 frames](../data/traces/miss_after.csv) |

`event-012` · Run `python3 -m ego2rollout --example miss` from the repository root.

## 2. A slip · 碗已经滑落，还来得及吗？

![Two policies carry a bowl and drop it. The right arm picks it up again after the alert.](../media/slip.gif)

The robot starts without an injected error. The fingers last hold the bowl together at **2.50 s**. The alert arrives at **2.85 s**, seven control steps later. Only the right run switches policies. The new policy grasps the bowl at **6.55 s** and reaches the stove at **8.10 s**.

这次原模型自己把碗抓起来，又掉了。右边的模型补救成功了。在那批从头开始的测试里，有 8 次报警发生在碗被抬起之后，其中 2 次救回。

| Response | Full video | Measurements |
| --- | --- | --- |
| Original policy continues | [15.05 s](../media/slip_original.mp4) | [301 frames](../data/traces/slip_original.csv) |
| Switch at the alert | [9.15 s](../media/slip_after.mp4) | [183 frames](../data/traces/slip_after.csv) |

`cold-251` · Run `python3 -m ego2rollout --example slip`.

## 3. A placed bowl · 两边都放好了，为什么只算一次成功？

![Two SmolVLA runs. Both place the bowl. The bottle moves much further in the left run.](../media/placement.gif)

Look at the bottle behind the bowl. At **2.10 s**, the displacement on the left crosses the 10 mm limit. It reaches **38.586 mm**. On the right it stays within **1.705 mm**. The same SmolVLA training procedure and data produced both policies, with different random seeds. Both recordings start at takeover.

看碗旁边的黑色瓶子。左边把碗放稳了，但中途把瓶子碰移了将近 4 厘米。右边也把碗放稳了，瓶子最多只动了约 1.7 毫米。

| Same training condition | Full video | Measurements |
| --- | --- | --- |
| Training run 1 | [4.80 s](../media/placement_fit1.mp4) | [96 frames](../data/traces/placement_fit1.csv) |
| Training run 3 | [4.30 s](../media/placement_fit3.mp4) | [86 frames](../data/traces/placement_fit3.csv) |

`repair-02` · Run `python3 -m ego2rollout --example placement`.

The examples illustrate specific outcomes. The [trial tables](../data/README.md) include failures and the unaltered attempts used in the comparisons.
