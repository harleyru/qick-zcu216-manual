# 采集与数据回传

三种运行方式、各自返回什么，以及怎样取回每一发的数据。

(acquire-entry)=
## 三个入口

| 方法 | 用途 | 返回 |
|---|---|---|
| `prog.acquire(soc, ...)` | 积分读出，逐发累加后平均 | 每个读出一个数组，I/Q 已除以窗口点数 |
| `prog.acquire_decimated(soc, ...)` | 窗口内的时间波形 | 每个读出一个数组，未归一化 |
| `prog.run_rounds(soc, ...)` | 只播放，不取数据 | `None` |

共同的参数：

| 参数 | 默认 | 说明 |
|---|---|---|
| `rounds` | 1 | 整个程序重复运行的次数，结果在电脑端平均 |
| `load_envelopes` | `True` | 是否重新写入包络 |
| `start_src` | `"internal"` | `"external"`：每轮等外部触发 |
| `progress` | `True` | 进度条。经脚本调用时设为 `False` |
| `remove_offset` | `True` | 减去读出模块固有的直流偏置 |

`acquire` 另有 `threshold` 和 `angle`：给了阈值后，返回的 I 是“超过阈值的发数比例”，`prog.get_shots()` 返回每发的 0/1。

(acquire-reps)=
## reps 和 rounds 的区别

| | `reps`（构造程序时给） | `rounds`（采集时给） |
|---|---|---|
| 在哪里重复 | 板上，处理器的循环 | 电脑上，重新启动程序 |
| 两次之间的间隔 | `final_delay` | 10 ms 量级 |
| 载波相位 | 连续，各发之间相干 | 每轮起始状态不同，相位不同 |

:::{admonition} 多轮平均 IQ 会损失幅度
:class: warning

例如 300 轮平均后，回环信号的幅度可能只剩单轮的不到一半。要多轮相干平均，在程序开头加[相位对齐前导](#phase-preamble)；或者只用 `reps`，把 `rounds` 留作 1。
:::

(acquire-raw)=
## 取每一发的数据

`acquire` 返回的是平均值。每一发的数据用手册辅助模块里的 `read_accumulated` 从累加缓冲区直接取回：

```python
from readback import read_accumulated          # helpers/readback.py，见“安装与连接”

ro_ch, reps, n = 0, 200, 1                    # 读出通道、构造程序时的 reps、每发在这个通道上开的窗口数

prog.acquire(soc, rounds=1, progress=False)    # 运行一轮
raw = read_accumulated(soc, ro_ch, reps * n)
raw = raw.reshape(reps, n, 2)                  # 每发、每个窗口的 I、Q 累加和
```

上面的写法适用于没有扫描循环的程序。

- 数值是窗口内各采样点之和。除以窗口的采样点数得到每点的平均值。
- 边沿计数的读出：`raw[..., 0]` 就是每个窗口的计数。
- 一轮最多 8191 个值（每发两个窗口时 4095 发）。更长的采集分多轮做：每次只运行一轮（`rounds=1`），取回并存下这一轮的数据，再运行下一轮；或者用[连续读出](#stream)。

库自己的逐发接口是 `prog.get_raw()[0]`（形状 `(reps, n, 2)`，只保留最后一轮）和 `prog.get_rounds()`（每一轮各自的平均）。它们受下面这个缺陷的影响。

(acquire-bug)=
### 为什么不直接用 acquire 的逐发数据

累加缓冲区的每一次传输，第 9 个值会变成它后面那个值。缓冲区里存的数据是对的，错在传输。`acquire` 按批回传，每批约 819 个值，所以约每 800 个值里有一个被相邻的值替换。

| 用法 | 影响 |
|---|---|
| 对很多发取平均 | 约 0.12 % 的值被相邻的值替换，通常可以忽略 |
| 逐发分析、单发判别 | 每 800 个值有一个是错的 |
| 两个窗口相减（信号减参考） | 一个窗口混入 0.12 % 的另一个窗口，是系统误差 |

`read_accumulated` 在一轮结束后读出缓冲区里指定数量的值，并把第 9 个值用第二次读取补上。[连续读出](#stream)的读取器每次传输多读前面 9 条再丢掉。两者取回的数据都是正确的。

(acquire-direct)=
## 直接读缓冲区

| 方法 | 返回 | 限制 |
|---|---|---|
| `soc.get_accumulated(ch, address=0, length=N)` | `(N, 2)` int32，I 和 Q 的累加和 | `N` 必须小于 8192；不给 `length` 会报错 |
| `soc.get_decimated(ch, address=0, length=N)` | `(N, 2)` int16 | `N` 必须小于波形缓冲长度；不给 `length` 会报错 |

传输长度会被补成偶数。

(acquire-manual)=
## 分步运行

无限循环的序列用这种方式启动。

```python
prog.config_all(soc)         # 编译、写入程序和包络、配置发生器和读出
soc.tproc.reset()
soc.start_tproc()
try:
    time.sleep(10)           # 序列在播放；在这里做你的测量（先 import time）
finally:
    soc.stop_tproc()         # 出错或被打断时也会停下
    soc.reset_gens()         # 程序用了周期模式时，这一步才让输出回到零
```

| 方法 | 作用 |
|---|---|
| `prog.config_all(soc, load_envelopes=True)` | 写入一切，但不启动；不配置读出缓冲 |
| `prog.config_bufs(soc, enable_avg=True, enable_buf=True)` | 配置并打开读出缓冲 |
| `soc.start_tproc()` / `soc.stop_tproc()` | 启动 / 停止 |
| `soc.tproc.reset()` | 复位处理器。每次启动前调用 |
| `soc.get_tproc_counter(addr=1)` | 已完成的发数（`AveragerProgramV2` 用计数器 1） |
| `soc.reload_mem()` | 把数据和波形存储恢复成程序加载时的内容 |
| `soc.reset_gens()` | 给每个发生器播一个零幅度脉冲，终止周期模式的输出 |

(acquire-speed)=
## 速度

边沿计数、每发 20.2 µs、两个窗口、每轮 4000 发并逐轮读取数据时，每秒约 32 500 发：66 % 的时间在播放，其余是加载和读取数据。更多数值见[技术指标](#specs-speed)。
