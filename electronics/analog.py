"""Offline W01 Rev D DC and first-order RC checks. Python standard library only."""
import argparse
import csv
from itertools import product
import json
from math import isclose, isfinite, log, pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE / "analog.json"
RS, RD, C = 4700., 22000., 4.7e-6
COLD = (7.3, 11.1)
R_EXAMPLE = sum(COLD) / 2  # arithmetic midpoint, not a typical value
R_POST = 22.0              # R1max condition only
RAILS = (4.5, 4.75, 5.)
SOURCES = (0., 1000., 10000.)
ADC_STEPS = 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(a, b):
    require(isclose(a, b, rel_tol=1e-10, abs_tol=1e-12), f"{a} != {b}")


def solve(fixed, edges, loads=None):
    """Solve resistive nodal equations in V, ohm, A. Positive loads sink current."""
    loads = loads or {}
    free = sorted({x for p, q, _ in edges for x in (p, q)} - fixed.keys())
    n = len(free)
    ix = {x: i for i, x in enumerate(free)}
    a = [[0.] * n + [-loads.get(x, 0.)] for x in free]
    for p, q, r in edges:
        require(isfinite(r) and r > 0, "invalid resistance")
        for i, j in ((p, q), (q, p)):
            if i in ix:
                row = a[ix[i]]
                row[ix[i]] += 1 / r
                if j in ix:
                    row[ix[j]] -= 1 / r
                else:
                    row[-1] += fixed[j] / r
    for k in range(n):
        pivot = max(range(k, n), key=lambda i: abs(a[i][k]))
        require(abs(a[pivot][k]) > 1e-15, "floating node")
        a[pivot], a[k] = a[k], a[pivot]
        a[k] = [v / a[k][k] for v in a[k]]
        for i in range(n):
            if i != k:
                a[i] = [x - a[i][k] * y for x, y in zip(a[i], a[k])]
    v = dict(fixed, **{name: a[i][-1] for name, i in ix.items()})
    for name in free:
        leaving = sum((v[name] - v[q if p == name else p]) / r
                      for p, q, r in edges if name in (p, q))
        close(leaving, -loads.get(name, 0.))
    return v


def corners(value):
    return (0.99 * value, 1.01 * value)


def span(values):
    values = list(values)
    return [min(values), max(values)]


def adc(v, avcc):
    return min(1023., max(0., ADC_STEPS * v / avcc))


def divider(rf, upper, lower, inputs, rail=5., avcc=5.):
    """J+. One supply leg with PPTC. Any number of inputs share one tap."""
    fixed = {"0": 0., "V5": rail}
    edges = [("V5", "P", rf)]
    tap = "S" if upper else "P"
    if upper:
        edges.append(("P", tap, upper))
    if lower:
        edges.append((tap, "0", lower))
    else:
        fixed[tap] = 0.
    for i, (rs, rd) in enumerate(inputs):
        edges.extend([(tap, str(i+1), rs), (str(i+1), "0", rd)])
    v = solve(fixed, edges)
    # Independent series/parallel reduction for the shared, loaded divider.
    g = sum(1 / (rs + rd) for rs, rd in inputs)
    vs = rail / (1 + (rf + upper) * (g + 1 / lower)) if lower else 0.
    close(v[tap], vs)
    current = (rail - v["P"]) / rf
    close(current, (rail - vs) / (upper + rf))
    codes = []
    for i, (rs, rd) in enumerate(inputs):
        vx = v[str(i+1)]
        close(vx, vs * rd / (rs + rd))
        codes.append(adc(vx, avcc))
    return dict(signal_V=v[tap], count=codes, branch_mA=current * 1000)


def dry_check(n):
    def test(rf, top=1000., bottom=1000., inputs=((RS, RD),)*n):
        return divider(rf, top, bottom, inputs)
    limits = []
    for rf, top, bottom, *branches in product(
            COLD, corners(1000), corners(1000), *([corners(RS), corners(RD)] * n)):
        limits.append(test(rf, top, bottom, list(zip(branches[::2], branches[1::2]))))
    result = dict(example=test(R_EXAMPLE), corner_cases=len(limits),
                  count_at_corners=span(k for row in limits for k in row["count"]),
                  R1max_example_count=test(R_POST)["count"][0])
    if n == 2:
        result["max_pair_difference_at_corners"] = max(
            abs(row["count"][0] - row["count"][1]) for row in limits)
    for rail in RAILS:
        row = divider(R_EXAMPLE, 1000., 1000., [(RS, RD)] * n, rail, rail)
        close(row["count"][0], result["example"]["count"][0])
    return result


def potentiometer():
    out = []
    for t in (0., .25, .5, .75, 1.):
        def test(rf, rs, rd):
            return divider(rf, 10000 * (1-t), 10000 * t, [(rs, rd)])
        row = test(R_EXAMPLE, RS, RD)
        limits = (test(*args)["count"][0] for args in product(COLD, corners(RS), corners(RD)))
        out.append(dict(tap_fraction=t, signal_V=row["signal_V"],
                        count=row["count"][0], branch_mA=row["branch_mA"],
                        count_at_corners=span(limits)))
    return out


def source(impedance, rs, rd, volts=2.3):
    # Zero source impedance is represented by a known terminal voltage.
    fixed = {"0": 0., "E": volts}
    edges = [("adc", "0", rd)]
    if impedance is not None:
        terminal = "S" if impedance else "E"
        if impedance:
            edges.append(("E", "S", impedance))
        edges.append((terminal, "adc", rs))
    v = solve(fixed, edges)["adc"]
    close(v, 0. if impedance is None else volts * rd / (impedance + rs + rd))
    return v


def rc(impedance, rs, rd, cap):
    # Turn off the ideal voltage source. Inject 10 uA at the capacitor node.
    edges = [("adc", "0", rd)]
    if impedance is not None:
        edges.append(("adc", "0", rs + impedance))
    req = solve({"0": 0.}, edges, {"adc": -1e-5})["adc"] / 1e-5
    close(req, rd if impedance is None else rd * (rs + impedance) / (rd + rs + impedance))
    tau = req * cap
    return dict(tau_ms=1000*tau, pole_Hz=1/(2*pi*tau),
                full_step_to_half_LSB_ms=1000*tau*log(2*ADC_STEPS))


def channel(z):
    v = source(z, RS, RD)
    limits = [rc(z, rs, rd, cap) for rs, rd, cap in
              product(corners(RS), corners(RD), (.9*C, 1.1*C))]
    return dict(source_ohm=z if z is not None else "open", adc_V=v,
                count_by_AVcc=[adc(v, ref) for ref in RAILS], **rc(z, RS, RD, C),
                at_corners={k: span(t[k] for t in limits) for k in limits[0]})


def power(rf, ma):
    # Each module represented by a constant current load on its own rail.
    i = ma / 1000
    voltages = []
    for rail in RAILS:
        v = solve({"V5": rail}, [("V5", "P", rf)], {"P": i})["P"]
        close(v, rail - i * rf)
        voltages.append(v)
    close(voltages[-1] * i + i*i*rf, RAILS[-1] * i)
    return dict(PPTC_ohm=rf, load_mA=ma, drop_mV=rf*ma, loss_mW=i*i*rf*1000,
                load_V_by_V5=voltages, module_mW_at_V5_5V=ma*voltages[-1])


def model():
    gains = [source(0, rs, rd, 1.) for rs, rd in product(corners(RS), corners(RD))]
    low_z = source(0, RS, RD, 1.)
    # Illustrative bias current, not an ATmega specification or design limit.
    leakage = solve({"0": 0.}, [("adc", "0", RD)], {"adc": -0.3e-6})["adc"]
    close(leakage, .3e-6 * RD)
    require(adc(5., 5.) == 1023 and adc(0., 5.) == 0, "ADC range error")
    require(round(adc(source(0, RS, RD, 5.), 5.)) == 844, "gain regression")
    return dict(revision="W01 Rev D", scope="Ideal DC and first-order RC model only",
                assumptions=dict(Rseries_ohm=RS, Rdown_ohm=RD, C_nF=C*1e9,
                                 tolerance_R_pct=1, tolerance_C_pct=10,
                                 PPTC_initial_ohm=COLD, example_ohm=R_EXAMPLE,
                                 R1max_sensitivity_ohm=R_POST,
                                 V5_or_AVcc_V=RAILS, open_circuit_signal_V=2.3),
                low_Z_gain=low_z, low_Z_gain_corners=span(gains),
                low_Z_gain_relative_error_pct=span(100*(g/low_z-1) for g in gains),
                source_cases=[channel(z) for z in (*SOURCES, None)],
                open_input_hypothesis=dict(injected_uA=.3, adc_V=leakage,
                                           count_at_AVcc_5V=adc(leakage, 5.)),
                common_1k_dual=dry_check(2), common_1k_single=dry_check(1),
                ideal_B10k=potentiometer(),
                initial_PPTC=[power(r, i) for r, i in product(COLD, (3, 6))],
                R1max_sensitivity=power(R_POST, 6))


def verify_pins():
    """Cross-check the generated pin schedule without importing the board generator."""
    with (HERE / "pins.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    pins = {(r["reference"], int(r["pad"])): r for r in rows}
    require(len(pins) == len(rows), "duplicate pin")
    def net(ref, pad):
        return pins[ref, pad]["net"]
    def pair(ref, a, b, value=None):
        require({net(ref, 1), net(ref, 2)} == {a, b}, f"wrong nets: {ref}")
        if value:
            require(pins[ref, 1]["part"].lower() == value.lower(), f"wrong value: {ref}")
    require(net("U1", 27) == "V5", "wrong V5 source")
    for i, ch in enumerate("AB", 1):
        power_net, adc_net, sig = "V"+ch, "ADC_"+ch, "IN_"+ch
        require([net("J"+str(i), n) for n in (1, 2, 3)] == ["GND", power_net, sig],
                f"wrong terminal: J{i}")
        require(net("U1", 18+i) == adc_net, f"wrong ADC: A{i-1}")
        pair("F"+str(i), "V5", power_net, "PPTC 50mA")
        pair("C"+str(i+2), power_net, "GND", "100n")
        pair("C"+str(i), adc_net, "GND", "4.7u")
        pair("R"+str(i*2+2), sig, adc_net, "4.7k")
        pair("R"+str(i*2+3), adc_net, "GND", "22k")
    for name, count in (("VA", 3), ("VB", 3), ("V5", 3), ("ADC_A", 4), ("ADC_B", 4),
                        ("IN_A", 2), ("IN_B", 2)):
        require(sum(r["net"] == name for r in rows) == count, f"extra or missing load: {name}")


def rounded(x):
    if isinstance(x, float):
        return round(x, 8)
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    return x


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="refresh analog.json after checking pins")
    args = cli.parse_args()
    report = rounded(model())
    verify_pins()
    if args.write:
        REPORT.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    require(report == json.loads(REPORT.read_text(encoding="utf-8")), "stale analog.json")
    print("PASS W01 Rev D: DC nodal vs divider, RC, PPTC power, tolerance corners, pins.csv")
