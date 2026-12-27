"""Offline C++11 host simulation. Only writes inside testing/firmware/."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
INO = HERE.parents[1] / "firmware" / "W01"
SOURCE = [INO / "W01.ino", INO / "W01Core.h", HERE / "Arduino.h", HERE / "stress.cpp"]
REPORT = HERE / "result.json"


def digests():
    return {s.name: hashlib.sha256(s.read_bytes()).hexdigest() for s in SOURCE}


def build_and_run():
    before = digests()
    compiler = os.environ.get("CXX") or shutil.which("clang++") or shutil.which("c++")
    if not compiler:
        raise SystemExit("A local C++11 compiler is required")
    version = subprocess.check_output([compiler, "--version"], text=True).splitlines()[0]
    with tempfile.TemporaryDirectory(prefix=".stress-", dir=HERE) as tmp:
        env = dict(os.environ, TMPDIR=tmp, ASAN_OPTIONS="halt_on_error=1",
                   UBSAN_OPTIONS="halt_on_error=1", CLANG_MODULE_CACHE_PATH=tmp)
        binary = str(Path(tmp)/"stress")
        base = [compiler, "-std=c++11", "-O1", "-Wall", "-Wextra", "-Werror",
                "-Wpedantic", "-fno-omit-frame-pointer", "-I", str(HERE)]
        # Only probe trivial programs. A sanitizer finding during the real
        # test is fatal and can never cause a silent unsanitized fallback.
        for kinds in ("address,undefined", "undefined", "address", ""):
            flags = ["-fsanitize="+kinds, "-fno-sanitize-recover=all"] if kinds else []
            probe = subprocess.run(base + flags + ["-x", "c++", "-", "-o", binary],
                                   input="int main() {return 0;}\n", text=True,
                                   env=env, capture_output=True)
            if probe.returncode == 0 and not subprocess.run(
                    [binary], env=env, capture_output=True).returncode:
                break
        else:
            raise SystemExit("Compiler probe failed: "+probe.stderr)
        subprocess.run(base+flags+[str(HERE/"stress.cpp"), "-o", binary], check=True, env=env)
        payload = subprocess.check_output([binary], env=env, timeout=300, text=True)
    data = json.loads(payload)
    data["revision"] = "W01 Rev D"
    data["interval_ms"] = 100
    data["initial_epochs_ms"] = [4000000000, 0, 0]
    data["compiler"] = version
    data["sanitizers"] = kinds.split(",") if kinds else []
    data["scope"] = "Synthetic Arduino API, virtual clock and UART only. No board or HEX execution."
    if digests() != before:
        raise RuntimeError("A tested source changed during compilation or simulation")
    data["sources_sha256"] = before
    data["totals"] = {key: sum(run[key] for run in data["runs"])
                      for key in data["runs"][0] if key != "seed"}
    t = data["totals"]
    rejected = t["conversions_over_1s"] + t["invalid_adc_windows"] + t["late_windows"]
    if (t["complete_windows"] + rejected != t["cycles"]
            or t["emitted_rows"] + t["skipped_tx_full"] != t["complete_windows"]
            or not 64*t["complete_windows"] <= t["raw_reads"] <= 64*t["cycles"]):
        raise ValueError("inconsistent counters")
    data["status"] = "PASS"
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with saved simulation, do not write")
    args = parser.parse_args()
    result = build_and_run()
    if args.check:
        stored = json.loads(REPORT.read_text(encoding="utf8"))
        for key in ("revision", "interval_ms", "initial_epochs_ms", "runs", "boundaries", "tone_sweep", "sources_sha256", "totals"):
            if result[key] != stored[key]:
                raise SystemExit("Mismatch in "+key)
    else:
        REPORT.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
