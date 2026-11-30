# 时序处理器

tProc 是一个小处理器。它按顺序执行程序，把带时间戳的命令发给发生器、读出通道和管脚。它有循环、寄存器和条件跳转，所以长序列和扫描都可以在板上完成，不需要电脑逐点重新加载。

(tproc-spec)=
## 规格

| 项目 | 数值 |
|---|---|
| 类型 | `qick_processor`（tProc v2），修订 26 |
| 程序存储 | 4096 字 |
| 波形存储 | 1024 条（每个不同的脉冲定义一条） |
| 数据存储 | 16384 字 |
| 数据寄存器 | 16 个 |
| 时间分辨率 | 2.325 ns（430.08 MHz） |
| 执行速度 | 215.04 MHz 时钟，每条指令几个周期 |
| 输出 | 16 路波形口（发生器 0–15）、19 路触发口、1 路数据口 |
| 输入 | 8 路（readout 0–7 的结果；可用的是 0 和 2–7） |
| 特性 | 随机数、除法器、算术单元、读时间 |

(tproc-time)=
## 时间控制

| 方法 | 作用 |
|---|---|
| `delay(t)` | 时间基准后移 `t` |
| `delay_auto(t=0, gens=True, ros=True)` | 时间基准移到最后一个脉冲或读出窗口结束之后再加 `t` |
| `wait(t)` | 处理器停下，直到时间到达基准之后 `t` |
| `wait_auto(t=0, gens=False, ros=True)` | 处理器停下，直到最后一个读出窗口结束之后再加 `t` |
| `resync(t=0.05)` | 把时间基准提到至少领先执行时间 `t`。等待外部信号之后用 |

`pulse`、`trigger`、`send_readoutconfig` 里的 `t` 都是相对时间基准的。`pulse` 的 `t` 还可以写 `"auto"`：紧接同一个发生器上一个脉冲之后。

:::{admonition} 两条规矩
:class: warning

- **命令按时间顺序写。** 窗口触发如果写在 200 条脉冲指令之后，第一发的窗口会晚开约 1.8 µs。
- **处理器来不及时，命令会晚发。** 一个周期里脉冲很多、周期又很短时，处理器可能跟不上时间表。用循环减少指令数，或在序列开头用 `delay` 留出余量。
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

- 每层循环占一个数据寄存器（共 16 个），循环名不能重复。
- 循环次数是 32 位。
- 循环体里的时间用 `delay` 推进，每次迭代时间基准累加。

一个长时间重复的序列（示例里的循环共 10 亿个周期，约 8 小时；要停下时主动停止）：

```{literalinclude} ../examples/periodic.py
:language: python
:caption: examples/periodic.py
```

```python
prog.config_all(soc)        # 写入程序、包络，配置发生器
soc.tproc.reset()           # 启动前复位处理器（见相位重复性）
soc.start_tproc()
```

停止：

```python
soc.stop_tproc()            # 停止处理器
soc.reset_gens()            # 发生器的输出回到零
```

**为什么要用循环。** 程序存储 4096 字，每个脉冲大约占一个字，展开写最多约 3900 个脉冲。重复单元写成循环后只占一份。每周期 2052 个脉冲的序列（XY8-128、CPMG-1024）展开写还能放下；XY8-256（4100 个脉冲）展开写放不下，写成循环只占不到 200 字。

:::{admonition} 循环单元的长度取整数个处理器周期
:class: note

循环每次迭代把时间基准推进同一个整数周期数。单元长度如果不是 2.325 ns 的整数倍，取整误差会逐次累积。示例里所有时间都写成 `n * TICK`。
:::

(tproc-sweeps)=
## 参数扫描

```{literalinclude} ../examples/sweep.py
:language: python
:caption: examples/sweep.py
```

- `add_loop(name, count)` 声明一层扫描循环。先加的在外层。
- `QickSweep1D(loop, start, end)` 是一个在该循环内从 `start` 线性变到 `end` 的量，可以用作 `freq`、`phase`、`gain`、`length`，也可以用作时间 `t`。
- 一个量随多层循环变化：`start + QickSpan("loop1", span1) + QickSpan("loop2", span2)`。
- 步长小于硬件分辨率时编译报错。

`acquire` 返回的数组多出扫描的维度。上例是 `(1, 21, 11, 2)`：1 次触发 × 21 个频率 × 11 个增益 × (I, Q)。

实际的扫描点（取整后）用下面的方法取：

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

`read_and_jump(ro_ch, component, threshold, test, label)`：读取读出 `ro_ch` 最近一次窗口的累加值，`component` 取 `"I"` 或 `"Q"`，`test` 取 `">="` 或 `"<"`，条件成立就跳到 `label`。

- `threshold` 是**未归一化的累加和**（各采样点之和），24 位有符号整数。
- 读之前必须 `wait_auto`，等窗口结束、结果到达处理器。
- 只有 readout 0–7 接到了处理器，其中可用的是 0 和 2–7。readout 10（DC in 0）没有接，不能用来做条件判断。
- 跳转只跳过脉冲命令；推进时间基准的 `delay_auto()` 写在标签之后，两条路径的时间才相同。

示例里的阈值 `100000` 只是示例值，需要根据你的信号重新确定：先用 `read_accumulated` 看有探测脉冲和没有探测脉冲时 I 的累加值各是多少（注意符号），把阈值取在两者中间。这样存在探测脉冲时会播出后面的脉冲，不存在时则跳过。

更底层的指令 <span class="st lib">试验性</span>：

| 方法 | 作用 |
|---|---|
| `read_input(ro_ch)` | 把 I、Q 累加值读进特殊寄存器 `s_port_l`、`s_port_h` |
| `cond_jump(label, arg1, test, op=None, arg2=None)` | 通用条件跳转。`test`：`"Z"`/`"NZ"`（零/非零）、`"S"`/`"NS"`（负/非负）、`"F"`/`"NF"`（外部标志）。`op`：`"+"`、`"-"`、`">>"`、`"&"` |
| `jump(label)`、`label(name)` | 无条件跳转、标号 |
| `call(label)`、`ret()` | 子程序 |

(tproc-registers)=
## 寄存器和数据存储

<span class="st lib">试验性</span>

| 方法 | 作用 |
|---|---|
| `add_reg(name=None, addr=None, init=None)` | 申请一个数据寄存器 |
| `write_reg(dst, src)` | 写入常数或另一个寄存器的值 |
| `inc_reg(dst, src)` | 加上常数或寄存器 |
| `read_dmem(dst, addr)`、`write_dmem(addr, src)` | 读写数据存储 |
| `read_wmem(name)`、`write_wmem(name)` | 把一条波形读进波形寄存器、写回（运行中修改脉冲参数） |

电脑端读写存储：`soc.load_mem(data, mem_sel="dmem", addr=0)`、`soc.read_mem(length, mem_sel="dmem", addr=0)`。

特殊寄存器的别名：`s_rand`（随机数）、`s_usr_time`（当前时间）、`s_div_q` / `s_div_r`（除法的商和余数）、`s_arith_l`（算术结果）。库里没有对应的 Python 方法，要用 `asm_inst()` 写原始指令。

(tproc-pins)=
## 数字管脚

```python
self.trigger(pins=[0], t=0.0, width=0.02)      # SPARE0 上 20 ns 的脉冲
```

- 可用管脚 0–3（SPARE0–SPARE3，1.8 V）。
- `width` 默认 10 个处理器周期（23 ns）。
- 触发口 4 留给[相位对齐](#phase)。

(tproc-external)=
## 外部启动

<span class="st lib">试验性</span>

```python
prog.acquire(soc, start_src="external")        # 每一轮等 SPARE5 上的一个脉冲
```

外部启动是电平敏感的：SPARE5 上的周期信号会让程序每个周期重新启动一次，所以每轮只能给一个脉冲。

(tproc-inspect)=
## 程序的检查和导出

| 方法 | 作用 |
|---|---|
| `print(prog.asm())` | 汇编文本 |
| `len(prog.binprog["pmem"])` | 占用的程序字数 |
| `prog.get_time_param(tag, "t")` | 带 `tag` 的命令取整后的时间 |
| `prog.get_pulse_param(name, "length")` | 脉冲参数取整后的值；`"total_length"` 总是可用 |
