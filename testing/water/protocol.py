"""Check the E firmware UART capture and both production receivers, offline."""
import itertools
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise SystemExit("Run without -O")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'serial'))
import run as rx

def read(name):
    return json.loads((HERE/name).read_text())

def encode(i, a, b, profile=16):
    # Independent fixed-code generator, including both counter wraparounds.
    low, high = (121,559) if profile else (6,1017)
    fa = 1 if a < low else 2 if a > high else 0
    fb = 1 if b < low else 2 if b > high else 0
    return rx.frame((i-2) & 0xffffffff, (100*i-200) & 0xffffffff,
                    a,b,profile+fa+4*fb,a,a,b,b)

def kind(x):
    return "low" if x <= 120 else "rail" if x >= 720 else "high" if x >= 560 else "ok"

def check_frames(raw):
    state = rx.WireMonitor()
    output = []
    for line in raw:
        err, fields = rx.parse(line)
        assert not err, line
        flags = state.add(fields)
        output.append([flags["wireStart"], flags["wireClear"], flags["wireMask"],
                       *[w["kind"] for w in state.wires], *[w["count"] for w in state.wires]])
    return output

# Exercise every constant ADC code within each declared envelope.
vectors = read('vectors.json')
assert [vectors[k] for k in ('low_max','high_min','rail_min')]==[120,560,720]
expected = {"normal":"ok","sig_open":"high","return_4700k":"low","rail":"rail",
            "matched_before":"ok","matched_after":"high"}
ranges = {r['id']:r for r in vectors['cases']}
assert {k:ranges[k]['expected'] for k in expected}==expected
for row in ranges.values():
    lo,hi = row['counts']
    assert 0 <= lo <= hi <= 1023 and all(kind(i)==row['expected'] for i in range(lo,hi+1))
assert vectors['old_matched_source']['D']==[176,176]
assert vectors['old_matched_source']['E']==[346,610]
assert all(kind(r['actual'])==r['indication'] for r in vectors['limitations'])

csv = (HERE/'simulated_water.csv').read_bytes()
header, *rows, end = csv.split(b'\r\n')
assert header==rx.HEADER and not end and len(rows)==188
emu = read('emulation.json')
wave = read('steps.json')
series = wave["scenarios"]
assert emu["bytes"]==3888 and emu["adcConversions"]==188*64
assert emu["sha256"]==read('review.json')['sha256']['firmware/build/W01E.hex']
assert len(emu['samples'])==len(rows)
assert len(series)==7 and wave['fault_start']==5 and wave['restore']==17
actual = check_frames(rows)
for i,r in enumerate(rows):
    err,fields = rx.parse(r)
    assert not err and fields[0:2]==(i,100*(i+1))
    assert list(fields)==[emu['samples'][i][k] for k in ('seq','ms','a','b','flags','min0','max0','min1','max1')]
    if i>=182:
        assert fields[4]==[16,25,26,22,25,16][i-182]
        assert actual[i][2]==0
        continue
    scenario, frame = divmod(i,26)
    for channel in range(2):
        s=series[(scenario+2*channel)%7]
        codes=s['frames'][frame]
        assert len(codes)==16 and (sum(codes)+8)//16==fields[2+channel]
        assert fields[5+2*channel:7+2*channel]==(min(codes),max(codes))
        if frame in (0,4,24,25):
            assert not actual[i][3+channel]
        if frame==16:
            assert actual[i][3+channel]==s['expected']
        # An independent oracle looks at the actual last 48 samples.
        if frame>=2:
            window=sum(s['frames'][frame-2:frame+1],[])
            if max(window)<=120:
                assert actual[i][3+channel]=='low'
            if min(window)>=720:
                assert actual[i][3+channel]=='rail'
            if min(window)>=560:
                assert actual[i][3+channel] in ('high','rail')
            if min(window)>120 and max(window)<560:
                assert not actual[i][3+channel]
assert actual[-1][-2:]==[7,7]
assert [[i,v[2],v[0],v[1]] for i,v in enumerate(actual) if v[0] or v[1]]==emu['transitions']

# Enumerate every four-group boundary sequence and offset the second channel.
stimuli=(120,121,559,560,719,720)
cases=[]
for a in range(1024):
    b=1023-a
    lines=[encode(i,a,b) for i in range(3)]
    result=check_frames(lines)
    assert result[2][3:5]==[("" if kind(c)=="ok" else kind(c)) for c in (a,b)]
    assert not any(r[2] for r in result[:2])
    cases.append([[x.decode() for x in lines],result])
for seq in itertools.product(stimuli, repeat=4):
    pairs=list(zip(seq,seq[::-1]))+[(300,300)]*3
    lines=[encode(i,a,b) for i,(a,b) in enumerate(pairs)]
    result=check_frames(lines)
    for n,state in enumerate(result):
        for ch in (0,1):
            if n<2:
                assert not state[3+ch]
                continue
            recent=[v[ch] for v in pairs[n-2:n+1]]
            prev=result[n-1][3+ch]
            now=prev
            if max(recent)<121:now="low"
            if min(recent)>559 and prev!="rail":now="high"
            if min(recent)>719:now="rail"
            if 120<min(recent) and max(recent)<560:now=""
            assert now==state[3+ch]
            assert bool(state[0] & 1<<ch)==bool(prev!=now and now)
            assert bool(state[1] & 1<<ch)==bool(prev and not now)
    cases.append([[x.decode() for x in lines],result])

# Prolonged rail -> high must not look like restoration. Switching sides
# changes the warning without counting another independent episode.
episode = [610]*3+[836]*3+[610]*3+[6]*3+[400]*3
episode_rows=[encode(i,x,300) for i,x in enumerate(episode)]
episode_state=check_frames(episode_rows)
assert [v[3] for v in episode_state[2::3]]==["high","rail","rail","low",""]
assert episode_state[-1][-2:]==[1,0]
cases.append([[x.decode() for x in episode_rows],episode_state])
cases.append([[x.decode() for x in rows],actual])

# Old and new records must never silently share a sequence.
mixed=[encode(0,300,300),encode(1,300,300,0)]
wrong=rx.frame(0,100,600,300,16,600,600,300,300)
assert rx.parse(wrong)[0]=='flag_errors'
eol=b'\r\n'
for stream in (mixed,[encode(0,300,300,0),encode(1,300,300)]):
    test=rx.pty_trial('profile_change',[(0,eol.join(stream+[b'']))],stream[:1],
                      dict(stop='profile_changed',flagged=0,valid=1),1,keep_open=True)
    assert test['passed'] and not rx.clean_capture(test['observed']),test
events=[]
test=rx.pty_trial('emulator_water',[(0,csv),(.4,b'')],rows,
                  dict(valid=188,missing=0,flagged=sum(bool(x['flags']&15) for x in emu['samples']),
                       silences=0,profile='E'),2,block=7,on_event=events.append)
assert test['passed'],test
assert {e['kind'] for e in events if 'kind' in e}=={'high','low','rail'}
assert all(w['count']==7 and not w['active'] for w in test['observed']['wires'])
events=[]
lines=[encode(i,610,836) for i in range(5)]
test=rx.pty_trial('interrupted',[(0,eol.join(lines[:2]+[wrong]+lines[2:]+[b''])),(.2,b'')],
                  lines,dict(valid=5,flag_errors=1),1,on_event=events.append)
assert test['passed'] and [e['seq'] for e in events if "kind" in e]==[2,2]  # fifth group, after uint32 wrap
assert [e.get("error") for e in events if "error" in e]==["flag_errors"]
# A bad CRC during a sustained rail episode must report interruption once.
events=[]
lines=[encode(i,836 if i<3 else 300,300) for i in range(6)]
bad=lines[2].replace(b"836",b"835",1)
test=rx.pty_trial("interrupted_rail",[(0,eol.join(lines[:3]+[bad,bad]+lines[3:]+[b""])),(.2,b"")],
                  lines,dict(valid=6,crc_errors=2),1,on_event=events.append)
assert test["passed"] and [e["kind"] for e in events if "kind" in e]==["rail"]
assert [e["error"] for e in events if "error" in e]==["crc_errors"]
assert not any("解除" in e["event"] for e in events)
# The JavaScript implementation parses the same UART bytes independently.
js=r"""
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const model=fs.readFileSync('dashboard/index.html','utf8').match(/<script id="data-model">([\s\S]*?)<\/script>/)[1];
const {fromCSV,toCSV,HEADER,parseRow,breakContinuity,blank,addRow}=vm.runInNewContext(model+';({fromCSV,toCSV,HEADER,parseRow,breakContinuity,blank,addRow})');
const {cases,mixed,wrong}=JSON.parse(fs.readFileSync(0,'utf8'));
const csv=lines=>[HEADER,...lines,''].join('\r\n');
for(const [lines,expected] of cases){
  const data=blank();
  for(const [n,line] of lines.entries()){
    const row=parseRow(line);
    addRow(data,row);
    assert.deepEqual([row.wireStart,row.wireClear,row.wireMask,row.kind0,row.kind1,...data.wires.map(w=>w.count)],expected[n]);
  }
  assert.equal(toCSV(data),csv(lines));
  assert.equal(data.alerts.length,lines.filter(s=>Number(s.split(',')[4])!==16).length);
}
assert.throws(()=>fromCSV(csv(mixed)),{code:"PROFILE"});
assert.throws(()=>parseRow(wrong),{code:"FLAGS"});
const d=fromCSV(csv(cases.at(-2)[0].slice(0,3)));
breakContinuity(d);
assert.equal(d.wires[0].count,1);
assert.equal(d.wires[0].kind,'');
assert.equal(d.wires[0].high,0);
"""
subprocess.run(['node','-e',js],input=json.dumps(dict(cases=cases,mixed=[x.decode() for x in mixed],
               wrong=wrong.decode())),text=True,cwd=HERE.parents[1],check=True,timeout=40)
print("PASS E, 188 HEX records, 7 fault traces on both channels, 1024 codes, 1296 boundary sequences, CRC, PTYs and profile isolation")
