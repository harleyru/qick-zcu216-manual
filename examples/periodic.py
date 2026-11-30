from qick.asm_v2 import QickProgramV2

TICK = 1 / 430.08                    # 一个 tProc 周期，µs


class Periodic(QickProgramV2):
    """不带读出的连续重复序列。每个 30 µs 周期包含激光门、同步脉冲和 8 个微波脉冲。"""

    def __init__(self, soccfg):
        super().__init__(soccfg)
        self.declare_gen(ch=5, nqz=1)
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.add_pulse(ch=13, name="laser", style="const", freq=0.0, phase=0.0, gain=0.8, length=14.0)
        for name, phase in (("x", 0.0), ("y", 90.0)):
            self.add_pulse(ch=5, name=name, style="const", freq=2870.0, phase=phase, gain=0.8,
                           length=17 * TICK)             # 约 40 ns

        self.delay(1.0)                                  # 起始留 1 µs 余量
        self.open_loop(1000, name="outer")               # 1000 × 1 000 000 个周期
        self.open_loop(1000000, name="inner")
        self.pulse(ch=13, name="laser", t=0.0)
        self.trigger(pins=[0], t=0.0, width=0.02)
        self.delay(15.0)                                 # 时间基准移到 15 µs
        # 用 tProc 循环播放重复单元，单元长度取整数个 tProc 周期
        self.open_loop(4, name="unit")
        self.pulse(ch=5, name="x", t=0.0)
        self.pulse(ch=5, name="y", t=86 * TICK)          # 200 ns 之后
        self.delay(172 * TICK)                           # 单元长 400 ns
        self.close_loop()
        self.delay(15.0 - 4 * 172 * TICK)                # 补足 30 µs 周期
        self.close_loop()
        self.close_loop()
        self.end()


prog = Periodic(soccfg)
prog.compile()
