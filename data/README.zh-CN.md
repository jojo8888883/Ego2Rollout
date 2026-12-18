# 怎样核对这些记录

[English](README.md) · [项目首页](../README.zh-CN.md) · [实验设计](../docs/study.zh-CN.md) · [对照录像](../docs/videos.zh-CN.md)

从仓库根目录运行 `python3 -m ego2rollout --json` 可以复算各组结果，只需 Python 标准库。这些文件从已完成的仿真中选取测量值和结果，各张表的每一行代表的对象不同。

| 文件 | 每行代表什么 | 数量 |
| --- | --- | ---: |
| [first_grasp.csv](first_grasp.csv) | 一个开局下三种抓法的结果 | 25 |
| [teaching.csv](teaching.csv) | 一个训练开局的两次示范，含未入选的示范 | 50 |
| [teaching_states.csv](teaching_states.csv) | 一个入选开局下两种示范的接手位置 | 41 |
| [direct.csv](direct.csv) | 轻量模型从正常开局或刚夹空开始的一次测试 | 144 |
| [attempts.csv](attempts.csv) | 原模型的一次执行 | 936 |
| [gripper.csv.gz](gripper.csv.gz) | 第 0 步之后一次控制决策所用的夹爪测量 | 121,215 |
| [handoffs.csv](handoffs.csv) | 报警时交给某组某份模型之后的执行 | 192 |
| [alert_states.csv](alert_states.csv) | 筛查时一次报警的位置和半秒后的距离 | 77 |
| [miss_distance.csv](miss_distance.csv) | 两段夹空测试录像同一帧的水平距离 | 127 |
| [gripper_swap.csv](gripper_swap.csv) | 一次替换前 10 步夹爪指令的干预 | 231 |
| [smolvla.csv](smolvla.csv) | 某起点、示范组和训练种子下的一次 SmolVLA 测试 | 144 |
| [traces/](traces/) | 每段原片每帧的观测，含最后一帧 | 10 个文件 |

## 怎样配对

- **A 组**在数据里叫 `early`，刚夹空就教。**B 组**叫 `after`，让旧模型走到报警再教。名字说的是训练时机，测试时的接手时机另记。
- `direct.csv` 中，`reset` 表示正常开始，`repair` 表示刚夹空。按起点 `start`、布局 `layout` 和训练编号 `fit` 配对。每种测试各有 12 个起点 × 3 次训练 × 2 组示范。
- 要看同一次夹空等到报警后会怎样，用相同的起点、布局和训练编号把 `repair` 行与 `attempts.csv` 中的 `event-*` 配对。`repeat-1` 和 `ordinary-1` 的末尾数字是训练编号。再按 `trial` 查 `handoffs.csv`。这 72 次已经包含在 77 次报警中。[看对照表](../docs/study.zh-CN.md#tests)
- `teaching_states.csv` 中，`initial_gap_mm` 用两组分开前仿真器中的关节坐标计算指间距。逐帧记录用模型观测到的手指位置。训练开局 0 中，这两个读数分别为 1.836 和 1.839 毫米。`prior_finger_contact` 记录此前是否有任一手指碰到碗。两组 XYZ 坐标都是程序开始示范时机械臂末端的位置减去碗的位置，单位毫米。
- `alert_states.csv` 沿用相同的坐标定义，最后两列是报警 10 步（0.5 秒）后两个模型各自的末端到碗的水平距离。[位置图](../docs/study.zh-CN.md#positions)取第 13 步报警的 72 行。`miss_distance.csv` 是 `event-012` 两段原片共同覆盖时段内逐帧的水平距离。
- JSON 报告里，`geometry` 比较两个教学起点，`positions` 比较报警位置和两组各自最近的示范起点，`direct` 和 `matched_alerts` 给出任务结果。

## 跟一次实际执行

在 [attempts.csv](attempts.csv) 里找到 `event-012`。旧模型是 `repeat-1`，从 `repair-00` 开始，第 13 步触发报警。步数除以 20 就是秒数。[两指位置](traces/miss_after.csv)显示这时的间距为 1.037 毫米。判断依据是第一次闭夹期间连续两次测得间距过窄。

[动作片段](miss_commands.json)保留旧模型的前两批指令和两组补救模型的第一批指令。[切换测试](../tests/test_control.py)核对程序执行旧指令第 0 至 12 步后，丢弃余下的 7 步，从第 13 步起执行补救模型的指令。这里回放的是原始动作记录。

```sh
python3 -m ego2rollout --example teacher
python3 -m ego2rollout --example direct
python3 -m ego2rollout --example miss
python3 -m ego2rollout --example slip
python3 -m ego2rollout --example placement
```

每段 MP4 与对应逐帧记录同名。左半边是外部相机，右半边是手腕相机。动图按原始时刻抽取外部画面并加上事件说明。10 段录像用于说明具体例子，表格则包含各项对照的全部记录。

<a name="training-examples"></a>
## 训练样本

[teacher_early.npz](teacher_early.npz) 和 [teacher_after.npz](teacher_after.npz) 都来自训练开局 0。在装有 NumPy 的 Python 环境中运行下面的命令。

```sh
python3 -m pip install -r requirements.txt
python3 -m ego2rollout.lessons
python3 -m ego2rollout.sampling
```

| 数组 | 形状 | 含义 |
| --- | --- | --- |
| `views` | (N+1, 2, 24, 24) | 外部与手腕相机的灰度图 |
| `state` | (N+1, 8) | 末端位置、旋转向量和两个手指关节 |
| `action` | (N, 7) | 归一化的平移、旋转和夹爪指令 |
| `teacher` | (N,) | 每一步是否由示范程序发令 |

[lessons.py](../ego2rollout/lessons.py) 把第 t 步观测和从 t 到 t+9 的动作配对，排除接手前由旧模型发出的指令。两段录像分别含 98 和 110 个示范动作，能组成 89 和 101 个有效窗口。后一段从第 13 步开始学。最后一帧观测没有后续动作。

[sampling.py](../ego2rollout/sampling.py) 根据 [sampling.json](sampling.json) 中 48 条公开示范的长度和 [teaching.csv](teaching.csv) 中 41 对示范的有效长度，重建 6 次训练各自的 1,200 × 64 个抽样索引。按行排列轨迹编号和窗口偏移量，转为小端 64 位整数，再与训练记录中的 SHA-256 摘要核对。

## 轻量模型

[PyTorch 模块](../ego2rollout/policy.py)保留机械臂特征、两路图像输入、动作预测层和模仿学习损失。模型有 197,350 个可训练参数。训练时背景缓冲区保存公开训练数据的平均图像。本仓库不提供训练权重，网络测试只核对张量形状。

```sh
python3 -m pip install -r requirements-policy.txt
python3 -m unittest discover -s tests
```

## 计数和评分字段

- `event-*` 是 360 次筛查，`cold-*` 是另外 576 次完整任务分析。两批都在多个模型间复用起点，同一种布局可以有多个起点。
- `scripted` 表示人为制造了偏差。`pre_alert` 表示报警前曾经双指抬起、双指碰到或夹空，留空表示未报警。
- `policy` 是原模型，后缀是训练编号。`public` 是共用初始模型。两组补救按 `fit` 配对。共用初始模型的两次报警各有 3 份接手结果，[study.py](../ego2rollout/study.py) 检查组内结果一致后，每个原始事件只计一次。
- `previous_close` 表示上一条指令是否要求闭夹。第 0 步不读手指关节。完整传感器表略去第 0 步和最后观测，逐帧记录保留两者。
- `complete` 要求抬起、达到目标并在最后松开。`quiet` 检查旁物位移不超过 10 毫米，`drawers_ok` 检查两个非目标抽屉打开不超过 20 毫米。补救还要求接手后重新用双指抬起。接触或抬起步数留空代表没有发生。
- `early_open` 强制 A 张开夹爪，`early_after_grip` 将 A 的夹爪指令换成 B 的，`after_early_grip` 则反过来。每次干预持续 10 步，另 6 个动作数值仍由接手模型给出。

## 来源

任务来自 [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO)。实验使用 [LeRobot 的 LIBERO 数据](https://huggingface.co/datasets/lerobot/libero) 和 [SmolVLA LIBERO 权重](https://huggingface.co/lerobot/smolvla_libero)。另一次实验中的 3 个手部下降距离从 [EgoDex](https://github.com/apple-aiml-research/ml-egodex) 量得。本仓库不包含真人原片、第三方示范数据包、仿真器资产或模型权重。
