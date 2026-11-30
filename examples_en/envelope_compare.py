import numpy as np
from qick.asm_v2 import AveragerProgramV2

GEN, MARK, F = 5, 13, 2870.0       # RF out 1, DC out 1 (scope trigger), carrier in MHz
N = 16 * 24                         # envelope length: 24 cycles of 599.04 MHz = 384 DAC samples = 40.06 ns


def edges(kind, t_edge_ns, fs):
    """Flat-top envelope with t_edge_ns at each end: kind = "lin" (linear ramp) or "cos" (raised cosine)."""
    k = np.arange(N) / fs * 1e3                        # sample times, ns
    T = N / fs * 1e3
    x = np.clip(np.minimum(k, T - k) / t_edge_ns, 0, 1)
    return x if kind == "lin" else 0.5 - 0.5 * np.cos(np.pi * x)


def gauss(sigma_ns, fs):
    k = np.arange(N) / fs * 1e3
    T = N / fs * 1e3
    return np.exp(-0.5 * ((k - T / 2) / sigma_ns) ** 2)


class EnvelopeCompare(AveragerProgramV2):
    def _initialize(self, cfg):
        self.declare_gen(ch=GEN, nqz=1)
        self.declare_gen(ch=MARK, nqz=1, mixer_freq=0.0)
        fs = self.soccfg["gens"][GEN]["fs"]            # 9584.64 MSa/s
        vmax = self.get_maxv(GEN)
        shapes = {"rect": np.ones(N), "lin2": edges("lin", 2.0, fs), "cos2": edges("cos", 2.0, fs),
                  "cos5": edges("cos", 5.0, fs), "gauss": gauss(N / fs * 1e3 / 6, fs)}
        for name, env in shapes.items():               # each envelope is one custom waveform, same peak
            self.add_envelope(ch=GEN, name=name, idata=vmax * env, qdata=np.zeros(N))
            self.add_pulse(ch=GEN, name=name, style="arb", envelope=name, freq=F, phase=0.0, gain=cfg["gain"])
        self.add_pulse(ch=GEN, name="const", style="const", freq=F, phase=0.0, gain=cfg["gain"],
                       length=N / fs)                  # reference: a const pulse of the same gain and length
        self.add_pulse(ch=MARK, name="mark", style="const", freq=0.0, phase=0.0, gain=0.8, length=0.5)
        self.names = list(shapes) + ["const"]

    def _body(self, cfg):
        self.pulse(ch=MARK, name="mark", t=0.0)
        for i, name in enumerate(self.names):          # one pulse every 1 µs
            self.pulse(ch=GEN, name=name, t=1.0 + i)


prog = EnvelopeCompare(soccfg, reps=8_000_000, final_delay=2.0, cfg={"gain": 0.8})
