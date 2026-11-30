from qick.asm_v2 import AveragerProgramV2

RF, SPARE, RO = 4, 0, 0              # RF out 0's own generator, one spare generator, RF in 0
F1, F2 = 2870.0, 2890.0              # the two frequencies played together, MHz
ROUTE = 0                            # routing word that adds all four spare generators to RF out 0
LATENCY = 0.45                       # loop latency of the loopback cable, µs. Remeasure after connecting a device


class TwoTones(AveragerProgramV2):
    def _initialize(self, cfg):
        # The routing word goes to the processor's data port. It resets to 0 when a program starts, so a
        # program that needs a different routing writes it every time
        self.asm_inst({"CMD": "DPORT_WR", "DST": "0", "SRC": "imm", "DATA": str(ROUTE), "TIME": "@0"})
        self.declare_gen(ch=RF, nqz=1)
        self.declare_gen(ch=SPARE, nqz=1)                            # a spare generator is declared like any other
        self.declare_readout(ch=RO, length=cfg["window"])
        self.add_readoutconfig(ch=RO, name="rx", freq=F1, gen_ch=RF)
        self.send_readoutconfig(ch=RO, name="rx", t=0)
        # the two pulses play together. Their gains add up to no more than 1
        self.add_pulse(ch=RF, name="a", ro_ch=RO, style="const", freq=F1, phase=0.0, gain=0.4, length=cfg["pulse"])
        self.add_pulse(ch=SPARE, name="b", ro_ch=RO, style="const", freq=F2, phase=0.0, gain=0.4,
                       length=cfg["pulse"])
        self.delay(1.0)                                              # start 1 µs after the routing word is written

    def _body(self, cfg):
        late = self.soccfg.cycles2us(2)                              # 2 processor cycles, 4.65 ns
        self.pulse(ch=RF, name="a", t=0.0)
        self.pulse(ch=SPARE, name="b", t=late)                       # gen 4's commands are 2 cycles late, so the spare generator waits for them
        self.trigger(ros=[RO], t=LATENCY + 0.5)


prog = TwoTones(soccfg, reps=200, final_delay=10.0, cfg={"pulse": 2.0, "window": 1.0})
