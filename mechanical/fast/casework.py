#!/usr/bin/env python3
"""W01 F desktop case. All dimensions in millimetres, X right, Y down, Z up.
Only --write replaces the four generated files. No hardware or network I/O.
"""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

if not __debug__:
    raise SystemExit("Run without -O")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BOARD = ROOT/'electronics/fast/eda/PCB_W01F.json'
BOM = ROOT/'docs/bom-f.csv'
sys.path.insert(0, str(HERE.parent))
sys.path.insert(1, str(ROOT/'testing/mech'))
from build import (WALL, FLOOR, LID, PILOT, CLEARANCE, Mesh, arc, circle, edges,
                   plane, pt, rect, rim, tongues, write_stl)
from check import verify
from assembly import scan

W, H, Z = 116., 98., 36.4
REACH = 12.
PCB = (6., 13., 10.4)
STOCK = (104., 72., 1.6)
STANDS = [(PCB[0]+x, PCB[1]+y) for x in (5.,99.) for y in (5.,67.)]
BOSSES = [(16.,7.), (101.,7.), (12.,91.), (104.,91.)]
POST_R, BOSS_R = 3.8, 4.0
OPENINGS = [(22.,40.), (58.,76.)]
DECK = 19.4
USB = ('L',35.,63.,12.,Z)
BOUND = (0.,0.,W,H,6.)
SHELL = dict(rect=BOUND, height=Z, bosses=BOSSES, leds=[],
             windows=[USB]+[('R',l,h,DECK,25.4) for l,h in OPENINGS])
# Three 3.6-wide observation slots above the Nano. Board clones differ.
SLOTS = (43.,49.,55.)
# Deck profile starts on the exterior sidewall. The front edge turns
# through an R2.4 tangent arc. The tie passage has a 45 degree roof.
SIDE = ([(0.,0.),(REACH,0.)]+arc(REACH-2.4,DECK-2.4,2.4,0.,math.pi/2,12)
        +[(0.,DECK),(0.,USB[3]),(0.,FLOOR)])
EYE = [(3.6,11.6),(8.4,11.6),(8.4,14.6),(6.,17.),(3.6,14.6)]


def split(loop):
    chain = []
    for a,b in edges(loop):
        n = 1 if a[0]==b[0]==0 else math.ceil(math.dist(a,b)/1.2)
        for k in range(n):
            chain.append(tuple(round(i+(j-i)*k/n,6) for i,j in zip(a,b)))
    return chain


def shelves(m,outer):
    side, hole = split(SIDE), split(EYE)
    section = plane(side, [hole])

    def xyz(a,y):
        return (W+a[0], y, a[1])

    for first,last in OPENINGS:
        levels = sorted(y for x,y in outer if x==W and first<=y<=last)
        assert levels[0]==first and levels[-1]==last
        for a,b,c in section:
            m.faces.append((xyz(a,first),xyz(b,first),xyz(c,first)))
            m.faces.append((xyz(c,last),xyz(b,last),xyz(a,last)))
        for loop in (side,hole[::-1]):
            for a,b in edges(loop):
                if a[0]==b[0]==0:
                    continue
                for i,j in zip(levels,levels[1:]):
                    m.quad(xyz(a,j),xyz(b,j),xyz(b,i),xyz(a,i))


def base():
    m = Mesh()
    outer = rim(BOUND,SHELL['windows'])
    inner = rim(BOUND,SHELL['windows'],WALL)
    m.flat(outer,0,up=False)
    shelves(m,outer)
    columns = [(circle(p,r),circle(p,PILOT/2),z)
               for points,r,z in [(STANDS,POST_R,PCB[2]),(BOSSES,BOSS_R,Z)]
               for p in points]
    m.flat(inner,FLOOR,[q[0] for q in columns])
    for seat,bore,z in columns:
        m.boss(seat,bore,FLOOR,z)

    def cap(a,b):
        for side,l,h,z,_ in SHELL['windows']:
            if a[0]==b[0]==(0. if side=='L' else W) and l<(a[1]+b[1])/2<h:
                return z
        return Z

    levels = (FLOOR,USB[3],DECK,Z)
    for i,(a,b) in enumerate(edges(outer)):
        c,d = inner[i],inner[(i+1)%len(inner)]
        h = cap(a,b)
        ledge = h==DECK
        m.quad(pt(a,h),pt(b,h),pt(d,h),pt(c,h))
        if not ledge:
            m.side(a,b,0,FLOOR)
        for p,q in zip(levels,levels[1:]):
            if q>h:
                continue
            if not ledge:
                m.side(a,b,p,q)
            m.side(d,c,p,q)
            if cap(outer[i-1],a)<q:
                m.side(c,a,p,q)
            if cap(b,outer[(i+2)%len(outer)])<q:
                m.side(b,d,p,q)
    return m


def lid():
    m=Mesh()
    outer=[]
    for a,b in edges(rim(BOUND)):
        outer.append(a)
        if a[0]==b[0]==W:
            outer.extend((W,round(a[1]+q*(b[1]-a[1])/3,6)) for q in (1,2))
    holes=[circle(p,CLEARANCE/2) for p in BOSSES]
    for y in SLOTS:
        holes.append(split(arc(46,y,1.8,-math.pi/2,math.pi/2,16)
                           +arc(12,y,1.8,math.pi/2,3*math.pi/2,16)))
    tabs=[(rect(*p,step=.6),z) for p,z in tongues(SHELL)]
    m.flat(outer,Z,holes+[p for p,z in tabs],up=False)
    m.wall(outer,Z,Z+LID)
    m.flat(outer,Z+LID,holes)
    for p in holes:
        m.wall(p,Z,Z+LID,True)
    for p,z in tabs:
        m.wall(p,z,Z)
        m.flat(p,z,up=False)
    return m


def solids(out):
    stats = {}
    for tag,m,through in [('fast_case',base(),2),('fast_lid',lid(),7)]:
        f = out/(tag+'.stl')
        write_stl(m.print_space(tag=='fast_lid'),f)
        stats[tag] = verify(f,through)
    assert stats['fast_case']['size_mm']==[128.,98.,36.4]
    assert stats['fast_lid']['size_mm']==[116.,98.,13.4]
    return stats


def read_board(eda):
    """Coordinates and drilled holes from the PCB, not the rendered views."""
    def mm(x):
        return round(float(x)*.254,4)
    def xy(x,y):
        return (round(mm(x)-101.6,4),round(mm(y)-76.2,4))
    frame, holes, pads, copper = [], [], {}, []
    for shape in eda['shape']:
        rec = [s.split('~') for s in shape.split('#@$')]
        t = rec[0]
        if t[0]=='TRACK' and t[2]=='10':
            q = t[4].split()
            frame += [xy(x,y) for x,y in zip(q[::2],q[1::2])]
        if t[0]=='VIA':
            loc=xy(*t[1:3])
            copper.append((loc,loc,mm(t[3])/2))
        if t[0]=='TRACK' and t[2] in ('1','2'):
            q=t[4].split()
            seq=[xy(x,y) for x,y in zip(q[::2],q[1::2])]
            copper.extend((a,b,mm(t[1])/2) for a,b in zip(seq,seq[1:]))
        if t[0]=='HOLE':
            assert mm(2*float(t[3]))==3.6
            holes.append(xy(t[1],t[2]))
        if t[0]=='LIB':
            ref = next(row[10] for row in rec if row[:2]==['TEXT','P'])
            for row in rec:
                if row[0]=='PAD':
                    k = (ref,int(row[8]))
                    assert k not in pads and row[1]=='ELLIPSE' and row[4]==row[5]
                    pads[k] = (*xy(*row[2:4]),mm(row[4]),mm(2*float(row[9])))
    assert frame==[(0,0),(104,0),(104,72),(0,72),(0,0)] and len(pads)==84
    assert sorted((x+PCB[0],y+PCB[1]) for x,y in holes)==sorted(STANDS)
    for i,y in enumerate((13.,49.),1):
        for k in (1,2,3):
            assert pads[f'W{i}',k]==(97.,y+5*(k-1),2.8,1.2)
    for i in range(15):
        x=round(5.08+i*2.54,2)
        assert pads['U1',15-i]==(x,28.38,1.8,1.05)
        assert pads['U1',16+i]==(x,43.62,1.8,1.05)
    for i in range(4):
        x=round(58.62-i*2.54,2)
        y=round(9.+i*2.54,2)
        assert pads['U2',1+i]==(x,32.,1.8,1.)
        assert pads['U2',8-i]==(x,39.62,1.8,1.)
        assert pads['U3',1+i]==(26.,y,1.8,1.05)
        assert pads['U3',8-i]==(33.62,y,1.8,1.05)
    def distance(x,y,a,b):
        u,v=b[0]-a[0],b[1]-a[1]
        t=max(0,min(1,((x-a[0])*u+(y-a[1])*v)/(u*u+v*v))) if a!=b else 0.
        return math.hypot(x-a[0]-t*u,y-a[1]-t*v)
    assert len(copper)>20
    copper.extend(((x,y),(x,y),d/2) for x,y,d,_ in pads.values())
    gap=min(distance(*h,a,b)-POST_R-r for h in holes for a,b,r in copper)
    assert gap>.7
    return holes,pads,round(gap,4)


def bounds(x,y,w,h):
    return (x-w/2,y-h/2,x+w/2,y+h/2)


def envelopes(pads):
    # Rectangles in the board plane. Use installed envelopes, including U3 carrier.
    parts={'U1':bounds(22.85,36.,44.3,19.1),
           'U2':bounds(54.81,35.81,10.67,8.5),
           'U3':bounds(29.81,12.81,14.,15.)}
    for prefix,n,pitch,length,width in (('R',8,10.16,7.,2.6),('D',2,10.16,4.5,2.2),
                                         ('C',4,2.54,5.44,3.2),('F',2,5.08,8.2,3.3)):
        for i in range(n):
            ref=prefix+str(i+1)
            x,y,d,b=pads[ref,1]
            u,v,diam,bore=pads[ref,2]
            assert (x==u or y==v) and abs(math.dist((x,y),(u,v))-pitch)<1e-6
            assert b==bore==.90 and d==diam and d==(1.75 if prefix in 'CF' else 1.8)
            a,b=(length,width) if y==v else (width,length)
            parts[ref]=bounds((x+u)/2,(y+v)/2,a,b)
    return parts


def gap(a,b):
    x0,y0,x1,y1=a
    u0,v0,u1,v1=b
    return math.hypot(max(x0-u1,u0-x1,0),max(y0-v1,v0-y1,0))


def triangles(p,cap):
    def restore(x,y,z):
        return (x,y,Z+LID-z) if cap else (x,H-y,z)
    return [tuple(restore(*r[k:k+3]) for k in (3,6,9))
            for r in struct.iter_unpack('<12fH',p.read_bytes()[84:])]


def fit(out,holes,pads,parts):
    shell=triangles(out/'fast_case.stl',False)
    cover=triangles(out/'fast_lid.stl',True)

    def probe(solid,axis,at,want):
        got=scan(solid,axis,at)
        assert len(got)==len(want) and all(abs(i-j)<2e-5 for i,j in zip(got,want)), (at,got,want)

    for x,y in STANDS+BOSSES:
        z = PCB[2] if (x,y) in STANDS else Z
        probe(shell,2,(x,y),[0.,2.4])
        probe(shell,2,(x+2.5,y),[0.,z])
        if (x,y) in BOSSES:
            probe(cover,2,(x,y),[])
            probe(cover,2,(x+2.5,y),[Z,Z+LID])
    inradius=[]
    for p in BOSSES:
        walls = [t for t in cover if all(abs(math.dist(q[:2],p)-2)<2e-5 for q in t)]
        assert len(walls)==96
        for t in walls:
            a,b=sorted(set(v[:2] for v in t))
            inradius.append(abs((a[0]-p[0])*(b[1]-p[1])-(b[0]-p[0])*(a[1]-p[1]))/math.dist(a,b))
    assert min(inradius)>1.995
    # After a 180 degree turn the X offsets range from -4 to +3 mm.
    reverse_offsets = [round(W-x-u,3) for (x,y),(u,v) in zip(BOSSES,reversed(BOSSES))]
    assert max(reverse_offsets)-min(reverse_offsets) > 2*(CLEARANCE/2-1.5)
    plate = (PCB[0],PCB[1],PCB[0]+STOCK[0],PCB[1]+STOCK[1])
    boss_gap = min(gap(plate,(x,y,x,y))-BOSS_R for x,y in BOSSES)
    assert boss_gap>=2.
    assert min(PCB[0]-WALL,PCB[1]-WALL,W-WALL-plate[2],H-WALL-plate[3])>=3.59
    washer_gap = min(math.dist(h,(x,y))-3.25-d/2 for h in holes for x,y,d,_ in pads.values())
    post_gap = min(math.dist(h,(x,y))-POST_R-d/2 for h in holes for x,y,d,_ in pads.values())
    assert washer_gap>1. and post_gap>1.
    assert PCB[2]-FLOOR-2.5>=5.5 and Z-(PCB[2]+STOCK[2]+21.)>=3.39
    assert PCB[2]-FLOOR-(8.-.5-STOCK[2])>2.
    assert len(parts)==19
    assert all(x>=0 and y>=0 and u<=STOCK[0] and v<=STOCK[1] for x,y,u,v in parts.values())
    body_clear=min((gap(a,b),k,j) for k,a in parts.items() for j,b in parts.items() if k<j)
    assert body_clear[0]>.2,body_clear
    assert min(gap(r,(x,y,x,y))-3.25 for x,y in holes for r in parts.values())>1.
    # Include other parts' pads even where a body is narrower than its leads.
    pad_clear=min((gap(r,(x,y,x,y))-d/2,k,j,i) for k,r in parts.items()
                  for (j,i),(x,y,d,_) in pads.items() if j!=k)
    assert pad_clear[0]>.2,pad_clear
    assert gap(bounds(29.81,12.81,18.,15.),parts['C4'])==0.
    # Nominal square tails and DIP lower leads, centred and vertical.
    assert 1.05/2-math.hypot(.64,.64)/2>.072
    assert 1./2-math.hypot(.022,.015)*25.4/2>.161

    # Bounding boxes cover every facet; gauges start outside the solids.
    boxes = [tuple((min(v),max(v)) for v in zip(*t)) for t in shell+cover]
    def free(x,y,z):
        return all(a[1]<x[0] or a[0]>x[1] or b[1]<y[0] or b[0]>y[1] or
                   c[1]<z[0] or c[0]>z[1] for a,b,c in boxes)

    wires, ties = 0,0
    for low,high in OPENINGS:
        probe(shell,2,(W+6.,low+7),[0.,11.6,17.,19.4])
        probe(shell,2,(W+3.,low+7),[0.,19.4])
        probe(cover,2,(W-1.,low+7),[25.4,Z+LID])
        assert free((W+4.75,W+7.25),(low-1,high+1),(12.5,13.7))
        assert not free((W+4.75,W+7.25),(low-1,high+1),(11.5,12.7))
        ties+=1
        for y in (low+4,low+9,low+14):
            probe(shell,2,(W+1.,y),[0.,19.4])
            probe(cover,2,(W-1.,y),[25.4,Z+LID])
            lane=(y-1.,y+1.)
            region=(96.,y-14.,104.,y-12.)
            assert all(gap(r,region)>1. for r in parts.values())
            assert free((102.,110.),lane,(12.,21.9))
            assert free((108.,131.),lane,(19.9,21.9))
            # Lowered into deck and raised through cover tongue.
            assert not free((108.,131.),lane,(19.2,21.2))
            assert not free((108.,131.),lane,(23.6,25.6))
            wires+=1
    assert wires==6 and ties==2
    # USB plug shell, not its contacts or insertion depth within the Nano.
    probe(shell,2,(1.,49.),[0.,12.])
    probe(shell,2,(1.,34.5),[0.,Z])
    probe(shell,2,(1.,63.5),[0.,Z])
    probe(cover,2,(1.,49.),[Z,Z+LID])
    assert free((-15.,6.),(38.,60.),(17.,34.))
    for y,z in [((34.,56.),(17.,34.)),((42.,64.),(17.,34.)),
                ((38.,60.),(11.,28.)),((38.,60.),(20.,37.))]:
        assert not free((-15.,6.),y,z)
    for y in SLOTS:
        probe(cover,2,(28.,y),[])
        probe(cover,2,(28.,y+2.7),[Z,Z+LID])
    probe(cover,1,(28.,37.5),[0.,41.2,44.8,47.2,50.8,53.2,56.8,H])
    assert all(len(scan(cover,2,(W-x,H-y)))==2 for x,y in BOSSES)
    return dict(board_mm=STOCK,board_origin_mm=PCB,mounts=STANDS,cover_holes=BOSSES,
                screw_head_max_d_mm=6.5,washer_to_pad_mm=round(washer_gap,4),
                standoff_to_pad_mm=round(post_gap,4),lid_boss_to_board_mm=boss_gap,
                lid_min_inradius_mm=round(min(inradius),5),pad_count=len(pads),
                body_envelopes=len(parts),min_body_gap=[round(body_clear[0],4),*body_clear[1:]],
                min_body_to_other_pad=[round(pad_clear[0],4),*pad_clear[1:]],
                shelf_mm=[12.,18.,19.4],wires_checked=wires,ties_checked=ties,
                negative_controls=dict(wire=2*wires,tie=ties,usb=4,reversed_lid=1,wide_carrier=1),
                observation_slots=3,active_hardware=False)


def bom_check(stats,pads):
    with BOM.open(encoding='utf-8-sig',newline='') as f:
        header,*rows=csv.reader(f)
    assert len(header)==15 and len(rows)==40
    table={r[1]:r for r in rows}
    assert len(table)==len(rows)
    sums={k:Decimal(0) for k in ('F 采集','F 机装','水实验','辅助盒')}
    for row in rows:
        assert len(row)==len(header) and row[1] and row[13]
        assert int(row[5])>0 and Decimal(row[7])>=0
        assert int(row[5])*Decimal(row[7])==Decimal(row[8])
        sums[row[0]]+=Decimal(row[8])
    assert list(map(str,sums.values()))==['58.00','16.61','188.46','7.56']
    for k,item in stats.items():
        row=table[k]
        assert row[3]==k+'.stl' and str(item['solid_cm3']) in row[4]
        assert ' × '.join(str(x) if x%1 else str(int(x)) for x in item['size_mm']) in row[4]
        cost=(Decimal(str(item['solid_cm3']))*Decimal('.15')).quantize(Decimal('.01'),ROUND_HALF_UP)
        assert int(row[5])==1 and Decimal(row[8])==cost
    groups={'U1':'ATmega328P','U2':'MCP6002-I/P','U3':'MCP6562-E/SN',
            'C1 C2 C3 C4':'100 nF','F1 F2':'50 mA','D1 D2':'1N4148',
            'R1 R2':'22 kΩ','R3 R4':'330 kΩ','R5':'330 Ω','R6':'470 Ω',
            'R7 R8':'1 kΩ','W1 W2':'Ø1.2 mm'}
    for k,val in groups.items():
        assert val in table[k][4] and int(table[k][5])==len(k.split())
    assert sorted(' '.join(groups).split())==sorted(set(ref for ref,i in pads))
    for k,n in [('U1 插座',2),('U3 载板',1),('U3 排针',2),('F 板紧固',8),('F 板垫片',4),
                ('F 板扎带',2),('S-A / B',2),('杯 A / B',2),('辅助盒紧固',4)]:
        assert int(table[k][5])==n
    return dict(rows=len(rows),groups_cny={k:str(v) for k,v in sums.items()},total_cny=str(sum(sums.values())))


def drawing(holes,pads,parts):
    """A4, two true-scale plans and the cable saddle section."""
    svg=['''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<title>清流 W01 F · 采集板干区机盒装配与盖面定位</title>
<style>
text{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;fill:#183947;font-size:3px}
.h{font-weight:650;font-size:4px}.title{font-weight:700;font-size:6.3px}.light{fill:#50737e;font-size:2.6px}
.code{font-size:2.8px;fill:#007467;font-weight:600}.dim{font-size:2.6px;fill:#007467}
.pin{font-size:2.1px;fill:#464c63;font-weight:600}.alert{font-weight:600;fill:#a34414}
</style><rect x="0" y="0" width="210" height="297" fill="#ffffff"/>''']
    ink,teal,wash,steel,amber='#183947','#007467','#def1ec','#ccdade','#bd5a25'

    def box(x,y,w,h,fill='none',stroke=ink,r=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".3"/>')
    def dot(x,y,r,fill='white',stroke=ink):
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".25"/>')
    def text(x,y,s,c='',center=False):
        anchor='middle' if center else 'start'
        svg.append(f'<text x="{x}" y="{y}" class="{c}" text-anchor="{anchor}">{s}</text>')
    def line(x,y,a,b,color=steel,width=.3,dash='none'):
        svg.append(f'<path d="M{x} {y} L{a} {b}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    def start(x,y):
        svg.append(f'<g transform="translate({x} {y})">')
    def end():
        svg.append('</g>')
    def dim(x,y,w,s):
        line(x,y,x+w,y,teal)
        for i in (x,x+w):line(i,y-1,i,y+1,teal)
        text(x+w/2,y-1.5,s,'dim',True)
    text(12,12,'清流  W01 F','title')
    text(12,19,'独立采集板   /   干区机盒与引线定位','h')
    text(148,11,'按 A4 原始尺寸打印   ·   单位 mm','light')
    dim(148,19,50,'校验线 50')
    line(12,24,198,24,teal,.6)
    text(12,31,'01    底盒俯视','h')
    text(59,31,'板上原点在盒内 (6, 13)   ·   元件面朝上','light')
    start(12,42)
    dim(0,-3,W,'116')
    dim(W,-3,REACH,'12')
    line(-2.5,0,-2.5,H,teal)
    for z in (0,H):line(-3.5,z,-1.5,z,teal)
    text(-6.4,50,'98','dim',True)
    box(0,0,W,H,'#e4edee',ink,6)
    box(WALL,WALL,W-2*WALL,H-2*WALL,'white',steel,3.6)
    box(0,35,WALL,28,'#f4dcc5','none')
    box(PCB[0],PCB[1],*STOCK[:2],wash,teal,0)
    for x,y in BOSSES:
        dot(x,y,BOSS_R,'#dce7e9',ink)
        dot(x,y,PILOT/2)
    for x,y in holes:
        dot(PCB[0]+x,PCB[1]+y,3.25,'white',teal)
        dot(PCB[0]+x,PCB[1]+y,1.8,'#f2f7f7',ink)
    for ref,(x,y,u,v) in parts.items():
        x,u=x+PCB[0],u+PCB[0]
        y,v=y+PCB[1],v+PCB[1]
        box(x,y,u-x,v-y,'#b5dbd3' if ref.startswith('U') else 'white',teal,.45)
        if ref.startswith('D'):
            line(u-.9,y,u-.9,v,ink,.65)
    for (ref,i),(x,y,d,b) in pads.items():
        if ref.startswith('W'):continue
        if i==1 and ref.startswith('U'):
            dot(x+PCB[0],y+PCB[1],1.34,'#f2b65b','none')
        dot(x+PCB[0],y+PCB[1],d/2,'#edc68b' if i==1 else 'white',ink)
        dot(x+PCB[0],y+PCB[1],b/2,'#4d636a','none')
    text(30,50,'U1    NANO','code',True)
    text(35.81,26.54,'U3','pin',True)
    text(60.81,49.55,'U2','pin',True)
    text(13,50,'USB','pin',True)
    line(1.5,49,8.,49,amber,.6)
    for z in (47.8,50.2):line(1.5,49,4.,z,amber,.6)
    text(58,8.3,'F     /     104 × 72     /     顶视','code',True)
    text(58,92,'先核对板上标识与线序，再装盖','light',True)
    for idx,(lo,hi) in enumerate(OPENINGS,1):
        mid=(lo+hi)/2
        box(W-WALL,lo,REACH+WALL,hi-lo,'#f6e9d9',amber)
        box(W+3.6,lo+1,4.8,hi-lo-2,'white',amber,.7)
        text(97,mid-9,'W'+str(idx),'code',True)
        for i,(name,col) in enumerate(zip(('G','+','SIG'),(ink,amber,teal)),1):
            x,y=map(sum,zip(pads['W'+str(idx),i][:2],PCB[:2]))
            line(x,y,W+REACH,y,col,.7)
            dot(x,y,1.4,'white',col)
            dot(x,y,.6,col,'none')
            text(x-5,y+.7,name,'pin',True)
    end()
    for y,s in [(44,'板件定位'),(79,'方向检查'),(115,'线束固定')]:text(148,y,s,'h')
    for y,s in [(51,'板孔 Ø3.6，柱距 94 × 62'),(57,'板柱高 8，顶面 Z = 10.4'),
                (63,'板面到盖底 24.4'),(69,'螺钉头下放绝缘垫片'),
                (86,'USB 朝左，W1 在上'),(92,'W1 接 A，W2 接 B'),(98,'首脚在 U2 右上、U3 左上'),
                (104,'U3 用转接小板，核对脚序'),(122,'每束从上到下 G、+、SIG'),(128,'丝印与导通优先于线色'),
                (134,'两条扎带穿过侧台下方'),(140,'线端扣头留在盒外')]:text(148,y,s)
    line(12,147,198,147,teal,.5)
    text(12,155,'02    顶盖定位','h')
    text(55,155,'三道视槽朝左    /    双舌朝右下伸','light')
    start(12,161)
    box(0,0,W,H,'#f3f8f8',ink,6)
    for x,y in BOSSES:dot(x,y,2,'white',ink)
    for y in SLOTS:box(10.2,y-1.8,37.6,3.6,'white',teal,1.8)
    for (_,a,b,c),z in tongues(SHELL):
        box(W-WALL,a,WALL-.6,c-a,'#efdbc2',amber)
    text(58,20,'Ø4   /   M3 × 8     ·     4 处','light',True)
    text(29,37,'Nano 观察槽','code',True)
    text(29,63,'板载灯位置需试配','light',True)
    box(54,27,52,44,wash,teal,2)
    text(80,35,'W01    /    F','h',True)
    text(80,41,'清流   ·   双通道采集','code',True)
    line(59,45,101,45,teal)
    text(80,51,'A    W1       B    W2','h',True)
    text(80,58,'仅限干区    /    教学用','light',True)
    text(80,65,'禁止接入人体','alert',True)
    text(58,81,'绿色框为 52 × 44 可裁剪纸标','dim',True)
    end()
    text(138,155,'03    过线台剖面','h')
    text(138,162,'右壁向外伸出 12，圆角 R2.4','light')
    start(138,169)
    # Side section through the centre conductor. Positive Z points up.
    box(0,0,49,LID,'#dce8ea',ink)
    top=Z+LID
    box(0,top-FLOOR,49,FLOOR,'#dce8ea',ink)
    box(46.6,top-DECK,WALL,DECK-FLOOR,'#dce8ea',ink)
    box(46.6,LID,WALL-.6,11.,'#f1dcc4',amber)
    for p,fill in ((SIDE,'#dce8ea'),(EYE,'white')):
        pts=' '.join(f'{49+x},{top-z}' for x,z in p)
        svg.append(f'<polygon points="{pts}" stroke="{ink}" stroke-width=".3" fill="{fill}"/>')
    box(0,top-12,43.,1.6,wash,teal)
    svg.append(f'<path d="M36 {top-12} v-2.4 a6 6 0 0 1 6 -6 H61" fill="none" stroke="{teal}" stroke-width="2"/>')
    dot(36,top-11.2,.7,ink,'none')
    box(53.75,top-13.7,2.5,1.2,'#e5853d','none')
    text(2,10,'盖舌底 Z 25.4','light')
    text(2,17,'导线中心 Z 20.4','code')
    text(2,24,'弯曲半径 6','dim')
    text(2,33,'焊尾预留 ≤ 2.5','light')
    end()
    text(138,218,'整机尺寸','h')
    for y,s in [(225,'128 × 98 × 38.8，含过线台'),(231,'不计螺钉头、扎带扣与线束'),
                (237,'USB 开口 28 × 24.4'),(243,'每束过线净口 18 × 6'),(249,'扎带净孔 4.8 × 3'),
                (255,'打印前核对实物与装配公差')]:text(138,y,s)
    line(12,266,198,266,teal,.5)
    text(12,274,'仅供清水与食盐水扩散教学。机盒不防水，放在远离盛水区的干燥平面。','alert')
    text(12,281,'禁止接入人体、动物、血液、体液、医疗管路或临床设备。断电后装配。')
    text(12,288,'本图为未试装的名义几何模型。按实物复核 USB、载板、线束及紧固件，勿强压。','light')
    return '\n'.join(svg+['</svg>',''])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    write=ap.parse_args().write
    holes,pads,copper_gap=read_board(json.loads(BOARD.read_text()))
    parts=envelopes(pads)
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        stats=solids(out)
        result=fit(out,holes,pads,parts)
        result['standoff_to_any_copper_mm']=copper_gap
        costs=bom_check(stats,pads)
        data=dict(units='mm',scope='F teaching model. Dry enclosure only. No physical tests.',
                  parts=stats,fit=result,bom=costs)
        (out/'assembly.svg').write_text(drawing(holes,pads,parts),encoding='utf8')
        ET.parse(out/'assembly.svg')
        def sha(p):
            return hashlib.sha256(p.read_bytes()).hexdigest()
        data['board_sha256']=sha(BOARD)
        data['bom_sha256']=sha(BOM)
        data['sha256']={f.name:sha(f) for f in sorted(out.iterdir())}
        (out/'validation.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
        for f in sorted(out.iterdir()):
            file=HERE/f.name
            if write:
                file.write_bytes(f.read_bytes())
            assert file.read_bytes()==f.read_bytes(),f'Outdated {f.name}'
    print('PASS W01 F case and lid, 84 pads, 19 body envelopes, 6 wires, 2 ties, USB, '
          '20 obstruction controls, 40 BOM items, CNY 270.63, no hardware')


if __name__=='__main__':
    main()
