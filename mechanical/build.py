#!/usr/bin/env python3
"""Offline W01 parametric solids. Millimetres, Python >= 3.9, no dependencies.
Design coordinates X right, Y down from plan view, Z up from bench.
Each export is transformed into right-handed, positive, bed-ready coordinates.
"""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
OUT = HERE / 'parts'
WALL, FLOOR, LID = 2.4, 2.4, 2.4
PILOT, CLEARANCE, MOUNT = 2.5, 4.0, 3.6
RIB_RADIUS, RIB_HEIGHT = 4.6, 1.2
LEAD_IN = .35
TIE_Y = ((8.58,25.58),(33.58,50.58))
TIE_CENTER_X=105.4
EDGE_RADIUS=2.4
# Rev D widened decks, aligned to the pin axes, and a self-supporting 45° roof.
# The surface starts and ends with a tangent R2.4 transition (7.5° chord increments).
def support_profile():
    r=EDGE_RADIUS
    def turn(cx,first,last):
        return [(round(cx+r*math.cos(math.radians(7.5*i)),6),
                 round(13.6-r+r*math.sin(math.radians(7.5*i)),6))
                for i in range(first,last+1)]
    return ([(96.,0.),(110.,0.)]+turn(110.-r,0,12)
            +turn(99.6+r*(math.sqrt(2)-1),12,18)+[(96.,10.),(96.,2.4)])
SUPPORT = support_profile()
TUNNEL = [(103.2,6.4), (107.6,6.4), (107.6,9.4), (105.4,11.6), (103.2,9.4)]
PCB = (90.0, 60.0, 1.6)
PCB_HOLES = [(5,5), (85,5), (5,55), (85,55)]
LEDS = [(22,10), (40,10), (58,10)]
STANDOFF = 8.0
PCB_Z = FLOOR + STANDOFF
TOP = PCB_Z + PCB[2] + 28.0
LED_WINDOW = 9.0
TRAY_X, TRAY_Y, CUP, RING = 170., 88., 74., 10.
CUPS = [(TRAY_X/4,TRAY_Y/2), (TRAY_X*3/4,TRAY_Y/2)]
# Body: min X, min Y, max X, max Y, corner radius
# Windows: left or right, y0, y1, bottom, top after lid has been installed
MAIN = dict(rect=(-6., -14., 96., 74., 6.), height=TOP, risers=PCB_HOLES,
            bosses=[(10,-6),(80,-6),(10,66),(80,66)], radius=4.2,
            leds=LEDS, divider=[],
            windows=[('L',16.,44.,11.,38.), ('R',6.5,27.5,10.,26.), ('R',31.5,52.5,10.,26.)])
AUX = dict(rect=(0.,0.,68.,88.,4.8), height=26., risers=[],
           bosses=[(7,7),(61,7),(7,81),(61,81)], radius=3.6,
           leds=[], divider=[(6.,42.8,62.,45.2)],
           windows=[(side,y,y+24.,3.,26.) for side in ('L','R') for y in (11.,53.)])
SAG = 0.9 # clearance at each end of a lid tongue

def arc(x,y,r,a,b,n):
    return [(round(x+r*math.cos(a+(b-a)*i/n),6),round(y+r*math.sin(a+(b-a)*i/n),6)) for i in range(n+1)]

def circle(pt,r,n=48):
    return arc(*pt,r,0,math.tau,n)[:-1]

def rect(x1,y1,x2,y2,step=1.2):
    c=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    v=[]
    for a,b in edges(c):
        n=math.ceil(math.dist(a,b)/step)
        for k in range(n):
            v.append((round(a[0]+(b[0]-a[0])*k/n,6),round(a[1]+(b[1]-a[1])*k/n,6)))
    return v

def rim(boundary,windows=(),inset=0):
    """Corresponding outer and inner wall loops, split at cable windows."""
    x0,y0,x1,y1,r=boundary
    assert r>inset
    loop=[]
    for q,(x,y) in enumerate([(x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r),(x1-r,y0+r)]):
        loop.extend(arc(x,y,r-inset,q*math.pi/2,(q+1)*math.pi/2,10))
        if q in [1,3]:
            side='L' if q==1 else 'R'
            v={v for s,a,b,*_ in windows if s==side for v in (a,b)}
            if side=='R' and boundary==MAIN['rect'] and windows:
                v.update(j for pair in TIE_Y for j in pair)
            assert all(y0+r<j<y1-r for j in v)
            # Add extra vertices only on the vertical wall. Same XY stations for both wall faces.
            v.update(round(y0+r+i*(y1-y0-2*r)/49,6) for i in range(1,49))
            loop.extend(((x0+inset if q==1 else x1-inset),j) for j in sorted(v,reverse=q==1))
    return loop

def edges(loop):
    return zip(loop,loop[1:]+loop[:1])

def o(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])

def within(p,loop):
    # All contours used here are convex and CCW in the design xy plane.
    return all(o(a,b,p)>=-1e-9 for a,b in edges(loop))

def circum(a,b,c):
    bx,by=b[0]-a[0],b[1]-a[1]
    cx,cy=c[0]-a[0],c[1]-a[1]
    d=2*(bx*cy-cx*by)
    assert d>1e-10, (a,b,c)
    bs,cs=bx*bx+by*by,cx*cx+cy*cy
    x=(cy*bs-by*cs)/d
    y=(bx*cs-cx*bs)/d
    return x+a[0],y+a[1],x*x+y*y

def plane(loop,holes):
    """Incremental Delaunay on a convex perimeter with convex cutouts.
    The boundary assertion rejects dimensions where an edge is not recovered.
    """
    if not holes:
        c=tuple(sum(v)/len(v) for v in zip(*loop))
        return [(c,a,b) for a,b in edges(loop)]
    pts=loop+sum(holes,[])
    assert len(pts)==len(set(pts))
    big=[(-50000.,-50000.),(50000.,-50000.),(0.,50000.)]
    work={tuple(big):circum(*big)}
    for p in pts:
        bad=[t for t,(x,y,r2) in work.items() if (x-p[0])**2+(y-p[1])**2<r2-1e-10]
        front=set()
        for t in bad:
            del work[t]
            for a,b in edges(t):
                if (b,a) in front: front.remove((b,a))
                else: front.add((a,b))
        for a,b in sorted(front):
            work[a,b,p]=circum(a,b,p)
    faces=[]
    check=Counter()
    boxes=[(min(x),min(y),max(x),max(y),h) for h in holes for x,y in [list(zip(*h))]]
    for tri in work:
        if any(p in big for p in tri): continue
        x,y=(sum(v)/3 for v in zip(*tri))
        if any(x0<=x<=x1 and y0<=y<=y1 and within((x,y),h) for x0,y0,x1,y1,h in boxes): continue
        faces.append(tri)
        for a,b in edges(tri): check[tuple(sorted((a,b)))]+=1
    target={tuple(sorted(q)) for boundary in [loop]+holes for q in edges(boundary)}
    actual={q for q,count in check.items() if count==1}
    assert actual==target, ('unrecovered edge', list(actual^target)[:5])
    return faces

def pt(a,z): return (a[0],a[1],z)

class Mesh:
    def __init__(self):
        self.faces=[]
    def quad(self,a,b,c,d):
        self.faces.extend([(a,b,c),(c,d,a)])
    def side(self,a,b,z0,z1):
        self.quad(pt(a,z0),pt(b,z0),pt(b,z1),pt(a,z1))
    def wall(self,loop,z0,z1,inside=False):
        for a,b in edges(loop):
            if inside: a,b=b,a
            self.side(a,b,z0,z1)
    def flat(self,loop,z,holes=(),up=True):
        for a,b,c in plane(loop,list(holes)):
            self.faces.append(tuple(pt(p,z) for p in ((a,b,c) if up else (c,b,a))))
    def donut(self,outer,inner,z):
        assert len(outer)==len(inner)
        for (a,b),(c,d) in zip(edges(outer),edges(inner)):
            self.quad(pt(a,z),pt(b,z),pt(d,z),pt(c,z))
    def boss(self,out,inn,z0,z1):
        self.wall(out,z0,z1)
        self.wall(inn,z0,z1,True)
        self.donut(out,inn,z1)
        self.flat(inn,z0)
    def print_space(self,is_lid):
        x0,y0,z0=[min(q) for q in zip(*(p for t in self.faces for p in t))]
        x1,y1,z1=[max(q) for q in zip(*(p for t in self.faces for p in t))]
        def change(p):
            x,y,z=p
            return x-x0, (y-y0 if is_lid else y1-y), (z1-z if is_lid else z-z0)
        # Mirroring the original left-handed design basis requires inverted winding.
        self.faces=[tuple(change(p) for p in reversed(t)) for t in self.faces]
        return self

def tongues(spec):
    x0,_,x1,_,_=spec['rect']
    h=spec['height']
    for side,a,b,_,top in spec['windows']:
        if top>=h: continue
        x=x0+0.6 if side=='L' else x1-WALL
        yield (round(x,4),a+SAG,round(x+WALL-0.6,4),b-SAG),top

def anchors(mesh,ext):
    """Y extrusion, with open attachment to the existing sidewall.
    XZ has opposite handedness to XY, so the near face gets the positive winding.
    """
    def subdivide(loop):
        result=[]
        for p,q in edges(loop):
            chunks=1 if p[0]==q[0]==96 else math.ceil(math.dist(p,q)/1.2)
            for i in range(chunks):
                result.append(tuple(round(v+(u-v)*i/chunks,6) for v,u in zip(p,q)))
        return result
    contour=subdivide(SUPPORT)
    aperture=subdivide(TUNNEL)
    triangles=plane(contour,[aperture])
    def e(v,y):return (v[0],y,v[1])
    for lo,hi in TIE_Y:
        levels=sorted(y for x,y in ext if x==96 and lo<=y<=hi)
        assert levels[0]==lo and levels[-1]==hi
        for a,b,c in triangles:
            mesh.faces.append((e(a,lo),e(b,lo),e(c,lo)))
            mesh.faces.append((e(c,hi),e(b,hi),e(a,hi)))
        for loop in (contour,aperture[::-1]):
            for a,b in edges(loop):
                if a[0]==b[0]==96:continue
                for y,z in zip(levels,levels[1:]):
                    mesh.quad(e(a,z),e(b,z),e(b,y),e(a,y))

def tapered_boss(mesh,p,z,flared):
    # 0.35 x 45 degree entry bevel. Pilot remains 2.50 mm below it.
    seat=circle(p,3.8 if flared else MAIN['radius'])
    rim=circle(p,PILOT/2+LEAD_IN)
    bore=circle(p,PILOT/2)
    def stitch(loop1,z1,loop2,z2):
        for (a,b),(c,d) in zip(edges(loop1),edges(loop2)):
            mesh.quad(pt(a,z1),pt(b,z1),pt(d,z2),pt(c,z2))
    if flared: stitch(circle(p,RIB_RADIUS),FLOOR,seat,FLOOR+RIB_HEIGHT)
    mesh.wall(seat,FLOOR+(RIB_HEIGHT if flared else 0),z)
    mesh.donut(seat,rim,z)
    stitch(rim,z,bore,z-LEAD_IN)
    mesh.wall(bore,FLOOR,z-LEAD_IN,True)
    mesh.flat(bore,FLOOR)

def body(spec):
    m=Mesh()
    boundary=spec['rect']
    x0,_,x1,_,_=boundary
    h=spec['height']
    windows=spec['windows']
    ext=rim(boundary,windows)
    inn=rim(boundary,windows,WALL)
    columns=[(circle(p,spec['radius']),circle(p,PILOT/2),h) for p in spec['bosses']]
    columns.extend((circle(p,RIB_RADIUS),circle(p,PILOT/2),PCB_Z) for p in spec['risers'])
    divs=[rect(*p) for p in spec['divider']]
    m.flat(ext,0,up=False)
    def joined(a,b):
        return (spec is MAIN and a[0]==b[0]==96 and
                any(lo<(a[1]+b[1])/2<hi for lo,hi in TIE_Y))
    if spec is MAIN: anchors(m,ext)
    for a,b in edges(ext):
        if not joined(a,b):m.side(a,b,0,FLOOR)
    m.flat(inn,FLOOR,[c[0] for c in columns]+divs)
    if spec is MAIN:
        for p in spec['bosses']:tapered_boss(m,p,h,False)
        for p in spec['risers']:tapered_boss(m,p,PCB_Z,True)
    else:
        for out,inside,z in columns:m.boss(out,inside,FLOOR,z)
    for d in divs:
        m.wall(d,FLOOR,h-1.0)
        m.flat(d,h-1.0)
    levels=sorted(set([FLOOR,h]+[w[3] for w in windows]))
    def cap(a,b):
        for s,y0,y1,l,_ in windows:
            if a[0]==b[0]==(x0 if s=='L' else x1) and y0<(a[1]+b[1])/2<y1: return l
        return h
    for i,(a,b) in enumerate(edges(ext)):
        c,d=inn[i],inn[(i+1)%len(inn)]
        zcap=cap(a,b)
        m.quad(pt(a,zcap),pt(b,zcap),pt(d,zcap),pt(c,zcap))
        for bot,top in zip(levels,levels[1:]):
            if top>zcap: continue
            if not joined(a,b):m.side(a,b,bot,top)
            m.side(d,c,bot,top)
            if top>cap(ext[i-1],a): m.side(c,a,bot,top)
            if top>cap(b,ext[(i+2)%len(ext)]): m.side(b,d,bot,top)
    return m

def lid(spec):
    m=Mesh()
    h=spec['height']
    ext=rim(spec['rect'],spec['windows'])
    holes=[circle(p,CLEARANCE/2) for p in spec['bosses']]+[circle(p,LED_WINDOW/2) for p in spec['leds']]
    tabs=[(rect(*p,step=0.6),z) for p,z in tongues(spec)]
    # A regularly sampled perimeter for close tab edges.
    x0,y0,x1,y1,r=spec['rect']
    ext=rim(spec['rect'],[])
    extra=[]
    for a,b in edges(ext):
        extra.append(a)
        if a[0]==b[0] and (a[0]==x1 or a[0]==x0):
            for k in [1/3,2/3]:
                extra.append((a[0], round(a[1]*(1-k)+b[1]*k,6)))
    ext=extra
    m.flat(ext,h,holes+[l for l,_ in tabs],False)
    m.wall(ext,h,h+LID)
    m.flat(ext,h+LID,holes)
    for hole in holes: m.wall(hole,h,h+LID,True)
    for l,z in tabs:
        m.wall(l,z,h)
        m.flat(l,z,up=False)
    return m

def tray():
    m=Mesh()
    ext=rim((0.,0.,TRAY_X,TRAY_Y,14.))
    circles=[(circle(c,CUP/2+WALL,128),circle(c,CUP/2,128)) for c in CUPS]
    marks=[rect(x,6,x+1.8,13) for x in [14,95,99]]
    m.flat(ext,0,up=False)
    m.wall(ext,0,FLOOR)
    m.flat(ext,FLOOR,[q for q,_ in circles]+marks)
    for a,b in circles: m.boss(a,b,FLOOR,FLOOR+RING)
    for mark in marks:
        m.wall(mark,FLOOR,FLOOR+0.8)
        m.flat(mark,FLOOR+0.8)
    return m

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def normal(t): return cross(sub(t[1],t[0]),sub(t[2],t[0]))
def unit(a):
    s=math.sqrt(dot(a,a))
    return tuple(w/s for w in a)

def write_stl(mesh,path):
    data=bytearray(struct.pack('<80sI',b'W01 / DRY BENCH ONLY / mm / '+path.stem.encode(),len(mesh.faces)))
    for tri in mesh.faces:
        data.extend(struct.pack('<12fH',*unit(normal(tri)),*tri[0],*tri[1],*tri[2],0))
    path.write_bytes(data)

def build():
    OUT.mkdir(exist_ok=True)
    if not __debug__: raise RuntimeError("Run without -O to perform validation")
    from check import verify, rules, board_fit, audit_mesh
    stats={'units':'mm','clearances':rules(),'parts':{}}
    stats['board_fit']=board_fit(write=True)
    targets={'case':(lambda:body(MAIN),len(TIE_Y)), 'lid':(lambda:lid(MAIN),7),
             'cup_tray':(tray,0), 'aux_case':(lambda:body(AUX),0),
             'aux_lid':(lambda:lid(AUX),4)}
    for name,(ctor,holes) in targets.items():
        mesh=ctor().print_space(name.endswith('lid'))
        path=OUT/(name+'.stl')
        write_stl(mesh,path)
        stats['parts'][name]=verify(path,holes)
        print(name,stats['parts'][name],flush=True)
    stats['mesh_fit']=audit_mesh()
    (HERE/'validation.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    from scad import write as write_scad
    write_scad()
    from views import write as write_view
    from drawing import write as write_drawing
    from template import write as write_template
    from labels import write as write_labels
    write_labels()
    write_template()
    write_view()
    write_drawing()

if __name__=='__main__': build()
