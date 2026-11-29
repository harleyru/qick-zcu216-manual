from qick.asm_v2 import AveragerProgramV2, QickSweep1D

GEN, RO = 4, 0


class Sweep2D(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_readout(ch=RO, length=1.0)

        # 先声明循环，再把扫描量当作普通参数传给脉冲。先加的循环在外层。
        self.add_loop("freq", 21)
        self.add_loop("gain", 11)
        f = QickSweep1D("freq", 2860.0, 2880.0)          # 21 个点，2860 – 2880 MHz
        g = QickSweep1D("gain", 0.0, 1.0)                # 11 个点，0 – 1

        self.add_readoutconfig(ch=RO, name="rx", freq=f, gen_ch=GEN)
        self.add_pulse(ch=GEN, name="probe", ro_ch=RO, style="const", freq=f, phase=0.0, gain=g, length=2.0)

    def _body(self, cfg):
        self.send_readoutconfig(ch=RO, name="rx", t=0)   # 频率在变，每发都要重新发送读出配置
        self.pulse(ch=GEN, name="probe", t=0.1)
        self.trigger(ros=[RO], t=0.1 + 0.44 + 0.5)


prog = Sweep2D(soccfg, reps=100, final_delay=10.0)
