from qick.asm_v2 import AveragerProgramV2

RF, SPARE, RO = 4, 0, 0              # RF out 0 自己的发生器、一个备用发生器、RF in 0
F1, F2 = 2870.0, 2890.0              # 同时输出的两个频率，MHz
ROUTE = 0                            # 路由字，把四个备用发生器都加到 RF out 0
LATENCY = 0.45                       # 回环线的回路延时，µs。接了器件后要重新测


class TwoTones(AveragerProgramV2):
    def _initialize(self, cfg):
        # 路由字写到处理器的数据口。每次程序启动时它都回到 0，要用别的路由就在每个程序里都写一次
        self.asm_inst({"CMD": "DPORT_WR", "DST": "0", "SRC": "imm", "DATA": str(ROUTE), "TIME": "@0"})
        self.declare_gen(ch=RF, nqz=1)
        self.declare_gen(ch=SPARE, nqz=1)                            # 备用发生器的声明和别的发生器一样
        self.declare_readout(ch=RO, length=cfg["window"])
        self.add_readoutconfig(ch=RO, name="rx", freq=F1, gen_ch=RF)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        # 两个脉冲同时播放，增益之和不超过 1
        self.add_pulse(ch=RF, name="a", ro_ch=RO, style="const", freq=F1, phase=0.0, gain=0.4, length=cfg["pulse"])
        self.add_pulse(ch=SPARE, name="b", ro_ch=RO, style="const", freq=F2, phase=0.0, gain=0.4,
                       length=cfg["pulse"])
        self.delay(1.0)                                              # 路由字写入 1 µs 之后再开始

    def _body(self, cfg):
        late = self.soccfg.cycles2us(2)                              # 2 个处理器周期，4.65 ns
        self.pulse(ch=RF, name="a", t=0.0)
        self.pulse(ch=SPARE, name="b", t=late)                       # gen 4 的命令晚 2 个周期，所以备用发生器等它
        self.trigger(ros=[RO], t=LATENCY + 0.5)


prog = TwoTones(soccfg, reps=200, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
