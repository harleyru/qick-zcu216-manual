from qick.asm_v2 import QickProgramV2

ALIGN_PORT = 4                       # phase_align 接在 tProc 触发口 4


def align(prog, gens, freq_mhz, shift, readouts=()):
    """相位对齐前导。放在所有声明之后、时间线之前。

    gens      要让相位可重复的发生器
    freq_mhz  载波频率
    shift     对齐偏移 0..27（对齐偏移校准得到的值）
    readouts  要一起复位的读出，写成 [(读出通道, 读出配置的名字), ...]，配置定义时带 phrst=1
    """
    # 触发口 4 同时接了 SPARE4 管脚和 phase_align，QICK 库因此不把它列进管脚表。这里补上一项
    pins = list(prog.tproccfg["output_pins"])
    if not any(p[0] == "trig" and int(p[1]) == ALIGN_PORT for p in pins):
        pins.append(("trig", ALIGN_PORT, 0, "trig_4_o"))
    prog.tproccfg = dict(prog.tproccfg, output_pins=pins)    # 只改这个程序自己的一份，不动共享的 soccfg
    idx = next(i for i, p in enumerate(pins) if p[0] == "trig" and int(p[1]) == ALIGN_PORT)

    for g in gens:                                       # 零幅度、带相位复位的 10 ns 脉冲
        prog.add_pulse(ch=g, name=f"rst{g}", style="const", freq=freq_mhz, phase=0.0, gain=0.0,
                       length=0.01, phrst=1)
    prog.trigger(pins=[idx], t=0.05, width=0.05)         # 请求对齐
    prog.wait(1.0)                                       # 处理器空等，让 phase_align 重启时间
    prog.delay(1.0 + shift / 430.08)                     # 之后的指令都在对齐后的时间基准上
    prog.delay(1.0)
    for ro, name in readouts:
        prog.send_readoutconfig(ch=ro, name=name, t=0)   # 读出的振荡器在同一时刻复位
    for g in gens:
        prog.pulse(ch=g, name=f"rst{g}", t=0)            # 所有发生器在同一时刻复位相位
    prog.delay(1.0)


class Aligned(QickProgramV2):
    def __init__(self, soccfg, shift):
        super().__init__(soccfg)
        self.declare_gen(ch=5, nqz=1)
        self.add_pulse(ch=5, name="mw", style="const", freq=2870.0, phase=0.0, gain=0.8, length=0.1)
        align(self, gens=[5], freq_mhz=2870.0, shift=shift)
        self.open_loop(1000000, name="period")
        self.pulse(ch=5, name="mw", t=0.0)
        self.delay(20.0)
        self.close_loop()
        self.end()


prog = Aligned(soccfg, shift=7)           # 7 是例值，换成你校准得到的对齐偏移
prog.compile()
