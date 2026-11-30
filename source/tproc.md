# 时序处理器

时序处理器（tProc）是一颗小型处理器，按顺序执行程序，向发生器、读出通道和数字管脚发送带时间戳的命令。由于支持循环、寄存器和条件跳转，长序列和扫描都可以直接在板上运行，不需要电脑逐点重新加载。

(tproc-spec)=
## 规格

| 项目 | 数值 |
|---|---|
| 类型 | `qick_processor`（tProc v2），修订 26 |
| 程序存储 | 4096 字 |
| 波形存储 | 1024 条（每个不同的脉冲定义占一条） |
| 数据存储 | 16384 字 |
| 数据寄存器 | 16 个 |
| 时间分辨率 | 2.325 ns（430.08 MHz） |
| 执行速度 | 215.04 MHz 时钟，每条指令几个周期 |
| 输出 | 16 路波形口（发生器 0–15）、19 路触发口、1 路数据口 |
| 输入 | 8 路（readout 0–7 的结果，其中 0 和 2–7 可用） |
| 特性 | 随机数生成、除法器、算术单元、读取当前时间 |

(tproc-time)=
## 时间控制

| 方法 | 作用 |
|---|---|
| `delay(t)` | 时间基准后移 `t` |
| `delay_auto(t=0, gens=True, ros=True)` | 时间基准移到最后一个脉冲或读出窗口结束之后再加 `t` |
| `wait(t)` | 处理器停下，直到时间到达时间基准之后 `t` |
| `wait_auto(t=0, gens=False, ros=True)` | 处理器停下，直到最后一个读出窗口结束之后再加 `t` |
| `resync(t=0.05)` | 把时间基准推到至少领先执行时间 `t`，在等待外部信号之后使用 |

`pulse`、`trigger` 和 `send_readoutconfig` 里的 `t` 都相对于时间基准。`pulse` 的 `t` 还可以写 `"auto"`，让脉冲紧接在同一个发生器上一个脉冲之后。

:::{admonition} 两条规矩
:class: warning

- **命令按时间顺序写。** 如果把窗口触发写在 200 条脉冲指令之后，第一发的窗口会晚开约 1.8 µs。
- **处理器来不及时，命令会晚发。** 短周期内脉冲很多时，处理器可能跟不上时间表。此时可用循环减少指令数，或在序列开头用 `delay` 留出余量。
:::

(tproc-loops)=
## 循环

```python
self.open_loop(1000, name="outer")
self.open_loop(4, name="unit")
self.pulse(ch=5, name="x", t=0.0)
self.delay(0.4)
self.close_loop()
self.close_loop()
```

- 每层循环占用一个数据寄存器（共 16 个），循环名不能重复。
- 循环次数为 32 位整数。
- 循环体内用 `delay` 推进时间，时间基准会在每次迭代中累加。

下面的序列会长时间重复运行。示例里的循环总计 10 亿个周期，约 8 小时，需要结束时请主动停止：

```{literalinclude} ../examples/periodic.py
:language: python
:caption: examples/periodic.py
```

```python
prog.config_all(soc)        # 写入程序、包络，配置发生器
soc.tproc.reset()           # 启动前复位处理器（见相位重复性）
soc.start_tproc()
```

停止方法：

```python
soc.stop_tproc()            # 停止处理器
soc.reset_gens()            # 发生器的输出回到零
```

使用循环可以节省程序存储空间。程序存储共有 4096 字，每个脉冲大约占一个字，展开写最多只能放约 3900 个脉冲，而把重复单元写成循环后只存一份。每周期 2052 个脉冲的序列（如 XY8-128、CPMG-1024）展开写还能放下，但 XY8-256 有 4100 个脉冲，展开写放不下，写成循环只占不到 200 字。

:::{admonition} 循环单元的长度取整数个处理器周期
:class: note

循环每次迭代都把时间基准推进相同的整数个处理器周期。如果单元长度不是 2.325 ns 的整数倍，取整误差就会逐次累积。示例里所有时间都写成 `n * TICK`。
:::

(tproc-sweeps)=
## 参数扫描

```{literalinclude} ../examples/sweep.py
:language: python
:caption: examples/sweep.py
```

- `add_loop(name, count)` 声明一层扫描循环，先添加的循环在外层。
- `QickSweep1D(loop, start, end)` 定义一个在该循环内从 `start` 线性变化到 `end` 的量，可用于 `freq`、`phase`、`gain`、`length`，也可用于时间 `t`。
- 要让一个量随多层循环变化，写成 `start + QickSpan("loop1", span1) + QickSpan("loop2", span2)`。
- 如果步长小于硬件分辨率，编译时会报错。

`acquire` 返回的数组会增加扫描维度。上面例子的形状为 `(1, 21, 11, 2)`，对应 1 次触发 × 21 个频率 × 11 个增益 × (I, Q)。

读取取整后的实际扫描点：

```python
freqs = prog.get_pulse_param("probe", "freq", as_array=True)     # MHz
gains = prog.get_pulse_param("probe", "gain", as_array=True)
```

(tproc-feedback)=
## 根据读出结果跳转

```{literalinclude} ../examples/feedback.py
:language: python
:caption: examples/feedback.py
```

`read_and_jump(ro_ch, component, threshold, test, label)` 读取读出通道 `ro_ch` 最近一次窗口的累加值。其中 `component` 取 `"I"` 或 `"Q"`，`test` 取 `">="` 或 `"<"`，条件成立时就跳转到 `label`。

- `threshold` 是**未归一化的累加和**，即各采样点之和，为 24 位有符号整数。
- 读取前必须先调用 `wait_auto`，等窗口结束且结果到达处理器。
- 只有 readout 0–7 连接到处理器，其中 0 和 2–7 可用。readout 10（DC in 0）没有连接，不能用于条件判断。
- 跳转应只跳过脉冲命令，把推进时间基准的 `delay_auto()` 放在标签之后，两条路径的时间才会一致。

示例里的阈值 `100000` 只是参考值，实际使用时要根据你的信号重新确定。先用 `read_accumulated` 查看有探测脉冲和没有探测脉冲时 I 的累加值各是多少，注意符号，再把阈值取在两者中间。这样存在探测脉冲时会播出后面的脉冲，不存在时则跳过。

更底层的指令 <span class="st lib">试验性</span>：

| 方法 | 作用 |
|---|---|
| `read_input(ro_ch)` | 把 I、Q 累加值读入特殊寄存器 `s_port_l`、`s_port_h` |
| `cond_jump(label, arg1, test, op=None, arg2=None)` | 通用条件跳转。`test` 取 `"Z"`/`"NZ"`（零/非零）、`"S"`/`"NS"`（负/非负）、`"F"`/`"NF"`（外部标志），`op` 取 `"+"`、`"-"`、`">>"`、`"&"` |
| `jump(label)`、`label(name)` | 无条件跳转、标号 |
| `call(label)`、`ret()` | 子程序 |

(tproc-registers)=
## 寄存器和数据存储

<span class="st lib">试验性</span>

| 方法 | 作用 |
|---|---|
| `add_reg(name=None, addr=None, init=None)` | 申请一个数据寄存器 |
| `write_reg(dst, src)` | 写入常数或另一个寄存器的值 |
| `inc_reg(dst, src)` | 加上常数或另一个寄存器的值 |
| `read_dmem(dst, addr)`、`write_dmem(addr, src)` | 读写数据存储 |
| `read_wmem(name)`、`write_wmem(name)` | 将一条波形读入波形寄存器或写回，用于在程序运行中修改脉冲参数 |

在电脑端读写存储，可调用 `soc.load_mem(data, mem_sel="dmem", addr=0)` 和 `soc.read_mem(length, mem_sel="dmem", addr=0)`。

特殊寄存器有几个别名：`s_rand` 是随机数，`s_usr_time` 是当前时间，`s_div_q` / `s_div_r` 是除法的商和余数，`s_arith_l` 是算术结果。库里没有对应的 Python 方法，要用 `asm_inst()` 写原始指令。

(tproc-pins)=
## 数字管脚

```python
self.trigger(pins=[0], t=0.0, width=0.02)      # SPARE0 上 20 ns 的脉冲
```

- 可用管脚为 0–3（SPARE0–SPARE3，1.8 V）。
- `width` 默认为 10 个处理器周期（23 ns）。
- 触发口 4 留给[相位对齐](#phase)。

(tproc-external)=
## 外部启动

<span class="st lib">试验性</span>

```python
prog.acquire(soc, start_src="external")        # 每一轮等 SPARE5 上的一个脉冲
```

外部启动是电平敏感的。如果向 SPARE5 输入周期信号，程序每个周期都会重新启动一次，因此每轮只能给一个脉冲。

(tproc-inspect)=
## 检查和导出程序

| 方法 | 作用 |
|---|---|
| `print(prog.asm())` | 汇编文本 |
| `len(prog.binprog["pmem"])` | 占用的程序字数 |
| `prog.get_time_param(tag, "t")` | 带 `tag` 的命令取整后的时间 |
| `prog.get_pulse_param(name, "length")` | 脉冲参数取整后的值，其中 `"total_length"` 总是可用 |
