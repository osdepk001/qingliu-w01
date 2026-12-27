#!/usr/bin/env python3
"""Offline dry teaching adapter E. Millimetres, plan X right, Y down, Z up.
Run without arguments to compare the checked-in artifacts. --write recreates them.
"""
import argparse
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
BOARD = ROOT/'electronics/water/eda/PCB_W01E.json'
sys.path.insert(0, str(HERE.parent))
sys.path.insert(1, str(ROOT/'testing/mech'))
from build import (WALL, FLOOR, LID, PILOT, CLEARANCE, Mesh, arc, circle, edges,
                   lid, plane, pt, rim, write_stl)
from check import verify
from assembly import scan

W, H, Z = 72., 68., 24.
REACH = 12.
PCB = (12., 6., 10.4)
STOCK = (48., 56., 1.6)
STANDS = [(PCB[0]+x, PCB[1]+y) for x in (5.,43.) for y in (5.,51.)]
# Asymmetric cover screw pattern. The W1 corner is inset an extra 2 mm.
BOSSES = [(7.,9.), (65.,7.), (7.,61.), (65.,61.)]
POST_R, BOSS_R = 3.25, 3.6
OPENINGS = [(14.,30.), (38.,54.)]
DECK = 19.4
SHELL = dict(rect=(0.,0.,W,H,4.8), height=Z, bosses=BOSSES, leds=[],
             windows=[(s,l,h,DECK,Z) for s in ('L','R') for l,h in OPENINGS])
# d measures from either outer sidewall outwards. The 45° roof is above
# the 4.8 x 3 mm clear rectangle. End faces share nodes with the sidewall.
SIDE = ([(0.,0.),(REACH,0.)]+arc(REACH-2.4,DECK-2.4,2.4,0.,math.pi/2,12)
        +[(0.,DECK),(0.,FLOOR)])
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
    for wall,sign in ((0.,-1),(W,1)):
        def xyz(a,y):
            return (wall+sign*a[0], y, a[1])

        start = len(m.faces)
        for first,last in OPENINGS:
            levels = sorted(y for x,y in outer if x==wall and first<=y<=last)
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
        if sign<0:
            m.faces[start:] = [tuple(reversed(f)) for f in m.faces[start:]]


def base():
    m = Mesh()
    outer = rim(SHELL['rect'], SHELL['windows'])
    inner = rim(SHELL['rect'], SHELL['windows'], WALL)
    m.flat(outer,0,up=False)
    shelves(m,outer)
    columns = [(circle(p,r),circle(p,PILOT/2),z)
               for points,r,z in [(STANDS,POST_R,PCB[2]),(BOSSES,BOSS_R,Z)]
               for p in points]
    m.flat(inner,FLOOR,[q[0] for q in columns])
    for seat,bore,z in columns:
        m.boss(seat,bore,FLOOR,z)

    def window(a,b):
        return (a[0]==b[0] and a[0] in (0.,W) and
                any(y0<(a[1]+b[1])/2<y1 for y0,y1 in OPENINGS))

    for i,(a,b) in enumerate(edges(outer)):
        c,d = inner[i],inner[(i+1)%len(inner)]
        # The shelf replaces the outside wall only across the open notch.
        cut = window(a,b)
        h = DECK if cut else Z
        m.quad(pt(a,h),pt(b,h),pt(d,h),pt(c,h))
        if not cut:
            m.side(a,b,0,FLOOR)
            m.side(a,b,FLOOR,DECK)
            m.side(a,b,DECK,Z)
            m.side(d,c,DECK,Z)
            if window(outer[i-1],a):
                m.side(c,a,DECK,Z)
            if window(b,outer[(i+2)%len(outer)]):
                m.side(b,d,DECK,Z)
        m.side(d,c,FLOOR,DECK)
    return m


def solids(out):
    stats = {}
    for tag,m,through in [('water_case',base(),4),('water_lid',lid(SHELL),4)]:
        f = out/(tag+'.stl')
        write_stl(m.print_space(tag=='water_lid'),f)
        stats[tag] = verify(f,through)
    return stats


def read_board(eda):
    """Use the LCEDA primitive positions, not the assembly illustration."""
    def mm(x):
        return round(float(x)*.254,4)
    def xy(x,y):
        return (round(mm(x)-101.6,4),round(mm(y)-76.2,4))
    frame, holes, pads = [], [], {}
    for shape in eda['shape']:
        rec = [s.split('~') for s in shape.split('#@$')]
        t = rec[0]
        if t[0]=='TRACK' and t[2]=='10':
            q = t[4].split()
            frame += [xy(x,y) for x,y in zip(q[::2],q[1::2])]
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
    assert frame==[(0,0),(48,0),(48,56),(0,56),(0,0)] and len(pads)==20
    assert sorted((x+PCB[0],y+PCB[1]) for x,y in holes)==sorted(STANDS)
    for lane in range(2):
        for k in (1,2,3):
            y=11+24*lane+5*(k-1)
            for group,x in ((1,7),(3,41)):
                assert pads['W'+str(group+lane),k]==(x,y,2.8,1.2)
        for code,y in [('HB',16),('HS',21)]:
            for k,x in enumerate((18.92,29.08),1):
                assert pads[code+str(1+lane),k]==(x,y+24*lane,1.8,.9)
    return holes, pads


def triangles(p,cap):
    """Inverse of the two independent print poses."""
    def restore(x,y,z):
        return (x,y,Z+LID-z) if cap else (x-REACH,H-y,z)
    return [tuple(restore(*r[k:k+3]) for k in [3,6,9])
            for r in struct.iter_unpack('<12fH',p.read_bytes()[84:])]


def fit(out):
    holes,pads = read_board(json.loads(BOARD.read_text()))
    shell = triangles(out/'water_case.stl',False)
    cover = triangles(out/'water_lid.stl',True)
    def probe(solid,axis,at,want):
        got=scan(solid,axis,at)
        assert len(got)==len(want) and all(abs(i-j)<2e-5 for i,j in zip(got,want)), (at,got,want)
    # The pilot bores must end at the solid floor. Sample the seats as well.
    for x,y in STANDS+BOSSES:
        z = PCB[2] if (x,y) in STANDS else Z
        probe(shell,2,(x,y),[0.,2.4])
        probe(shell,2,(x+2.5,y),[0.,z])
        probe(shell,2,(x+3.85,y),[0.,2.4])
        if (x,y) in BOSSES:
            probe(cover,2,(x,y),[])
            probe(cover,2,(x+2.5,y),[24.,26.4])
    # Independently inspect all 48 facets of each through-hole in the lid.
    inradius=[]
    for p in BOSSES:
        walls = [t for t in cover if all(abs(math.dist(q[:2],p)-2)<2e-5 for q in t)]
        assert len(walls)==96
        for t in walls:
            a,b=sorted(set(v[:2] for v in t))
            inradius.append(abs((a[0]-p[0])*(b[1]-p[1])-(b[0]-p[0])*(a[1]-p[1]))/math.dist(a,b))
    assert min(inradius)>1.995
    # A reversed lid exchanges the left rear hole and the right front hole.
    # Even shifting the reversed lid in Y alone leaves at least 1 mm offset.
    assert math.dist((W-BOSSES[3][0],H-BOSSES[3][1]),BOSSES[0])==2.
    assert 2-2*(CLEARANCE/2-1.5)>0
    washer_gap = min(math.dist(h,(x,y))-3.25-d/2 for h in holes for x,y,d,_ in pads.values())
    assert washer_gap>1.67
    assert PCB[0]-7.-BOSS_R>1.39 and PCB[1]-WALL>=3.6
    assert PCB[2]-FLOOR-2.5>=5.5 and Z-(PCB[2]+STOCK[2]+4.)>=8
    assert PCB[2]-FLOOR-(8.-.5-STOCK[2])>2.
    # Conservative bounding boxes of the real facets. A complete straight
    # or bend gauge is accepted only when it is disjoint from every facet
    # box and has a known outside endpoint. No chord sampling is needed.
    boxes = [tuple((min(v),max(v)) for v in zip(*t)) for t in shell+cover]
    def free(x,y,z):
        return all(a[1]<x[0] or a[0]>x[1] or b[1]<y[0] or b[0]>y[1] or
                   c[1]<z[0] or c[0]>z[1] for a,b,c in boxes)
    wires, ties = 0,0
    for sign,x0 in ((-1,0.),(1,W)):
        def across(u,v):
            return sorted((x0+sign*u,x0+sign*v))
        for low,high in OPENINGS:
            # Rigid rectangular 2.5 x 1.2 tie fits in either direction.
            probe(shell,2,(x0+sign*6.,low+7),[0.,11.6,17.,19.4])
            probe(shell,2,(x0+sign*3.,low+7),[0.,19.4])
            assert free(across(4.75,7.25),(low-1,high+1),(12.5,13.7))
            # Negative tie gauge intersects the 11.6 mm floor.
            assert not free(across(4.75,7.25),(low-1,high+1),(11.5,12.7))
            ties += 1
            for y in (low+3,low+8,low+13):
                probe(shell,2,(x0+sign*1.,y),[0.,19.4])
                # From the top of the PCB to the 6 mm bend radius, then
                # through the window. The gauge is 0.5 mm above the ledge.
                lane = (y-1.,y+1.)
                assert free(across(-20.,-12.),lane,(12.,21.9))
                assert free(across(-14.,15.),lane,(19.9,21.9))
                # Pushing down 0.7 mm now cuts the actual deck surface.
                assert not free(across(-14.,15.),lane,(19.2,21.2))
                wires += 1
    assert wires==12 and ties==4
    return dict(board_mm=STOCK,board_origin_mm=PCB,mounts=STANDS,cover_holes=BOSSES,
                screw_head_max_d_mm=6.5,washer_to_pad_mm=round(washer_gap,4),
                lid_min_inradius_mm=round(min(inradius),5),
                shelf_mm=[12.,16.,19.4],wires_checked=wires,ties_checked=ties,
                obstructed_controls=wires+ties,active_hardware=False)


def drawing():
    """A4 sheet, 1:1 plan, longitudinal section and optional paper legend."""
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<title>清流 W01 E 干区盒 · 装配与纸样</title>
<style>
text{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;fill:#173d4c;font-size:3px}
.label{font-size:2.55px;fill:#4b6875}.h{font-size:4px;font-weight:700}.title{font-size:6.3px;font-weight:700}
.dim{font-size:2.8px;fill:#007569}.ref{font-size:2.4px;font-weight:700;fill:#0b5554}.alert{font-weight:600;fill:#924c12}
</style><rect width="210" height="297" fill="white"/>''']
    blue='#173d4c'
    mint='#007569'
    wash='#dcece9'

    def text(x,y,s,cls='',mid=False):
        svg.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{"middle" if mid else "start"}">{s}</text>')
    def line(a,b,c,d,ink='#739898',weight=.22,dash='none'):
        svg.append(f'<path d="M{a} {b}L{c} {d}" stroke="{ink}" stroke-width="{weight}" stroke-dasharray="{dash}"/>')
    def rect(x,y,w,h,fill='none',stroke=blue,r=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".25"/>')
    def dot(x,y,r,fill='white',stroke=blue):
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".25"/>')
    def dim(x,y,n,msg,vertical=False):
        svg.append(f'<g transform="translate({x} {y}) rotate({-90 if vertical else 0})">')
        line(0,0,n,0,mint)
        for t in (0,n):
            line(t,-1.3,t,1.3)
            line(t-.7,.7,t+.7,-.7,mint)
        text(n/2,-1,msg,'dim',True)
        svg.append('</g>')
    def note(x,y,title,lines):
        text(x,y,title,'h')
        for i,row in enumerate(lines):
            text(x,y+6+4.8*i,row)
    text(13,13,'清流 W01   /   E  转接板干区盒','title')
    text(13,20,'双通道采集教学    ·    装配尺寸与纸样    /    mm','dim')
    dim(148,13,50,'50 mm')
    text(173,19,'A4 原始比例打印，先核对标尺','label',True)
    line(13,25,197,25)
    text(13,33,'01   顶视   /   元件朝上，主板在左','h')
    svg.append('<g transform="translate(29 47)">')
    dim(-12,-6,96,'96  含两侧过线台')
    dim(0,75,72,'72')
    dim(90,68,68,'68',True)
    rect(0,0,W,H,wash,blue,4.8)
    rect(WALL,WALL,W-2*WALL,H-2*WALL,'white',blue,2.4)
    rect(12,6,48,56,'#eef8f4',mint)
    for p in STANDS:
        dot(*p,3.25,wash)
        dot(*p,1.8)
    for i,p in enumerate(BOSSES):
        dot(*p,3.6,'#fee8c8' if i==0 else wash)
        dot(*p,1.25)
    text(7,3.8,'↓','alert',True)
    text(36,11.7,'W01  E    48 × 56','dim',True)
    for i,(low,high) in enumerate(OPENINGS):
        for sign,x in [(-1,0),(1,W)]:
            rect(x-REACH if sign<0 else x,low,REACH,high-low,wash)
            rect(x if sign<0 else x-WALL,low,WALL,high-low,wash,'none')
            for cut in [3.6,8.4]:
                line(x+sign*cut,low,x+sign*cut,high,'#67868a',.22,'1 .6')
            px=x-sign*19
            text(px-sign*4.5,low+.2,'W'+str(i+(1 if sign<0 else 3)),'ref',True)
            for k,color in enumerate([blue,'#c0791f',mint]):
                py=low+3+5*k
                line(px,py,x+sign*14,py,color,.7)
                dot(px,py,1.4,'#ffd795')
                dot(px,py,.6)
                text(px-sign*4.5,py+.8,['G','+','IN' if sign<0 else 'SIG'][k],'ref',True)
        for j,ref in enumerate(['HB','HS']):
            y=low+8+5*j
            line(30.92,y,41.08,y)
            for x in (30.92,41.08):
                dot(x,y,.9,'#ffd795')
            rect(32.6,y-1.5,6.8,3,'white',mint,.6)
            text(36,y+.8,ref+str(i+1),'ref',True)
        text(36,low+3.8,'通道  '+'AB'[i],'ref',True)
    line(15,34,57,34,mint,.2,'1 1')
    text(36,58,'左  W1 / W2     ·     右  W3 / W4','label',True)
    svg.append('</g>')
    note(129,40,'装配基准',[
        '底盒左上角为原点，不计过线台。',
        'X 向右，Y 向下。板左上角 (12, 6)。',
        '板孔 X 为 17、55，Y 为 11、57。',
        '四孔 Ø3.6，垫片外径不超过 6.5。'])
    note(129,71,'盖孔定位',[
        '盖孔 Ø4，左右两列 X 为 7 和 65。',
        '左列 Y 为 9、61。右列为 7、61。',
        '橙色盖柱向内偏 2，勿把盖旋转半圈。'])
    note(129,97,'线位从上至下',[
        '左侧 G、+、IN。右侧 G、+、SIG。',
        'A 在上，B 在下。每路线距 5。',
        '按板面标识核对，色线仅用于区分。',
        '同名引脚须按通道分别接线。'])
    line(13,129,197,129)
    text(13,137,'02   穿过 A 路中线的纵剖面   /   Y = 22','h')
    svg.append('<g transform="translate(29 177)">')
    rect(0,-26.4,W,2.4,wash)
    rect(0,-2.4,W,2.4,wash)
    rect(12,-12,48,1.6,'#9acfbc')
    rect(30.92,-15,10.16,3,'#fff0d7')
    for sign,x in [(-1,0),(1,W)]:
        svg.append(f'<g transform="translate({x} 0) scale({sign} -1)">')
        def path(loop):
            return 'M'+' L'.join(f'{a} {b}' for a,b in loop)+' Z '
        profile = SIDE[:-1]+[(-2.4,DECK),(-2.4,2.4),(0,2.4)]
        svg.append(f'<path d="{path(profile)+path(EYE)}" fill-rule="evenodd" fill="{wash}" stroke="{blue}" stroke-width=".25"/>')
        svg.append('<path d="M-19 12 V14.4 A6 6 0 0 0 -13 20.4 H14" stroke="#c0791f" stroke-width="2" fill="none"/>')
        line(-19,9.5,-19,12,blue,.55)
        svg.append('</g>')
    dim(90,0,26.4,'26.4',True)
    text(36,-4.8,'板底至盒内底 8','dim',True)
    text(36,-18.5,'盖下至板顶 12','dim',True)
    dim(-12,6,12,'12')
    dim(12,6,48,'48')
    svg.append('</g>')
    note(129,144,'弯线空间',[
        '绝缘外径按 2，板上直段 2.4。',
        '弯曲中心半径按 6，轴高 20.4。',
        '线台高 19.4，线顶至盖底 2.6。',
        '线材若要求更大半径，先重新试配。',
        '穿带孔净矩形 4.8 × 3，顶有斜面。',
        '扎带绕整束，锁扣留在过线台外。'])
    line(13,191,197,191)
    note(13,201,'03   装配顺序',[
        '① 断电。复测四个板孔和四个盖孔，清除毛刺及塑屑。',
        '② Ø2.5 盲底孔先攻 M3 × 0.5 内螺纹。核实孔深，避免穿底。',
        '③ 先焊线并检查底面，垫片放在板顶与螺钉头之间。',
        '④ 用四颗 M3 × 8 固定电路板。分通道向两侧理线。',
        '⑤ 每个过线台一条扎带，保留松弛段。检查导线无压痕。',
        '⑥ 检查盖孔方向和盖下净空，用其余四颗 M3 × 8 装盖。'])
    text(129,201,'04   可剪下的盖面纸样','h')
    rect(137,208,52,42,'#f4faf8',mint,2)
    text(163,215,'W01    /    E','h',True)
    text(163,220,'仅限干区    ·    教学用','label',True)
    line(142,223,184,223)
    text(163,229,'主板侧       通道       模块侧','label',True)
    text(163,236,'W1       A       W3','h',True)
    text(163,243,'W2       B       W4','h',True)
    text(13,245,'本图按设计值绘制。焊尾、紧固件、圆角与导线形状以实物试配为准。','label')
    line(13,258,197,258)
    text(13,268,'仅供清水与食盐水扩散教学。无防水、医疗隔离或额定抗拉能力。','alert')
    text(13,275,'电子盒与接头始终置于远离盛水区的干燥平面。不得接入人体、血液、体液或医疗设备。')
    text(13,282,'模型与回读校验均未经过实物试装。本页不能替代加工图、极性核对或样件验收。','label')
    return '\n'.join(svg+['</svg>',''])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    write=ap.parse_args().write
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        parts=solids(out)
        data=dict(units='mm',scope='E passive water adapter. Dry teaching model only.',
                  parts=parts,fit=fit(out))
        (out/'assembly.svg').write_text(drawing(),encoding='utf8')
        ET.parse(out/'assembly.svg')
        digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
        data['board_sha256']=digest(BOARD)
        data['sha256']={f.name:digest(f) for f in sorted(out.iterdir())}
        (out/'validation.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
        for f in sorted(out.iterdir()):
            file=HERE/f.name
            if write:
                file.write_bytes(f.read_bytes())
            assert file.read_bytes()==f.read_bytes(),f'Outdated {f.name}'
        print('PASS E enclosure and lid, 4 board mounts, 12 wire and 4 tie gauges, '
              '16 obstruction controls, 20 adapter pads, no hardware')

if __name__=='__main__':
    main()
