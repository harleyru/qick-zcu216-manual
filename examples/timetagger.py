from qick.asm_v2 import AveragerProgramV2


class Tagging(AveragerProgramV2):
    """时间标记模块接在 DC in 1 上。trigger(tts=[0]) 在 width 时间内记录脉冲到达时间。"""

    def _initialize(self, cfg):
        self.declare_gen(ch=13, nqz=1, mixer_freq=0.0)
        self.add_pulse(ch=13, name="gate", style="const", freq=0.0, phase=0.0, gain=0.8, length=3.0)

    def _body(self, cfg):
        self.pulse(ch=13, name="gate", t=0.0)
        self.trigger(tts=[0], t=0.0, width=5.0)          # 记录 0 – 5 µs 内到达的脉冲


prog = Tagging(soccfg, reps=1000, final_delay=10.0)
