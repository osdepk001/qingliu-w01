"""W01 Rev D. Independent ngspice batch analysis of the exported analog nets.
Only run the known local test decks generated below, never arbitrary control input.
"""
import argparse, hashlib, itertools, json, math, os, re, shutil, subprocess, tempfile
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parents[1]
if not __debug__:raise SystemExit('Run without -O.')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--report',action='store_true',help='replace result.json and example decks')
args=parser.parse_args()
local=root/'.local-tools/nglocal/bin/ngspice'
exe=os.getenv('NGSPICE') or (str(local) if local.is_file() else shutil.which('ngspice'))
if not exe:raise SystemExit('ngspice is required. Point NGSPICE at the local executable.')
exe=str(Path(exe).resolve())
source='electronics/eda/PCB_W01.json'
data=(root/source).read_bytes()
digest=hashlib.sha256(data).hexdigest()
review=json.loads((root/'electronics/review.json').read_text())
assert review['revision']=='W01 Rev D' and digest==review['sha256'][source]
model=(root/'electronics/analog.json').read_bytes()
assert hashlib.sha256(model).hexdigest()==review['sha256']['electronics/analog.json']
expect=json.loads(model)
components={}
for shape in json.loads(data)['shape']:
    if not shape.startswith('LIB~'):continue
    seg=[x.split('~') for x in shape.split('#@$')]
    ref,=[s[10] for s in seg if s[:2]==['TEXT','P']]
    value,=[s[10] for s in seg if s[:2]==['TEXT','N']]
    nets={int(s[8]):s[7] for s in seg if s[0]=='PAD'}
    assert ref not in components
    components[ref]=(value,nets)
assert len(components)==19
def pin(ref,n):
    orig=components[ref][1][n]
    assert re.fullmatch('[A-Z][A-Z0-9_]*',orig)
    return '0' if orig=='GND' else orig.lower()
def pair(ref):
    return pin(ref,1)+' '+pin(ref,2)
def common():
    lines=['* From the pad nets of the Rev D PCB. Only the two analog branches.',
           '* PPTC represented by fixed cold resistance. No thermal or trip model.',
           '.options reltol=1e-8 vntol=1e-10 abstol=1e-13']
    for ref in ['R4','R5','R6','R7','C1','C2','C3','C4','F1','F2']:
        value=components[ref][0]
        if ref.startswith('F'):
            assert value=='PPTC 50mA'
            lines.append('R'+ref+' '+pair(ref)+' 9.2')
        else:
            assert value=={'R4':'4.7k','R5':'22k','R6':'4.7k','R7':'22k',
                           'C1':'4.7u','C2':'4.7u','C3':'100n','C4':'100n'}[ref]
            lines.append(ref+' '+pair(ref)+' '+value)
    return lines
v5=pin('U1',27)
a,b=pin('U1',19),pin('U1',20)
p,q=pin('J1',2),pin('J2',2)
x,y=pin('J1',3),pin('J2',3)
assert pin('U1',4)==pin('U1',29)==pin('J1',1)==pin('J2',1)=='0'
assert (v5,a,b,p,q,x,y)==('v5','adc_a','adc_b','va','vb','in_a','in_b')
for ref,u,v in [('R4',x,a),('R5',a,'0'),('R6',y,b),('R7',b,'0'),
                ('C1',a,'0'),('C2',b,'0'),('C3',p,'0'),('C4',q,'0'),
                ('F1',v5,p),('F2',v5,q)]:
    assert {pin(ref,1),pin(ref,2)}=={u,v},ref
power='Vusb '+v5+' 0 5'
decks={}
def run(name,extra,cmd):
    deck='\n'.join(['W01 Rev D / '+name,*common(),*extra,'.control','set numdgt=15',
        'set wr_singlescale','set noaskquit',*cmd,'quit','.endc','.end',''])
    decks[name]=deck
    with tempfile.TemporaryDirectory(prefix='.w01-spice-',dir=here) as td:
        f=Path(td)/(name+'.cir');f.write_text(deck)
        call=subprocess.run([exe,'-n','-b',f.name],cwd=td,capture_output=True,text=True,
            env={**os.environ,'HOME':td,'LC_ALL':'C','SPICE_HISTORY':'/dev/null'},timeout=80)
        msg=call.stdout+call.stderr
        if call.returncode or re.search(r'(?i)error:|fatal|analysis aborted|singular matrix|warning:',msg):
            raise RuntimeError(name+' '+msg[-2200:])
        vals=[]
        for s in (Path(td)/'values.dat').read_text().splitlines():
            row=list(map(float,s.split()))
            assert all(map(math.isfinite,row))
            vals.append(row)
        return vals
def near(actual,target,tol=1e-5):
    assert abs(actual-target)<=tol,(actual,target,tol)
def solve(name,extra):
    rows=run(name,extra,['op',f'wrdata values.dat v({a}) v({b}) v({p}) v({q}) v({v5})'])
    assert len(rows)==1 and len(rows[0])==6,(name,rows)
    return rows[0][1:]
def drive(name,extra,expected=None):
    values=solve(name,extra)
    codes=[v*1024/values[-1] for v in values[:2]]
    if expected is not None:
        for actual,want in zip(codes,expected):near(actual,want)
    tests.append(dict(id=name,adc_v=values[:2],vref=values[-1],ports_v=values[2:4],counts=codes))
    return values
tests=[]
base=expect['common_1k_dual']
dual=[power,f'Rtop {p} mid 1k','Rbot mid 0 1k',f'Vwa mid {x} 0',f'Vwb mid {y} 0']
drive('open',[power],[0,0])
drive('shared_mid',dual,base['example']['count'])
drive('only_A',dual[:-1],[expect['common_1k_single']['example']['count'][0],0])
drive('only_B',dual[:-2]+dual[-1:],[0,expect['common_1k_single']['example']['count'][0]])
drive('pots',[power,f'Rpa {p} {x} 5k',f'Rga {x} 0 5k',f'Vwb {q} {y} 0',f'Rgb {y} 0 10k'],
      [expect['ideal_B10k'][i]['count'] for i in [2,4]])
load=[f'Ia {p} 0 6m',f'Ib {q} 0 3m',f'Vsa {x} 0 2.3',f'Vsb {y} 0 1']
gain=expect['low_Z_gain']
v=drive('module_5V',[power,*load],[expect['source_cases'][0]['count_by_AVcc'][2],gain*1024/5])
near(v[2],4.9448);near(v[3],4.9724)
drive('module_4V5',[f'Vusb {v5} 0 4.5',*load],[expect['source_cases'][0]['count_by_AVcc'][0],gain*1024/4.5])
drive('open_leakage',[power,f'Ileak 0 {a} 0.3u',f'Vsb {y} 0 1'],[1.35168,gain*1024/5])
drive('input_at_supply',[power,f'Vsa {x} 0 5',f'Vsb {y} 0 1'],[gain*1024,gain*1024/5])
# 7 two-valued parameters: external divider pair, 4 board resistors, F1.
cmd=['set appendwrite']
for rs in itertools.product(*([(990,1010)]*2+[(4653,4747),(21780,22220)]*2+[(7.3,11.1)])):
    cmd.extend('alter '+ref+' = '+str(r) for ref,r in zip(('rtop','rbot','r4','r5','r6','r7','rf1'),rs))
    cmd+=['op',f'wrdata values.dat v({a}) v({b})','destroy $curplot']
corners=run('corners',dual,cmd)
assert len(corners)==128
vals=[r[i]*1024/5 for r in corners for i in [1,2]]
bounds=[min(vals),max(vals)];diff=max(abs(r[1]-r[2])*1024/5 for r in corners)
for actual,target in zip(bounds,base['count_at_corners']):near(actual,target)
near(diff,base['max_pair_difference_at_corners'])
# AC: linear gain of a low-impedance source. 10, 50, 60 Hz included exactly via linear sweep.
ac=run('response',[power,f'Vsa {x} 0 dc 1 ac 1',f'Vsb {y} 0 1'],
    ['ac lin 2000 1 2000',f'wrdata values.dat mag(v({a}))'])
assert len(ac)==2000
small={str(i):ac[i-1][1] for i in (1,10,50,60,100,355,1000,2000)}
cutoff=next(t for t,v in ac if v<gain/math.sqrt(2))
near(cutoff,expect['source_cases'][0]['pole_Hz'],1.0)
for index,(f,g) in enumerate(ac,1):
    near(f,index,1e-8)
    near(g,gain/math.sqrt(1+(f/expect['source_cases'][0]['pole_Hz'])**2),1e-6)
# Only change C1, R4 and R5. Simulate the same input node both with the
# previous 100 nF value and with Rev D's 4.7 uF. A 50% effective value is
# a deliberately hypothetical stress case, not a capacitor specification.
grid=list(itertools.product((100,4700),(1.0,0.5),(0.9,1,1.1),
                           (4653,4700,4747),(21780,22000,22220)))
cmd=['set appendwrite']
for nominal,fraction,tolerance,rs,rd in grid:
    c_nf=nominal*fraction*tolerance
    cmd += [f'alter c1 = {c_nf:.8g}n',f'alter r4 = {rs}',f'alter r5 = {rd}']
    for f in (50,60):
        cmd += [f'ac lin 1 {f} {f}',f'wrdata values.dat mag(v({a}))','destroy $curplot']
responses=run('sensitivity',[power,f'Vsa {x} 0 dc 1 ac 1',f'Vsb {y} 0 1'],cmd)
assert len(responses)==2*len(grid)==216,(len(responses), responses[:5])
summary=[]
for nominal,fraction in itertools.product((100,4700),(1.0,0.5)):
    by_freq={}
    for fi,freq in enumerate((50,60)):
        values=[]
        for i,(n,d,t,rs,rd) in enumerate(grid):
            if (n,d)!=(nominal,fraction):continue
            f,mag=responses[2*i+fi]
            near(f,freq,1e-9)
            # Direct complex impedance of the parallel shunt and capacitor.
            c=round(n*d*t,6)*1e-9
            parallel=1/(1/rd+2j*math.pi*f*c)
            near(mag,abs(parallel/(rs+parallel)),1e-8)
            values.append((mag,t,rs,rd))
        assert len(values)==27
        center,=[m for m,t,rs,rd in values if (t,rs,rd)==(1,4700,22000)]
        if (nominal,fraction)==(4700,1.0):near(center,small[str(freq)],1e-8)
        assert min(values)[1:]==(1.1,4747,21780)
        assert max(values)[1:]==(0.9,4653,22220)
        by_freq[str(freq)]=dict(center=center,min=min(values)[0],max=max(values)[0])
    summary.append(dict(nominal_nF=nominal,effective_fraction=fraction,
                        effective_nF=nominal*fraction,gain_v_per_v=by_freq))
sensitivity=dict(
    assumption='Ideal low-Z source. Effective fraction 0.5 is hypothetical, not a part guarantee.',
    cases=len(grid),ac_points=len(responses),c1_tolerance_factors=[0.9,1.0,1.1],
    r4_ohm=[4653,4700,4747],r5_ohm=[21780,22000,22220],scenarios=summary)
# Transient: a stable input B checks the limits of an ideal independent return model.
step=run('step',[power,f'Vsa {x} 0 pulse(0 2.3 1m 1n 1n 250m 500m)',f'Vsb {y} 0 1'],
    ['tran 10u 200m 0 10u',f'wrdata values.dat v({a}) v({b})'])
step_target=2.3*gain
rise=next(t for t,v,_ in step if v>=step_target*(1-math.exp(-1)))-.001
settle=next(t for t,v,_ in step if v>=step_target-5/2048)-.001
near(rise*1000,expect['source_cases'][0]['tau_ms'],.011)
near(settle*1000,expect['source_cases'][0]['tau_ms']*math.log(step_target*2048/5),.011)
assert max(abs(row[2]-gain) for row in step)<1e-6
# Model a signal wire opened after the input capacitor was charged at DC.
release=run('unplug',[power,'Vbase src 0 2.3','Vgate ctrl 0 pulse(1 0 1m 1n 1n 3 6)',
    f'Sopen src {x} ctrl 0 wire','.model wire sw(ron=0.001 roff=1e13 vt=0.5 vh=0.01)',f'Vsb {y} 0 1'],
    ['tran 100u 2.5 0 100u',f'wrdata values.dat v({a}) v({b})'])
unplug=next(t for t,v,_ in release if t>.001 and v*1024/5<6)-.001
near(unplug*1000,103.4*math.log(step_target*1024/5/6),.11)
def check_wave(trace,is_step):
    # Time in ms, source changes at 1 ms. Compare the entire curve, not
    # just the first point beyond a threshold. Allow 1 uV for numeric error.
    tau=expect['source_cases'][0]['tau_ms'] if is_step else 103.4
    last=-1.
    for t,v in trace:
        assert t>last and t>=0
        decay=math.exp(-max(0.,t-1.)/tau)
        near(v,step_target*(1-decay if is_step else decay),1e-6)
        last=t
    near(last,200. if is_step else 2500.,1e-5)
for trace,is_step in ((step,True),(release,False)):
    check_wave(((t*1000,v) for t,v,_ in trace),is_step)
# Intentional rail coupling through a hypothetical upstream 0.5 ohm shared path.
coupled=run('shared_supply',['Vsource bus 0 5',f'Rshared bus {v5} 0.5',f'Ia {p} 0 pulse(3m 6m 1m 1u 1u 5m 15m)',
    f'Ib {q} 0 3m',f'Vsa {x} 0 1',f'Vsb {y} 0 2.3'],
    ['tran 2u 3m 0 2u',f'wrdata values.dat v({p}) v({q}) v({v5})'])
drops=[(coupled[0][j]-coupled[-1][j])*1000 for j in (1,2,3)]
for actual,target in zip(drops,[29.1,1.5,1.5]):near(actual,target,1e-4)
def small_trace(trace,spacing):
    return [[round(t*1e3,5),round(u,8)] for k,(t,u,_) in enumerate(trace) if k%spacing==0 or k==len(trace)-1]
version=subprocess.check_output([exe,'--version'],text=True,stderr=subprocess.STDOUT)
tool=next(line.strip(' *') for line in version.splitlines() if 'ngspice-' in line)
report=dict(tool=tool,mode='ngspice / passive analog model / simulated only',pcb_sha256=digest,
    drive=tests,corner_runs=len(corners),count_range=bounds,worst_channel_difference=diff,
    ac_points=len(ac),gain_v_per_v=small,first_below_half_power_hz=cutoff,step_tau_ms=rise*1000,
    step_half_lsb_ms=settle*1000,open_to_below_6_ms=unplug*1000,shared_supply_drop_mV=drops,
    step_trace=small_trace(step,100),open_trace=small_trace(release,125),sensitivity=sensitivity)
examples=('shared_mid','response','step','unplug','shared_supply','sensitivity')
if args.report:
    (here/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    for name in examples:
        (here/(name+'.cir')).write_text(decks[name])
else:
    saved=json.loads((here/'result.json').read_text())
    assert saved['pcb_sha256']==digest and saved['corner_runs']==128
    assert saved['ac_points']==len(ac) and saved['gain_v_per_v'].keys()==small.keys()
    for name in ('step_trace','open_trace'):
        assert len(saved[name])>=200 and saved[name][0][0]==0
        check_wave(saved[name],name=='step_trace')
    for name in examples:assert (here/(name+'.cir')).read_text()==decks[name]
    for item,prev in zip(tests,saved['drive']):
        assert item['id']==prev['id']
        for key in ('counts','adc_v','ports_v'):
            assert len(item[key])==len(prev[key])
            for u,v in zip(item[key],prev[key]):near(u,v)
        near(item['vref'],prev['vref'])
    assert len(tests)==len(saved['drive'])
    for key,v in small.items():near(v,saved['gain_v_per_v'][key],1e-8)
    for key in ('count_range','shared_supply_drop_mV'):
        assert len(report[key])==len(saved[key])
        for u,v in zip(report[key],saved[key]):near(u,v)
    for key,tol in [('worst_channel_difference',1e-5),('first_below_half_power_hz',1e-8),
                    ('step_tau_ms',.011),('step_half_lsb_ms',.011),('open_to_below_6_ms',.11)]:
        near(saved[key],report[key],tol)
    old=saved['sensitivity']
    assert len(old['scenarios'])==len(summary)
    for key in sensitivity:
        if key!='scenarios':assert old[key]==sensitivity[key]
    for prev,cur in zip(old['scenarios'],summary):
        for key in ('nominal_nF','effective_fraction','effective_nF'):assert prev[key]==cur[key]
        for freq in ('50','60'):
            for key in ('center','min','max'):
                near(prev['gain_v_per_v'][freq][key],cur['gain_v_per_v'][freq][key],1e-8)
print('PASS',tool, 'DC',len(tests),'corners',bounds,'max pair delta',diff,
      'AC',small,'sensitivity cases',len(grid),'step tau, settle, release (ms)',rise*1000,settle*1000,unplug*1000,'rail changes (mV)',drops)
