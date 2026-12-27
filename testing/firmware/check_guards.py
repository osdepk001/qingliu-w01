"""Offline negative controls for Rev D, using only temporary source copies.

Each run activates one intentionally bad expression in the copy. A compile
failure, crash, timeout or arbitrary nonzero exit never counts as detection.
"""
from pathlib import Path
import os
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1] / "firmware"

# Label, exact original expression, deliberately incorrect replacement.
CASES = [
    ("miss_timeout_before_adc",
     "ms - windowTickMs >= w01::kWindowTimeoutMs", "false"),
    ("miss_timeout_after_adc",
     "millis() - windowTickMs >= w01::kWindowTimeoutMs", "false"),
    ("round_odd_start_deadline_up",
     "elapsed - offset > w01::kLateUs", "elapsed - offset > w01::kLateUs + (offset & 2U)"),
    ("ignore_delayed_first_pair",
     "elapsed - offset > w01::kLateUs", "offset != 0 && elapsed - offset > w01::kLateUs"),
    ("round_odd_finish_deadline_up",
     "offset + w01::kFinishUs", "offset + w01::kFinishUs + (offset & 2U)"),
    ("move_finish_deadline_with_lateness",
     "offset + w01::kFinishUs", "elapsed + w01::kFinishUs"),
    ("compare_absolute_flash_time",
     "ms - flashStartMs >= w01::kFlashMs", "ms >= flashStartMs + w01::kFlashMs"),
    ("compare_absolute_group_time",
     "startMs - windowData.startMs < w01::kIntervalMs", "startMs < windowData.startMs + w01::kIntervalMs"),
    ("skip_timer0_correction", "w01::sampleMs(ms, startUs)", "ms"),
    ("include_timestamp_division", "windowData.begin(startMs, micros())",
     "windowData.begin(startMs, startUs)"),
    ("accept_stale_grid_anchor",
     "windowData.startUs - startUs > w01::kLateUs", "false"),
    ("reuse_id_on_discard",
     "digitalWrite(kRangeLed, HIGH)", "(--sequence, digitalWrite(kRangeLed, HIGH))"),
    ("accept_short_tx_queue",
     "Serial.availableForWrite() < w01::kMaxCsvBytes",
     "Serial.availableForWrite() < w01::kMaxCsvBytes - 1"),
    ("clear_warning_on_group_start",
     "windowData.begin(startMs, micros())",
     "(digitalWrite(kRangeLed, LOW), windowData.begin(startMs, micros()))"),
    ("keep_warning_on_blocked_normal_group",
     "windowData.flags() ? HIGH : LOW",
     "(windowData.flags() || Serial.availableForWrite() < 61) ? HIGH : LOW"),
]
# Avoid deliberate SIGABRTs and OS crash reports. Mark only assertion failures.
CHECK = """
#include <cstdlib>
#include <cstdio>
#undef assert
#define assert(expr) do { if (!(expr)) { \\
  std::fprintf(stderr, "W01_ASSERT %s %d %s\\n", __func__, __LINE__, #expr); \\
  std::exit(71); } } while (false)
"""


def instrument():
    src = (FW / "W01/W01.ino").read_text()
    # Multiple independent mutations may touch the same expression.
    # Group them first, so each run changes exactly one condition.
    choices = {}
    for i, (label, old, wrong) in enumerate(CASES, 1):
        if src.count(old) != 1:
            raise ValueError("Review mutation after sketch changes: " + label)
        choices[old] = f"((guardMutant=={i}) ? ({wrong}) : ({choices.get(old, old)}))"
    for old, changed in choices.items():
        if src.count(old) != 1:
            raise ValueError("Overlapping changes: " + old)
        src = src.replace(old, changed)
    return '#include <cstdlib>\nstatic int guardMutant=std::atoi(std::getenv("W01_MUTANT"));\n' + src


def main():
    with tempfile.TemporaryDirectory(prefix=".guards-", dir=HERE) as tmp:
        base = Path(tmp)
        (base/"W01").mkdir()
        (base/"tests/fake").mkdir(parents=True)
        (base/"W01/W01.ino").write_text(instrument())
        (base/"W01/W01Core.h").write_bytes((FW/"W01/W01Core.h").read_bytes())
        for name in ("tests/test.cpp", "tests/fake/Arduino.h"):
            orig = (FW/name).read_text()
            (base/name).write_text(orig.replace("#include <string>", "#include <string>\n" + CHECK))
        env = dict(os.environ, TMPDIR=tmp, CLANG_MODULE_CACHE_PATH=tmp)
        subprocess.run([env.get("CXX", "c++"), "-std=c++11", "-Wall", "-Wextra",
                        "-Werror", "-Wpedantic", "-Itests/fake", "tests/test.cpp",
                        "-o", "guards"], cwd=tmp, env=env, check=True, timeout=90)
        for i, label in enumerate(["original"] + [case[0] for case in CASES]):
            res = subprocess.run([str(base/"guards")], cwd=tmp, env=dict(env, W01_MUTANT=str(i)),
                                 text=True, capture_output=True, timeout=15)
            if i == 0:
                if res.returncode or "Rev D PASS" not in res.stdout:
                    raise SystemExit("Unmodified behavior failed: " + res.stderr)
                continue
            if res.returncode != 71 or not res.stderr.startswith("W01_ASSERT "):
                raise SystemExit(f"Mutation {label} was not caught by an assertion: {res.stderr}")
            print(label, "->", res.stderr.strip())
        print(f"PASS normal behavior, {len(CASES)} of {len(CASES)} negative controls detected")


if __name__ == "__main__":
    main()
