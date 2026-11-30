from qick.asm_v2 import AveragerProgramV2

GEN, RO, DRIVE = 4, 0, 5


class Conditional(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_gen(ch=DRIVE, nqz=1)
        self.declare_readout(ch=RO, length=1.0)
        self.add_readoutconfig(ch=RO, name="rx", freq=2870.0, gen_ch=GEN)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.add_pulse(ch=GEN, name="probe", ro_ch=RO, style="const", freq=2870.0, phase=0.0, gain=0.8, length=2.0)
        self.add_pulse(ch=DRIVE, name="pi", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.04)

    def _body(self, cfg):
        self.pulse(ch=GEN, name="probe", t=0.0)
        self.trigger(ros=[RO], t=0.94)
        self.wait_auto(t=0.1)                 # 处理器停在这里，直到读出窗口结束后 0.1 µs
        self.delay_auto(t=0.3)                # 时间基准移到探测脉冲和读出窗口都结束后 0.3 µs
        # 读出的 I 累加值小于阈值就跳过下面的脉冲
        self.read_and_jump(ro_ch=RO, component="I", threshold=cfg["threshold"], test="<", label="skip")
        self.pulse(ch=DRIVE, name="pi", t=0.0)
        self.label("skip")
        self.delay_auto()                     # 放在标签后面，不管跳不跳过，时间基准都后移同样多


prog = Conditional(soccfg, reps=100, final_delay=10.0, cfg={"threshold": 100000})   # 阈值是例值，按你的信号重新定
