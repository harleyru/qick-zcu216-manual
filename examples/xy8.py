from qick.asm_v2 import QickProgramV2

TICK = 1 / 430.08                    # 处理器周期，µs
RFCLK = 1 / 599.04                   # RF 发生器周期，µs
SKEW = 0.0223                        # RF 输出比 DC 输出早 22.3 ns，所以微波命令晚发这么多
PI2, PI = 12 * RFCLK, 24 * RFCLK     # 20.03 ns、40.06 ns
PITCH = 86                           # 相邻 π 脉冲间距，86 个处理器周期 = 199.96 ns
MW_AT = 15.0                         # 微波块在激光门之后的起点，µs


class XY8(QickProgramV2):
    """XY8-n 序列，激光门 14 µs，暗时间里播 π/2 – (XYXYYXYX)^n – π/2，同步脉冲在周期起点。"""

    def __init__(self, soccfg, n, shift):
        super().__init__(soccfg)
        self.declare_gen(ch=5, nqz=1)
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.add_pulse(ch=13, name="laser", style="const", freq=0.0, phase=0.0, gain=0.8, length=14.0)
        self.add_pulse(ch=5, name="x90", style="const", freq=2870.0, phase=0.0, gain=0.8, length=PI2)
        self.add_pulse(ch=5, name="x", style="const", freq=2870.0, phase=0.0, gain=0.8, length=PI)
        self.add_pulse(ch=5, name="y", style="const", freq=2870.0, phase=90.0, gain=0.8, length=PI)
        self.add_pulse(ch=5, name="rst", style="const", freq=2870.0, phase=0.0, gain=0.0, length=0.01, phrst=1)

        # 相位对齐前导（见"相位重复性"）
        pins = list(self.tproccfg["output_pins"])           # 触发口 4 不在库的管脚表里，所以补上一项
        if not any(p[0] == "trig" and int(p[1]) == 4 for p in pins):
            pins.append(("trig", 4, 0, "trig_4_o"))
        self.tproccfg = dict(self.tproccfg, output_pins=pins)   # 只改这个程序自己的一份，不动共享的 soccfg
        idx = next(i for i, p in enumerate(pins) if p[0] == "trig" and int(p[1]) == 4)
        self.trigger(pins=[idx], t=0.05, width=0.05)
        self.wait(1.0)
        self.delay(1.0 + shift * TICK)
        self.delay(1.0)
        self.pulse(ch=5, name="rst", t=0)
        self.delay(1.0)

        # 一个周期，周期长度取整数个处理器周期
        block = n * 8 * PITCH                            # 微波块的长度，处理器周期
        period = round((MW_AT + 2.0) / TICK) + block
        self.open_loop(1000, name="outer")
        self.open_loop(1000000, name="inner")
        self.pulse(ch=13, name="laser", t=0.0)
        self.trigger(pins=[0], t=0.0, width=0.02)
        self.delay(MW_AT + SKEW)                         # 时间基准移到第一个 π/2
        self.pulse(ch=5, name="x90", t=0.0)
        self.open_loop(n, name="unit")                   # 8 个 π 脉冲为一个单元，循环 n 次
        for k, axis in enumerate("xyxyyxyx"):
            self.pulse(ch=5, name=axis, t=(PITCH // 2 + k * PITCH) * TICK)
        self.delay(8 * PITCH * TICK)
        self.close_loop()
        self.pulse(ch=5, name="x90", t=0.0)              # 最后一个 π 之后半个间距
        self.delay(period * TICK - MW_AT - SKEW - block * TICK)
        self.close_loop()
        self.close_loop()
        self.end()


prog = XY8(soccfg, n=8, shift=7)
prog.compile()
