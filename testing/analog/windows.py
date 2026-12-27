"""Verify actual Rev D HEX sample times against ngspice and sweep event offsets."""
from bisect import bisect_right
from binascii import crc_hqx
import hashlib

import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

if not __debug__:
    raise SystemExit("Assertions must be enabled")
here=Path(__file__).resolve().parent
root=here.parents[1]
emulator=here.parent/'emulator'
events=json.loads((emulator/'events.json').read_text())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert events['sha256']==sha(root/'firmware/build/W01.hex')
assert len(events['samples'])==120 and events['adcConversions']==7680
assert events['poisonedDiscardReads']==3840
model=json.loads((root/'electronics/analog.json').read_text())
assert model['revision']=='W01 Rev D'
# The shared branch fragment is checked against the deck produced from the PCB.
# Do not feed files or arbitrary control commands from disk into the solver.
branches="""R4 adc_a in_a 4.7k
R5 adc_a 0 22k
R6 adc_b in_b 4.7k
R7 adc_b 0 22k
C1 adc_a 0 4.7u
C2 adc_b 0 4.7u
C3 va 0 100n
C4 vb 0 100n
RF1 v5 va 9.2
RF2 v5 vb 9.2
Vusb v5 0 5
"""
assert branches in (here/'unplug.cir').read_text()
deck="""W01 D / time-aligned input transients / virtual stimulus only
.options reltol=1e-8 vntol=1e-10 abstol=1e-13
"""+branches+"""Vsrc src 0 PWL(0 2.3 1.2 2.3 1.20000001 0 1.7 0 1.70000001 2.3
+ 1.95 2.3 1.95000001 0 2.2 0 2.20000001 2.3)
Vctrl ctrl 0 PWL(0 1 3.2 1 3.20000001 0 6.5 0 6.50000001 1
+ 7.2 1 7.20000001 0 11 0 11.00000001 1)
Sopen src in_a ctrl 0 wire
.model wire sw(ron=0.001 roff=1e13 vt=0.5 vh=0.01)
Ileak 0 adc_a PWL(0 0 7.2 0 7.20000001 0.3u 11 0.3u 11.00000001 0)
* B: remote low-impedance 0V output, 4.7k series + 100k to loaded VB
Ib vb 0 3m
Rbseries remote 0 4.7k
Rbbias vb remote 100k
VgateB gateb 0 PWL(0 1 3.2 1 3.20000001 0 6.5 0 6.50000001 1)
Sb remote in_b gateb 0 wire
IleakB 0 adc_b PWL(0 0 3.2 0 3.20000001 0.3u 6.5 0.3u 6.50000001 0)
.control
set numdgt=15
set wr_singlescale
set noaskquit
tran 100u 12.2 0 100u
wrdata trace.dat v(adc_a) v(adc_b)
quit
.endc
.end
"""

def solve():
    local=root/'.local-tools/nglocal/bin/ngspice'
    exe=os.getenv('NGSPICE') or (local if local.exists() else shutil.which('ngspice'))
    if not exe: raise SystemExit('Point NGSPICE at a local ngspice binary.')
    with tempfile.TemporaryDirectory(prefix='w01-events-') as tmp:
        path=Path(tmp)/'events.cir'
        path.write_text(deck)
        proc=subprocess.run([str(Path(exe).resolve()),'-n','-b',path.name],cwd=tmp,
            env={**os.environ,'HOME':tmp,'LC_ALL':'C','SPICE_HISTORY':'/dev/null'},
            text=True,capture_output=True,timeout=100)
        output=proc.stderr+proc.stdout
        if proc.returncode or re.search('error:|warning:|fatal|aborted',output,re.I):
            raise RuntimeError(output[-1500:])
        ts,va,vb=[],[],[]
        with (Path(tmp)/'trace.dat').open() as f:
            for line in f:
                t,a,b=map(float,line.split())
                assert not ts or 0<t*1000-ts[-1]<=.10001
                assert -1e-6<a<2.31 and 0<b<.18
                ts.append(t*1000)
                va.append(a)
                vb.append(b)
    assert ts[0]==0 and math.isclose(ts[-1],12200)
    return ts,(va,vb)

def validate_replay():
    ts,signals=solve()
    # Interpolate only within the two adjacent solution points around a sample.
    def interpolate(t,c):
        j=bisect_right(ts,t)
        assert 0<j<len(ts)
        f=(t-ts[j-1])/(ts[j]-ts[j-1])
        return (1-f)*signals[c][j-1]+f*signals[c][j]
    lines=(emulator/'simulated_events.csv').read_bytes().split(b'\r\n')
    assert lines.pop()==b'' and lines.pop(0)==b'seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16'
    assert len(lines)==len(events['volts'])==len(events['readTimes'])==120
    errors=[]
    output=[]
    for i,line in enumerate(lines):
        payload,crc=line.rsplit(b',',1)
        assert crc==b'%04X'%crc_hqx(payload,0xffff)
        data=[int(s) for s in payload.split(b',')]
        sample=events['samples'][i]
        assert data==[sample[k] for k in ('seq','ms','a','b','flags','min0','max0','min1','max1')]
        assert data[0]==i
        for c in (0,1):
            times=events['readTimes'][i][c]
            assert len(times)==len(events['volts'][i][c])==16
            voltages=[interpolate(t,c) for t in times]
            errors.extend(abs(a-b) for a,b in zip(voltages,events['volts'][i][c]))
            codes=[math.floor(v*1024/5) for v in voltages]
            assert (sum(codes)+8)//16==data[2+c]
            assert [min(codes),max(codes)]==data[5+2*c:7+2*c]
            assert (data[4]>>(2*c))&3==(min(codes)<6)+2*(max(codes)>1017)
        output.append([data[j] for j in (1,2,5,6,4)])
    assert len(errors)==3840 and max(errors)<10e-6, max(errors)
    assert output[0][1:]==output[2][1:]==[388,388,388,0]
    assert all(any(lo<=r["startMs"]<hi and r['flags']&1 for r in events['samples'])
               for lo,hi in [(1200,1700),(1950,2200),(3200,6500),(7200,11000)])
    assert [events['samples'][i]['b'] for i in (0,50,119)]==[32,1,32]
    # Independent decode of alarm history, with two concurrent suspect inputs.
    want=[[14,1,1,0],[18,0,0,1],[35,2,2,0],[38,3,1,0],[66,2,0,1],[67,0,0,2],[78,1,1,0],[111,0,0,1]]
    assert events['transitions']==want
    sys.path.insert(0,str(here.parent/'serial'))
    import run as reader
    w=reader.WireMonitor()
    history=[]
    for i,line in enumerate(lines):
        err,fields=reader.parse(line)
        assert err is None
        r=w.add(fields)
        if r["wireStart"] or r["wireClear"]:history.append([i,r["wireMask"],r["wireStart"],r["wireClear"]])
    assert history==want and [v['count'] for v in w.wires]==[3,1]
    print('PASS ngspice versus HEX, 3840 retained samples, 120 frames, max voltage error (uV)',round(max(errors)*1e6,4))
    return output

def sweep():
    # Each hypothetical event starts from a fully settled initial condition.
    # Bin the first retained A0 conversion strictly below the six-count boundary.
    reads=[t for pair in events['readTimes'] for t in pair[0]]
    stops=[s['startMs']+s['scanMs'] for s in events['samples']]
    starts=[s['startMs'] for s in events['samples']]
    assert reads==sorted(reads) and all(t<stops[i//16] for i,t in enumerate(reads))
    phases=[starts[i]+(starts[i+1]-starts[i])*k/1000 for i in range(8) for k in range(1000)]
    durations=[50,90,100,150,250,500,750,900,1000,1100,2000,2100,2500,3000,3050]
    assert max(phases)+max(durations)+1<reads[-1]
    params=model['assumptions']
    rd,rs,cap=params['Rdown_ohm'],params['Rseries_ohm'],params['C_nF']*1e-9
    tau=1000*cap*rd*rs/(rd+rs)
    assert abs(tau-model['source_cases'][0]['tau_ms'])<1e-7
    initial=2.3*rd/(rd+rs)
    level=6*5/1024
    cases=[]
    for mode,tc,offset in [('zero',tau,0),('open',1000*cap*rd,0),('leakage',1000*cap*rd,0.30e-6*rd)]:
        crossing=None if offset>=level else tc*math.log((initial-offset)/(level-offset))
        results=[]
        for duration in durations:
            delays=[]
            confirmed=[]
            last=offset+(initial-offset)*math.exp(-duration/tc)
            end=duration+tau*math.log((initial-last)/(initial-level)) if last<level else None
            assert (end is not None)==(crossing is not None and crossing<duration)
            for number,t0 in enumerate(phases):
                hit=None
                if end is not None:
                    index=bisect_right(reads,t0+crossing)
                    if reads[index]<t0+end:
                        hit=index
                        delays.append(stops[index//16]-t0)
                        # Three whole windows must fit below the threshold.
                        first=(index+15)//16
                        if reads[16*(first+3)-1]<t0+end:confirmed.append(stops[first+2]-t0)
                # Independently recompute actual sample voltages on a spread
                # of offsets and at the ends of each phase grid.
                if number%113==0 or number%1000 in (0,999):
                    observed=None
                    for index in range(bisect_right(reads,t0),len(reads)):
                        dt=reads[index]-t0
                        v=offset+(initial-offset)*math.exp(-dt/tc) if dt<=duration else initial+(last-initial)*math.exp(-(dt-duration)/tau)
                        if math.floor(v*1024/5)<6:
                            observed=index
                            break
                        if dt>duration:break
                    assert observed==hit,(mode,t0,duration)
            results.append(dict(duration_ms=duration,hits=len(delays),suspects=len(confirmed),
                suspect_ms=[round(min(confirmed),3),round(max(confirmed),3)] if confirmed else None,
                group_finish_ms=[round(min(delays),3),round(max(delays),3)] if delays else None))
        assert all(0<=r['suspects']<=r['hits'] for r in results)
        assert results[-1]['suspects']==8000 and results[-1]['suspect_ms'][1]<900
        assert [r['hits'] for r in results]==sorted(r['hits'] for r in results)
        cases.append(dict(mode=mode,threshold_ms=round(crossing,4) if crossing is not None else None,
                          min_count_at_steady_state=math.floor(offset*1024/5),results=results))
    assert cases[0]['results'][0]['hits']==0 and cases[0]['results'][-1]['hits']==8000
    assert cases[0]['results'][5]['hits']==8000
    for case in cases[1:]:
        assert case['results'][4]['hits']==0 and case['results'][5]['hits']==8000
    assert cases[2]['min_count_at_steady_state']==1
    for c in [0,1]:
        ts=[t for pair in events['readTimes'] for t in pair[c]]
        assert max(b-a for a,b in zip(ts,ts[1:]))<6.45
    return dict(offsets=len(phases), cases=cases, total=len(phases)*len(cases)*len(durations),
                longest_A1_gap_ms=round(max(b-a for a,b in zip(ts,ts[1:])),4),
                longest_A0_gap_ms=round(max(b-a for a,b in zip(reads,reads[1:])),4))

if __name__=='__main__':
    replay=validate_replay()
    stats=sweep()
    result=dict(analysis='W01 Rev D, nominal water teaching model, simulated time offsets only',
        sha256={str(p.relative_to(root)):sha(p) for p in [emulator/'events.json',emulator/'simulated_events.csv',
                 root/'electronics/analog.json',here/'unplug.cir',root/'firmware/build/W01.hex']},
        replay=replay,**stats)
    for name,body in [('events.cir',deck),('windows.json',json.dumps(result,indent=2)+'\n')]:
        target=here/name
        if '--report' in sys.argv: target.write_text(body)
        else: assert target.read_text()==body, name+' out of date'
    print('PASS',stats['total'],'synthetic event offsets, longest A0 gap (ms)',stats['longest_A0_gap_ms'])
