from qick.asm_v2 import AveragerProgramV2

GEN, RO, F = 4, 0, 2870.0            # RF out 0 -> RF in 0（回环线或被测器件）
LATENCY = 0.44                       # 回环线的回路延时，µs；接了器件后要重新测


class Loopback(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_readout(ch=RO, length=cfg["window"])            # 积分窗口长度，µs
        # 动态读出的频率由 tProc 指令设置：先定义配置，再在 t = 0 发给读出模块
        self.add_readoutconfig(ch=RO, name="rx", freq=F, gen_ch=GEN)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        self.add_pulse(ch=GEN, name="probe", ro_ch=RO, style="const", freq=F, phase=0.0, gain=0.8,
                       length=cfg["pulse"])

    def _body(self, cfg):
        self.pulse(ch=GEN, name="probe", t=0.0)
        self.trigger(ros=[RO], t=LATENCY + 0.5)                      # 避开脉冲前沿 0.5 µs 再开窗


prog = Loopback(soccfg, reps=200, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
