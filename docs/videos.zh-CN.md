# 看清机械臂从哪里接手

[English](videos.md) · [项目首页](../README.zh-CN.md) · [实验设计](study.zh-CN.md) · [成功判据](study.zh-CN.md#scoring)

看前三组录像时，可以一直盯着同一件事。程序开始教、模型开始自己做的时候，夹爪离碗还有多远？

原片每秒 20 帧，左半边是外部相机，右半边是手腕相机。逐帧数据包含最后一帧观测。动图选取外部相机的画面，按原速播放。时间从各段录像开头算起。

<a name="training"></a>
## 两次都成功的训练示范

![上排左边立即教，右边等报警后再教，两次都把碗放好了。下排换了一个测试开局，只有右边成功。](../media/comparison.zh-CN.gif)

上排是**训练开局 0** 的两种示范。录像开始时，两边的夹爪都已空着合上，两指都没碰到碗。左边立刻由控制程序接手。右边先让旧模型走 13 步，等报警后再由同一套程序接手。训练只学程序给出的动作。

下排是另一次测试 `event-012`。两边模型都从 **0.65 秒**开始控制机械臂。上排某段录像播完后会标上“结束”并保留最后一帧。整张动图在下排较短的一段播完时结束。

| 训练开局 0 | 开始教 | 首次双指夹住 | 原片 | 逐帧记录 |
| --- | ---: | ---: | --- | --- |
| A · 立即教 | 0.00 秒 | 1.35 秒 | [4.95 秒](../media/teacher_early.mp4) | [99 帧](../data/traces/teacher_early.csv) |
| B · 报警时教 | 0.65 秒 | 2.60 秒 | [6.20 秒](../media/teacher_after.mp4) | [124 帧](../data/traces/teacher_after.csv) |

[训练输入和动作标签](../data/README.zh-CN.md#training-examples) · `python3 -m ego2rollout --example teacher`

<a name="timing"></a>
## 同一个模型，早点接手能抓回来吗？

![左边刚夹空就让 A 模型接手，能抓回来。右边让旧模型继续走到报警再换成同一个 A 模型，没能抓回来。](../media/timing.gif)

**左右两边用的是同一份 A 模型。** 左边从第一帧就交给它，1.30 秒时两指夹住了碗。右边先让旧模型把空着的夹爪带离碗边，0.65 秒报警后才交给它。两段录像从完全相同的夹空开局 `repair-00` 出发，轮到 A 动手时，机械臂所处的位置已经不同。

| 刚夹空就接手 | 首次达到目标 | 原片 | 逐帧记录 |
| --- | ---: | --- | --- |
| A · 第 1 次训练 | 4.10 秒 | [5.15 秒](../media/direct_early.mp4) | [103 帧](../data/traces/direct_early.csv) |
| B · 第 1 次训练 | 5.25 秒 | [6.30 秒](../media/direct_after.mp4) | [126 帧](../data/traces/direct_after.csv) |

这张动图对照的是**本表第一行**和**下一张表的第一行**。本表第二行也可以看，B 刚夹空就接手也能完成。[全部直接接手测试](../data/direct.csv) · `python3 -m ego2rollout --example direct`

<a name="miss"></a>
## 都等到报警再接手，谁能回来重抓？

![报警前两条轨迹完全一致。报警后，只有右边回来抓住了碗并放上炉面。](../media/miss.gif)

**0.65 秒**时，两边的机械臂末端到碗的水平距离都是 18.36 厘米。到 **1.15 秒**，左边离碗 25.16 厘米，右边只剩 9.90 厘米。右边在 **2.55 秒**双指夹住碗，**3.20 秒**把碗抬高超过 4 厘米，**5.30 秒**首次达到目标。左边直到结束都没能用双指夹住碗。

| 测试 `event-012` | 原片 | 逐帧记录 |
| --- | --- | --- |
| A · 训练时立即教 | [15.05 秒](../media/miss_early.mp4) | [301 帧](../data/traces/miss_early.csv) |
| B · 训练时等报警再教 | [6.35 秒](../media/miss_after.mp4) | [127 帧](../data/traces/miss_after.csv) |

[每一帧的水平距离](../data/miss_distance.csv) · `python3 -m ego2rollout --example miss`

<a name="slip"></a>
## 碗已经抓起来又滑落，还来得及吗？

![两边都把碗搬到一半又掉了。右边换模型后重新抓起了碗。](../media/slip.gif)

这次没有人为制造失手。滑落前，夹爪最后一次用两指夹住碗是在 **2.50 秒**。又过了 7 步，到 **2.85 秒**才报警。只有右边换了模型，它在 **6.55 秒**重新抓住碗，**8.10 秒**放到炉面上。回看 576 次从头开始的仿真，有 8 次报警发生在碗被抬起之后，其中 2 次救回。

| 测试 `cold-251` | 原片 | 逐帧记录 |
| --- | --- | --- |
| 原模型继续 | [15.05 秒](../media/slip_original.mp4) | [301 帧](../data/traces/slip_original.csv) |
| 报警时交给 B | [9.15 秒](../media/slip_after.mp4) | [183 帧](../data/traces/slip_after.csv) |

[完整任务分析](study.zh-CN.md#full-task) · `python3 -m ego2rollout --example slip`

<a name="placement"></a>
## 两边都把碗放好了，为什么只算一次成功？

![两边都把碗放在炉面上。左边把黑色瓶子碰出了允许范围。](../media/placement.gif)

看碗旁边的黑色瓶子。左边在 **2.10 秒**时把瓶子碰移了超过 10 毫米，最远移了 **38.586 毫米**。右边最多移了 **1.705 毫米**。两边是**同一条件下训练的两份 SmolVLA**，训练随机种子不同。录像从各自接手时开始。

| 测试 `repair-02` | 原片 | 逐帧记录 |
| --- | --- | --- |
| 第 1 次训练 | [4.80 秒](../media/placement_fit1.mp4) | [96 帧](../data/traces/placement_fit1.csv) |
| 第 3 次训练 | [4.30 秒](../media/placement_fit3.mp4) | [86 帧](../data/traces/placement_fit3.csv) |

[全部 SmolVLA 测试](../data/smolvla.csv) · `python3 -m ego2rollout --example placement`

以上命令都从仓库根目录运行。录像用于说明具体案例，[逐次记录](../data/README.zh-CN.md)保留了成功、失败和未报警的执行结果。
