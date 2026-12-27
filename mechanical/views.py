"""Self-contained offline model viewer. Decode the exported STLs, do not fetch assets."""
import struct, json
from build import *

def stl(name,spec,face_up):
    files=OUT/(name+'.stl')
    rows=struct.iter_unpack('<12fH',files.read_bytes()[84:])
    t=[]
    for q in rows:
        tri=[]
        for i in (3,6,9):
            x,y,z=q[i:i+3]
            if spec:
                x+=spec['rect'][0]
                if face_up:
                    y+=spec['rect'][1]
                    z=spec['height']+LID-z
                else:
                    y=spec['rect'][3]-y
            else:
                y=TRAY_Y-y
            tri.append((x,y,z))
        t.append(tri[::-1])
    return t

def cube(x,y,z,a,b,h):
    m=Mesh()
    loop=rect(x,y,x+a,y+b,step=200)
    m.wall(loop,z,z+h)
    m.flat(loop,z,up=False)
    m.flat(loop,z+h)
    return m.faces

def cyl(x,y,z,r,h):
    loop=circle((x,y),r,20)
    m=Mesh()
    m.wall(loop,z,z+h)
    m.flat(loop,z,up=False)
    m.flat(loop,z+h)
    return m.faces

def led_faces(h):
    from fit import placed_board
    top=PCB_Z+PCB[2]
    for k,col in enumerate(['5ae7b5','42b5ff','ffbf51'],1):
        placement=placed_board()['parts']['D'+str(k)]
        x,y,r=placement['body']
        for px,py,*_ in placement['pads'].values():
            yield cyl(px,py,top,.33,h-8.6),'b2bdc5'
            if h>12: yield cyl(px,py,top,.79,h-8.6),'dce6e9'
        yield cyl(x,y,top+h-8.6,r,.85),col
        yield cyl(x,y,top+h-7.75,2.5,5.25),col
        radii=[2.5*math.cos(i*math.pi/10) for i in range(5)]
        z=[top+h-2.5+2.5*math.sin(i*math.pi/10) for i in range(5)]
        rings=[circle((x,y),v,20) for v in radii]
        m=Mesh()
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            for (u,v),(w,q) in zip(edges(a),edges(b)):
                m.quad(pt(u,z[j]),pt(v,z[j]),pt(q,z[j+1]),pt(w,z[j+1]))
        for u,v in edges(rings[-1]): m.faces.append((pt(u,z[-1]),pt(v,z[-1]),(x,y,top+h)))
        yield m.faces,col

def screw(x,y,z):
    yield cyl(x,y,z,2.85,2),'a8b9bd'
    yield cube(x-1.6,y-.26,z+2,3.2,.52,.02),'485b65'
    yield cube(x-.26,y-1.6,z+2,.52,3.2,.02),'485b65'

def main_board():
    from fit import placed_board,HEADERS,SPACER,NANO_BOARD,WASHER_OD
    pkg=placed_board()['parts']
    top=PCB_Z+PCB[2]
    m=Mesh()
    outer=rect(0,0,90,60,step=4)
    holes=[circle(p,MOUNT/2,24) for p in PCB_HOLES]
    for ref in ('J1','J2'):
        for x,y,diam,drill,*_ in pkg[ref]['pads'].values():
            holes.append(circle((x,y),drill/2,24))
    m.flat(outer,PCB_Z,holes,False)
    m.flat(outer,top,holes)
    m.wall(outer,PCB_Z,top)
    for hole in holes: m.wall(hole,PCB_Z,top,True)
    yield m.faces,'147469'
    for x,y in PCB_HOLES:
        yield cyl(x,y,top,WASHER_OD/2,.5),'e6eff1'
        yield from screw(x,y,top+.5)
    for ref,part in pkg.items():
        for px,py,diam,drill,*_ in part['pads'].values():
            if ref in ('J1','J2'):
                # Expose the actual plated opening from beneath. Rectangular leg
                # orientation remains an assumption, not a pin-forming instruction.
                pad=Mesh()
                outer=circle((px,py),diam/2,24)
                inner=circle((px,py),drill/2,24)
                pad.wall(outer,PCB_Z-.05,PCB_Z)
                pad.wall(inner,PCB_Z-.05,PCB_Z,True)
                pad.donut(outer,inner,PCB_Z-.05)
                yield pad.faces,'e5bf75'
                yield cube(px-.25,py-.5,PCB_Z-1.8,.5,1,PCB[2]+1.8),'b5c3cd'
                continue
            yield cyl(px,py,PCB_Z-.32,diam/2,.32),'e5bf75'
            yield cyl(px,py,PCB_Z-1.8,drill*.35,1.48),'b5c3cd'
    nano=pkg['U1']
    z=top+HEADERS+SPACER
    for y in (22.38,37.62):
        yield cube(3.81,y-1.27,top,38.1,2.54,HEADERS),'263748'
        yield cube(3.81,y-1.27,top+HEADERS,38.1,2.54,SPACER),'415669'
    for x,y,d,*_ in nano['pads'].values():
        yield cyl(x,y,z+NANO_BOARD,d/2,.09),'f4c577'
        yield cube(x-.32,y-.32,z+NANO_BOARD+.09,.64,.64,.72),'bdc8cd'
    x,y,a,b=nano['body']
    yield cube(x,y,z,a,b,NANO_BOARD),'2567a8'
    yield cube(-.5,26,z+NANO_BOARD,9,8,4.2),'bcccd0'
    yield cube(-.54,26.6,z+NANO_BOARD+.45,.04,6.8,3.3),'193349'
    yield cube(-.59,27.1,z+NANO_BOARD+2,.05,5.8,.8),'d5e2e6'
    yield cube(21.2,26.2,z+NANO_BOARD,7.5,7.5,1.5),'1e3245'
    yield cube(34.8,27.5,z+NANO_BOARD,5.5,5.5,1.8),'95a5b0'
    yield cyl(37.55,30.25,z+NANO_BOARD+1.8,1.6,.7),'b54130'
    for ref,part in pkg.items():
        if ref[0] not in 'RCJF': continue
        x,y,a,b=part['body']
        pads=list(part['pads'].values())
        if ref[0]=='F':
            yield cube(x+.1,y+.1,top+1,8,3.1,8.3),'dab447'
            yield cube(x+.8,y+.05,top+4.6,6.6,.08,.48),'91631a'
            for xc,yc,*_ in pads: yield cyl(xc,yc,top,.25,1),'c8cbc9'
        if ref[0]=='J':
            yield cube(x,y,top,a,b,10),'319b8c'
            for xc,yc,*_ in pads:
                yield cyl(xc,yc,top+10,1.55,.15),'dce0e3'
                yield cube(xc-1.25,yc-.23,top+10.15,2.5,.46,.03),'385a62'
                yield cube(x+a,yc-1.5,top+2,.1,3,3.5),'284354'
        if ref[0]=='C':
            if ref in ('C1','C2'):
                yield cube(x+(a-4.5)/2,y+(b-3)/2,top+.65,4.5,3,5.5),'de9363'
            else: yield cube(x,y,top+.65,a,b,4.8),'efa84b'
            for xc,yc,*_ in pads: yield cyl(xc,yc,top,.25,.65),'dce0e3'
        if ref[0]=='R':
            x0,yy=pads[0][:2]
            yield cube(x0,yy-.29,top+1.24,10.16,.58,.57),'c1ced2'
            for xc,yc,*_ in pads: yield cyl(xc,yc,top,.29,1.75),'c1ced2'
            yield cube(x,y,top+.18,a,b,2.7),'dcc39b'
            for offset in [1.3,2.25,3.2,5.7]:
                yield cube(x+offset,y-.03,top+.15,.32,b+.06,2.76),'865539' if offset<5 else 'c8984b'

def layers():
    for k,s,prefix in [(0,MAIN,''),(2,AUX,'aux_')]:
        yield k,0,'366279',stl(prefix+'case',s,False)
        yield k,2,'e0e9eb',stl(prefix+'lid',s,True)
        for x,y in s['bosses']:
            for faces,col in screw(x,y,s['height']+LID): yield k,3,col,faces
        if k==0:
            from fit import LED_LOW,LED_HIGH
            for faces,col in main_board(): yield k,1,col,faces
            for faces,col in led_faces(LED_LOW): yield k,4,col,faces
            for faces,col in led_faces(LED_HIGH): yield k,5,col,faces
        else:
            for y in [6.6,49.4]: yield k,1,'157c6e',cube(13,y,FLOOR+3,42,32,1.6)
    # Dry wire routing example. Side wall opening ends when the cable reaches the outer ledge.
    for lo,hi in TIE_Y:
        centre=(lo+hi)/2
        for offset,col in [(-1,'273c50'), (0,'d45d47'), (1,'ecb345')]:
            mesh=Mesh()
            rings=[]
            for x in [87.3,91.,94.,97.,100.,102.,104.,TIE_CENTER_X,107.6,110.,115.]:
                t=min(1,max(0,(x-87.3)/16.7)); t=t*t*(3-2*t)
                y=centre+offset*5.08  # Keep the pitch, no lateral convergence
                z=15.95-1.35*t
                rings.append([(x,a,b) for a,b in circle((y,z),1.,16)])
            for ring,next_ring in zip(rings,rings[1:]):
                for (a,b),(c,d) in zip(edges(ring),edges(next_ring)):mesh.quad(a,b,d,c)
            for a,b in edges(rings[-1]):mesh.faces.append(((115.,centre+5.08*offset,14.6),a,b))
            yield 0,6,col,mesh.faces
        length=hi-lo+1.8
        for row in [(lo-.9,7.1,length,.9),(lo-.9,15.6,length,.9),
                    (lo-.9,8.,.9,7.6),(hi,8.,.9,7.6),(hi+.9,12.65,2.5,3.85)]:
            yield 0,6,'29837e',cube(TIE_CENTER_X-1.25,row[0],row[1],2.5,row[2],row[3])
    yield 1,0,'79b8b0',stl('cup_tray',None,False)

def write():
    grouped=defaultdict(list)
    for k,d,col,faces in layers(): grouped[k,d,col].extend(faces)
    data=[]
    for (k,d,col),faces in grouped.items():
        pts={}
        indices=[]
        for face in faces:
            for p in face:
                v=tuple(round(q,4) for q in p)
                indices.append(pts.setdefault(v,len(pts)))
        data.append([k,d,int(col,16),[q for p in pts for q in p],indices])
    html=(HERE/'viewer.tpl').read_text(encoding='utf-8').replace('/*GEOMETRY*/',json.dumps(data,separators=(',',':')))
    (HERE/'viewer.html').write_text(html,encoding='utf-8')
if __name__=='__main__': write()
