"""Replay Rev D simulator UART bytes via private PTYs. No hardware access."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

if not __debug__:
    raise SystemExit("Run without -O.")
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("w01_pty", here / "serial/run.py")
port = importlib.util.module_from_spec(spec)
spec.loader.exec_module(port)

payload = (here / "emulator/simulated_uart.csv").read_bytes()
head, *lines = payload.splitlines()
eol = b"\r\n"
assert head == port.HEADER, "需要 Rev D 十列模拟器输出"
assert len(lines) == 13 and payload == eol.join([head, *lines, b""]), "检查模拟行数及 CRLF"
assert lines[1].split(b",")[2:4] == [b"404", b"404"]
assert all(port.parse(row)[0] is None for row in lines)
assert [int(row.split(b",")[1]) for row in lines] == list(range(100, 1301, 100))
cases = []


def trial(tag, contents, accepted, **stats):
    data = eol.join([head, *contents, b""])
    # 13-byte writes and 7-byte reads deliberately break every full record.
    plan = [(idx * .002, data[pos:pos+13]) for idx, pos in enumerate(range(0, len(data), 13))]
    plan.append((plan[-1][0] + .15, b""))
    checks = dict(headers=1, valid=len(accepted), stop="disconnect", missing=0,
                  crc_errors=0, flag_errors=0, stats_errors=0, legacy_errors=0,
                  format_errors=0, too_long=0, incomplete=0, long_intervals=0, silences=0)
    checks.update(stats)
    result = port.pty_trial(tag, plan, accepted, checks, 2)
    assert result["passed"], result
    assert not any(w["count"] for w in result["observed"]["wires"])
    cases.append(result)


def replace_second(row):
    return [lines[0], row, *lines[2:]]


removed = [lines[0], *lines[2:]]
trial("clean", lines, lines)
trial("one_record_removed", removed, removed, missing=1)

# Flip only a single character in a plausible ADC value. Leave the original CRC.
changed = lines[1].replace(b",404,404,", b",405,404,", 1)
assert sum(a != b for a, b in zip(lines[1], changed)) == 1 and len(changed) == len(lines[1])
trial("valid_digit_change_rejected", replace_second(changed), removed, missing=1, crc_errors=1)

# Calculate fresh checksums to ensure field validation runs independently of CRC.
_, fields = port.parse(lines[1])
bad_flags = port.frame(*fields[:4], fields[4] ^ 1, *fields[5:])
bad_extrema = port.frame(*fields[:5], 404, 1023, *fields[7:])
legacy = b",".join(lines[1].split(b",")[:5])
trial("inconsistent_flags_rejected", replace_second(bad_flags), removed, missing=1, flag_errors=1)
trial("impossible_extrema_rejected", replace_second(bad_extrema), removed, missing=1, stats_errors=1)
trial("legacy_five_columns_rejected", replace_second(legacy), removed, missing=1, legacy_errors=1)

spikes = (here / "emulator/simulated_spikes.csv").read_bytes()
spike_head, *spike_lines = spikes.splitlines()
assert spike_head == head and spikes == eol.join([head, *spike_lines, b""])
parsed = [port.parse(row)[1] for row in spike_lines]
assert all(r and 5 < r[2] < 1018 and 5 < r[3] < 1018 for r in parsed)
assert [r[4] for r in parsed] == [1, 8, 9, 15, 0]
trial("spikes_with_in_range_means", spike_lines, spike_lines, flagged=4)

detected = cases[2]["observed"]["crc_errors"] == 1 and cases[2]["observed"]["valid"] == 12
assert detected
report = dict(mode="Rev D HEX emulator UART replay to private PTYs only",
              physical_device_tested=False, profile="38400 8N1",
              sha256=hashlib.sha256(payload).hexdigest(), before=lines[1].decode(),
              spikes_sha256=hashlib.sha256(spikes).hexdigest(), spike_flags=[r[4] for r in parsed],
              after=changed.decode(), silent_change_detected=detected,
              passed=all(c["passed"] for c in cases), tests=cases)
if "--report" in sys.argv:
    (here / "roundtrip.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print("PASS Rev D PTY replay:", len(lines), "records,", len(cases),
      "scenarios. 404 -> 405 rejected by CRC.")
