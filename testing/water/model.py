"""Independent DC and transient checks for the E teaching-water adapter. No device I/O."""
import argparse
from bisect import bisect_right
from itertools import product
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
LOW, HIGH, RAIL = 120, 560, 720
ERROR = 8                 # Assumed additional ADC error, in counts, either sign.
CAP = (4.23e-6, 5.17e-6)
ON, OFF, FRAMES = 5, 17, 26
PERIOD, PAIR = 100, 6.25  # Ideal group and within-group intervals in ms.


class Point(NamedTuple):
    ref: float = 5.0
    pptc: float = 9.2
    load: float = .003
    hs: float = 4700.
    hb: float = 10000.
    board: float = 4700.
    down: float = 22000.
    leak: float = 0.
    sig: float = 0.
    source: float = 0.


GRID = dict(ref=(4.5, 5.), pptc=(7.3, 11.1), load=(.003, .006),
            hs=(4653., 4747.), hb=(9900., 10100.), board=(4653., 4747.),
            down=(21780., 22220.), leak=(-.3e-6, .3e-6), sig=(0., 2.3), source=(0., 1000.))
# Rpar from V+ to board-side IN, present only during a return break.
RETURN = {"return_open": None, "return_4700k": 4.7e6, "return_4000k": 4.e6,
          "return_1000k": 1.e6, "return_220k": 220.e3, "return_68k": 68.e3}
EXPECTED = {"normal": "ok", "sig_open": "high", "rail": "rail", "ground": "low",
            **{k: "low" for k in RETURN if k != "return_68k"}}
MODES = [*EXPECTED, "return_68k", "hb_open"]


class DC(NamedTuple):
    adc: float             # V
    req: float             # ohms at the capacitor
    supply: float          # local V+ downstream of PPTC
    signal: float          # A, positive out of the module
    bias: float            # A, from V+ through HB
    pin: float             # voltage at board-side IN


def code(v, ref):
    return min(1023, max(0, math.floor(1024*v/ref)))


def span(xs, precision=6):
    xs = list(xs)
    assert xs and all(math.isfinite(x) for x in xs)
    return [round(min(xs), precision), round(max(xs), precision)]


def classify(n):
    if n <= LOW:
        return "low"
    if n >= RAIL:
        return "rail"
    return "high" if n >= HIGH else "ok"


def solve(q, mode):
    """Reduce the sources seen from IN. Then reconstruct voltages, currents and KCL."""
    u, rp, load, hs, hb, board, down, leak, sig, source = q
    h = hs + source
    idle = u - rp*load
    if mode in RETURN:
        # The remote HB and HS still load the supply even with a broken return.
        r = RETURN[mode]
        vu = (idle*(h+hb)+sig*rp)/(h+hb+rp)
        ru = rp*(h+hb)/(h+hb+rp)
        vth, rth = vu, None if r is None else ru+r
    elif mode == "ground":
        vth, rth = 0., 0.
    elif mode == "sig_open":
        vth, rth = idle, hb+rp
    elif mode == "hb_open":
        vth, rth = sig, h
    else:
        assert mode in ("normal", "rail")
        # In the high-side control the two ends of HB are at the same voltage.
        r = rp + (hb if mode == "normal" else 0.)
        rth = h*r/(h+r)
        vth = (idle*h + sig*r)/(h+r)
    if rth is None:
        adc, req = down*leak, down
    else:
        adc = down*(vth+leak*(rth+board))/(down+board+rth)
        req = down*(board+rth)/(down+board+rth)
    ir = adc/down - leak
    pin = adc + ir*board
    if mode in RETURN:
        supply = vu - ir*ru
        ibias = (supply-sig)/(hb+h)
        isig = -ibias
        assert abs(ir - (0. if r is None else (supply-pin)/r)) < 1e-12
        extra = ir
    else:
        supply = (pin if mode == "rail" else
                  idle if mode == "hb_open" else idle-rp*(idle-pin)/(hb+rp))
        ibias = 0. if mode == "hb_open" else (supply-pin)/hb
        isig = 0. if mode == "sig_open" else (sig-pin)/h
        extra = ir-isig if mode == "rail" else 0.
        if mode == "ground":
            assert abs(pin) < 1e-12
        else:
            assert abs(ibias + isig + extra - ir) < 1e-12
    assert abs((u-supply)/rp - load - ibias - extra) < 1e-12
    assert abs((pin-adc)/board + leak - adc/down) < 1e-12
    return DC(adc, req, supply, isig, ibias, pin)


def drive_uA(q, initial_adc):
    # At an ideal SIG step with a continuous ADC voltage, neglect rail capacitance.
    h, b = q.hs+q.source, q.hb+q.pptc
    remote = ((q.ref-q.load*q.pptc)/b+q.sig/h+initial_adc/q.board)/(1/b+1/h+1/q.board)
    return (q.sig-remote)/h*1e6


def identical_reading():
    old = Point(hb=100000.)
    match = solve(old, "sig_open").pin
    old = old._replace(sig=match)
    new = Point(sig=match)
    def pair(q):
        return [code(solve(q, m).adc, q.ref) for m in ("normal", "sig_open")]
    assert pair(old) == [176, 176]
    assert abs(solve(old, "normal").signal) < 1e-14
    assert [classify(n) for n in pair(new)] == ["ok", "high"]
    return old, new, dict(matched_signal_V=round(match, 10), D=pair(old), E=pair(new))


# These sequences are synthetic 16-point inputs for the actual firmware test.
def pulse_cases():
    q = identical_reading()[1]
    full = Point(sig=2.3, leak=.3e-6)
    return [("sig_open", q), ("return_open", full), ("return_4700k", full),
            ("return_4000k", full), ("return_220k", full), ("rail", Point()), ("ground", full)]


def pulses():
    steps, traces = [], []
    times = [PERIOD*i+PAIR*j for i in range(FRAMES) for j in range(16)]
    for mode, q in pulse_cases():
        normal, fault = solve(q, "normal"), solve(q, mode)
        # The same physical fault and module signal on the historical D lead.
        # In the last two controls the ADC value on the broken circuit alone
        # need not move. Changing the normal window makes it distinguishable.
        replay = {"sig_open": ([176, 176], [346, 610]),
                  "return_4700k": ([349, 6], [475, 6]),
                  "rail": ([32, 837], [239, 837])}
        if mode in replay:
            for p, want in zip((q._replace(hb=100000.), q), replay[mode]):
                assert [code(solve(p, m).adc, p.ref) for m in ("normal", mode)] == want

        def rc(v, target, elapsed_ms):
            return target.adc+(v-target.adc)*math.exp(-elapsed_ms/(target.req*4.7e-3))

        stop = rc(normal.adc, fault, PERIOD*(OFF-ON))
        vs = [normal.adc if t < PERIOD*ON else
              rc(normal.adc, fault, t-PERIOD*ON) if t < PERIOD*OFF else
              rc(stop, normal, t-PERIOD*OFF) for t in times]
        frames = [[code(v, q.ref) for v in vs[k:k+16]] for k in range(0, len(vs), 16)]
        for a, b, want in ((0, ON, "ok"), (OFF-3, OFF, EXPECTED[mode]), (FRAMES-5, FRAMES, "ok")):
            assert all(classify(n) == want for f in frames[a:b] for n in f)
        steps.append(dict(id=mode, expected=EXPECTED[mode], frames=frames))
        traces.append(vs)
    return (dict(scope="E synthetic ADC sequences, uniform ideal timing, initial DC equilibrium",
                 period_ms=PERIOD, pair_ms=PAIR, fault_start=ON, restore=OFF, scenarios=steps),
            times, traces)


def encode(data):
    # Compact integer arrays keep the 16 retained samples of one group on one line.
    return re.sub(r"\[\s*(\d+(?:,\s*\d+)+)\s*\]",
                  lambda m: "["+re.sub(r"\s+", " ", m.group(1))+"]",
                  json.dumps(data, indent=2, allow_nan=False))+"\n"


def check_pins():
    """Compare both sets of design pin tables with the modeled components and wiring."""
    import csv
    root = HERE.parents[1]/"electronics"

    def read(path):
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        table = {(r["reference"], r["pad"]): (r["part"], r["net"]) for r in rows}
        assert len(table) == len(rows)
        return table

    main, daughter = read(root/"pins.csv"), read(root/"water/pins.csv")
    assert len(daughter) == 20

    def part(table, key, val, *nets):
        for i, net in enumerate(nets, 1):
            assert table[key, str(i)] == (val, net), (key, i, val, net)

    for n, side in enumerate("AB", 1):
        g, v, pin, sig, adc = "G"+side, "V"+side, "IN_"+side, "SIG_"+side, "ADC_"+side
        part(daughter, f"HB{n}", "10k", pin, v)
        part(daughter, f"HS{n}", "4.7k", pin, sig)
        part(daughter, f"W{n}", "HOST "+side, g, v, pin)
        part(daughter, f"W{n+2}", "MODULE "+side, g, v, sig)
        part(main, f"J{n}", "INPUT "+side, "GND", v, pin)
        part(main, f"R{2*n+2}", "4.7k", adc, pin)
        part(main, f"R{2*n+3}", "22k", adc, "GND")
        part(main, f"C{n}", "4.7u", adc, "GND")
        part(main, f"C{n+2}", "100n", v, "GND")
        part(main, f"F{n}", "PPTC 50mA", "V5", v)


def envelope(points):
    """Continuous code bounds before flooring, including negative ideal node voltages."""
    return [(p.adc*1024/q.ref, p.req) for q, p in points]


def check_strays(dc):
    # In a return break, allow an arbitrary fixed Thevenin source in
    # [0, AVcc] at IN through >= 220 kOhm. With d = pulldown and r = total
    # source resistance, normalized voltage is bounded by d*(1+r*i)/(d+r).
    # It increases with d and decreases with r, since d*i < 1.
    d = max(GRID["down"])
    i = 1.e-6/min(GRID["ref"])
    r = RETURN["return_220k"]+min(GRID["board"])
    assert d*i < 1
    bound = 1024*d*(1+r*i)/(d+r)
    assert math.floor(bound)+ERROR == 104 < LOW
    for m in RETURN:
        if RETURN[m] is None or RETURN[m] >= RETURN["return_220k"]:
            assert all(1024*p.adc/q.ref <= bound for q, p in dc[m])
    # Reconnection after a settled fault. The model ignores the short
    # rail-capacitor transient, and is not a module current rating.
    for name, expected in (("sig_open", [-466, -101]), ("rail", [-561, -177]),
                           ("return_open", [-207, 117])):
        assert span((drive_uA(q, p.adc) for q, p in dc[name]), 0) == expected


def latency(dc):
    # Pessimistic bound: combine the slowest time constant with the least
    # favorable source and target across corners, including independent leakage.
    def ext(mode):
        values = envelope(dc[mode])
        return (min(v for v, r in values), max(v for v, r in values),
                max(r for v, r in values)*max(CAP)*1000)

    normal_lo, normal_hi, normal_tau = ext("normal")

    def bound(a, b, tau, target):
        # Guarantee one full additional continuous count of headroom for
        # strictly-less-than comparisons after flooring and ADC error.
        ratio = (a-b)/(target-b)
        assert ratio > 1
        cross = math.ceil(tau*math.log(ratio))
        v = b+(a-b)*math.exp(-cross/tau)
        assert v <= target if a > b else v >= target
        # Round up to whole ms. Covers any grid phase, not missed frames.
        return [cross, math.ceil(cross+3*PERIOD+15*PAIR)]

    summary = {}
    for mode, kind in EXPECTED.items():
        if mode == "normal":
            continue
        lo, hi, tau = ext(mode)
        if kind == "low":
            enter = bound(normal_hi, hi, tau, LOW-ERROR)
            clear = bound(lo, normal_lo, normal_tau, LOW+1+ERROR)
        else:
            limit = RAIL if kind == "rail" else HIGH
            enter = bound(normal_lo, lo, tau, limit+ERROR)
            clear = bound(hi, normal_hi, normal_tau, HIGH-1-ERROR)
        assert enter[1] < PERIOD*(OFF-ON) and clear[1] < PERIOD*(FRAMES-OFF)
        summary[mode] = dict(enter_ms=enter, clear_ms=clear)
    return summary


def summary():
    assert tuple(GRID) == Point._fields
    assert all(math.isclose(sum(GRID[k])/2, getattr(Point(), k)) for k in ("hs", "hb", "board", "down"))
    corners = [Point(*parts) for parts in product(*GRID.values())]
    assert len(corners) == len(set(corners)) == 1024
    more = [q._replace(leak=math.copysign(1.e-6, q.leak)) for q in corners]
    dc = {mode: [(q, solve(q, mode)) for q in corners+more] for mode in MODES}
    check_strays(dc)
    old, new, witness = identical_reading()
    cases = []

    def add(name, kind, pairs):
        values = [code(p.adc, q.ref) for q, p in pairs]
        typical = [code(p.adc, q.ref) for q, p in pairs if abs(q.leak) <= .3e-6]
        lower, upper = max(0, min(values)-ERROR), min(1023, max(values)+ERROR)
        assert all(classify(n) == kind for n in range(lower, upper+1)), (name, lower, upper)
        cases.append(dict(id=name, expected=kind, counts=[lower, upper], ideal_030uA=span(typical),
                          ideal_up_to_1uA=span(values), points=len(pairs)))

    for mode, kind in EXPECTED.items():
        add(mode, kind, dc[mode])
    for sig, name in [(0., "normal_zero"), (2.3, "normal_2300mV")]:
        add(name, "ok", [(q, p) for q, p in dc["normal"] if q.sig == sig])
    add("matched_before", "ok", [(new, solve(new, "normal"))])
    add("matched_after", "high", [(new, solve(new, "sig_open"))])
    assert span(code(p.adc, q.ref) for q, p in dc["normal"][:1024]) == [232, 514]
    assert span(code(p.adc, q.ref) for q, p in dc["sig_open"][:1024]) == [599, 616]
    assert span(code(p.adc, q.ref) for q, p in dc["rail"][:1024]) == [825, 842]
    # Every matched source that would hide a SIG break now exceeds 2.3 V.
    matches = span(p.pin for q, p in dc["sig_open"])
    assert matches[0] > 2.3

    # Failure controls outside the single-fault or performance assumptions.
    controls = []
    extra = []
    for name, mode, q, want in [
            ("excess_source_100k", "normal", Point(source=100.e3), "high"),
            ("excess_leak_60uA", "return_open", Point(leak=60.e-6), "ok"),
            ("parasitic_68k", "return_68k", Point(sig=2.3), "ok"),
            ("missing_bias_2300mV", "hb_open", Point(sig=2.3), "ok"),
            ("missing_bias_zero", "hb_open", Point(), "low")]:
        actual = code(solve(q, mode).adc, q.ref)
        assert classify(actual) == want
        controls.append(dict(id=name, actual=actual, indication=want))
        extra.append(q)

    normal = dc["normal"]
    drive = dict(
        signal_uA=span(p.signal*1e6 for q, p in normal),
        bias_uA=span(p.bias*1e6 for q, p in normal),
        Vplus_V=span(p.supply for q, p in normal),
        input_V=span(p.pin for q, p in normal),
        supply_current_mA=span((q.ref-p.supply)*1e3/q.pptc for q, p in normal),
        nominal_connected_tau_ms=span(p.req*c*1000 for q, p in normal for c in CAP),
        step_signal_uA=span(drive_uA(q, solve(q._replace(sig=2.3-q.sig), "normal").adc)
                            for q, p in normal),
        initial_ADC_zero_uA=span(drive_uA(q, 0.) for q, p in normal),
        return_open_uA=span(p.signal*1e6 for q, p in dc["return_open"]),
        rail_control_uA=span(p.signal*1e6 for q, p in dc["rail"]),
        ground_control_uA=span(p.signal*1e6 for q, p in dc["ground"]))
    params = dict(scope="E water adapter simulation only. No hardware tested.",
                  units="V, ohm, A, F unless otherwise indicated; positive signal current leaves module",
                  grid=GRID, extended_leak_A=[-1.e-6, 1.e-6], capacitance_F=CAP,
                  nominal=Point()._asdict(), endpoints_per_grid=len(corners),
                  low_max=LOW, high_min=HIGH, rail_min=RAIL, adc_error_counts=ERROR,
                  cases=cases, old_matched_source=witness, E_matched_signal_V=matches,
                  limitations=controls, drive=drive, delay_bounds=latency(dc))
    # The original and revised witness use identical signal, supply and load.
    return params, corners+more+[old, new]+extra


def solver(deck):
    # Construct every netlist from fixed topologies, never from imported code.
    local = HERE.parents[1]/".local-tools/nglocal/bin/ngspice"
    exe = os.getenv("NGSPICE") or (local if local.is_file() else shutil.which("ngspice"))
    if not exe:
        raise SystemExit("Set NGSPICE to an installed local ngspice executable")
    with tempfile.TemporaryDirectory(prefix="w01e-water-") as tmp:
        path = Path(tmp)
        (path/"test.cir").write_text(deck, encoding="ascii")
        result = subprocess.run([str(Path(exe).resolve()), "-n", "-b", "test.cir"],
                                cwd=tmp, capture_output=True, text=True, timeout=120,
                                env=dict(os.environ, HOME=tmp, LC_ALL="C", SPICE_HISTORY="/dev/null"))
        log = result.stdout+result.stderr
        if result.returncode or re.search("error:|warning:|aborted|fatal", log, re.I):
            raise RuntimeError(log[-1600:])
        with (path/"trace.dat").open() as f:
            for line in f:
                values = list(map(float, line.split()))
                assert all(math.isfinite(v) for v in values)
                yield values


def branches(q):
    """Eleven node-level circuits sharing only ground and the ideal rail."""
    values = {"vref rail 0": q.ref}
    for n, m in enumerate(MODES):
        vp, pin, a = f"p{n}", f"w{n}", f"a{n}"
        if m == "rail":
            pin = vp
        elif m == "ground":
            pin = "0"
        remote = f"x{n}" if m in RETURN else pin
        values[f"rp{n} rail {vp}"] = q.pptc
        values[f"il{n} {vp} 0"] = q.load
        if m not in ("hb_open", "rail"):
            values[f"rb{n} {vp} {remote}"] = q.hb
        if m != "sig_open":
            values[f"vs{n} s{n} 0"] = q.sig
            values[f"rh{n} s{n} {remote}"] = q.hs+q.source
        if RETURN.get(m):
            values[f"rpar{n} {vp} {pin}"] = RETURN[m]
        values[f"rin{n} {pin} {a}"] = q.board
        values[f"rd{n} {a} 0"] = q.down
        values[f"ia{n} 0 {a}"] = q.leak
    return values


def spice_dc(points):
    elements = branches(points[0])
    probes = []
    for n, m in enumerate(MODES):
        probes += [f"v(a{n})", f"v(p{n})"]
        if m != "sig_open":
            probes.append(f"i(vs{n})")
    assert len(probes) == 32
    deck = ["W01 E teaching water adapter DC controls",
            ".options reltol=1e-9 vntol=1e-10 abstol=1e-14"]
    deck.extend(f"{e} {v:.16g}" for e, v in elements.items())
    deck.extend([".control", "set noaskquit", "set appendwrite", "set wr_singlescale", "set numdgt=15"])
    for q in points:
        nxt = branches(q)
        assert elements.keys() == nxt.keys()
        deck.extend(f"alter {e.split()[0]} = {v:.16g}" for e, v in nxt.items() if v != elements[e])
        deck += ["op", "wrdata trace.dat "+" ".join(probes), "destroy $curplot"]
        elements = nxt
    deck += ["quit", ".endc", ".end", ""]
    dv = di = rows = 0
    for row in solver("\n".join(deck)):
        q = points[rows]
        assert len(row) == len(probes)+1
        pos = 1
        for mode in MODES:
            dc = solve(q, mode)
            v, vp = row[pos:pos+2]
            dv = max(dv, abs(v-dc.adc), abs(vp-dc.supply))
            assert code(v, q.ref) == code(dc.adc, q.ref), (mode, q, v, dc)
            pos += 2
            if mode != "sig_open":
                di = max(di, abs(row[pos]+dc.signal))
                pos += 1
        rows += 1
    assert rows == len(points) and dv < 1e-8 and di < 1e-10
    print("PASS ngspice DC", rows, "points,", len(MODES), "circuits,", len(probes),
          "probes, max deltas", dv, "V,", di, "A")


def spice_steps(times, traces):
    # Include C3/C4 here to independently check the one-capacitor approximation.
    # Both fault-control sources are ideal. No physical faults are requested.
    assert (ON, OFF, FRAMES, PERIOD) == (5, 17, 26, 100)
    deck = ["""W01 E teaching water adapter pulses
.options reltol=1e-8 vntol=1e-10 abstol=1e-13
.model path sw(ron=0.001 roff=1e13 vt=0.5 vh=0.01)
Vrail rail 0 5
Vok ok 0 PWL(0 1 0.5 1 0.50000001 0 1.7 0 1.70000001 1)
Vfault err 0 PWL(0 0 0.5 0 0.50000001 1 1.7 1 1.70000001 0)"""]
    probes = []
    for n, (m, q) in enumerate(pulse_cases()):
        assert (q.ref, q.source) == (5., 0.)
        vp, remote, adc = f"p{n}", f"x{n}", f"a{n}"
        sig = f"s{n}" if m != "sig_open" else f"h{n}"
        pin = remote if m not in RETURN else f"w{n}"
        deck += [f"rp{n} rail {vp} {q.pptc}", f"il{n} {vp} 0 {q.load}",
                 f"cp{n} {vp} 0 100n", f"vs{n} s{n} 0 {q.sig:.16g}",
                 f"rhs{n} {sig} {remote} {q.hs}", f"rhb{n} {vp} {remote} {q.hb}",
                 f"rin{n} {pin} {adc} {q.board}", f"rd{n} {adc} 0 {q.down}",
                 f"ca{n} {adc} 0 4.7u", f"ia{n} 0 {adc} {q.leak}"]
        if m == "sig_open":
            deck.append(f"sopen{n} s{n} {sig} ok 0 path")
        elif m in RETURN:
            deck.append(f"sline{n} {remote} {pin} ok 0 path")
            if RETURN[m]:
                deck += [f"spar{n} {vp} b{n} err 0 path", f"rpar{n} b{n} {pin} {RETURN[m]}"]
        else:
            assert m in ("rail", "ground")
            rail = vp if m == "rail" else "0"
            deck.append(f"sfault{n} {pin} {rail} err 0 path")
        probes.append(f"v({adc})")
    deck.extend([".control", "set noaskquit", "set wr_singlescale", "set numdgt=15",
                 "tran 50u 2.6 0 50u", "wrdata trace.dat "+" ".join(probes), "quit", ".endc", ".end", ""])
    ts, waves = [], []
    for row in solver("\n".join(deck)):
        t = row[0]*1000
        assert len(row) == len(probes)+1
        assert not ts or 0 < t-ts[-1] < .05001
        ts.append(t)
        waves.append(row[1:])
    assert ts[0] == 0 and math.isclose(ts[-1], 2600)
    errors = []
    for i, t in enumerate(times):
        k = bisect_right(ts, t)
        assert 0 < k < len(ts)
        f = (t-ts[k-1])/(ts[k]-ts[k-1])
        for n, trace in enumerate(traces):
            v = waves[k-1][n]*(1-f)+waves[k][n]*f
            errors.append(abs(v-trace[i]))
            assert code(v, 5.) == code(trace[i], 5.), (i, n, t, v, trace[i])
    assert len(errors) == FRAMES*16*len(probes) and max(errors) < 10.e-6, max(errors)
    print("PASS ngspice transient", len(errors), "ADC samples, max delta", max(errors)*1.e6, "uV")


def main():
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spice", action="store_true", help="verify voltages and counts with local ngspice")
    parser.add_argument("--report", action="store_true", help="replace vectors.json and steps.json after checks")
    args = parser.parse_args()
    check_pins()
    vectors, points = summary()
    steps, times, traces = pulses()
    if args.spice:
        spice_dc(points)
        spice_steps(times, traces)
    for name, result in (("vectors.json", vectors), ("steps.json", steps)):
        path = HERE/name
        data = encode(result)
        if args.report:
            path.write_text(data, encoding="utf-8")
        elif data != path.read_text(encoding="utf-8"):
            raise SystemExit(f"{name} differs from the current model")
    print("PASS E adapter", len(vectors["cases"]), "DC intervals,",
          len(vectors["limitations"]), "failure controls,", len(traces), "pulse records")


if __name__ == "__main__":
    main()
