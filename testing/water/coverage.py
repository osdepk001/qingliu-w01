"""Ideal E sample grid, 8,000 phases per pulse length, no physical stimuli."""
import math
import model as water


PHASES = 8000
DURATIONS = (5, 25, 50, 100, 150, 200, 300, 350, 400, 450, 500, 600, 750, 1200)
PAIR, PERIOD = water.PAIR, water.PERIOD
assert PERIOD == 16*PAIR


def trial(mode, q, threshold, duration):
    normal, fault = water.solve(q, "normal"), water.solve(q, mode)
    low = threshold == water.LOW
    # Use continuous voltages to find the interval with a qualifying ADC code.
    # For a low result the strict boundary lies one count above the limit.
    limit = (threshold+int(low))*q.ref/1024
    v0, v1 = normal.adc, fault.adc
    tau, recovery = fault.req*4.7e-3, normal.req*4.7e-3
    vend = v1+(v0-v1)*math.exp(-duration/tau)

    def voltage(t):
        if t < 0:
            return v0
        if t >= duration:
            return v0+(vend-v0)*math.exp((duration-t)/recovery)
        return v1+(v0-v1)*math.exp(-t/tau)

    def hit(v):
        n = water.code(v, q.ref)
        return n <= threshold if low else n >= threshold

    assert not hit(v0) and ((v1 < v0) == low)
    if hit(vend):
        start = tau*math.log((v0-v1)/(limit-v1))
        end = duration+recovery*math.log((vend-v0)/(limit-v0))
        assert 0 < start <= duration <= end
    else:
        # Monotone charge then monotone recovery. No sample can reach the threshold.
        start = end = None

    single = persistent = 0
    for i in range(PHASES):
        phase = PERIOD*i/PHASES
        if start is None:
            first, last = 1, 0
        else:
            a, b = (phase+start)/PAIR, (phase+end)/PAIR
            first = math.floor(a)+1 if low else math.ceil(a)
            last = math.ceil(b)-1 if low else math.floor(b)
        # Three aligned groups require 48 samples, starting at a group boundary.
        first_group = (first+15)//16
        once = first <= last
        three = last >= 16*first_group+47
        if start is not None:
            assert not hit(voltage((first-1)*PAIR-phase))
            assert not hit(voltage((last+1)*PAIR-phase))
            assert hit(voltage(first*PAIR-phase)) == once
            assert hit(voltage(last*PAIR-phase)) == once
        if i % 97 == 0 or i == PHASES-1:
            # A separate brute-force digitized trace checks group alignment,
            # including the residual tail following a short pulse.
            raw = [hit(voltage(k*PAIR-phase)) for k in range((duration//PERIOD+8)*16)]
            assert not raw[-1] and once == any(raw)
            assert three == any(all(raw[k:k+48]) for k in range(0, len(raw)-47, 16))
        single += once
        persistent += three
    assert 0 <= persistent <= single <= PHASES
    return single, persistent


def run():
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    levels = {"high": water.HIGH, "rail": water.RAIL, "low": water.LOW}
    cases = [(m, q, levels[water.EXPECTED[m]]) for m, q in water.pulse_cases()]
    cases += [("return_68k", water.Point(sig=2.3, leak=.3e-6), water.LOW),
              ("rail", water.Point(), water.HIGH)]
    print("duration_ms", *DURATIONS)
    results = {}
    for m, q, threshold in cases:
        key = (m, threshold)
        rows = [trial(m, q, threshold, duration) for duration in DURATIONS]
        assert key not in results
        results[key] = dict(zip(DURATIONS, rows))
        print(m, threshold, *(f"{one}/{three}" for one, three in rows))
        assert all(a <= x and b <= y for (a, b), (x, y) in zip(rows, rows[1:]))
        if m == "return_68k":
            assert all(row == (0, 0) for row in rows)
        else:
            assert rows[0][1] == 0 and rows[-1] == (PHASES, PHASES)
    for t in DURATIONS:
        high = results["rail", water.HIGH][t]
        severe = results["rail", water.RAIL][t]
        assert all(h >= r for h, r in zip(high, severe))
    assert results["sig_open", water.HIGH][400] == (8000, 3474)
    assert results["return_4700k", water.LOW][150] == (7120, 0)
    assert results["return_4700k", water.LOW][500] == (8000, 5507)
    assert results["return_220k", water.LOW][600] == (8000, 5208)
    assert results["rail", water.RAIL][350] == (8000, 2600)
    assert results["rail", water.HIGH][350] == (8000, 4741)
    print("PASS ideal RC phase sweep,", len(cases)*PHASES*len(DURATIONS),
          "threshold evaluations, values are single/three-full-group hits")


if __name__ == "__main__":
    run()
