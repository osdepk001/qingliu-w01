"""Rev D teaching-water remote bias, DC and first-order endpoint model only."""
import argparse
from itertools import product
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REPORT = HERE/"harness.json"
# V5, PPTC, module load, remote series, remote bias, board series,
# board pulldown, leakage into the ADC while connected, external signal.
GRID = ((4.5, 5.), (7.3, 11.1), (.003, .006), (4653., 4747.), (99000., 101000.),
        (4653., 4747.), (21780., 22220.), (-.3e-6, .3e-6), (0., 2.3))
CAP = (4.23e-6, 5.17e-6)
OPEN_LEAK = (-.3e-6, .3e-6)
PERIOD_MS, LAST_MS = 100, 93.75


def code(v, ref):
    return max(0, min(1023, math.floor(v*1024/ref)))


def bounds(xs):
    numbers = list(xs)
    return [round(min(numbers), 8), round(max(numbers), 8)]


def solve(q):
    ref, rp, load, hs, hb, rs, rd, leak, sig = q
    # Thevenin source at the remote signal junction, including PPTC drop
    # due both to the constant module load and to the HB current.
    idle = ref-rp*load
    rb = hb+rp
    rw = hs*rb/(hs+rb)
    vw = (idle*hs+sig*rb)/(hs+rb)
    r_adc = rd*(rw+rs)/(rd+rw+rs)
    adc = r_adc*(vw/(rw+rs)+leak)
    wire = adc + rs*(adc/rd-leak)
    ibias = (idle-wire)/rb
    supply = idle-rp*ibias
    isig = (sig-wire)/hs
    # Independent KCL residuals using the original branch voltages.
    assert abs((ref-supply)/rp-load-(supply-wire)/hb) < 1e-12
    assert abs((wire-adc)/rs-isig-(supply-wire)/hb) < 1e-12
    assert abs((adc-wire)/rs+adc/rd-leak) < 1e-12
    # With SIG missing upstream of HS, HB alone feeds the board. With HB
    # missing, the module zero is no longer shifted away from the limit.
    missing_sig = (idle+leak*(rb+rs))*rd/(rb+rs+rd)
    missing_hb = (sig+leak*(hs+rs))*rd/(hs+rs+rd)
    return dict(adc_V=adc, count=code(adc, ref), signal_uA=isig*1e6,
                bias_uA=ibias*1e6, module_V=supply, wire_V=wire, r_adc_ohm=r_adc,
                missing_sig_count=code(missing_sig, ref), missing_hb_count=code(missing_hb, ref))


def signal_current(q, initial_adc):
    # Capacitor voltage cannot jump at the instant of a source step.
    ref, rp, load, hs, hb, rs, _, _, sig = q
    rb = hb+rp
    wire = ((ref-rp*load)/rb+sig/hs+initial_adc/rs)/(1/rb+1/hs+1/rs)
    return (sig-wire)*1e6/hs


def timing(v0, v1, tc, ref):
    # A monotone transition makes the first sample the limiting sample for
    # a whole group to be low on opening, or high on reconnection.
    opening = v0 > v1
    threshold = 6*ref/1024
    crossing = tc*math.log((v0-v1)/(threshold-v1))
    assert crossing > 0
    delays = []
    for phase in range(PERIOD_MS):
        t = (phase+crossing)/PERIOD_MS
        group = math.floor(t)+1 if opening else math.ceil(t)
        dt = group*PERIOD_MS-phase
        # Check the candidate group and its predecessor from actual ADC
        # flooring. At negative time this event has not started yet.
        for test, wanted in ((dt-100, False), (dt, True)):
            v = v1+(v0-v1)*math.exp(-max(test, 0)/tc)
            assert (code(v, ref) < 6) == (opening == wanted)
        delays.append(dt+2*PERIOD_MS+LAST_MS)
    return crossing, min(delays), max(delays)


def model(corners):
    summary = []
    for sig in (0., 2.3):
        subset = [(q, v) for q, v in corners if q[-1] == sig]
        dc = {key: bounds(v[key] for q, v in subset) for key in subset[0][1]}
        issues, clears, reconnect, steps, tcs = [], [], [], [], []
        for q, v in subset:
            ref, _, _, _, _, _, rd, _, _ = q
            assert v["count"] > 5
            previous = solve(q[:-1]+(2.3-sig,))
            steps.append(signal_current(q, previous["adc_V"]))
            for cap, iopen in product(CAP, OPEN_LEAK):
                x = iopen*rd
                reconnect.append(signal_current(q, x))
                tau = 1000*cap*v["r_adc_ohm"]
                tcs.append(tau)
                issues.append(timing(v["adc_V"], x, 1000*cap*rd, ref))
                clears.append(timing(x, v["adc_V"], tau, ref))
        def summarize(rows):
            return dict(crossing_ms=bounds(s[0] for s in rows),
                        third_group_last_A0_ms=[min(r[1] for r in rows), max(r[2] for r in rows)])
        summary.append(dict(signal_V=sig, dc=dc, drive_tau_ms=bounds(tcs),
                            step_signal_uA=bounds(steps), reconnect_signal_uA=bounds(reconnect),
                            sustained_open=summarize(issues), restore_after_settling=summarize(clears)))
    assert summary[0]["dc"]["count"] == [30, 33] and summary[1]["dc"]["count"] == [346, 387]
    assert all(v["missing_sig_count"] > 5 for q, v in corners)
    assert all(v["missing_hb_count"] <= 5 for q, v in corners if q[-1] == 0)
    leak_cases = []
    for leak in (-.30, .30, 1., 1.20, 1.50):
        vals = [(ref, rd*leak*1e-6) for ref, rd in product(GRID[0], GRID[6])]
        leak_cases.append(dict(uA=leak, ideal_V=bounds(v for ref, v in vals),
                               count=bounds(code(v, ref) for ref, v in vals)))
    return dict(scope="W01 Rev D, one remote-biased water bench channel, endpoint simulation only",
                units="V, ohm, A, F unless field specifies otherwise",
                grid=dict(zip(("AVcc_V5", "pptc", "module_load", "HS", "HB", "Rseries", "Rdown",
                                "closed_leak", "signal", "C", "open_leak"), GRID+(CAP, OPEN_LEAK))),
                dc_cases=len(corners), transitions_per_direction=len(corners)*len(CAP)*len(OPEN_LEAK),
                phase_ms=list((0, 99)), event_phases_tested=2*len(corners)*len(CAP)*len(OPEN_LEAK)*PERIOD_MS,
                scenarios=summary, open_tau_ms=bounds(1000*rd*c for rd, c in product(GRID[6], CAP)),
                open_min_positive_leak_to_hide_uA=bounds(1e6*6*ref/1024/rd for ref, rd in product(GRID[0], GRID[6])),
                sustained_open_leakage=leak_cases)


def spice(corners):
    local = HERE.parents[1]/".local-tools/nglocal/bin/ngspice"
    exe = os.getenv("NGSPICE") or (str(local) if local.is_file() else shutil.which("ngspice"))
    if not exe:
        raise SystemExit("Use NGSPICE to select an installed local executable.")
    deck = """W01 Rev D, one ideal remote-biased water logger input
.options reltol=1e-9 vntol=1e-10 abstol=1e-14
Vref rail 0 5
Rp rail vp 9.2
Iload vp 0 5m
Rhs sig wire 4700
Rhb vp wire 100k
Rseries wire adc 4700
Rdown adc 0 22k
Ileak 0 adc 0
Vsig sig 0 2.3
.control
set noaskquit
set appendwrite
set wr_singlescale
set numdgt=15
"""
    refs = "vref rp iload rhs rhb rseries rdown ileak vsig".split()
    for q, _ in corners:
        deck += "".join(f"alter {r} = {x:.12g}\n" for r, x in zip(refs, q))
        deck += "op\nwrdata volt.dat v(adc) v(wire) v(vp) i(vsig)\ndestroy $curplot\n"
    deck += "quit\n.endc\n.end\n"
    with tempfile.TemporaryDirectory(dir=HERE, prefix=".harness-") as tmp:
        (Path(tmp)/"test.cir").write_text(deck)
        res = subprocess.run([str(Path(exe).resolve()), "-n", "-b", "test.cir"],
                             cwd=tmp, capture_output=True, text=True, timeout=90,
                             env=dict(os.environ, HOME=tmp, LC_ALL="C", SPICE_HISTORY="/dev/null"))
        log = res.stdout+res.stderr
        if res.returncode or re.search("error:|warning:|fatal|aborted", log, re.I):
            raise RuntimeError(log[-1200:])
        rows = (Path(tmp)/"volt.dat").read_text().splitlines()
    assert len(rows) == len(corners)
    dv, di = [], []
    for (q, v), row in zip(corners, rows):
        _, a, w, p, isrc = map(float, row.split())
        dv.extend([abs(a-v["adc_V"]), abs(w-v["wire_V"]), abs(p-v["module_V"])])
        di.append(abs(isrc+v["signal_uA"]*1e-6))
        assert code(a, q[0]) == v["count"]
    assert max(dv) < 1e-8 and max(di) < 1e-10
    print("PASS ngspice", len(rows), "DC corners, max errors", max(dv), "V,", max(di), "A")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="update harness.json")
    parser.add_argument("--spice", action="store_true", help="also compare DC with local ngspice")
    args = parser.parse_args()
    corners = [(q, solve(q)) for q in product(*GRID)]
    results = model(corners)
    if args.spice:
        spice(corners)
    text = json.dumps(results, indent=2, allow_nan=False)+"\n"
    if args.report:
        REPORT.write_text(text, encoding="utf-8")
    elif REPORT.read_text(encoding="utf-8") != text:
        raise SystemExit("harness.json differs from recalculation")
    print("PASS remote bias", len(corners), "DC cases,", results["event_phases_tested"], "event phases")
