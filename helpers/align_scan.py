"""Alignment-shift calibration for the manual. Find the shift where a program starts the same way every time.

    from align_scan import scan_shifts, choose_shift

    rows = scan_shifts(soc, soccfg)            # about 20 seconds
    shift, info = choose_shift(rows)
    print(shift, info)

Wire RF out 0 -> 45 dB of attenuation -> RF in 0 (the manual's RF loopback).

After the alignment request the program waits `shift` more processor cycles (0..27). On some shifts, transferring
a command from the processor clock to the generator or readout clock lands on a clock edge, so that channel starts
one clock cycle early or late on alternate starts. scan_shifts() restarts a probe program many times on each
shift and reports how often the probe phase lands in its most common state. choose_shift() picks the clean
shift farthest in time from the bad ones.

Keep the probe at two pulses. With a single pulse in the generator's queue, bad shifts do not show.

scan_shifts() stops the running program, sets the attenuators of the probe generator and readout (without
restoring them), and leaves all generators stopped even if it fails. Make sure nobody else is using the
instrument. The scan restarts one loaded program. Afterwards, load your own program a few times and check that
its phase stays the same. The margin reported by choose_shift() is computed from the pattern of bad shifts to
pick a shift, not a measured timing margin.
"""
import time

import numpy as np
from qick.asm_v2 import QickProgramV2

ALIGN_PORT = 4                       # processor trigger port wired to the phase-align module
PERIOD = 28                          # processor cycles in the common clock period (65.1 ns)
TPROC_MHZ = 430.08                   # processor clock
GEN_STEP_PS = 1e6 / 599.04 / PERIOD  # one shift moves the RF generator clock phase by 11 of these 59.6 ps steps
RO_STEP_PS = 1e6 / 307.2 / 7         # and the readout clock phase by 5 of these 465 ps steps
PROBE_US, WINDOW_US = 2.0, 1.8       # each probe pulse and the readout window inside it
STEP_DEG = 90.0                      # phase of the second probe pulse relative to the first


def align_pin(prog):
    """Return the index of trigger port 4 in the program's pin list.

    The library leaves this port out because it drives both the SPARE4 pin and the phase-align module,
    so add an entry for it here.
    """
    pins = list(prog.tproccfg["output_pins"])
    if not any(p[0] == "trig" and int(p[1]) == ALIGN_PORT for p in pins):
        pins.append(("trig", ALIGN_PORT, 0, "trig_4_o"))
    prog.tproccfg = dict(prog.tproccfg, output_pins=pins)            # copy for this program so soccfg stays unchanged
    return next(i for i, p in enumerate(pins) if p[0] == "trig" and int(p[1]) == ALIGN_PORT)


class Probe(QickProgramV2):
    """Send an alignment request, reset generator and readout phases together, then play two probe pulses
    (phase 0 and +90 degrees), each read back in its own window."""

    def __init__(self, soccfg, shift, gen=4, ro=0, freq=2870.0, gain=0.8, latency=0.44):
        super().__init__(soccfg)
        self.declare_gen(ch=gen, nqz=1 if freq <= soccfg["gens"][gen]["f_dds"] / 2 else 2)
        self.declare_readout(ch=ro, length=WINDOW_US)
        self.add_readoutconfig(ch=ro, name="rx", freq=freq, gen_ch=gen, phrst=1)
        self.add_pulse(ch=gen, name="reset", ro_ch=ro, style="const", freq=freq, phase=0.0, gain=0.0,
                       length=0.01, phrst=1)
        for name, phase in (("probe", 0.0), ("step", STEP_DEG)):
            self.add_pulse(ch=gen, name=name, ro_ch=ro, style="const", freq=freq, phase=phase, gain=gain,
                           length=PROBE_US)
        self.trigger(pins=[align_pin(self)], t=0.05, width=0.05)     # alignment request
        self.wait(1.0)                                               # idle while the module restarts the time
        self.delay(1.0 + shift / TPROC_MHZ)
        self.delay(1.0)
        self.send_readoutconfig(ch=ro, name="rx", t=0)               # reset both phases at the same time
        self.pulse(ch=gen, name="reset", t=0)
        window = latency + (PROBE_US - WINDOW_US) / 2
        self.pulse(ch=gen, name="probe", t=0.1)
        self.pulse(ch=gen, name="step", t=0.1 + PROBE_US)
        self.trigger(ros=[ro], t=0.1 + window)
        self.trigger(ros=[ro], t=0.1 + PROBE_US + window)
        self.delay(0.1 + 2 * PROBE_US + 1.0)
        self.end()


def restart(soc, prog, ro):
    """Stop, re-arm the buffer, reset and start the processor, and return the two probe windows as (first, second)."""
    soc.stop_tproc()
    prog.config_bufs(soc, enable_avg=True, enable_buf=False)
    soc.tproc.reset()
    soc.start_tproc()
    time.sleep(0.001)                                                # probe program lasts 8 us
    d = np.asarray(soc.get_accumulated(ch=ro, address=0, length=2), dtype=float).reshape(2, 2)
    return complex(d[0, 0], d[0, 1]), complex(d[1, 0], d[1, 1])


def top_share(z, tol_deg=20.0):
    """Return the share of reads whose phase lies within tol_deg of the most common phase (1.0 means one state).

    Reads with less than half the median amplitude count as outside.
    """
    z = np.asarray(z)
    ok = np.abs(z) > 0.5 * np.median(np.abs(z))
    ph = np.degrees(np.angle(z))
    best = 0
    for p in ph[ok]:
        d = np.abs((ph - p + 180.0) % 360.0 - 180.0)
        best = max(best, int(np.count_nonzero(ok & (d <= tol_deg))))
    return best / len(z)


def scan_shifts(soc, soccfg, restarts=40, gen=4, ro=0, freq=2870.0, att=(30.0, 10.0), ro_att=31.75, latency=0.44,
                progress=print):
    """Probe every shift 0..27 on the gen -> ro loopback and return one row per shift.

    Each row {"k", "share", "amp", "step_deg"} gives top_share() over `restarts` restarts, the median
    probe amplitude in ADC codes, and the median phase step between the two probe pulses (should read 90).
    """
    if restarts < 4:
        raise ValueError("restarts must be at least 4")
    n_win = soccfg.us2cycles(ro_ch=ro, us=WINDOW_US)
    rows = []
    try:
        soc.stop_tproc()
        soc.rfb_set_gen_rf(gen, att[0], att[1])
        soc.rfb_set_ro_rf(ro, ro_att)
        warm = Probe(soccfg, 0, gen, ro, freq, latency=latency)      # first program after a server restart can read
        warm.config_all(soc)                                         # garbage, so run one and drop it
        for _ in range(20):
            restart(soc, warm, ro)
        for shift in range(PERIOD):
            prog = Probe(soccfg, shift, gen, ro, freq, latency=latency)
            prog.config_all(soc)
            reads = np.array([restart(soc, prog, ro) for _ in range(restarts)])
            step = np.degrees(np.angle(reads[:, 1] * np.conj(reads[:, 0])))
            rows.append({"k": shift, "share": top_share(reads[:, 0]),
                         "amp": float(np.median(np.abs(reads[:, 0])) / n_win),
                         "step_deg": float(np.median(step))})
            if progress:
                progress("shift %2d: %3.0f %% in one state" % (shift, 100 * rows[-1]["share"]))
    finally:
        soc.stop_tproc()
        soc.reset_gens()
    return rows


def _circ(a, b, n):
    d = abs(a - b) % n
    return min(d, n - d)


def _arc(points, n):
    """Return the smallest stretch of the circle 0..n-1 that holds all points as (first, length), or None."""
    p = sorted(set(points))
    if not p:
        return None
    gap, i = max(((p[(i + 1) % len(p)] - p[i]) % n or n, i) for i in range(len(p)))
    return p[(i + 1) % len(p)], n - gap + 1


def choose_shift(rows, min_share=0.9):
    """Return (shift, info) for the clean shift with the most margin.

    A shift is clean when the probe shows one state (share >= min_share). At shift k, the readout clock phase
    is (5 k) mod 7 steps of 465 ps. When all four shifts of one readout phase are bad, that phase is a bad
    readout phase. The other bad shifts belong to the generator, whose clock phase is (11 k) mod 28 steps of
    59.6 ps and whose bad phases form one stretch. The margin of a clean shift is its time distance to the
    nearest bad phase of either kind, taking the lowest shift on a tie.
    info holds {"margin_ps", "clean", "bad", "readout_bad_phases", "generator_bad_stretch"}.
    """
    if sorted(r["k"] for r in rows) != list(range(PERIOD)):
        raise ValueError("rows must hold every shift 0..27 once")
    amp = np.median([r["amp"] for r in rows])
    if not amp >= 50:
        raise ValueError("probe amplitude %.0f codes: check the loopback wiring and the attenuators" % amp)
    step = np.median([r["step_deg"] for r in rows])
    if not abs((step - STEP_DEG + 180.0) % 360.0 - 180.0) <= 15.0:
        raise ValueError("the probe's +90 degree step reads %.0f degrees: the readback is not usable, scan again" % step)
    bad = [r["k"] for r in rows if not r["share"] >= min_share]
    clean = [r["k"] for r in rows if r["k"] not in bad]
    if not clean:
        raise ValueError("no shift is clean: check the loopback wiring and the probe amplitude")
    gp = lambda k: (11 * k) % PERIOD
    rp = lambda k: (5 * k) % 7
    ro_bad = [p for p in range(7) if all(k in bad for k in range(PERIOD) if rp(k) == p)]
    arc = _arc([gp(k) for k in bad if rp(k) not in ro_bad], PERIOD)

    def gen_distance(k):
        if arc is None:
            return PERIOD // 2
        first, length = arc
        if (gp(k) - first) % PERIOD < length:
            return 0
        return min(_circ(gp(k), first, PERIOD), _circ(gp(k), (first + length - 1) % PERIOD, PERIOD))

    def margin(k):
        ro = min((_circ(rp(k), p, 7) for p in ro_bad), default=3.5)
        return min(gen_distance(k) * GEN_STEP_PS, ro * RO_STEP_PS)

    best = max(clean, key=lambda k: (round(margin(k), 3), -k))
    return best, {"margin_ps": round(margin(best), 1), "clean": clean, "bad": bad, "readout_bad_phases": ro_bad,
                  "generator_bad_stretch": None if arc is None else [arc[0], (arc[0] + arc[1] - 1) % PERIOD]}
