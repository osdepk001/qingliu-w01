"""Checks operate on the serialized STL geometry, in its print orientation."""
from collections import Counter, defaultdict
import math
import struct
from build import (MAIN,AUX,WALL,FLOOR,LID,PILOT,CLEARANCE,LEAD_IN,PCB,PCB_Z,TOP,STANDOFF,TRAY_X,TRAY_Y,CUP,
                   CUPS,LEDS,LED_WINDOW,SAG,TIE_Y,TUNNEL,TIE_CENTER_X,SUPPORT,EDGE_RADIUS,edges,normal,cross,sub,dot,unit)

EPS=1e-7

def interval(tri,d,k):
    v=[p[k] for p,r in zip(tri,d) if abs(r)<EPS]
    for i in range(3):
        j=(i+1)%3
        if d[i]*d[j]<0:
            t=d[i]/(d[i]-d[j])
            v.append(tri[i][k]*(1-t)+tri[j][k]*t)
    return min(v),max(v)

def overlap(t,u,n,m):
    """Plane separation, then 1-D intersection on the line common to both
    planes. For coplanar faces use planar separating axes. Neighbouring
    triangles are allowed to touch on their shared edge or vertex only.
    """
    d=[dot(n,sub(p,t[0])) for p in u]
    if min(d)>EPS or max(d)<-EPS: return False
    shared=sum(p in u for p in t)
    if shared==3: return True
    if max(map(abs,d))<EPS:
        # Orthogonal projection; any non-degenerate axes suffice.
        k=max(range(3),key=lambda i:abs(n[i]))
        i,j=(k+1)%3,(k+2)%3
        for tri in (t,u):
            for a,b in edges(tri):
                dx,dy=b[i]-a[i],b[j]-a[j]
                def proj(p): return dx*(p[j]-a[j])-dy*(p[i]-a[i])
                v=[proj(p) for p in t]
                w=[proj(p) for p in u]
                gap=max(min(w)-max(v),min(v)-max(w))
                if gap>EPS or (shared and gap>=-EPS): return False
        return True
    if shared==2: return False
    e=[dot(m,sub(p,u[0])) for p in t]
    if min(e)>EPS or max(e)<-EPS: return False
    line=cross(n,m)
    k=max(range(3),key=lambda i:abs(line[i]))
    x,y=interval(t,e,k)
    z,w=interval(u,d,k)
    return min(y,w)-max(x,z)>(EPS if shared else -EPS)

def intersections(tris,ns):
    # Sweep along X, then reject non-overlapping Y and Z intervals.
    rows=[]
    for i,t in enumerate(tris):
        x,y,z=zip(*t)
        rows.append((min(x),max(x),min(y),max(y),min(z),max(z),i))
    active=[]
    count=0
    for left,right,lo,hi,bottom,top,i in sorted(rows):
        active=[q for q in active if q[0]>=left]
        for _,low,high,base,cap,j in active:
            if low>hi or high<lo or base>top or cap<bottom: continue
            count+=1
            if overlap(tris[i],tris[j],ns[i],ns[j]):
                raise ValueError(('crossing or T-junction',i,j,tris[i],tris[j]))
        active.append((right,lo,hi,bottom,top,i))
    return count

def verify(path,holes):
    data=path.read_bytes()
    n=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*n
    boundary=Counter()
    links=defaultdict(dict)
    volume=0.
    tris=[]
    ns=[]
    for rec in struct.iter_unpack('<12fH',data[84:]):
        tri=rec[3:6],rec[6:9],rec[9:12]
        axis=normal(tri)
        assert dot(axis,axis)>1e-16
        assert dot(unit(axis),rec[:3])>0.999
        volume+=dot(axis,tri[0])/6
        for q in edges(tri): boundary[q]+=1
        for i,p in enumerate(tri): links[p][tri[(i+1)%3]]=tri[(i+2)%3]
        tris.append(tri)
        ns.append(unit(axis))
    assert volume>0
    assert all(n==1 and boundary[b,a]==1 for (a,b),n in boundary.items()),'open edge or invalid winding'
    # Exactly one cycle around each vertex excludes a pinched or bow-tie vertex.
    for nb in links.values():
        start=next(iter(nb)); v=start
        for steps in range(1,len(nb)+1):
            v=nb[v]
            if v==start: break
        assert steps==len(nb) and v==start
    seen=set()
    pending=[next(iter(links))]
    while pending:
        v=pending.pop()
        if v in seen: continue
        seen.add(v)
        pending.extend(links[v])
    assert len(seen)==len(links)
    chi=len(links)-len(boundary)//2+n
    assert chi==2-2*holes, (chi,holes)
    size=[]
    for axis in zip(*links):
        assert abs(min(axis))<EPS
        size.append(round(max(axis),3))
    tested=intersections(tris,ns)
    return dict(size_mm=size,triangles=n,manifold=True,connected=True,positive_winding=True,
                through_holes=holes,possible_pairs_tested=tested,intersections=0,
                solid_cm3=round(volume/1000,2))

def rules():
    x0,y0,x1,y1,_=MAIN['rect']
    pcb_side_gap=min(-x0,-y0,x1-PCB[0],y1-PCB[1])-WALL
    assert pcb_side_gap>=3
    post_gap=min(abs(y if y<0 else PCB[1]-y) for _,y in MAIN['bosses'])-MAIN['radius']
    assert post_gap>1
    assert PILOT<3<CLEARANCE
    assert SAG>=0.3
    assert MAIN['height']-PCB_Z-PCB[2]>=26
    assert LED_WINDOW-5>=3
    # Assume a 3x5.08 pitch, 15.24 wide rectangular terminal envelope centred at y=17.08 and 42.08.
    _,usb_a,usb_b,usb_z,usb_end=MAIN['windows'][0]
    assert usb_a+usb_b==60 and usb_b-usb_a>=24 and usb_end-usb_z>=24
    jack_gap=min(min(y-7.62-w[1],w[2]-y-7.62) for w,y in zip(MAIN['windows'][1:],(17.08,42.08)))
    assert jack_gap>2
    widths=[round(b-a,5) for a,b in TIE_Y]
    assert widths==[17.,17.]
    assert all(abs((a+b)/2-y)<1e-7 and a>window[1] and b<window[2]
               for (a,b),window,y in zip(TIE_Y,MAIN['windows'][1:],[17.08,42.08]))
    slot_w=TUNNEL[1][0]-TUNNEL[0][0]
    slot_h=TUNNEL[2][1]-TUNNEL[1][1]
    assert min(slot_w-2.5,slot_h-1.2)>1.7
    assert abs(sum(x for x,_ in TUNNEL[:2])/2-TIE_CENTER_X)<1e-7
    deck_top=max(z for _,z in SUPPORT)
    assert deck_top-max(z for _,z in TUNNEL)>=2.
    assert min(a for a,b in TIE_Y)>8.
    assert EDGE_RADIUS>=2.4 and TIE_CENTER_X+1.25 < 110.-EDGE_RADIUS
    washer_gap=min(17.08-7.62-5,55-42.08-7.62)-6.5/2
    assert washer_gap>1
    tray_gap=min(CUPS[0][0],TRAY_Y/2)-CUP/2-WALL
    assert tray_gap>=2
    aux_gap=34-42/2-AUX['radius']-7
    assert aux_gap>2
    reach=8-PCB[2]-0.5
    assert reach>4 and STANDOFF-reach>=1.5
    return {k:round(v,3) for k,v in {
        'pcb_to_wall_min':pcb_side_gap, 'pcb_to_lid_boss':post_gap,
        'under_board':STANDOFF,'above_board':TOP-PCB_Z-PCB[2],
        'nominal_3p_envelope_to_window_y_min':jack_gap,
        'washer_to_nominal_3p_envelope_y_min':washer_gap,
        'saddle_width':widths[0], 'saddle_edge_radius':EDGE_RADIUS,
        'outer_d2_wire_to_saddle_edge':widths[0]/2-5.08-1.,
        'tie_slot_width':slot_w, 'tie_slot_rect_height':slot_h, 'tie_slot_roof_web':deck_top-max(z for _,z in TUNNEL),
        'usb_opening_width':usb_b-usb_a,'usb_opening_height':usb_end-usb_z,
        'tongue_side_gap':SAG, 'lid_hole_to_screw_radial':(CLEARANCE-3)/2,
        'board_screw_engagement':reach,'board_screw_to_floor':STANDOFF-reach,
        'lid_screw_engagement':8-LID,'board_thread_after_bevel':reach-LEAD_IN,'lid_thread_after_bevel':8-LID-LEAD_IN,'led_to_window_radial':(LED_WINDOW-5)/2,
        'cup_70_to_ring_radial':(CUP-70)/2, 'tray_edge_to_ring':tray_gap,
        'aux_42mm_board_to_lid_boss':aux_gap}.items()}


from fit import audit_board as board_fit, audit_mesh

if __name__=='__main__':
    if not __debug__: raise RuntimeError("Checks require Python without -O")
    import json
    from build import HERE,OUT
    reference=json.loads((HERE/'validation.json').read_text())
    assert rules()==reference['clearances']
    fit=board_fit()
    if type(fit)==dict: assert fit==reference['board_fit']
    print(fit)
    interfaces=audit_mesh()
    assert interfaces==reference["mesh_fit"]
    print(interfaces)
    for name,row in reference['parts'].items():
        result=verify(OUT/(name+'.stl'),row['through_holes'])
        assert result==row, (result,row)
        print('PASS',name,result['size_mm'])
