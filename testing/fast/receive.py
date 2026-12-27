"""W01 F1 teaching data. Strict ASCII file / stdin reader, never opens a port.
Run --self-test offline. The serial and comparator examples are synthetic.
"""
import argparse
import binascii
import io
import json
from pathlib import Path
import re
import sys

HEADER = "profile,seq,ms,ha,la,pa,dna,dxa,hb,lb,pb,dnb,dxb,flags,crc16"
FIELDS = HEADER.split(",")
MASK = (1 << 32) - 1
MAX_ROW = 89  # Includes CRLF
DECIMAL = re.compile(r"0|-?[1-9][0-9]{0,9}")
HEX = re.compile(r"[0-9A-F]{4}")
ALERTS = (
    "A 峰值偏高", "A 激励响应异常", "B 峰值偏高", "B 激励响应异常",
    "时序失效丢组", "发送队列丢组", "A 比较器事件", "B 比较器事件",
)


def possible(h, l, p, dn, dx, n=40):
    """Exact existence of n pairs producing the two rounded means and all extrema.

    With peak on high, exchange its difference with the largest difference.
    The latter is nonnegative and both low values stay in [0,p]. Mirror for
    peak on low. Reserve that pair and the opposite extremum, whose two
    values may both grow by at most p-abs(d). For the other n-2 pairs, split
    an integer total difference into floor/ceil differences of one sign.
    They meet all bounds. Distribute remaining common increments up to the
    sum of the free capacities. The box and strip test is therefore exact.
    """
    if n < 2 or not (0 <= h <= p <= 1023 and 0 <= l <= p and -p <= dn <= dx <= p):
        return False
    def reserve(a, b, d):
        bh, bl = a + max(d, 0), b + max(-d, 0)
        cap = (n-1)*p - abs(d)
        x, y = h*n - n//2 - bh, l*n - n//2 - bl
        x0, x1 = max(x, 0), min(x+n-1, cap)
        y0, y1 = max(y, 0), min(y+n-1, cap)
        return (x0 <= x1 and y0 <= y1 and
                max(x0-y1, (n-2)*dn) <= min(x1-y0, (n-2)*dx))
    return ((dx >= 0 and reserve(p, p-dx, dn)) or
            (dn <= 0 and reserve(p+dn, p, dx)))


def checksum(body):
    return f"{binascii.crc_hqx(body.encode('ascii'), 0xffff):04X}"


def decode(line: str) -> dict:
    """Decode exactly one F1 row, without CR or LF. Raise ValueError on any defect."""
    if not isinstance(line, str) or not line.isascii() or len(line) > MAX_ROW-2:
        raise ValueError("非 ASCII 帧或行过长")
    cols = line.split(",")
    if len(cols) != len(FIELDS) or cols[0] != "F1":
        raise ValueError("需要独立的 F1 十五列格式")
    if not HEX.fullmatch(cols[-1]) or checksum(line.rsplit(",", 1)[0]) != cols[-1]:
        raise ValueError("CRC 不匹配或不是四位大写十六进制")
    if any(not DECIMAL.fullmatch(token) for token in cols[1:-1]):
        raise ValueError("整数格式错误")
    r = dict(zip(FIELDS, [cols[0], *map(int, cols[1:-1]), cols[-1]]))
    if not 0 <= r["seq"] <= MASK or r["ms"] != (40*r["seq"]) & MASK:
        raise ValueError("序号或逻辑时标错误")
    if not 0 <= r["flags"] <= 255:
        raise ValueError("状态位超出范围")
    flags = 0
    for i, c in enumerate("ab"):
        h, l, p, dn, dx = (r[key+c] for key in ("h", "l", "p", "dn", "dx"))
        if not possible(h, l, p, dn, dx):
            raise ValueError(c.upper() + " 路统计无法由 40 对样本产生")
        if p >= 580:
            flags |= 1 << (2*i)
        if dn <= 25 or dx >= 120:
            flags |= 2 << (2*i)
    if flags != r["flags"] & 15:
        raise ValueError("低四位状态和样本极值不符")
    return r


def read_lines(stream):
    """Bound memory even for a missing newline. Drain an overlong row only once."""
    while True:
        buf = stream.readline(MAX_ROW+1)
        if not buf:
            return
        if len(buf) > MAX_ROW:
            while buf and not buf.endswith(b"\n"):
                buf = stream.readline(4096)
            yield None
            continue
        if buf.endswith(b"\r\n"):
            buf = buf[:-2]
        elif buf.endswith(b"\n"):
            buf = buf[:-1]
        try:
            yield buf.decode("ascii")
        except UnicodeDecodeError:
            yield None


def receive(stream, out, err):
    """Read one or more explicitly headed segments. Return constant-space counts."""
    stats = dict(segments=0, accepted=0, errors=0, gaps=0, warnings=0)
    prev = None
    interrupted = False
    line_no = 0

    def notice(message):
        print(f"行 {line_no} · 第 {stats['segments']} 段 · {message}", file=err, flush=True)

    def reject(reason):
        nonlocal interrupted
        interrupted = True
        stats["errors"] += 1
        notice("拒收并中断连续性 · " + str(reason))

    for line_no, s in enumerate(read_lines(stream), 1):
        if s == HEADER:
            if stats["segments"] and prev is None:
                reject("上一段只有表头或无有效帧")
            stats["segments"] += 1
            prev = None
            interrupted = False
            notice("新段开始")
            continue
        try:
            if s is None:
                raise ValueError("非 ASCII 或行过长")
            if not stats["segments"]:
                raise ValueError("缺少 F1 表头")
            row = decode(s)
            seq = row["seq"]
            step = 1 if prev is None else (seq - prev) & MASK
            if not 0 < step < (1 << 31):
                raise ValueError("重复、倒序或跳变过大，请从新表头分段")
        except ValueError as e:
            reject(e)
            continue
        missing = seq if prev is None else step-1
        flags = row["flags"]
        reasons = []
        if interrupted:
            reasons.append("前方有拒收记录")
        if missing:
            reasons.append(f"段首序号 {seq}，前段未观测" if prev is None else f"缺少 {missing} 组")
        if flags & 48 and not missing:
            reasons.append("丢组位与序号不一致")
        if missing or flags & 48 or interrupted:
            stats["gaps"] += 1
        reasons.extend(label for i, label in enumerate(ALERTS) if flags & (1 << i))
        if flags & 192 and flags & 48:
            reasons.append("比较器事件可来自丢组期")
        if reasons:
            stats["warnings"] += 1
            notice(f"序号 {seq} · " + " · ".join(reasons))
        record = dict(segment=stats["segments"], line=line_no, missing=missing,
                      interrupted=interrupted, warnings=reasons, **row)
        print(json.dumps(record, ensure_ascii=False, separators=(",", ":")), file=out, flush=True)
        prev = seq
        interrupted = False
        stats["accepted"] += 1
    if not stats["segments"]:
        reject("无 F1 表头")
    elif prev is None:
        reject("末段无有效帧")
    return stats


def self_test():
    if not __debug__:
        raise RuntimeError("Self-test requires assertions")
    import itertools
    import random
    assert checksum("123456789") == "29B1"
    # Exhaustive, independent oracle. Build all reachable aggregates for a
    # 0..4 converter, then compare both valid and impossible extrema tuples.
    domain = range(5)
    pairs = list(itertools.product(domain, repeat=2))
    aggregate = {(0, 0, 0, 4, -4)}
    tested = 0
    for n in range(1, 7):
        aggregate = {(u+h, v+l, max(p,h,l), min(dn,h-l), max(dx,h-l))
                     for u,v,p,dn,dx in aggregate for h,l in pairs}
        if n < 2:
            continue
        reachable = {((u+n//2)//n, (v+n//2)//n, p,dn,dx) for u,v,p,dn,dx in aggregate}
        for x in itertools.product(domain, domain, domain, range(-4,5), range(-4,5)):
            assert possible(*x, n) == (x in reachable), (n,x)
            tested += 1
    rng = random.Random(310)
    for _ in range(2000):
        pairs = [(rng.randrange(1024),rng.randrange(1024)) for i in range(40)]
        h,l = [(sum(a)+20)//40 for a in zip(*pairs)]
        ds = [x-y for x,y in pairs]
        assert possible(h,l,max(map(max,pairs)),min(ds),max(ds))
    csv = Path(__file__).resolve().parent / "avr/simulated_f.csv"
    raw = csv.read_bytes()
    strings = raw.decode("ascii").splitlines()
    assert strings[0] == HEADER and len(strings) == 42
    valid = [decode(s) for s in strings[1:]]
    assert [r["seq"] for r in valid] == list(range(41))
    assert [r["flags"] for r in valid[:5]] == [0,64,128,192,192]

    def patch(**overrides):
        row = dict(valid[0], **overrides)
        body = ",".join(str(row[k]) for k in FIELDS[:-1])
        return body + "," + checksum(body)

    def must_reject(s):
        try:
            decode(s)
        except ValueError:
            return
        raise AssertionError(s)

    for change in (dict(profile="E"), dict(seq=1), dict(seq=MASK+1), dict(ms=-1),
                   dict(ha="0286"), dict(hb="+458"), dict(ms="-0"), dict(flags=1),
                   dict(flags=256), dict(flags=-1), dict(pb=1024), dict(dna=-1024),
                   dict(dnb=65), dict(ha=284), dict(dna=62, dxa=62), dict(pa=279),
                   dict(ha=0,la=0,pa=579,dna=0,dxa=0,flags=2)):
        must_reject(patch(**change))
    for bad in (strings[1]+"\r", strings[1][:-1], strings[1]+",", "é", "", None):
        must_reject(bad)
    flips = 0
    for line in strings[1:]:
        for i, ch in enumerate(line):
            for bit in range(7):
                must_reject(line[:i] + chr(ord(ch) ^ (1 << bit)) + line[i+1:])
                flips += 1

    def replay(data):
        out,err = io.StringIO(),io.StringIO()
        stats = receive(io.BytesIO(data),out,err)
        return stats, list(map(json.loads, out.getvalue().splitlines())), err.getvalue()

    counts,rows,_ = replay(raw)
    assert (counts["accepted"],counts["errors"],counts["gaps"]) == (41,0,0)
    assert rows[1]["flags"] == 64
    source = [patch(), HEADER, patch(seq=MASK,ms=MASK-39), patch(), patch(),
              patch(seq=MASK,ms=MASK-39), patch(seq=2,ms=80,flags=144),
              HEADER, patch(), "L"*10000, patch(seq=1,ms=40), patch(seq=2,ms=80,flags=32)]
    counts,rows,errors = replay("\n".join(source).encode())
    assert counts == dict(segments=2,accepted=6,errors=4,gaps=4,warnings=4), counts
    assert rows[0]["seq"] == MASK and not rows[1]["warnings"]
    assert rows[2]["missing"] == 1 and rows[2]["interrupted"]
    assert rows[-2]["interrupted"] and "丢组位与序号不一致" in errors
    assert "比较器事件可来自丢组期" in errors
    assert replay(b"")[0]["errors"] and replay(b"\xff\n")[0]["errors"]
    assert replay((HEADER+"\n").encode())[0]["errors"]
    assert replay((HEADER+"\n"+patch()+"\r").encode())[0]["errors"]
    print(f"PASS F1 receiver: 41 AVR frames, {tested} tuple checks, 2000 random windows, "
          f"{flips} bit flips, CRC-valid invalid tuples, loss, wrap, malformed lines and resets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", default="-", help="ASCII CSV or - for standard input")
    parser.add_argument("--self-test", action="store_true")
    a = parser.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.file == "-":
        stats = receive(sys.stdin.buffer, sys.stdout, sys.stderr)
    else:
        p = Path(a.file)
        if not p.is_file():
            parser.error("文件输入仅接受普通文件")
        with p.open("rb") as f:
            stats = receive(f,sys.stdout,sys.stderr)
    print(json.dumps(stats), file=sys.stderr)
    return int(bool(stats["errors"] or stats["gaps"]))


if __name__ == "__main__":
    sys.exit(main())
