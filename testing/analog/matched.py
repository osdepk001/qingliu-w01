"""Replay both firmware timing captures on identical Rev C.1 event starts."""
from pathlib import Path
import math, json, hashlib
from bisect import bisect_right

if not __debug__:
    raise SystemExit("Run with assertions enabled")
folder=Path(__file__).resolve().parent
archive=folder.parent/'emulator/revc1-events.json'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='c7738174171957ca3165d7a30e6ca9dc8de065ba575fa9afb64e0b8925335682'
c=json.loads(archive.read_text())
d=json.loads((folder.parent/'emulator/events.json').read_text())
assert c['sha256']=='baca02164a0bf58047ce61ef3e3d970044b1f596024a91741665046772b063b3'
assert d['sha256']==hashlib.sha256((folder.parents[1]/'firmware/build/W01.hex').read_bytes()).hexdigest()
starts=[row['startMs'] for row in c['samples']]
grid=[starts[i]+(starts[i+1]-starts[i])*k/1000 for i in range(8) for k in range(1000)]
assert len(grid)==len(set(grid))==8000
# Search from threshold crossing, then check the actual sample and adjacent
# one using the charging / discharging equations, independently of windows.py.
def replay(run,down):
    a=[t for group in run['readTimes'] for t in group[0]]
    assert run['samples'][0]['startMs']<=min(grid)<max(grid)+3051<a[-1]
    v0=2.30*down/(4700+down)
    charge=.0047*4700*down/(4700+down)
    limit=5*6/1024
    def test(duration,constant,base):
        if base>=limit:
            assert math.floor(base*1024/5)>=6
            return set()
        threshold=constant*math.log((v0-base)/(limit-base))
        minimum=base+(v0-base)*math.exp(-duration/constant)
        def low(dt):
            if dt<=0:return False
            if dt<=duration:v=base+(v0-base)*math.exp(-dt/constant)
            else:v=v0+(minimum-v0)*math.exp((duration-dt)/charge)
            return math.floor(v*1024/5)<6
        detected=set()
        for idx,start in enumerate(grid):
            k=bisect_right(a,start+threshold)
            assert not low(a[k-1]-start)
            if low(a[k]-start):detected.add(idx)
        return detected
    return (test(500,charge,0), test(2500,.0047*down,0), test(3050,.0047*down,.3e-6*down))
old,new=replay(c,100000),replay(d,22000)
for label,before,after,count in zip(('500 ms, zero drive','2500 ms, open','3050 ms, leakage'),old,new,(4019,4515,0)):
    assert len(before)==count and before<=after and len(after)==8000
    print('PASS',label,'at identical C.1 onsets. C.1',len(before),'D',len(after),'recovered',len(after-before))
