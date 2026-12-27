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
# Synthetic DC controls only. Never reproduce a fault on powered hardware.
PARASITICS = {"p47": 4.7e6, "p40": 4.e6}
EXAMPLE = (5., 9.2, .003, 4700., 100000., 4700., 22000., 0., 0.)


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


def controls(q, normal):
    """Prediction at each SPICE probe. Source currents point into the + pin."""
    ref, rp, load, hs, hb, rs, rd, leak, sig = q
    idle = ref-rp*load
    # IN is tied to the module rail (HB bypassed), or tied to GND.
    hi = (idle/rp+sig/hs+leak*rd/(rs+rd))/(1/rp+1/hs+1/(rs+rd))
    ahi = (hi+leak*rs)*rd/(rs+rd)
    alo = leak*rs*rd/(rs+rd)
    assert abs((ref-hi)/rp-load-(hi-sig)/hs-(hi-ahi)/rs) < 1e-12
    assert abs((hi-ahi)/rs+leak-ahi/rd) < 1e-12

    # Set SIG equal to the junction voltage with HS disconnected. This
    # makes the connection unobservable even at infinite ADC resolution.
    rb = hb+rp
    star = (idle*(rs+rd)+leak*rd*rb)/(rb+rs+rd)
    afloat = (idle+leak*(rb+rs))*rd/(rb+rs+rd)
    matched = solve(q[:-1]+(star,))
    assert 0 < star < 2.3 and abs(matched["signal_uA"]) < 1e-8
    assert abs(matched["adc_V"]-afloat) < 1e-12
    assert code(afloat, ref) == matched["count"] == normal["missing_sig_count"]

    probes = {"v(adc)": normal["adc_V"], "v(wire)": normal["wire_V"],
              "v(vp)": normal["module_V"], "i(vsig)": -normal["signal_uA"]*1e-6,
              "v(hi)": hi, "v(ahi)": ahi, "i(vhi)": (hi-sig)/hs,
              "i(vmeter)": (ref-hi)/rp, "v(alo)": alo, "i(vlo)": -sig/hs,
              "v(wstar)": star, "v(wopen)": star, "v(astar)": afloat,
              "v(aopen)": afloat, "i(vstar)": 0.}
    # Broken return conductor. HS and HB still load the module rail.
    # An independent parasitic resistance feeds the board end from V+.
    source = (idle*(hb+hs)+sig*rp)/(hb+hs+rp)
    source_r = rp*(hb+hs)/(hb+hs+rp)
    for name, parasitic in PARASITICS.items():
        r = source_r+parasitic+rs
        probes[f"v(a{name})"] = (source+leak*r)*rd/(r+rd)
    return probes


def check_controls(cases):
    def counts(probe, subset):
        return [code(p[probe], q[0]) for q, p in subset]

    hi, lo = counts("v(ahi)", cases), counts("v(alo)", cases)
    assert len(hi) == 512 and bounds(hi) == [825, 842] and set(lo) == {0}
    assert all(5 < c < 1018 for c in hi)
    sink = bounds(p["i(vhi)"]*1e6 for _, p in cases)
    source = bounds(-p["i(vlo)"]*1e6 for _, p in cases)
    pptc = bounds(p["i(vmeter)"]*1e3 for _, p in cases)
    assert 1067 < sink[1] < 1068 and 494 < source[1] < 495 and 7.25 < pptc[1] < 7.26
    print("PASS model IN=V+ counts", bounds(hi), "SIG sink uA", sink, "PPTC mA", pptc,
          "IN=GND counts", bounds(lo), "SIG source uA", source)

    # The matching source replaces the last coordinate of q.
    unique = [(q, p) for q, p in cases if q[-1] == 0]
    assert len(unique) == 256 and bounds(counts("v(aopen)", unique)) == [171, 181]
    example = controls(EXAMPLE, solve(EXAMPLE))
    assert abs(example["v(wstar)"]-1.0477777462) < 1e-10
    assert code(example["v(astar)"], EXAMPLE[0]) == 176
    print("PASS model invisible SIG opens", len(unique), "matched SIG V",
          bounds(p["v(wstar)"] for _, p in unique), "example", example["v(wstar)"], "V, 176 counts")

    positive = [(q, p) for q, p in cases if q[7] == .3e-6]
    assert len(positive) == 256 and {code(q[6]*q[7], q[0]) for q, _ in positive} == {1}
    for name, expected, above in (("p47", [5, 6], 240), ("p40", [6, 7], 256)):
        values = counts(f"v(a{name})", positive)
        assert bounds(values) == expected and sum(c > 5 for c in values) == above
        print("PASS model broken wire", PARASITICS[name], "ohm to V+, +0.30 uA, counts",
              expected, "above 5:", above, "/", len(values))

    # Independent channels share AVcc. Do not mix 4.5 and 5 V endpoints.
    for ref, sig, expected in ((4.5, 0., [30, 33]), (5., 0., [30, 33]),
                               (4.5, 2.3, [381, 387]), (5., 2.3, [346, 352])):
        group = [(q, p) for q, p in cases if q[0] == ref and q[-1] == sig]
        assert len(group) == 128 and bounds(counts("v(adc)", group)) == expected
        print("PASS model common AVcc", ref, "V, same SIG", sig, "V, counts", expected)
    pair = [(q, p) for q, p in cases if q[:3] == (4.5, 7.3, .006) and q[4] == 101000.
            and q[-1] == 2.3 and (q[3], q[5], q[6], q[7]) in
            ((4747., 4747., 21780., -.3e-6), (4653., 4653., 22220., .3e-6))]
    assert sorted(counts("v(adc)", pair)) == [381, 387]
    assert sorted(round(p["v(adc)"], 6) for _, p in pair) == [1.678680, 1.700979]


def network(q, matched_sig):
    """Seven independent circuits sharing only the ideal reference and GND."""
    ref, rp, load, hs, hb, rs, rd, leak, sig = q
    parts = {"vref rail 0": ref, "vmeter rail meter": 0.}
    for branch in ("", "hi", "lo", "star", "open", *PARASITICS):
        vp, wire, adc = "vp"+branch, "w"+branch, "a"+branch
        rail = "rail"
        if not branch:
            wire, adc = "wire", "adc"
        elif branch == "hi":
            vp = wire = "hi"
            rail = "meter"
        elif branch == "lo":
            wire = "0"
        parts[f"rp{branch} {rail} {vp}"] = rp
        parts[f"iload{branch} {vp} 0"] = load
        if branch != "hi":
            parts[f"rhb{branch} {vp} {wire}"] = hb
        if branch != "open":
            src = branch or "sig"
            parts[f"v{src} s{src} 0"] = matched_sig if branch == "star" else sig
            parts[f"rhs{branch} s{src} {wire}"] = hs
        if branch in PARASITICS:
            wire = "in"+branch
            parts[f"rpar{branch} {vp} {wire}"] = PARASITICS[branch]
        parts[f"rseries{branch} {wire} {adc}"] = rs
        parts[f"rdown{branch} {adc} 0"] = rd
        parts[f"ileak{branch} 0 {adc}"] = leak
    return parts


def spice(cases):
    local = HERE.parents[1]/".local-tools/nglocal/bin/ngspice"
    exe = os.getenv("NGSPICE") or (str(local) if local.is_file() else shutil.which("ngspice"))
    if not exe:
        raise SystemExit("Use NGSPICE to select an installed local executable.")
    cases = cases + [(EXAMPLE, controls(EXAMPLE, solve(EXAMPLE)))]
    probes = list(cases[0][1])
    assert len(probes) == 17 and sum(name.startswith("v(a") for name in probes) == 7
    parts = network(cases[0][0], cases[0][1]["v(wstar)"])
    deck = """W01 Rev D, remote bias and synthetic DC controls
.options reltol=1e-9 vntol=1e-10 abstol=1e-14
"""
    deck += "".join(f"{part} {x:.16g}\n" for part, x in parts.items())
    deck += """.control
set noaskquit
set appendwrite
set wr_singlescale
set numdgt=15
"""
    for q, expected in cases:
        updated = network(q, expected["v(wstar)"])
        assert updated.keys() == parts.keys()
        deck += "".join(f"alter {part.split()[0]} = {x:.16g}\n"
                        for part, x in updated.items() if x != parts[part])
        deck += "op\nwrdata volt.dat "+" ".join(probes)+"\ndestroy $curplot\n"
        parts = updated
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
    assert len(rows) == len(cases)
    dv, di = [], []
    for (q, expected), row in zip(cases, rows):
        values = list(map(float, row.split()[1:]))
        assert len(values) == len(probes) and all(map(math.isfinite, values))
        for name, actual in zip(probes, values):
            error = abs(actual-expected[name])
            (dv if name.startswith("v(") else di).append(error)
            if name.startswith("v(a"):
                assert code(actual, q[0]) == code(expected[name], q[0]), (q, name, actual)
    assert max(dv) < 1e-8 and max(di) < 1e-10
    print("PASS ngspice", len(rows)-1, "DC corners + 1 example, 7 circuits each,",
          len(probes), "probes, max errors", max(dv), "V,", max(di), "A")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="update harness.json")
    parser.add_argument("--spice", action="store_true", help="also compare DC with local ngspice")
    args = parser.parse_args()
    corners = [(q, solve(q)) for q in product(*GRID)]
    results = model(corners)
    cases = [(q, controls(q, normal)) for q, normal in corners]
    check_controls(cases)
    if args.spice:
        spice(cases)
    text = json.dumps(results, indent=2, allow_nan=False)+"\n"
    if args.report:
        REPORT.write_text(text, encoding="utf-8")
    elif REPORT.read_text(encoding="utf-8") != text:
        raise SystemExit("harness.json differs from recalculation")
    print("PASS remote bias", len(corners), "DC cases,", results["event_phases_tested"], "event phases")
