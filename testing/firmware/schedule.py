"""Mathematical comparison of three ideal 16-sample schedules, no hardware I/O."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path

REPORT = Path(__file__).with_suffix(".json")
PERIOD = 1_000_000  # microseconds
SLOTS = {
    "rev_c": [6250*j for j in range(16)],
    "rev_d": [6250*j for j in range(16)],
    "candidate": [125000*k + offset for k in range(8) for offset in (0, 59375)],
}
RS, C = 4700., 4.7e-6
PULLDOWN = {"rev_c": 100000., "candidate": 100000., "rev_d": 22000.}
PERIOD_US = {"rev_c": PERIOD, "candidate": PERIOD, "rev_d": 100000}
VREF, VIN = 5., 2.3
THRESHOLD = 6*VREF/1024


def network(name):
    rd = PULLDOWN[name]
    dc = rd/(RS+rd)
    return rd, dc, C*RS*dc


def rounded(value):
    return round(value, 10)


def train(n, pitch_us, f10):
    # Magnitude of an equally weighted geometric sum of length n. Evaluate
    # multiples of the sample rate directly to avoid a removable singularity.
    base = PERIOD*10
    turn = (pitch_us*f10) % base
    if turn == 0:
        return 1.
    x = math.pi * min(turn, base-turn) / base
    return abs(math.sin(n*x)/(n*math.sin(x)))


def response(name, f10):
    # Frequencies are exact integers in tenths of a hertz. Compute the
    # phasor average directly from the slots, then check by factorization.
    angles = [2*math.pi*((t*f10) % (PERIOD*10))/(PERIOD*10) for t in SLOTS[name]]
    discrete = math.hypot(math.fsum(map(math.cos, angles)), math.fsum(map(math.sin, angles)))/16
    expected = (train(16, 6250, f10) if name != "candidate" else
                train(8, 125000, f10) * train(2, 59375, f10))
    assert abs(discrete-expected) < 1e-12
    omega = 2*math.pi*f10/10
    rd, dc, tau = network(name)
    analog = dc/math.hypot(1, omega*tau)
    # Second form from the complex impedance of the shunt.
    assert abs(analog - abs(1/(1+RS*(1/rd+1j*omega*C)))) < 1e-12
    return analog, discrete, analog*discrete


def sweep(step):
    points = list(range(10, 20001, step))
    gains = {name: {i: response(name, i)[2] for i in points} for name in SLOTS}
    def peak(values, lo, hi):
        i = max((f for f in points if 10*lo <= f <= 10*hi), key=values.get)
        return {"Hz": i/10, "gain_V_per_V": rounded(values[i])}
    bands = [(1, 2000), (10, 2000), (20, 2000), (100, 2000)]
    if step == 1:
        bands += [(49.5, 50.5), (59.5, 60.5)]
    delta = {i: gains["candidate"][i]-gains["rev_c"][i] for i in points}
    return {
        "step_Hz": step/10, "points_per_schedule": len(points),
        "peak_by_band": [
            {"band_Hz": [lo, hi], **{k: peak(v, lo, hi) for k, v in gains.items()}}
            for lo, hi in bands],
        "candidate_higher_points": sum(x > 1e-10 for x in delta.values()),
        "candidate_lower_points": sum(x < -1e-10 for x in delta.values()),
        "equal_within_1e_10_points": sum(abs(x) <= 1e-10 for x in delta.values()),
    }


def events(name, mode):
    # Same settled state and threshold as testing/analog/windows.py. Use
    # only ideal A0 slots. No instruction, ADC or UART durations are added.
    rd, dc, tau = network(name)
    initial = dc*VIN
    period_ms = PERIOD_US[name]//1000
    duration, tc = (500., tau) if mode == "zero" else (2500., rd*C)
    tc_ms = tc*1000
    crossing = tc_ms*math.log(initial/THRESHOLD)
    low_at_end = initial*math.exp(-duration/tc_ms)
    recovery = duration+1000*tau*math.log((initial-low_at_end)/(initial-THRESHOLD))
    assert crossing < duration < recovery < duration + 1.
    reads = [k*period_ms+t/1000 for k in range(1+4000//period_ms) for t in SLOTS[name]]
    assert period_ms-1+recovery < reads[-1]
    first, last = [], []
    for start in range(period_ms):
        index = bisect_right(reads, start+crossing)
        hit = index if reads[index] < start+recovery else None
        # Cross-check ALL offsets by independent voltage evaluation and
        # 10-bit ADC flooring, including the voltage after the event ends.
        direct = None
        for j, sample in enumerate(reads):
            dt = sample-start
            if dt < 0:
                continue
            v = (initial*math.exp(-dt/tc_ms) if dt <= duration else
                 initial+(low_at_end-initial)*math.exp(-(dt-duration)/(1000*tau)))
            if math.floor(1024*v/VREF) <= 5:
                direct = j
                break
            if dt > duration:
                break
        assert direct == hit, (mode, start, direct, hit)
        if hit is not None:
            first.append(reads[hit]-start)
            last.append(reads[hit//16*16+15]-start)
    return {
        "mode": mode, "duration_ms": int(duration),
        "below_6_interval_ms_exclusive": [rounded(crossing), rounded(recovery)],
        "hits": len(first), "misses": period_ms-len(first),
        "first_hit_delay_ms": [min(first), max(first)],
        "hit_group_last_A0_delay_ms": [min(last), max(last)],
        "hit_group_last_A0_after_event_count": sum(d > duration for d in last),
    }


def analyze():
    data = {
        "scope": "Ideal mathematical targets only. No firmware, HEX, measured timing or hardware.",
        "model": {"Rseries_ohm": RS, "C_F": C,
                  "settled_input_V": VIN, "AVcc_V": VREF,
                  "event_phase_step_ms": 1, "source": "ideal low impedance at IN, no remote bias"},
        "schedules": {}, "sweeps": [sweep(10), sweep(1)], "selected_frequencies": [],
    }
    for name, slots in SLOTS.items():
        assert len(slots) == len(set(slots)) == 16 and slots == sorted(slots)
        period = PERIOD_US[name]
        rd, dc, tau = network(name)
        intervals = [b-a for a, b in zip(slots, slots[1:]+[period])]
        assert slots[0] == 0 and max(intervals) == intervals[-1]
        cases = [events(name, mode) for mode in ("zero", "open")]
        assert [c["hits"] for c in cases] == ([503, 565] if name == "rev_c" else [period//1000]*2)
        data["schedules"][name] = {
            "period_us": period, "phases_per_event": period//1000, "Rdown_ohm": rd,
            "gain_dc": rounded(dc), "drive_tau_ms": rounded(tau*1000),
            "open_tau_ms": rounded(C*rd*1000),
            "A0_targets_us": slots, "cross_group_gap_us": intervals[-1],
            "max_gap_us": max(intervals), "last_A0_us": slots[-1], "events": cases,
        }
    for i in (10, 80, 159, 160, 161, 240, 320, 490, 495, 499, 500, 501, 505, 510,
              590, 595, 599, 600, 601, 605, 610, 1040, 1598, 1600, 3200, 20000):
        row = {"Hz": i/10}
        for name in SLOTS:
            analog, discrete, combined = response(name, i)
            row[name] = {"analog_V_per_V": rounded(analog), "mean_gain": rounded(discrete),
                         "total_V_per_V": rounded(combined)}
            if i in (500, 600) or (name == "candidate" and i == 1600):
                assert combined < 1e-12
        data["selected_frequencies"].append(row)
    return data


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare saved results without writing")
    args = parser.parse_args()
    result = analyze()
    encoded = json.dumps(result, indent=2, allow_nan=False)+"\n"
    if args.check:
        if REPORT.read_text(encoding="utf-8") != encoded:
            raise SystemExit("schedule.json differs from recalculation")
    else:
        REPORT.write_text(encoded, encoding="utf-8")
    print("PASS ideal schedules, 2000 + 19991 frequency points per schedule, 4200 event phases")
