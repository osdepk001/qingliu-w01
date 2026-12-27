#!/usr/bin/env python3
"""W01 local serial monitor. No arguments -> synthetic PTY tests only."""
import argparse
import binascii
from contextlib import contextmanager
import errno
import fcntl
import json
import os
from pathlib import Path
import pty
import re
import select
import stat
import sys
import termios as tc
import threading
import time

HEADER = b"seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16"
UINT32_MAX = 2**32 - 1
COLUMNS = re.compile(rb"(?:(?:0|[1-9][0-9]{0,9}),){9}[0-9A-F]{4}")
# Longest Rev D frame has 59 ASCII bytes, CR and LF.
MAX_BEFORE_LF = 60
GROUP_MS = 100
LONG_MS = 180
SILENCE_S = .45
STARTUP_S = 3.5
REPORT = Path(__file__).resolve().with_name("result.json")


def crc16(body):
    """CRC-16/IBM-3740 over the first nine ASCII fields only."""
    return f"{binascii.crc_hqx(body, 0xFFFF):04X}".encode("ascii")


def frame(*fields):
    """Build one synthetic record, excluding its CRLF delimiter."""
    body = ",".join(map(str, fields)).encode("ascii")
    return body + b"," + crc16(body)


def feasible(mean, low, high):
    return low <= high and (15*low+high+8)//16 <= mean <= (15*high+low+8)//16


def parse(line):
    """Returns (error class, None) or (None, 9 integers). No invalid row escapes."""
    if len(line) > MAX_BEFORE_LF - 1:
        return "format_errors", None
    if line.count(b",") == 4:
        return "legacy_errors", None
    if not COLUMNS.fullmatch(line):
        return "format_errors", None
    body, checksum = line.rsplit(b",", 1)
    if checksum != crc16(body):
        return "crc_errors", None
    values = tuple(map(int, body.split(b",")))
    seq, ms, a, b, flags, lo0, hi0, lo1, hi1 = values
    if max(seq, ms) > UINT32_MAX or max(a, b, lo0, hi0, lo1, hi1) > 1023:
        return "format_errors", None
    if not feasible(a, lo0, hi0) or not feasible(b, lo1, hi1):
        return "stats_errors", None
    # Bit 4 is a CRC-covered firmware profile, not an alarm.
    profile = flags & 16
    lower, upper = (120, 560) if profile else (5, 1018)
    expected = (profile | (lo0 <= lower) | ((hi0 >= upper) << 1) |
                ((lo1 <= lower) << 2) | ((hi1 >= upper) << 3))
    if flags != expected:
        return "flag_errors", None
    return None, values


WATER_LABEL = {"low":"低端异常，检查回板线、供电或接地",
               "high":"高端异常，检查模块 SIG 与偏置连接",
               "rail":"异常高值，检查 IN 是否接近本路正极"}


def water_group(wire, lo, hi):
    """Qualify full groups. A rail group also counts as a high group."""
    previous = wire.get("kind", "")
    for key, applies in (("low", hi <= 120), ("high", lo >= 560),
                         ("rail", lo >= 720), ("recovery", lo > 120 and hi < 560)):
        wire[key] = min(3, wire.get(key, 0) + 1) if applies else 0
    current = previous
    if wire["recovery"] == 3:
        current = ""
    elif wire["low"] == 3:
        current = "low"
    elif wire["rail"] == 3:
        current = "rail"
    elif wire["high"] == 3 and previous != "rail":
        current = "high"
    if not current:
        wire["recovery"] = 0
    if not previous and current:
        wire["count"] += 1
    wire.update(kind=current, active=bool(current))
    return previous, current


class WireMonitor:
    """D dry/legacy and E water adapter profiles. Pass already parsed, CRC-checked records."""

    def __init__(self):
        self.wires = [dict(active=False, count=0, low=0, recovery=0) for _ in range(2)]
        self.previous = None
        self.ds = self.dt = 0

    def interrupt(self):
        # An unknown interval is not evidence of recovery.
        for wire in self.wires:
            wire.update(active=False, low=0, recovery=0)
            if "kind" in wire:
                wire.update(high=0, rail=0, kind="")

    def add(self, fields):
        seq, ms = fields[:2]
        if self.previous is not None:
            if (fields[4] ^ self.previous[4]) & 16:
                self.interrupt()
                raise ValueError("profile_changed")
            self.ds = (seq - self.previous[0]) & UINT32_MAX
            self.dt = (ms - self.previous[1]) & UINT32_MAX
            if not (0 < self.ds < 2**31 and self.ds * GROUP_MS <= self.dt < 2**31):
                self.interrupt()
                raise ValueError("order_or_reset")
            if self.ds > 1 or self.dt > LONG_MS:
                self.interrupt()
        self.previous = fields
        result = dict(wireMask=0, wireStart=0, wireClear=0)
        for i, wire in enumerate(self.wires):
            low, high = fields[5+2*i:7+2*i]
            if fields[4] & 16:
                old, new = water_group(wire, low, high)
                if new:
                    result["wireMask"] |= 1 << i
                if old != new:
                    result["wireStart" if new else "wireClear"] |= 1 << i
                continue
            if wire["active"]:
                wire["recovery"] = wire["recovery"]+1 if low > 5 else 0
                if wire["recovery"] >= 3:
                    wire.update(active=False, recovery=0)
                    result["wireClear"] |= 1 << i
            else:
                wire["low"] = wire["low"]+1 if high <= 5 else 0
                if wire["low"] >= 3:
                    wire.update(active=True, low=0)
                    wire["count"] += 1
                    result["wireStart"] |= 1 << i
            if wire["active"]:
                result["wireMask"] |= 1 << i
        return result


@contextmanager
def receiver(path):
    """Open the explicitly selected endpoint read-only. No UART writes."""
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY | os.O_NOFOLLOW)
    previous = None
    try:
        if not stat.S_ISCHR(os.fstat(fd).st_mode) or not os.isatty(fd):
            raise ValueError("目标不是字符终端")
        if (fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE) != os.O_RDONLY:
            raise ValueError("目标未以只读方式打开")
        previous = tc.tcgetattr(fd)
        current = tc.tcgetattr(fd)
        current[0] = current[1] = current[3] = 0
        current[2] = tc.CS8 | tc.CREAD | tc.CLOCAL
        current[4] = current[5] = tc.B38400
        current[6][tc.VMIN], current[6][tc.VTIME] = 1, 0
        tc.tcsetattr(fd, tc.TCSANOW, current)
        flags = tc.tcgetattr(fd)
        if (flags[4:6] != [tc.B38400, tc.B38400] or
                flags[2] & (tc.CSIZE | tc.PARENB | tc.CSTOPB) != tc.CS8 or
                flags[3] & (tc.ECHO | tc.ICANON)):
            raise ValueError("未能确认 38400 8N1 无回显模式")
        yield fd
    finally:
        try:
            if previous is not None:
                tc.tcsetattr(fd, tc.TCSANOW, previous)
        except (tc.error, OSError):
            # The far end may already be gone after a simulated or real unplug.
            pass
        finally:
            os.close(fd)


def capture(fd, seconds, on_row, block=2048, on_event=None):
    """Read a single sequence. Export only validated complete records."""
    start = time.monotonic()
    stats = dict(valid=0, headers=0, flagged=0, format_errors=0, flag_errors=0,
                 crc_errors=0, stats_errors=0, legacy_errors=0, too_long=0,
                 incomplete=0, stale_frames=0, missing=0, long_intervals=0, silences=0, seq_wraps=0,
                 ms_wraps=0, reads=0, bytes=0, stop="timeout")
    tail = b""
    tail_started = None
    skip = False
    monitor = WireMonitor()
    stats["wires"] = monitor.wires
    last_valid = start
    stale = False

    def reject(key):
        stats[key] += 1
        pending = any(w["active"] or w["low"] or w.get("high") for w in monitor.wires)
        monitor.interrupt()
        if pending and on_event:
            on_event(dict(event="异常记录中断连续判断，不能视为恢复", error=key))

    def check_silence(now):
        nonlocal stale, tail, tail_started, skip
        limit = SILENCE_S if stats["valid"] else STARTUP_S
        expired = not stale and now - last_valid > limit
        # A late LF must never turn a pre-pause fragment into a fresh sample.
        # Also bound the first record's lifetime and records begun while stale.
        if tail_started is not None and (expired or now - tail_started > SILENCE_S):
            tail, tail_started, skip = b"", None, True
            reject("stale_frames")
        if expired:
            stale = True
            stats["silences"] += 1
            monitor.interrupt()
            if on_event:
                on_event(dict(event="串口暂无更新，连续判断已中断", seconds=limit))
        return limit

    while True:
        now = time.monotonic()
        remaining = seconds - (now - start)
        if remaining <= 0:
            break
        limit = check_silence(now)
        wait = remaining if stale else min(remaining, max(.0001, limit-(now-last_valid)))
        if tail_started is not None:
            wait = min(wait, max(.0001, SILENCE_S - (now - tail_started)))
        if not select.select([fd], [], [], wait)[0]:
            continue
        try:
            chunk = os.read(fd, block)
        except BlockingIOError:
            continue
        except OSError as exc:
            if exc.errno not in (errno.EIO, errno.ENXIO, errno.ENODEV):
                raise
            chunk = b""
        if not chunk:
            stats["stop"] = "disconnect"
            break
        stats["reads"] += 1
        stats["bytes"] += len(chunk)
        now = time.monotonic()
        check_silence(now)
        lines = (tail + chunk).split(b"\n")
        tail = lines.pop()
        for raw in lines:
            if skip:
                skip = False
                continue
            if len(raw) > MAX_BEFORE_LF:
                reject("too_long")
                continue
            if not raw.endswith(b"\r"):
                reject("format_errors")
                continue
            line = raw[:-1]
            if line == HEADER:
                stats["headers"] += 1
                if monitor.previous is not None:
                    monitor.interrupt()
                    stats["stop"] = "reset_header"
                    break
                continue
            error, values = parse(line)
            if error:
                reject(error)
                continue
            seq, ms, _, _, flags = values[:5]
            previous = monitor.previous
            try:
                state = monitor.add(values)
            except ValueError as exc:
                stats["stop"] = "profile_changed" if str(exc) == "profile_changed" else "order_or_reset"
                break
            if flags & 16:
                stats["profile"] = "E"
            if previous is not None:
                stats["missing"] += monitor.ds - 1
                stats["long_intervals"] += int(monitor.ds == 1 and monitor.dt > LONG_MS)
                stats["seq_wraps"] += int(seq < previous[0])
                stats["ms_wraps"] += int(ms < previous[1])
            if on_event:
                if stale:
                    on_event(dict(event="已恢复接收，从本组重新判断连续越界"))
                if previous and (monitor.ds > 1 or monitor.dt > LONG_MS):
                    on_event(dict(event="缺样或长间隔，从本组重新判断连续越界", seq=seq))
                for i in (0, 1):
                    if flags & 16:
                        lo, hi = values[5+2*i:7+2*i]
                        if flags & (3 << (2*i)):
                            on_event(dict(channel="A"+str(i), seq=seq, event="E 组内越界",
                                          minimum=lo, maximum=hi, rail=hi >= 720))
                        if state["wireStart"] & (1 << i):
                            cause = monitor.wires[i]["kind"]
                            on_event(dict(channel="A"+str(i), seq=seq, kind=cause,
                                          event="E 连续越界提示。"+WATER_LABEL[cause]))
                        if state["wireClear"] & (1 << i):
                            on_event(dict(channel="A"+str(i), seq=seq, event="E 连续三组回到窗口，提示解除"))
                        continue
                    if state["wireStart"] & (1 << i):
                        on_event(dict(channel="A"+str(i), seq=seq,
                                      event="疑似断线或对地短路。仅偏置水样线可解释，干测零位、未偏置或掉电也可能触发，不能确认线缆状态"))
                    if state["wireClear"] & (1 << i):
                        on_event(dict(channel="A"+str(i), seq=seq, event="连续低值提示解除"))
            stale = False
            last_valid = now
            stats["valid"] += 1
            stats["flagged"] += int((flags & 15) != 0)
            on_row(line)
            if stats["valid"] >= 86400:
                stats["stop"] = "limit"
                break
        if stats["stop"] != "timeout":
            break
        if skip:
            tail = b""
        elif len(tail) > MAX_BEFORE_LF:
            reject("too_long")
            skip, tail = True, b""
        if not tail:
            tail_started = None
        elif lines or tail_started is None:
            tail_started = now
    end = time.monotonic()
    check_silence(end)
    if stats["stop"] in ("timeout", "disconnect") and not skip and tail:
        reject("incomplete")
    stats["elapsed_s"] = round(end - start, 4)
    return stats


def clean_capture(stats):
    """At least one record, expected end and no observed communication faults."""
    return (stats["stop"] in ("timeout", "limit") and stats["valid"] > 0 and
            not any(stats[k] for k in ("format_errors", "flag_errors", "crc_errors",
                    "stats_errors", "legacy_errors", "too_long", "incomplete", "stale_frames",
                    "missing", "long_intervals", "silences")))


def pty_trial(name, plan, expected, checks, timeout, keep_open=False, block=7, on_event=None):
    """Only this function writes bytes, and only to its own newly created master."""
    master, slave = pty.openpty()
    stop = threading.Event()
    errors, seen, times = [], [], []
    worker = None

    def send():
        try:
            for offset, payload in plan:
                if stop.wait(max(0.0, start + offset - time.monotonic())):
                    return
                remaining = memoryview(payload)
                while remaining:
                    remaining = remaining[os.write(master, remaining):]
            if keep_open:
                stop.wait(timeout + 1)
        except OSError as exc:
            errors.append("模拟源故障 errno=" + str(exc.errno))
        finally:
            os.close(master)

    def collect(row):
        seen.append(row)
        times.append(round(time.monotonic() - start, 4))

    try:
        with receiver(os.ttyname(slave)) as fd:
            start = time.monotonic()
            worker = threading.Thread(target=send, daemon=True)
            worker.start()
            # The default of seven bytes splits every full CSV line.
            stats = capture(fd, timeout, collect, block=block, on_event=on_event)
    finally:
        stop.set()
        if worker is not None:
            worker.join(1.0)
            if worker.is_alive():
                errors.append("模拟源未退出")
        else:
            os.close(master)
        os.close(slave)
    if seen != expected:
        errors.append("有效行内容或顺序与注入计划不一致")
    for key, wanted in checks.items():
        if stats[key] != wanted:
            errors.append(f"{key} expected={wanted} got={stats[key]}")
    if name == "real_clock_wrap_and_disconnect":
        if len(times) != 4 or times[-1] - times[0] < .56 or stats["reads"] <= len(seen):
            errors.append("未验证实时分包或时间跨度")
    return dict(name=name, passed=not errors, checks=checks, observed=stats,
                arrivals_s=times, errors=errors)


def self_test():
    start = time.monotonic()
    if crc16(b"123456789") != b"29B1":
        raise ValueError("CRC 自检失败")
    # Mirrors the host --gaps fixture. PTY tests do not execute firmware.
    rows = [b"4294967293,4294967095,500,560,0,500,500,560,560,C910",
            b"4294967294,4294967195,510,550,0,510,510,550,550,4034",
            b"1,199,510,550,0,510,510,550,550,F658",
            b"2,444,501,555,0,501,501,555,555,130A"]
    eol = b"\r\n"
    realtime = [
        (0, HEADER[:5]), (.015, HEADER[5:] + b"\r"), (.025, b"\n"),
        (.070, rows[0][:10]), (.095, rows[0][10:] + eol),
        (.195, rows[1] + eol), (.210, b"bad,packet\r\n"),
        (.235, b"\xff\x00\xfe\r\n"), (.255, frame(8,500,1024,1,4,1024,1024,1,1)+eol),
        (.295, frame(4294967295,4294967295,5,1018,0,5,5,1018,1018)+eol),
        (.340, b"0" * 120), (.355, b"0" * 140 + eol),  # no seq 0
        (.495, rows[2] + eol), (.740, rows[3] + eol),
        (.785, b"3,54"), (.90, b"")]
    a = frame(23,2400,5,1018,9,5,5,1018,1018)
    b = frame(24,2500,1018,5,6,1018,1018,5,5)
    reset = frame(0,100,0,0,5,0,0,0,0)
    # Three types of defect are distinguished. A damaged digit, a newly
    # checksummed but impossible average, and a false flag with valid CRC.
    before = frame(1,200,404,404,0,401,410,402,407)
    changed = before.replace(b",404,404,", b",405,404,")
    if sum(x != y for x, y in zip(before, changed)) != 1 or parse(changed)[0] != "crc_errors":
        raise ValueError("单字节误码未被识别")
    extremes = b"0,100,512,512,15,0,1023,0,1023,748D"
    mixed = b"0,100,480,544,9,0,512,512,1023,6A52"
    bad_records = [
        changed,
        frame(1,200,404,404,0,404,1023,402,407),  # impossible average
        frame(1,200,404,404,0,410,404,402,407),   # min > max
        frame(1,200,404,404,0,0,440,402,407),     # wrong flags
        frame("01",200,404,404,0,404,404,404,404),
        extremes.lower(),
        b"seq,ms,a0,a1,flags", b"1,200,404,404,0"]
    malformed = eol.join([HEADER, *bad_records]) + eol + before + b"\n" + before + eol
    results = [
        pty_trial("real_clock_wrap_and_disconnect", realtime, rows,
                  dict(valid=4, headers=1, missing=2, long_intervals=1,
                       seq_wraps=1, ms_wraps=1, silences=0, format_errors=3, flag_errors=1,
                       crc_errors=0, stats_errors=0, too_long=1, incomplete=1, flagged=0,
                       stop="disconnect"), 10),
        pty_trial("reset_after_data", [(0, eol.join([HEADER,a,b,b""])),
                  (.03, eol.join([HEADER,reset,b""]))], [a, b],
                  dict(valid=2, headers=2, flagged=2, stop="reset_header"), 1, True),
        pty_trial("headerless_reset", [(0, eol.join([a,reset,b""]))], [a],
                  dict(valid=1, headers=0, missing=0, stop="order_or_reset"), 1, True),
        pty_trial("impossible_jump", [(0, eol.join([a,frame(33,2500,99,99,0,99,99,99,99),b""]))], [a],
                  dict(valid=1, missing=0, stop="order_or_reset"), 1, True),
        pty_trial("silent_timeout", [], [], dict(valid=0, reads=0, stop="timeout"), .15, True),
        pty_trial("join_mid_stream", [(0, eol.join([b"ial",a,b,b""])), (.10, b"")], [a,b],
                  dict(valid=2, headers=0, format_errors=1, flagged=2,
                       missing=0, stop="disconnect"), 1),
        pty_trial("damaged_and_malformed_frames", [(0,malformed),(.2,b"")], [before],
                  dict(valid=1, headers=1, crc_errors=1, stats_errors=2, flag_errors=1,
                       format_errors=3, legacy_errors=2, missing=0, stop="disconnect"), 1),
        pty_trial("simultaneous_low_high_flags", [(0,extremes+eol),(.1,b"")], [extremes],
                  dict(valid=1, flagged=1, crc_errors=0, flag_errors=0, stop="disconnect"), 1),
        pty_trial("isolated_endpoint_samples", [(0,mixed+eol),(.1,b"")], [mixed],
                  dict(valid=1, flagged=1, crc_errors=0, flag_errors=0, stop="disconnect"), 1)]
    return dict(mode="self_test", source="synthetic Rev D bytes via newly allocated PTYs",
                physical_device_tested=False, actual_uart_timing_tested=False,
                profile="38400 8N1", clock="time.monotonic", crc_check="29B1", tests=results,
                elapsed_s=round(time.monotonic() - start, 4),
                passed=all(r["passed"] for r in results))


def main():
    parser = argparse.ArgumentParser(description="清流 W01 串口干测。默认只自测新建的伪终端，不扫描设备。")
    parser.add_argument("--report", action="store_true", help="仅自测时将汇总写入同目录 result.json")
    parser.add_argument("--device", help="由操作者显式输入 macOS 串口设备节点")
    parser.add_argument("--confirm-read-only", action="store_true", help="确认只读访问明确指定的教学台架")
    parser.add_argument("--seconds", type=int, help="硬件模式持续秒数，范围 1 至 86400，默认 30")
    args = parser.parse_args()
    if args.device is None:
        if args.confirm_read_only or args.seconds is not None:
            parser.error("实物模式需要明确的设备节点和只读确认")
        result = self_test()
        text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if args.report:
            REPORT.write_text(text, encoding="utf-8")
        sys.stdout.write(text)
        return 0 if result["passed"] else 1
    if not args.confirm_read_only or args.report:
        parser.error("实物模式须同时明确 --device 和 --confirm-read-only，且不允许 --report")
    if not re.fullmatch(r"/dev/(?:cu|tty)\.[A-Za-z0-9_.-]+", args.device):
        parser.error("仅接受明确的 macOS cu 或 tty 串口节点，不能使用通配符")
    seconds = 30 if args.seconds is None else args.seconds
    if not 1 <= seconds <= 86400:
        parser.error("持续秒数须在 1 到 86400 之间")

    def stream(row):
        sys.stdout.buffer.write(row + b"\r\n")
        sys.stdout.buffer.flush()

    def notify(event):
        print(json.dumps(event, ensure_ascii=False), file=sys.stderr, flush=True)

    with receiver(args.device) as fd:
        stream(HEADER)
        stats = capture(fd, seconds, stream, on_event=notify)
    print(json.dumps(stats, ensure_ascii=False), file=sys.stderr)
    return 0 if clean_capture(stats) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, tc.error, ValueError) as exc:
        print("串口或本地文件操作失败，未记录设备路径。错误类别为 " +
              type(exc).__name__, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit(130)
