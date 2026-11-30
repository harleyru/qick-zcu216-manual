# 采集与数据回传

三种运行方式、各自返回什么，以及怎样读取每一发的数据。

(acquire-entry)=
## 三个入口

| 方法 | 用途 | 返回 |
|---|---|---|
| `prog.acquire(soc, ...)` | 积分读出，逐发累加后平均 | 每个读出返回一个数组，I/Q 已除以窗口点数 |
| `prog.acquire_decimated(soc, ...)` | 窗口内的时间波形 | 每个读出返回一个数组，未归一化 |
| `prog.run_rounds(soc, ...)` | 只播放，不取数据 | `None` |

共同的参数：

| 参数 | 默认 | 说明 |
|---|---|---|
| `rounds` | 1 | 整个程序重复运行的次数，结果在电脑端平均 |
| `load_envelopes` | `True` | 是否重新写入包络 |
| `start_src` | `"internal"` | 设为 `"external"` 时，每轮等待外部触发 |
| `progress` | `True` | 显示进度条。在脚本中调用时设为 `False` |
| `remove_offset` | `True` | 减去读出模块固有的直流偏置 |

`acquire` 还支持 `threshold` 和 `angle`。设置阈值后，返回的 I 为“超过阈值的发数比例”，`prog.get_shots()` 返回每发的 0 或 1。

(acquire-reps)=
## reps 和 rounds 的区别

| | `reps`（构造程序时给） | `rounds`（采集时给） |
|---|---|---|
| 在哪里重复 | 板上处理器循环 | 电脑端重启程序 |
| 两次之间的间隔 | `final_delay` | 10 ms 量级 |
| 载波相位 | 连续，各发之间相干 | 每轮起始状态不同，相位不同 |

:::{admonition} 多轮平均 IQ 会损失幅度
:class: warning

例如平均 300 轮后，回环信号的幅度可能不到单轮的一半。若需要多轮相干平均，在程序开头加上[相位对齐前导](#phase-preamble)，或者只用 `reps` 重复，把 `rounds` 保持为 1。
:::

(acquire-raw)=
## 取每一发的数据

`acquire` 返回的是平均结果。要获取每一发的数据，调用手册辅助模块中的 `read_accumulated` 直接从累加缓冲区读取：

```python
from readback import read_accumulated          # helpers/readback.py，见“安装与连接”

ro_ch, reps, n = 0, 200, 1                    # 读出通道、构造程序时的 reps、每发在这个通道上开的窗口数

prog.acquire(soc, rounds=1, progress=False)    # 运行一轮
raw = read_accumulated(soc, ro_ch, reps * n)
raw = raw.reshape(reps, n, 2)                  # 每发、每个窗口的 I、Q 累加和
```

上面的写法适用于没有扫描循环的程序。

- 数值为窗口内各采样点之和。除以窗口的采样点数，可得每点的平均值。
- 对于边沿计数读出，`raw[..., 0]` 就是每个窗口的计数。
- 一轮最多保存 8191 个值（每发两个窗口时为 4095 发）。更长的采集分多轮进行，每次只运行一轮（`rounds=1`），读取并保存该轮数据后再运行下一轮，或者改用[连续读出](#stream)。

库自带的逐发接口是 `prog.get_raw()[0]` 和 `prog.get_rounds()`。前者形状为 `(reps, n, 2)` 且只保留最后一轮，后者返回每一轮各自的平均值。这两个接口都受下面这个缺陷的影响。

(acquire-bug)=
### 为什么不直接用 acquire 的逐发数据

每次从累加缓冲区传输数据时，第 9 个值都会变成它后面那个值。缓冲区里存储的数据是对的，问题出在传输过程。`acquire` 分批回传数据，每批约 819 个值，因此大约每 800 个值中就有一个被相邻值替换。

| 用法 | 影响 |
|---|---|
| 对很多发取平均 | 约 0.12 % 的值会被相邻值替换，通常可以忽略 |
| 逐发分析、单发判别 | 每 800 个值有一个是错的 |
| 两个窗口相减（信号减参考） | 一个窗口混入 0.12 % 的另一个窗口数据，引入系统误差 |

`read_accumulated` 在一轮结束后从缓冲区读出指定数量的值，再用第二次读取补回第 9 个值。[连续读出](#stream)的读取器每次传输都会多读前面 9 条数据再丢弃。这两种方式取回的数据都是正确的。

(acquire-direct)=
## 直接读缓冲区

| 方法 | 返回 | 限制 |
|---|---|---|
| `soc.get_accumulated(ch, address=0, length=N)` | `(N, 2)` int32，I 和 Q 的累加和 | `N` 必须小于 8192。不给 `length` 会报错 |
| `soc.get_decimated(ch, address=0, length=N)` | `(N, 2)` int16 | `N` 必须小于波形缓冲长度。不给 `length` 会报错 |

传输长度会补成偶数。

(acquire-manual)=
## 分步运行

无限循环的序列按下面方式启动。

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
| `prog.config_all(soc, load_envelopes=True)` | 写入全部内容但不启动，也不配置读出缓冲 |
| `prog.config_bufs(soc, enable_avg=True, enable_buf=True)` | 配置并打开读出缓冲 |
| `soc.start_tproc()` / `soc.stop_tproc()` | 启动 / 停止 |
| `soc.tproc.reset()` | 复位处理器。每次启动前调用 |
| `soc.get_tproc_counter(addr=1)` | 已完成的发数（`AveragerProgramV2` 用计数器 1） |
| `soc.reload_mem()` | 将数据和波形存储恢复为程序加载时的内容 |
| `soc.reset_gens()` | 在每个发生器上播放零幅度脉冲，停止周期模式输出 |

(acquire-speed)=
## 速度

使用边沿计数、每发 20.2 µs、两个窗口、每轮 4000 发并逐轮读取数据时，每秒约 32 500 发。其中 66 % 的时间用于播放，其余时间用于加载和读取数据。更多数值见[技术指标](#specs-speed)。
