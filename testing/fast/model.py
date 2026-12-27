"""F water teaching board. DC envelopes + independent two-channel ngspice comparison.
No device I/O. SI units. All component values and pulse sources are synthetic.
"""
import argparse, itertools as it, json, math, os, re, shutil, subprocess, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if not __debug__:
    raise SystemExit('Use normal Python, without -O')
V = (4.5,5.25)
ERROR = 8
VT = 1.83*8.617333262e-5*300.15
IS = 4.35e-9
def resistor(r):
    return (r*.99,r*1.01)
def divider(v,top,bottom):
    return v*bottom/(top+bottom),top*bottom/(top+bottom)
def adc(v,rail):
    return max(0,min(1023,math.floor(v*1024/rail)))
def trip(h,l):
    return max(h,l)>=580 or not 25<h-l<120
def output(v,rail):
    return min(rail-.025,max(.025,v))
def span(xs):
    return [min(xs),max(xs)]
def point(v,x,rs,ri,rb,rt,rd,inject,drive,channels=2):
    # Identical branches. A second low branch is cross-checked separately in SPICE.
    r = rs+ri
    ref,rc = divider(v,rt,rd)
    req = rb*r/(rb+r)
    u = req*(x/r+drive/rb+inject)
    # Find diode junction voltage, including its series resistance and
    # shared reference lift. Monotonic for all the input combinations.
    z = req+channels*rc+.65
    lo,hi = min(u-ref,-6.),1.
    for _ in range(48):
        w=(lo+hi)/2
        if w+z*IS*math.expm1(w/VT)>u-ref:hi=w
        else:lo=w
    i=(u-ref-(lo+hi)/2)/z
    p=u-req*i
    assert abs((x-p)/r+(drive-p)/rb+inject-i)<1e-12
    return p,ref+channels*rc*i,(x-p)/r,i

def sweep():
    cases={}
    for name,src,rs in [
            ('normal',(0,1.1,2.3),(0,1000)),('open',(0.,),(1e12,)),
            ('up68',('v',),(68000,)),('mid68',(1.1,),(68000,)),
            ('down68',(0.,),(68000,)),('mid47',(1.1,),(47000,)),
            ('mid10',(1.1,),(10000,)),('matched',(1.1,),(1000,)),
            ('rail',('v',),(0,)),('over',(12.,),(0,))]:
        vals=[]
        for v,x,r,ri,rb,rt,rd,inj,sag in it.product(V,src,rs,resistor(22000),
                resistor(330000),resistor(330),resistor(470),(-30e-9,30e-9),(0,.05)):
            if x=='v':x=v
            hh,ll=[point(v,x,r,ri,rb,rt,rd,inj,drive) for drive in (v-sag,sag)]
            h,l=[adc(output(p,v),v) for p,_,_,_ in (hh,ll)]
            vals.append((h,l,h-l,hh[0],ll[0],hh[2]*1e6,ll[2]*1e6,hh[1],ll[1],
                         max(hh[3],ll[3])*1e6,max(hh[0],ll[0])-v))
        d={k:[round(a,6) for a in span(col)] for k,col in zip(
            ['h','l','delta','ph','pl','module_h_uA','module_l_uA','ref_h','ref_l','diode_uA','p_minus_v'],zip(*vals))}
        d['corners']=len(vals)
        # Test both error directions; extrema alone do not establish a channel's paired response.
        for h,l,*_ in vals:
            # Distance between the rectangle and the valid strip (both values below 580).
            h0,h1=max(0,h-ERROR),min(579,h+ERROR)
            l0,l1=max(0,l-ERROR),min(579,l+ERROR)
            possible=h0<=h1 and l0<=l1 and h1-l0>=26 and h0-l1<=119
            if name in ('normal','matched'):
                assert possible and h+ERROR<580 and l+ERROR<580
                assert h-l-2*ERROR>25 and h-l+2*ERROR<120,(name,d)
            elif name!='mid10':
                assert not possible,(name,h,l,d)
        cases[name]=d
    # Look for a missed fault with a voltage source identical to an intact module.
    assert cases['mid10']['delta'][1]<120
    for v in V:
        # Construct a different two-resistor network with the same terminal
        # behaviour: RA to V5, RG to ground. Check KCL at the source pin.
        ra,rg=1000*v/1.1,1000*v/(v-1.1)
        for drive in [0,v]:
            p,ref,im,_=point(v,1.1,1000,22000,330000,330,470,0,drive)
            w=p+im*22000
            assert abs((v-w)/ra-w/rg-im)<1e-12
            fake=point(v,v*rg/(ra+rg),ra*rg/(ra+rg),22000,330000,330,470,0,drive)
            assert abs(fake[0]-p)<1e-9 and abs(fake[1]-ref)<1e-9
    # Direct bound for any source in [0,12] on both SIGs. Positive forward drop
    # bounded by 1 V as an assumption. Divider tolerance, both injectors and leakage.
    bounds=[]
    for v in V:
        i=12/21780+v/326700+30e-9
        lim=v*474.7/(326.7+474.7)+2*i*divider(v,333.3,474.7)[1]+1
        assert lim<v
        bounds.append(dict(rail=v,peak_p_V=round(lim,6),margin_V=round(v-lim,6),
                           max_diode_mA=round(i*1000,6)))
    # Additional paths to fixed fractions of Vcc with nonsymmetric opposing leakage.
    n=miss=0
    for v,r,k,ri,rb,rt,rd in it.product(V,[47000,68000,100000,220000,1000000],
            range(41),resistor(22000),resistor(330000),resistor(330),resistor(470)):
        h,l=[adc(output(point(v,v*k/40,r,ri,rb,rt,rd,inj,u)[0],v),v) for u,inj in [(v-.05,-30e-9),(.05,30e-9)]]
        n+=1
        if h-ERROR<580 and h-l-2*ERROR<120:miss+=1
    assert not miss
    return dict(cases=cases,dc_points=sum(x['corners'] for x in cases.values()),
                grid_checks=n,positive_bound=bounds)

def solve(lines):
    exe=os.environ.get('NGSPICE') or str(ROOT/'.local-tools/nglocal/bin/ngspice')
    if not Path(exe).is_file():exe=shutil.which(exe) or shutil.which('ngspice')
    if not exe:raise SystemExit('Set NGSPICE or install ngspice')
    with tempfile.TemporaryDirectory(prefix='w01f-') as tmp:
        f=Path(tmp)/'study.cir'
        f.write_text('\n'.join(lines+['quit','.endc','.end','']),encoding='ascii')
        p=subprocess.run([str(Path(exe).resolve()),'-n','-b',f.name],cwd=tmp,capture_output=True,
                         text=True,timeout=150,env=dict(os.environ,HOME=tmp,LC_ALL='C',SPICE_HISTORY='/dev/null'))
        log=p.stdout+p.stderr
        if p.returncode or re.search('error:|warning:|aborted|fatal',log,re.I):
            raise RuntimeError(log[-1200:])
        for s in (Path(tmp)/'trace.dat').read_text().splitlines():
            row=list(map(float,s.split()))
            assert all(map(math.isfinite,row))
            yield row

def common():
    return ['F two active inputs / teaching simulation only',
        '.options reltol=1e-8 vntol=1e-10 abstol=1e-14 gmin=1e-15 temp=27 tnom=27',
        '.model ds D(Is=4.35n N=1.83 Rs=.65)',
        'rt rail clamp 330','rd clamp 0 470']+[
        item for ch in 'ab' for item in [f'd{ch} p{ch} clamp ds',f'rb{ch} bias p{ch} 330k']]
def control():
    return ['.control','set appendwrite','set wr_singlescale','set numdgt=14','set noaskquit']

def spice():
    deck=common()+['vv rail 0 5','vt bias 0 0','vx wire 0 0','ra wire pa 22k','rb wire pb 22k',
                   'il1 0 pa 0','il2 0 pb 0']+control()
    expected=[]
    for v,x,r,edge,sgn in it.product(V,[0.,1.1,2.3,5.,12.],[1e-3,1000,68000,1e12],[0,1],[-1,1]):
        for top,bottom in [(326.7,474.7),(333.3,465.3)]:
            bias=v*edge
            ri=22000*(1+.01*sgn)
            rb=330000*(1-.01*sgn)
            inj=30e-9*sgn
            expected.append(point(v,x,r,ri,rb,top,bottom,inj,bias))
            values=dict(vv=v,vt=bias,vx=x,ra=r+ri,rb=r+ri,rba=rb,rbb=rb,
                        rt=top,rd=bottom,il1=inj,il2=inj)
            deck += ['alter %s = %.16g'%(k,y) for k,y in values.items()]
            deck += ['op','wrdata trace.dat v(pa) v(pb) v(clamp) i(vx)','destroy $curplot']
    rows=list(solve(deck))
    assert len(rows)==len(expected)
    dv=di=0
    for (_,a,b,c,i),(pa,ref,im,_) in zip(rows,expected):
        dv=max(dv,abs(a-pa),abs(b-pa),abs(c-ref))
        di=max(di,abs(i+im*2))
    assert dv<1e-5 and di<1e-9,(dv,di)
    print('PASS F ngspice',len(rows),'dual-channel DC solves, max delta %.4g V, %.4g A'%(dv,di))
    return transient()

def transient():
    # Compare simultaneous faults and an intact adjacent channel. The follower
    # has finite bandwidth here. Clamp and cable capacitances are explicit.
    count=0
    for other in [1.1,12.]:
        for pulse in [2,10,50]:
            deck=common()+['vv rail 0 4.5','vt bias 0 pulse(0 4.5 10u .05u .05u 500u 1m)']
            for ch,peak in [('a',12.),('b',other)]:
                deck += [f'v{ch} x{ch} 0 pulse(1.1 {peak} 100u .01u .01u {pulse}u 1m)',
                   f'rs{ch} x{ch} w{ch} 100',f'cw{ch} w{ch} 0 150p',f'ri{ch} w{ch} p{ch} 22k',
                   f'cp{ch} p{ch} 0 25p',f'e{ch} e{ch} 0 p{ch} 0 1',
                   f'ro{ch} e{ch} o{ch} 1k',f'co{ch} o{ch} 0 160p',
                   f'rout{ch} o{ch} adc{ch} 1k',f'cadc{ch} adc{ch} 0 14p']
            deck+=control()+['tran .025u 200u 95u .025u',
                      'wrdata trace.dat v(pa) v(pb) v(clamp) v(adca) v(adcb) v(oa) v(ob)']
            samples=list(solve(deck))
            count+=len(samples)
            assert samples[-1][0]>=199.99e-6
            for t,a,b,c,aa,bb,oa,ob in samples:
                assert 0<min(a,b,c,aa,bb,oa,ob)<=max(a,b,c,aa,bb,oa,ob)<4.5
                if other==1.1:assert bb<1.42 and b<1.42
            assert max(a for _,a,*_ in samples)>3.1
            assert max(oa-c for t,a,b,c,aa,bb,oa,ob in samples)>.2
            assert (max(ob-c for t,a,b,c,aa,bb,oa,ob in samples)>.2)==(other==12.)
    print('PASS F ngspice 6 one/both input transitions,',count,'time points (linearized buffer, no slew limit)')
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--write',action='store_true')
    args.add_argument('--spice',action='store_true')
    a=args.parse_args()
    s=sweep()
    out=HERE/'dc.json'
    encoded=json.dumps(s,indent=2)+'\n'
    if a.write:out.write_text(encoded)
    assert out.read_text()==encoded
    print('PASS F',s['dc_points'],'steady pairs,',s['grid_checks'],'stray-resistance pairs, positive bound')
    if a.spice:spice()
