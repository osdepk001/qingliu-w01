"""Synthetic Rev D transport faults. Uses only private PTYs and local Node.js."""
import json
from itertools import product
from pathlib import Path
import subprocess

import run as port

if not __debug__:
    raise SystemExit("Run without -O")

root = Path(__file__).resolve().parents[2]
eol = b"\r\n"


def sample(seq, ms):
    return port.frame(seq, ms, 1023, 1023, 10, 1023, 1023, 1023, 1023)


def pty_check(name, plan, expected, checks, seconds, **kw):
    result = port.pty_trial(name, plan, expected, checks, seconds, **kw)
    assert result["passed"], result
    return result["observed"]


top = port.UINT32_MAX
first, second, third = sample(top, top), sample(0, 99), sample(1, 199)
assert len(first + eol) == 61
# UTF-8 noise is counted in bytes. A plausible suffix on an oversize record
# must not be accepted, even if it begins at the start of a read().
noise = ("流" * 21).encode()
damaged = first.replace(b"1023", b"1022", 1)
payload = eol.join([
    port.HEADER, first, noise, b"X"*1024 + second, b"\x80\x00",
    damaged, second, b"X"*60, b"\n" + third
]) + eol + b"2,299,\xe2"
expected = [first, second, third]
checks = dict(valid=3, headers=1, flagged=3, seq_wraps=1, ms_wraps=1,
              too_long=3, format_errors=2, incomplete=1, crc_errors=1,
              missing=0, long_intervals=0, silences=0, stop="disconnect")
for size in (1, 7, 2048):
    observed = pty_check("byte_framing", [(0, payload), (.3, b"")],
                         expected, checks, 2, block=size)
    assert not port.clean_capture(observed)

# Repeated zero is ambiguous, not a fresh segment. Stop before the next row.
reset = sample(0, 100)
for separator, stop in [(reset, "order_or_reset"), (port.HEADER, "reset_header")]:
    stream = eol.join([port.HEADER, reset, separator, b"1,200,"])
    for size in (1, 2048):
        pty_check(stop, [(0, stream)], [reset],
                  dict(valid=1, stop=stop, incomplete=0, missing=0), 1,
                  keep_open=True, block=size)

js = r"""
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync('dashboard/index.html','utf8');
const model=html.match(/<script id="data-model">([\s\S]*?)<\/script>/)[1];
const {serialFramer,parseRow,blank,addRow,toCSV,HEADER,SILENCE_MS}=
  vm.runInNewContext(model+';({serialFramer,parseRow,blank,addRow,toCSV,HEADER,SILENCE_MS})');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
assert.equal(SILENCE_MS,input.silenceMs);
// Late LF, a valid-looking suffix, and startup at the exact age limit.
for(const age of [450,451]){
  const got=[], rejected=[];
  const rx=serialFramer(line=>got.push(line),code=>rejected.push(code));
  rx.push(Buffer.from("one\r"),0);
  rx.push(Buffer.from("\ntwo\r\n"),age);
  assert.deepEqual(got,age===450?["one","two"]:["two"]);
  assert.deepEqual(rejected,age===450?[]:["STALE_FRAME"]);
  rx.push(Buffer.from("x"),500);
  rx.expire(501,true);
  rx.push(Buffer.from("two\r\nthree\r\n"),502);
  rx.finish();
  assert.deepEqual(got.slice(-2),["two","three"]);
  assert.equal(rejected.length,age===450?1:2);
}
const payload=Buffer.from(input.bytes,'hex');
for(const size of [...Array.from({length:62},(_,i)=>i+1),127,256,2048]){
  const out=blank(), errors=[];
  let headers=0;
  const rx=serialFramer(line=>{
    if(line===HEADER){headers++;return}
    try{addRow(out,parseRow(line))}catch(e){errors.push(e.code)}
  },code=>errors.push(code));
  for(let i=0;i<payload.length;i+=size)rx.push(payload.subarray(i,i+size));
  rx.finish();
  assert.equal(headers,1);
  assert.deepEqual(errors,["OVERLONG","OVERLONG","FORMAT","CRC","OVERLONG","FORMAT","PARTIAL"]);
  assert.equal(toCSV(out),input.expected);
  assert.equal(out.alerts.length,3);
  assert.equal(out.lost+out.delays,0);
}
"""
subprocess.run(["node", "-e", js], cwd=root, check=True, timeout=20, text=True,
               input=json.dumps(dict(bytes=payload.hex(), silenceMs=port.SILENCE_S * 1000,
                                     expected=eol.join([port.HEADER, *expected, b""]).decode())))
print("PASS 3 PTY read sizes, 65 JS chunk sizes, dual wrap, overflow, reset and partial EOF")

# Real-clock silence must invalidate the most recent low streak, including
# recovery candidates. Board time in this stream advances normally by 100 ms.
def low(seq, ms=None):
    return port.frame(seq, (seq+1)*100 if ms is None else ms, 5, 34, 1, 5, 5, 34, 34)


short = pty_check("healthy", [(.60, reset+eol)], [reset],
                  dict(valid=1, silences=0, stop="timeout"), .8, keep_open=True)
assert port.clean_capture(short)  # The first 3.5 s allow opening and resetting a Nano.
sample_rows = [low(i) for i in range(5)]
for label, bad, counter in [
        ("crc", low(2).replace(b",34,", b",35,", 1)+eol, "crc_errors"),
        ("flags", port.frame(2,300,5,34,0,5,5,34,34)+eol, "flag_errors"),
        ("stats", port.frame(2,300,5,34,1,5,1023,34,34)+eol, "stats_errors"),
        ("broken_eol", low(2)+b"\n", "format_errors"),
        ("oversize", b"x"*64+low(2)+eol, "too_long")]:
    messages = []
    joined = eol.join(sample_rows[:2])+eol+bad+eol.join(sample_rows[2:])+eol
    r = pty_check(label, [(0, joined), (.1, b"")], sample_rows,
                  {counter:1, "valid":5, "missing":0, "silences":0}, 1,
                  on_event=messages.append)
    assert [e["seq"] for e in messages if "疑似断线" in e["event"]] == [4], messages
    assert not port.clean_capture(r)

for size in (1, 2048):
    messages = []
    r = pty_check("expired_lf", [(0,low(0)+eol+low(1)+b"\r"),
                  (.66,b"\n"+eol.join(sample_rows[2:])+eol), (.80,b"")],
                  [low(0),*sample_rows[2:]],
                  dict(stale_frames=1,valid=4,missing=1,silences=1,incomplete=0),
                  2,block=size,on_event=messages.append)
    assert [e["seq"] for e in messages if "疑似断线" in e["event"]] == [4], messages

for prefix, content in [(b"x", low(0)), (low(0)+b"\r", b"")]:
    # Startup grace applies to idle time, never to a stale fragment.
    r = pty_check("expired_startup", [(0,prefix), (.62,content+b"\n"+low(1)+eol)],
                  [low(1)], dict(stale_frames=1,valid=1,missing=0,silences=0,
                  incomplete=0,format_errors=0,stop="timeout"), .80, keep_open=True)
    assert not port.clean_capture(r)

both = [port.frame(i,100*(i+1),4,4,5,4,4,4,4) for i in range(3)]
recover = [sample(i,100*(i+1)) for i in range(3,6)]
messages = []
r = pty_check("damaged_recovery",
              [(0,eol.join([*both,*recover[:2],b"?",recover[2],b""])),(.12,b"")],
              [*both,*recover],dict(valid=6,format_errors=1,missing=0),1,
              on_event=messages.append)
assert [(e["channel"],e["seq"]) for e in messages if "channel" in e] == [("A0",2),("A1",2)]
assert all(w["count"]==1 and not w["active"] for w in r["wires"])
print("PASS corrupted extra frames, expired fragments, delayed LF and interrupted recovery")
messages = []
quiet = pty_check("pause_resume_and_stall",
                  [(0, sample_rows[0]+eol), (.10, sample_rows[1]+eol),
                   (.8, sample_rows[2]+eol), (.90, sample_rows[3]+eol), (1, sample_rows[4]+eol)],
                  sample_rows, dict(valid=5, silences=2, long_intervals=0,
                                    missing=0, stop="timeout"), 1.65, keep_open=True,
                  on_event=messages.append)
assert not port.clean_capture(quiet)
assert [w["count"] for w in quiet["wires"]] == [1, 0]
assert not any(w["active"] for w in quiet["wires"])
assert [e["seq"] for e in messages if "疑似断线" in e["event"]] == [4], messages
print("PASS host silence before and after recovery, retained five rows,",
      quiet["elapsed_s"], "seconds, no physical device")

# Independently predict the diagnostic transitions on the emulator's water-line script.
events = (root / 'testing/emulator/simulated_events.csv').read_bytes()
header, *rows, end = events.split(eol)
assert header == port.HEADER and len(rows) == 120 and not end
changes = [(14, 1, 0), (18, 0, 1), (35, 2, 0), (38, 1, 0),
           (66, 0, 1), (67, 0, 2), (78, 1, 0), (111, 0, 1)]
notices = []
diagnostics = pty_check("wire_events", [(0, events), (.25, b"")], rows,
                        dict(valid=120, long_intervals=0, silences=0, missing=0,
                             stop="disconnect"), 2, block=2048, on_event=notices.append)
assert [w["count"] for w in diagnostics["wires"]] == [3, 1]
assert [(e["seq"], e["channel"]) for e in notices] == [
    (seq, "A0" if (a or b) == 1 else "A1") for seq, a, b in changes]
monitor = port.WireMonitor()
states = []
for row in rows:
    error, values = port.parse(row)
    assert error is None
    states.append(monitor.add(values))
assert [(i, s["wireStart"], s["wireClear"]) for i, s in enumerate(states)
        if s["wireStart"] or s["wireClear"]] == changes
assert all(s["wireMask"] == 3 for s in states[38:66])

# A 180 ms interval is continuous. A 181 ms interval, skipped sample, order
# conflict or silent receiver must break the streak. Natural wraps must not.
def check(rows, masks, expected_counts):
    monitor = port.WireMonitor()
    for row, mask in zip(rows, masks):
        error, fields = port.parse(row)
        assert error is None
        assert monitor.add(fields)["wireMask"] == mask
    assert len(rows) == len(masks)
    assert [w["count"] for w in monitor.wires] == expected_counts
    return monitor


check([low(top-1, top-100), low(top, top), low(0, 99)], [0, 0, 1], [1, 0])
check([low(0), low(1), low(2, 380)], [0, 0, 1], [1, 0])
check([low(0), low(1), low(2, 381)], [0, 0, 0], [0, 0])
check([low(0), low(1), low(3)], [0, 0, 0], [0, 0])
mix = port.frame(5, 600, 6, 34, 1, 5, 6, 34, 34)
check([low(0), low(1), low(2), sample(3,400), sample(4,500), mix,
       sample(6,700), sample(7,800), sample(8,900)], [0,0,1,1,1,1,1,1,0], [1,0])
for bad in (low(2), low(3,399), low(4,499), low(1,100)):
    monitor = check([low(0), low(1), low(2)], [0,0,1], [1,0])
    try:
        monitor.add(port.parse(bad)[1])
        raise AssertionError("invalid order was accepted")
    except ValueError:
        assert not monitor.wires[0]["active"] and monitor.wires[0]["count"] == 1

js = r"""
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync('dashboard/index.html','utf8');
const model=html.match(/<script id="data-model">([\s\S]*?)<\/script>/)[1];
const {fromCSV,toCSV,GROUP_MS,LONG_MS,STARTUP_MS}=
  vm.runInNewContext(model+';({fromCSV,toCSV,GROUP_MS,LONG_MS,STARTUP_MS})');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
assert.deepEqual([GROUP_MS,LONG_MS,STARTUP_MS],[100,180,3500]);
const data=fromCSV(input.events);
assert.equal(toCSV(data),input.events);
assert.equal(JSON.stringify(data.wires),JSON.stringify(input.wires));
const states=Array.from(data.samples,({wireMask,wireStart,wireClear})=>({wireMask,wireStart,wireClear}));
assert.deepEqual(states,input.states);
"""
subprocess.run(["node", "-e", js], cwd=root, check=True, timeout=20, text=True,
               input=json.dumps(dict(events=events.decode(), states=states, wires=diagnostics["wires"])))
print("PASS 120 emulator groups and 8 independent wire transitions, [3, 1] low streaks, 28 simultaneous groups")

# Accelerated transport stress. The timestamps span 2 h 23 min 59.9 s of
# nominal sample time, but the synthetic source deliberately writes in bulk.
full = [port.frame(i, (i+1)*100, 34, 33, 0, 34, 34, 33, 33) for i in range(86400)]
bulk = eol.join([port.HEADER, *full, b"86400,8640100,"])
at_limit = pty_check("frame_limit", [(0, bulk)], full,
                     dict(valid=86400, headers=1, incomplete=0, missing=0,
                          long_intervals=0, silences=0, stop="limit"),
                     30, keep_open=True, block=2048)
assert port.clean_capture(at_limit)
print("PASS 86400 valid rows plus a partial suffix, accelerated private PTY,",
      at_limit["elapsed_s"], "seconds")

# Enumerate the full two-channel debounce state at a record boundary. Generate
# real input prefixes instead of mutating the receiver's internal counters.
# L = all low, M = mixed (5 and 6), H = none low. Both natural counters wrap.
prefixes = ("", "L", "LL", "LLL", "LLLH", "LLLHH")
levels = {"L": (5,5,5,1), "M": (6,5,6,1), "H": (6,6,6,0)}
trials = []
for pa,pb in product(prefixes,repeat=2):
    for ka,kb in product("LMH",repeat=2):
        for boundary in ("regular","at_180","at_181","lost","silent"):
            rows = []
            expected = []
            previous = [False,False]
            history = [0,0]
            part = ["",""]
            device = port.WireMonitor()
            for i, pair in enumerate(zip(pa.rjust(5,"H")+ka,pb.rjust(5,"H")+kb)):
                last = i==5
                seq = (top-4+i+int(last and boundary=="lost")) & top
                tick = (top-400+i*100+(dict(at_180=80,at_181=81,lost=100).get(boundary,0) if last else 0)) & top
                a,la,ha,fa = levels[pair[0]]
                b,lb,hb,fb = levels[pair[1]]
                raw = port.frame(seq,tick,a,b,fa+4*fb,la,ha,lb,hb)
                error,fields = port.parse(raw)
                assert error is None
                if last and boundary=="silent":
                    device.interrupt()
                if last and boundary in ("at_181","lost","silent"):
                    part = ["",""]
                    previous = [False,False]
                mask = begin = clear = 0
                for c in (0,1):
                    part[c] += pair[c]
                    # Independent oracle: whichever side most recently
                    # achieved a 3-record run determines the active state.
                    active = part[c].rfind("LLL") > part[c].rfind("HHH")
                    if active:
                        mask |= 1 << c
                        if not previous[c]:
                            history[c] += 1
                            begin |= 1 << c
                    elif previous[c]:
                        clear |= 1 << c
                    previous[c] = active
                seen = device.add(fields)
                want = [mask,begin,clear,*history]
                assert [seen['wireMask'],seen['wireStart'],seen['wireClear'],
                        *(v["count"] for v in device.wires)] == want
                rows.append(raw.decode("ascii"))
                expected.append(want)
            trials.append([boundary,rows,expected])
assert len(trials)==1620
js = r"""
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync('dashboard/index.html','utf8');
const model=html.match(/<script id="data-model">([\s\S]*?)<\/script>/)[1];
const {parseRow,blank,addRow,breakContinuity}=vm.runInNewContext(
  model+';({parseRow,blank,addRow,breakContinuity})');
for(const [boundary,rows,expected] of JSON.parse(fs.readFileSync(0,'utf8'))){
  const d=blank();
  for(const [i,raw] of rows.entries()){
    if(i===5 && boundary==='silent')breakContinuity(d);
    const row=parseRow(raw);addRow(d,row);
    assert.deepEqual([row.wireMask,row.wireStart,row.wireClear,d.wires[0].count,d.wires[1].count], expected[i]);
  }
}
"""
subprocess.run(["node", "-e", js], cwd=root, check=True, timeout=20, text=True,
               input=json.dumps(trials))
print("PASS both readers vs independent 3-group oracle, 36 combined states, 1620 paths, 9720 records")
