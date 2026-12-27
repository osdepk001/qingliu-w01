"""Geometry handoff for W01 Rev D, millimetres, top view. No network access.
PCB silk boxes represent design allowances. They are not component datasheets.
"""
from build import (MAIN,AUX,PCB,PCB_HOLES,LEDS,PCB_Z,HERE,TOP,TRAY_X,TRAY_Y,CUP,CUPS,
                   LID,LED_WINDOW,WALL,FLOOR,PILOT,CLEARANCE,MOUNT,LEAD_IN,RIB_RADIUS,TUNNEL,TIE_Y,SUPPORT,tongues)
from itertools import combinations
import math, json, csv

EDA=HERE.parent/'electronics'
SAVED=HERE/'layout.json'
HEADERS=8.5
SPACER=1.5
NANO_BOARD=1.6
LED_LOW=10.
LED_HIGH=23.
WASHER_OD=6.5

def mm(x): return round(float(x)*.254,4)
def xy(x,y): return [round(mm(x)-101.6,4),round(mm(y)-76.2,4)]
def contour(a): return [xy(x,y) for x,y in zip(a[::2],a[1::2])]

def exported_board():
    """Derive the mockups from the board, not from a second hand-maintained placement."""
    shapes=json.loads((EDA/'eda'/'PCB_W01.json').read_text(encoding='utf-8'))['shape']
    layout={}
    frame=[]
    mounts=[]
    for sh in shapes:
        rows=[s.split('~') for s in sh.split('#@$')]
        t=rows[0]
        if t[0]=='TRACK' and t[2]=='10':
            frame.extend(contour(t[4].split()))
        elif t[0]=='HOLE':
            mounts.append(xy(*t[1:3])+[mm(2*float(t[3]))])
        elif t[0]=='LIB':
            label=next(q[10] for q in rows if q[:2]==['TEXT','P'])
            assert label not in layout
            pads={}
            boxes=[]
            for row in rows:
                if row[0]=='PAD':
                    assert row[8] not in pads and row[6]=='11' and row[1]=='ELLIPSE'
                    assert mm(row[4])==mm(row[5])
                    pads[row[8]]=xy(*row[2:4])+[mm(row[4]),mm(2*float(row[9])),row[7]]
                if row[0]=='TRACK' and row[2]=='3':
                    pts=contour(row[4].split())
                    if len(pts)==5 and pts[0]==pts[-1]:
                        xs,ys=zip(*pts)
                        if len(set(xs))==len(set(ys))==2:
                            boxes.append([min(xs),min(ys),round(max(xs)-min(xs),4),round(max(ys)-min(ys),4)])
                if row[0]=='CIRCLE' and row[5]=='3':
                    boxes.append(xy(*row[1:3])+[mm(row[3])])
            assert len(boxes)>0,label
            layout[label]=dict(pads=pads,body=max(boxes,key=lambda b:math.prod(b[2:])),package=t[3].split(chr(96))[1])
    return dict(mounts=mounts,outline=frame,parts=layout)

def placed_board():
    return json.loads(SAVED.read_text(encoding='utf-8'))

def gap(a,b):
    """Signed clearance of two axis-aligned silk envelopes, circles or rectangles."""
    if len(a)==3 and len(b)==3: return math.dist(a[:2],b[:2])-a[2]-b[2]
    if len(b)==3: return gap(b,a)
    x,y,w,h=b
    u,v,r=a[:3]
    if len(a)==3:
        return math.hypot(max(x-u,0,u-x-w),max(y-v,0,v-y-h))-r
    return math.hypot(max(x-u-r,0,u-x-w),max(y-v-a[3],0,v-y-h))

def audit_board(write=False):
    if not (EDA/'eda'/'PCB_W01.json').is_file():
        return 'Skipped, EDA file absent. The viewer uses the archived local dimensions.'
    m=exported_board()
    parts=m['parts']
    assert m['outline']==[[0,0],[PCB[0],0],list(PCB[:2]),[0,PCB[1]],[0,0]]
    assert sorted(m['mounts'])==sorted([[x,y,MOUNT] for x,y in PCB_HOLES])
    assert len(parts)==19
    with (EDA/'pins.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len({(p['reference'],p['pad']) for p in rows})==sum(len(r['pads']) for r in parts.values())==68
    for p in rows:
        if p['reference'] in ['C1','C2']: assert p['part']=='4.7u'
        key=p['reference']
        spec=parts[key]
        pad=spec['pads'][p['pad']]
        assert p['package']==spec['package']
        assert pad==[float(p[n]) for n in ('x_mm','y_mm','copper_d_mm','finished_hole_mm')]+[p['net']],p
        assert pad[3]==dict(U=1.05,R=.9,C=.9,D=1.,J=1.50,F=.9)[key[0]],p
    for p in rows:
        if p['reference']!='U1': continue
        index=int(p['pad'])
        xx=round(5.08+2.54*(15-index if index<16 else index-16),2)
        yy=22.38 if index<16 else 37.62
        assert parts['U1']['pads'][str(index)][:2]==[xx,yy]
        assert p['function']==('TX RX RST GND D2 D3 D4 D5 D6 D7 D8 D9 D10 D11 D12 D13 '
                               '3V3 AREF A0 A1 A2 A3 A4 A5 A6 A7 5V RST GND VIN').split()[index-1]
    assert parts['U1']['body']==[.7,20.45,44.3,19.1]
    for k,(x,y) in enumerate(LEDS,1):
        p=parts['D'+str(k)]
        assert p['body']==[x,y,3.05]
        assert p['pads']['1'][:2]==[x+1.27,y] and p['pads']['2'][:2]==[x-1.27,y]
    for k,y in enumerate([12,37],1):
        p=parts['J'+str(k)]
        assert p['body']==[77.5,round(y-2.54,2),9.6,15.24]
        assert abs(sum(TIE_Y[k-1])/2-p['pads']['2'][1])<1e-6
        assert all(v[2:4]==[3.,1.50] for v in p['pads'].values())
        for i in range(3):
            assert p['pads'][str(i+1)][:2]==[82,round(y+5.08*i,2)]
    for k,x,y in [(1,62.35,17.08),(2,48,35.3)]:
        fp=parts['F'+str(k)]
        assert sorted(pad[:2] for pad in fp['pads'].values())==[[x,y],[round(x+5.08,2),y]]
        assert fp['body']==[round(x-1.56,2),round(y-1.65,2),8.2,3.3]
    for name,d in parts.items():
        if name[0] not in 'RC':continue
        a,b=list(d['pads'].values())
        assert round(math.dist(a[:2],b[:2]),4)==(10.16 if name[0]=='R' else 2.54)
        if name[0]=='C':
            assert (d['body'][2]>d['body'][3])==(a[1]==b[1])
            if name in ['C3','C4']: assert a[0]==b[0]==71.7
    pair=min((gap(parts[a]['body'],parts[b]['body']),a,b) for a,b in combinations(sorted(parts),2))
    assert pair[0]>0,pair
    washer=min((gap([x,y,WASHER_OD/2],p['body']),k) for x,y in PCB_HOLES for k,p in parts.items())
    assert washer[0]>1
    pad_gap=min(math.dist(h,p[:2])-p[2]/2-3.8 for h in PCB_HOLES for c in parts.values() for p in c['pads'].values())
    pad_axis=min(math.dist(h,p[:2]) for h in PCB_HOLES for c in parts.values() for p in c['pads'].values())
    assert pad_gap>2
    f1=parts['F1']['body']
    f2=parts['F2']['body']
    r3=parts['R3']['pads']['2']
    near_pad=gap(f1,[*r3[:2],r3[2]/2])
    assert near_pad>.2 and gap(f2,parts['U1']['body'])>1
    if write:
        SAVED.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else:
        assert m==placed_board(),'Rebuild after any change to PCB placement, hole sizes, nets or outlines'
    return dict(source='electronics/eda/PCB_W01.json',board_outline=True,post_axes=4,led_centers=3,
                terminal_pads=6,terminal_finished_bore_mm=1.50,terminal_annulus_mm=.75,nano_centerline=True,nano_pads_and_roles=30,csv_pads_checked=len(rows),
                pptc_pads=4,f1_to_r3_pad_mm=round(near_pad,3),f2_to_u1_mm=round(gap(f2,parts['U1']['body']),3),
                pcb_body_pairs_checked=math.comb(len(parts),2),closest_envelopes=list(pair[1:]),
                min_silk_envelope_gap_mm=round(pair[0],3),min_washer_to_envelope_mm=round(washer[0],3),
                nearest_pad_axis_to_mount_axis_mm=round(pad_axis,3),min_standoff_to_pad_mm=round(pad_gap,3))

def audit_mesh():
    """Measure features after mapping the STL print positions back to the actual assembly."""
    from views import stl
    count=0
    def vertices(name,spec,lid):
        return {tuple(round(v,4) for v in p) for f in stl(name,spec,lid) for p in f}
    def ring(pts,xy,z,r,n):
        nonlocal count
        found=[p for p in pts if abs(p[2]-z)<.0002 and abs(math.dist(xy,p[:2])-r)<.0002]
        assert len(found)==n,(xy,z,r,len(found))
        angles=sorted(math.atan2(p[1]-xy[1],p[0]-xy[0]) for p in found)
        assert all(abs(a-b-math.tau/n)<.0002 for a,b in zip(angles[1:]+[angles[0]+math.tau],angles))
        count+=1
    for name,spec in [('',MAIN),('aux_',AUX)]:
        h=spec['height']
        base=vertices(name+'case',spec,False)
        cap=vertices(name+'lid',spec,True)
        if spec is MAIN:
            for a,b in TIE_Y:
                for y in (a,b):
                    for x,z in SUPPORT+TUNNEL:
                        assert any(math.dist(v,(x,y,z))<.00012 for v in base),(x,y,z)
        for p in spec['risers']:
            ring(base,p,PCB_Z,PILOT/2+LEAD_IN,48)
            ring(base,p,PCB_Z-LEAD_IN,PILOT/2,48)
            ring(base,p,FLOOR,RIB_RADIUS,48)
            ring(base,p,PCB_Z,3.8,48)
        for p in spec['bosses']:
            if spec is MAIN:
                ring(base,p,h,PILOT/2+LEAD_IN,48)
                ring(base,p,h-LEAD_IN,PILOT/2,48)
            else: ring(base,p,h,PILOT/2,48)
            ring(cap,p,h,CLEARANCE/2,48)
            ring(cap,p,h+LID,CLEARANCE/2,48)
        for p in spec['leds']:
            for z in (h,h+LID): ring(cap,p,z,LED_WINDOW/2,48)
        # Check both faces of all cable window sill corners.
        x0,_,x1,_,_=spec['rect']
        for side,y0,y1,z,top in spec['windows']:
            for x in ([x0,x0+WALL] if side=='L' else [x1-WALL,x1]):
                for y in (y0,y1): assert (x,y,z) in base,(x,y,z)
        for (x0,y0,x1,y1),z in tongues(spec):
            assert all((x,y,z) in cap for x in (x0,x1) for y in (y0,y1))
    tray=vertices('cup_tray',None,False)
    for c in CUPS: ring(tray,c,FLOOR,CUP/2,128)
    return dict(stl_rings_verified=count,cable_windows_verified=7,cap_tongues_verified=3,
                pcb_screw_radial_nominal_mm=round((MOUNT-3)/2,3),external_tie_channels=len(TIE_Y),stl_lid_hole_clearance_radial_mm=round(CLEARANCE/2*math.cos(math.pi/48)-1.5,3),
                stl_cup_inner_flat_to_flat_mm=round(CUP*math.cos(math.pi/128),3),
                max_cup_base_diameter_mm=70,nominal_cup_centres_mm=math.dist(*CUPS),
                min_centre_spacing_for_65mm_cup_bases_mm=math.dist(*CUPS)-(CUP-65),
                led_tip_centre_cone_half_angles_deg={str(int(h)):round(math.degrees(math.atan2(LED_WINDOW/2,TOP+LID-PCB_Z-PCB[2]-h)),2)
                                                     for h in [LED_LOW,22.,LED_HIGH,24.]})

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Run without -O')
    print(audit_board())
    print(audit_mesh())
