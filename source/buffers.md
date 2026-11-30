# 大容量缓冲

普通的波形缓冲只有 4096 点，在 307.2 MS/s 采样率下为 13.3 µs。如果要记录更长时间，或者获取不经抽取的原始速率记录，使用下面两个缓冲区。

| 缓冲区 | 数据 | 采样率 | 容量 | 接到 |
|---|---|---|---|---|
| DDR4 | 读出通道抽取后的 I/Q | 307.2 MS/s（readout 0、10） | 1 073 741 824 点（3.495 s） | 所有读出 |
| MR | 读出通道抽取前的 I/Q | 2457.6 MS/s | 8192 点（3.333 µs） | readout 0、1、10 |

两个缓冲区都在一条 `trigger` 指令里启动。

示例使用射频回环线，把 RF out 0 经衰减器接到 RF in 0。运行前按[快速开始](#quickstart-readout)设好 gen 4 和 readout 0 的衰减。

```{literalinclude} ../examples/buffers.py
:language: python
:caption: examples/buffers.py
```

(buffers-ddr4)=
## DDR4 缓冲

```python
nt = 20
soc.arm_ddr4(ch=0, nt=nt)                       # 把 readout 0 接到 DDR4，准备记录 nt 次传输
prog.acquire(soc, rounds=1, progress=False)     # 程序里的 trigger(..., ddr4=True) 启动记录
iq = soc.get_ddr4(nt)                           # (点数, 2) int16
t = prog.get_time_axis_ddr4(0, iq)              # µs
```

- 一次“传输”是 128 个点。`nt` 次传输会记录 `128 × nt` 个点，库去掉开头的无效点后返回其余数据。
- 第一次触发开始记录，之后的触发不起作用。需要再次记录时，重新调用 `arm_ddr4`。
- 同一时间只能接一个读出通道。
- `nt` 超过容量时会报错，但如果传入 `force_overwrite=True`，则会循环覆盖。
- `soc.clear_ddr4()` 把整块存储清零，需要几秒，一般不需要调用。

例如 `nt = 20` 返回 2159 点（7.02 µs）。

(buffers-mr)=
## MR 缓冲

```python
soc.arm_mr(ch=0)
prog.acquire(soc, rounds=1, progress=False)     # trigger(..., mr=True)
iq = soc.get_mr()                               # (8192, 2) int16
t = prog.get_time_axis_mr(0, iq)                # µs，每点 0.407 ns
```

MR 缓冲记录读出通道**下变频之后、抽取之前**的信号。因此被测载波出现在零频，也就是 I、Q 的直流分量，而不是原来的频率上。采样间隔为每点 0.407 ns，适合观察脉冲边沿这类比 3.26 ns 更快的细节。

如果记录里出现与输入信号无关的固定谱线，可能是接收链路自激振荡，也可能是外部干扰，见[故障排查](#trouble-rfin)。

(buffers-choose)=
## 怎么选

| 要看的内容 | 用什么 |
|---|---|
| 一个窗口内的平均 IQ，重复很多发 | `acquire`（[积分读出](#readouts-accumulated)） |
| 13 µs 以内的波形 | `acquire_decimated`（[时间波形](#readouts-decimated)） |
| 更长的连续记录，最长 3.5 s | DDR4 |
| 3 µs 以内、0.4 ns 分辨率的细节 | MR |
| 脉冲个数 | [边沿计数](#counting-edge) |
