#!/usr/bin/env python3
"""Offline, deterministic Rev D dry-fit sensitivity checks. Python 3.9+, no packages."""
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
from itertools import product

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
PATHS=['electronics/pins.csv','electronics/eda/PCB_W01.json','mechanical/parts/case.stl',
       'mechanical/layout.json','mechanical/parts/lid.stl']
EPS=1e-9

def check(condition, note):
    if not condition: raise ValueError(note)

def close(x,y):
    return abs(x-y)<EPS

def status(clearance):
    return 'gap' if clearance>EPS else 'overlap' if clearance<-EPS else 'contact'

def rounded(o):
    if isinstance(o,float): return round(o,7)+0.
    if isinstance(o,(list,tuple)):return [rounded(x) for x in o]
    if isinstance(o,dict):return {k:rounded(v) for k,v in o.items()}
    return o

def read_inputs():
    # No import or execution of code in the design directories.
    with (ROOT/PATHS[0]).open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    pads={(r['reference'],r['pad']):tuple(float(r[k]) for k in
           ('x_mm','y_mm','copper_d_mm','finished_hole_mm')) for r in rows}
    check(len(pads)==len(rows)==68,'unexpected pin table, require Rev D')
    check({(r['reference'],r['part']) for r in rows if r['reference'] in ['C1','C2']}==
          {('C1','4.7u'),('C2','4.7u')},'Rev D filter capacitors missing')
    holes=[]
    actual={}
    def xy(x,y):return [round((float(x)-400)*.254,5),round((float(y)-300)*.254,5)]
    for item in json.loads((ROOT/PATHS[1]).read_text(encoding='utf-8'))['shape']:
        group=[p.split('~') for p in item.split('#@$')]
        t=group[0]
        if t[0]=='HOLE':holes.append(xy(*t[1:3])+[round(.508*float(t[3]),5)])
        if t[0]!='LIB': continue
        ref=next(q[10] for q in group if q[:2]==['TEXT','P'])
        for p in group:
            if p[0]!='PAD':continue
            check(p[1]=='ELLIPSE' and p[4]==p[5] and p[6]=='11','unsupported pad')
            actual[ref,p[8]]=tuple(xy(*p[2:4])+[round(.254*float(p[4]),5),round(.508*float(p[9]),5)])
    check(actual==pads,'PCB vs pin CSV mismatch')
    check(len(holes)==4 and all(close(h[2],3.60) for h in holes),'unexpected mounting holes')
    layout=json.loads((ROOT/PATHS[3]).read_text(encoding='utf-8'))
    check(sorted(layout['mounts'])==sorted(holes),'mechanical drawing hole mismatch')
    for (k,i),p in pads.items():
        check(tuple(layout['parts'][k]['pads'][i][:4])==p,'mechanical placement mismatch')
    body={k:c['body'] for k,c in layout['parts'].items()}
    # Candidate dimensions are stated inputs in this folder's README.
    return pads,sorted(holes),body

def read_posts(holes):
    # The 4 separate connected annuli at z=10.4 are the standoff bearing faces.
    data=(ROOT/PATHS[2]).read_bytes()
    check(84+50*struct.unpack_from('<I',data,80)[0]==len(data),'bad binary STL')
    graph={}
    for face in struct.iter_unpack('<12fH',data[84:]):
        pts=[tuple(round(q,5) for q in face[i:i+3]) for i in (3,6,9)]
        if not all(z==10.4 for x,y,z in pts):continue
        for p in pts:graph.setdefault(p,set()).update(pts)
    groups=[]
    while graph:
        pending=[next(iter(graph))]
        vertices=set()
        while pending:
            p=pending.pop()
            if p in vertices:continue
            vertices.add(p)
            pending.extend(graph.pop(p))
        xs,ys,_=zip(*vertices)
        cx=(min(xs)+max(xs))/2
        cy=(min(ys)+max(ys))/2
        r=[math.hypot(x-cx,y-cy) for x,y,z in vertices]
        check(len(r)==96 and sum(abs(v-1.60)<2e-5 for v in r)==48 and
              sum(abs(v-3.8)<2e-5 for v in r)==48,'unexpected post face')
        # Reverse the bed transform Xp=X+6, Yp=74-Y.
        groups.append([round(cx-6,4),round(74-cy,4)])
    check(sorted(groups)==[h[:2] for h in holes],'case vs PCB mounting pattern mismatch')
    return sorted(groups)

def pin_reach(px,py,hole_pitch,pin_pitch,angle_deg):
    """Exact maximum corner radius for the 3-pin group, fixed yaw, centre registered.
    Coordinates in the terminal frame. The end pins are +/- one pitch away.
    """
    a=math.radians(angle_deg)
    dx=abs(hole_pitch*math.sin(a))
    dy=abs(pin_pitch-hole_pitch*math.cos(a))
    return math.hypot(px/2+dx,py/2+dy)

def brute_reach(px,py,hole_pitch,pin_pitch,angle_deg):
    # Independent explicit corner transform in the PCB frame.
    a=math.radians(angle_deg)
    cs,sn=math.cos(a),math.sin(a)
    return max(math.hypot(x*cs-(y+i*pin_pitch)*sn,x*sn+(y+i*pin_pitch)*cs-i*hole_pitch)
               for i,x,y in product((-1,0,1),(-px/2,px/2),(-py/2,py/2)))

def terminal(pads,holes,body):
    vals=[]
    for key in ('J1','J2'):
        p=[pads[key,str(i)] for i in [1,2,3]]
        check(all(v[0]==82 and v[2:]==(3.,1.50) for v in p),'terminal diameter changed')
        check(all(close(b[1]-a[1],5.08) for a,b in zip(p,p[1:])),'not 5.08 pitch')
        vals.append(p)
    P=vals[0][1][1]-vals[0][0][1]
    D=vals[0][0][3]
    alt=1.30 # Rev C and candidate supplier's recommended diameter
    old=1.45 # Rev B and Rev D low-bore sensitivity case
    candidate={}
    for d in (D,alt,old):
        yaw={}
        for x,y in [(.5,1.),(1.,.5)]:
            lo,hi=0.,10.
            for _ in range(56):
                mid=(lo+hi)/2
                if pin_reach(x,y,P,P,mid)<d/2:lo=mid
                else:hi=mid
            check(close(brute_reach(x,y,P,P,hi),d/2),'yaw root')
            yaw[str(x)+'x'+str(y)]=hi
        candidate[f'{d:.2f}']=dict(corner_gap=(d-math.hypot(.5,1.))/2,
            annular_ring_width=(vals[0][0][2]-d)/2,
            free_hole_section_mm2=math.pi*d*d/4-.5,
            centred_contact_yaw_deg=yaw)
    grid=[]
    # Hypotheses, not process limits. Offset is the worst residual radial translation
    # AFTER assembly alignment, independent of pitch and yaw.
    scenarios=[(0.,0.,0.,0.),(.04,.03,.05,0.),(.04,.03,.05,.5),
               (.08,.04,.06,.5),(.08,.04,.06,1.)]
    for loss,dp,e,a in scenarios:
        for px,py in [(.5,1.),(1.,.5)]:
            R=pin_reach(px,py,P,P+dp,a)
            check(close(R,brute_reach(px,py,P,P+dp,a)),'3-pin transform mismatch')
            diam=2*(R+e)
            g=[(d-loss-diam)/2 for d in (D,alt,old)]
            grid.append(dict(hole_diameter_loss=loss,pitch_delta=dp,residual_offset_bound=e,
              yaw_deg=a,section_xy=[px,py],required_min_finished_bore=diam,
              signed_radial_gap_150_130_145=g,geometry=[status(v) for v in g]))
    check(any(t['geometry']==['gap','overlap','gap'] for t in grid),'no one-sided witness')
    check(any(t['geometry']==['gap','overlap','overlap'] for t in grid),'historical failures lost')
    check(any(t['geometry']==['overlap']*3 for t in grid),'no interference witness')
    low_limit=[(old-t['required_min_finished_bore'])/2 for t in grid]
    check(min(low_limit)>.008 and max(low_limit)<.167,'1.45 finished-bore planar regression')
    # Nearest mounting point and washer sat on board top. Terminal projected Y extents.
    washer={}
    for key,p in zip(('J1','J2'),vals):
        x,y,w,h=body[key]
        check(close(h,15.24) and close(y+h/2,p[1][1]),'terminal shell dimensions changed')
        nearest=min(holes,key=lambda q:math.dist(q[:2],p[1][:2]))
        check(x<nearest[0]<x+w,'closest point not orthogonal')
        gap=abs(nearest[1]-p[1][1])-h/2-6.5/2
        washer[key]=dict(centre_y=p[1][1],washer_xy=nearest[:2],washer_od=6.5,
           nominal_y_gap=gap,remaining_gap_for_opposing_shell_and_washer_shifts=[
           dict(shell_y=s,washer_y=v,gap=gap-s-v) for s,v in [(0.,0.),(.4,.2),(.95,.3)]])
    return dict(current_revision_bore=D,rev_c_bore=alt,rev_b_bore=old,
           part_recommended_bore=alt,depart_from_recommendation=True,
           finished_bore_assumption=old,planar_gaps_at_fixed_145=low_limit,
           comparison_order=['D','C','B'],refs=['J1','J2'],candidate='1729131',model='rigid rectangular sections; two orientations, no chamfer',
           header_pins=vals,nominal_diagonal=math.hypot(.5,1),bore_comparison=candidate,
           delta_radial_gap=(D-alt)/2,delta_open_section_per_hole_mm2=math.pi*(D**2-alt**2)/4,
           delta_empty_prism_six_holes_mm3=6*1.6*math.pi*(D**2-alt**2)/4,
           hypotheses=grid,washer_projections=washer)

def four_holes(holes,posts):
    a=posts[-1][0]-posts[0][0]
    b=posts[-1][1]-posts[0][1]
    check((a,b)==(80.,50.),'unexpected spacing')
    D=holes[0][2]
    screw=3.
    centre=(45.,30.)
    grid=[]
    for loss in [0.,.04,.10]:
        for dx,dy in [(0.,0.),(.12,.12),(.16,.12),(.18,.15),(-.16,-.10),(-.20,-.125),(.48,.36),(.50,.40)]:
            available=(D-loss-screw)/2
            residual=.5*math.hypot(dx,dy)
            # Verify all four fitted coordinates after optimal recentring.
            fit=[(centre[0]+(x-centre[0])*(1+dx/a),centre[1]+(y-centre[1])*(1+dy/b)) for x,y in posts]
            check(all(close(math.dist(push,h[:2]),residual) for push,h in zip(fit,holes)),'pattern mismatch')
            grid.append(dict(diameter_loss=loss,span_error_xy=[dx,dy],best_residual=residual,
              radial_margin=available-residual,geometry=status(available-residual),
              rev_b_gap=(3.2-loss-screw)/2-residual,
              rev_b_geometry=status((3.2-loss-screw)/2-residual)))
    check({row['geometry'] for row in grid}=={'gap','contact','overlap'},'mount boundary test failed')
    witness=next(v for v in grid if v['diameter_loss']==0 and v['span_error_xy']==[.18,.15])
    check(witness['rev_b_geometry']=='overlap' and witness['geometry']=='gap','regression witness failed')
    check(sum(v['geometry']=='gap' for v in grid if abs(v['span_error_xy'][0])<=.20)==18,
          'legacy rectangle case still interferes')
    # One corner displaced outward along a diagonal: opposite corner distance grows by d,
    # so residual >= d/2. A translation by half that vector attains d/2 at all four.
    return dict(pcb_holes_x_y_d=holes,measured_stl_post_xy=posts,nominal_span=[a,b],screw_diameter_model=screw,
                rev_b_to_c_witness=witness,radial_margin=(D-screw)/2,max_span_vector_before_contact=D-screw,
                max_uniform_scale_error_percent=100*(D-screw)/math.hypot(a,b),
                rigid_rectangular_hypotheses=grid,
                single_corner_outward_diagonal_hypotheses=[dict(local_displacement=d,best_residual=d/2,
                    radial_margin=(D-screw-d)/2,geometry=status(D-screw-d)) for d in [.15,.20,.25,.60,.65]],
                common_offset='A pure offset can be removed by translation if no other features constrain assembly.')

def fuse(pads,body):
    def centre(name):return [sum(pads[name,p][c] for p in ('1','2'))/2 for c in (0,1)]
    f1,f2=centre('F1'),centre('F2')
    c3=centre('C3')
    r3=pads['R3','2']
    for key in ('F1','F2'):
        p,q=pads[key,'1'],pads[key,'2']
        check(close(math.dist(p[:2],q[:2]),5.08) and p[3]==q[3]==.9,'PPTC pad mismatch')
    # Conditions supporting the one-dimensional signed gap tests in plan view.
    check(abs(r3[1]-f1[1])<3.1/2 and abs(c3[1]-f1[1])<3.1/2,'y overlap')
    check(body['U1'][1] < f2[1] < sum(body['U1'][1::2]),'nano y')
    check(body['F1'][2:]==body['F2'][2:]==[8.2,3.3] and body['C3'][2]==3.2,'body guides changed')
    nr=body['U1'][0]+body['U1'][2]
    rpad=r3[0]+r3[2]/2
    def clearances(fwidth,cthickness):
        return [f1[0]-fwidth/2-rpad,c3[0]-cthickness/2-f1[0]-fwidth/2,f2[0]-fwidth/2-nr]
    silk=clearances(body['F1'][2],body['C3'][2])
    case=clearances(8.,3.18)
    check(all(close(a,b) for a,b in zip(silk,[.62,1.11,1.44])),'silk projection mismatch')
    grid=[]
    for dx1,dc,dx2,du,fh,underside in [(0,0,0,0,9.3,10),(-.75,0,0,0,9.3,10),
        (.7,-.6,-.7,.9,9.3,10),(.7,-.6,-.7,.9,10.2,10),(.6,-.6,-.6,.9,10.2,10)]:
        g=[case[0]+dx1,case[1]+dc-dx1,case[2]+dx2-du]
        grid.append(dict(signed_dx_f1_c3_f2_nano=[dx1,dc,dx2,du],projection_gaps=g,
                    projection_geometry=[status(v) for v in g],f2_height=fh,nano_underside=underside,
                    f2_nano_z_gap=underside-fh,f2_nano_box_intersection=(g[-1]<-EPS and fh>underside+EPS)))
    check(any(t['f2_nano_box_intersection'] for t in grid),'missing 3D overlap witness')
    check(any(t['projection_gaps'][-1]<0 and not t['f2_nano_box_intersection'] for t in grid),'missing projection-only witness')
    d=pads['F1','1'][3]
    need=abs(5.1-5.08)/2
    return dict(pair_order=['F1 vs R3.2 pad edge','F1 vs C3','F2 vs Nano right edge'],
                f1_xy=f1,c3_xy=c3,f2_xy=f2,nano_reference_right_x=nr,
                silk_projection_gaps=silk,candidate_max_width_projection_gaps=case,
                nominal_per_leg_pitch_mismatch=need,
                max_round_leg_before_contact_at_nominal_pitch=d-2*need,
                pitch_hypotheses=[dict(bore_loss=loss,excess_offset=e,
                   contact_round_leg_diameter=d-loss-2*(need+e)) for loss,e in [(0,0),(.04,.02),(.08,.05)]],
                hypotheses=grid)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def triangle_hits_box(tri,low,high):
    # Triangle/AABB SAT using 3 face axes, the triangle normal and 9 edge cross-products.
    for j in range(3):
        if all(p[j]<low[j] for p in tri) or all(p[j]>high[j] for p in tri):return False
    edge=[sub(tri[i],tri[i-1]) for i in range(3)]
    axes=[cross(edge[0],edge[1])]+[cross(u,v) for u in edge for v in [(1,0,0),(0,1,0),(0,0,1)]]
    centre=tuple((a+b)/2 for a,b in zip(low,high))
    half=[(a-b)/2 for a,b in zip(high,low)]
    t=[sub(p,centre) for p in tri]
    for axis in axes:
        b=dot(half,list(map(abs,axis)))
        coords=[dot(p,axis) for p in t]
        if min(coords)>b+EPS or max(coords)<-b-EPS:return False
    return True

def assembled_meshes():
    meshes=[]
    for filename,is_lid in [(PATHS[2],False),(PATHS[4],True)]:
        triangles=[]
        data=(ROOT/filename).read_bytes()
        for raw in struct.iter_unpack('<12fH',data[84:]):
            tri=[]
            for i in (3,6,9):
                x,y,z=raw[i:i+3]
                tri.append((x-6,y-14 if is_lid else 74-y,42.4-z if is_lid else z))
            triangles.append(tri)
        meshes.append(triangles)
    return meshes

def cable_paths(triangles):
    """Test positive and deliberately interfering gauges, each starts in free space.
    All coordinates in assembled board space (Y down). The axis-aligned gauge
    extends over the full length being evaluated, not just a sample of points.
    """
    checks=[]
    def try_gauge(feature,lo,hi,expected_clear):
        hits=sum(triangle_hits_box(t,lo,hi) for t in triangles)
        check((hits==0)==expected_clear,'failed physical gauge '+feature)
        checks.append(dict(test=feature,low=lo,high=hi,expected_clear=expected_clear,triangle_hits=hits))
    for i,y in enumerate([17.08,42.08],1):
        try_gauge('strap '+str(i),(103.3,y-9.,6.6),(107.5,y+9.,9.2),True)
        try_gauge('blocked strap '+str(i),(103.1,y-9.,6.6),(107.7,y+9.,9.2),False)
        try_gauge('opening '+str(i),(93,y-10.2,10.3),(96.1,y+10.2,25.7),True)
        try_gauge('hits lid '+str(i),(93,y-10.2,10.3),(96.1,y+10.2,26.3),False)
        try_gauge('flat harness '+str(i),(88,y-5,13.8),(111,y+5,23.8),True)
        try_gauge('too low '+str(i),(88,y-5,13.4),(111,y+5,23.8),False)
    return dict(stl_triangles=len(triangles),positive_gauges=6,negative_gauges=6,checks=checks)

def bounded(pads,body):
    # Engineering screening examples. Bounds are design hypotheses, not measured distributions.
    hole,pin_x,pin_y=1.45,.52,1.02
    a=math.radians(.15)
    delta,extra=.01,.02
    P=pads['J1','2'][1]-pads['J1','1'][1]
    # Triangle inequality in the pin frame for all signs of yaw and pitch.
    R=max(math.hypot(x/2+P*math.sin(a),y/2+delta+P*(1-math.cos(a)))
          for x,y in [(pin_x,pin_y),(pin_y,pin_x)])+extra
    corners=[]
    for (x,y),dp,angle in product([(pin_x,pin_y),(pin_y,pin_x)],[-delta,delta],[-.15,.15]):
        corners.append(brute_reach(x,y,P,P+dp,angle)+extra)
    check(close(max(corners),R) and hole/2-R>.116,'terminal limit changed')
    # Perturbations are relative to a common alignment, no independent recentering per hole.
    post_min=(3.50-3.)/2-.20
    cover_min=(3.8-3.)/2-.30
    tab_min=.90-.30-.30
    washer_min=12.08-7.62-3.25-.30-.20
    check(min(post_min,cover_min,tab_min,washer_min)>.049,'aperture bound changed')
    c=[]
    for ref in ('C1','C2'):
        p,q=pads[ref,'1'],pads[ref,'2']
        check(close(math.dist(p[:2],q[:2]),2.54) and p[3]==q[3]==.90,'capacitor footprint')
        box=body[ref]
        check(box[2:]==[5.44,3.2],'capacitor design allowance')
        pitch_err=abs(math.dist(p[:2],q[:2])-2.5)/2
        x0,y0=(p[0]+q[0])/2,(p[1]+q[1])/2
        check(close(x0,box[0]+box[2]/2) and close(y0,box[1]+box[3]/2),'cap centring')
        c.append(dict(ref=ref,centre_xy=[x0,y0],nominal_pitch_error_per_leg=pitch_err,
            component_max_envelope=[4.5,3.,5.5],guide_margin_xy=[(box[2]-4.5)/2,(box[3]-3.)/2],
            round_leg_d_contact_if_nominal=p[3]-2*pitch_err,
            round_leg_d_contact_if_hole_086_extra_offset_002=.86-2*(pitch_err+.02),
            nominal_clearance_to_nano_projection=y0-1.5-sum(body['U1'][1::2])))
    # Check the same projection hazards that were triggered by unbounded tilt.
    # Maximum additional extent is defined at the edge of each part, not at the lead.
    nominal=fuse(pads,body)['candidate_max_width_projection_gaps']
    projection_budget=[.30+.2,.30+.30,.30+.50]
    projected=[u-v for u,v in zip(nominal,projection_budget)]
    check(min(projected)>.21,'neighbour clearance bound changed')
    return dict(
      pptc_projection_budget=dict(order=['F1-R3.2 including solder','F1-C3','F2-Nano'],
          max_fuse_edge_shift=.30,max_pad_solder_extension=.20,max_cap_edge_shift=.3,
          max_nano_tail_extension=.50,min_gaps=projected),
      scope='One sufficient set of hypothetical bounds, not a supplier specification or measurement.',
      terminal=dict(min_bore=hole,max_section_xy=[pin_x,pin_y],max_yaw_deg=.15,
          max_abs_pitch_delta=delta,max_extra_offset=extra,worst_radial_gap=hole/2-R,
          verification_extremes=len(corners)),
      four_holes=dict(min_pcb_hole=3.5,max_shaft=3.,max_axis_offset=.2,min_radial_gap=post_min),
      lid=dict(min_circular_opening=3.8,max_shaft=3.,max_axis_offset=.30,min_radial_gap=cover_min,
          max_relative_tab_shift=.30,max_combined_edge_loss=.30,min_tab_side_gap=tab_min),
      washer_j1=dict(max_od=6.5,max_shell_shift=.30,max_washer_shift=.20,min_gap=washer_min),
      input_capacitors=c)

def main():
    pads,holes,body=read_inputs()
    posts=read_posts(holes)
    from assembly import verify
    case,lid=assembled_meshes()
    result=rounded(dict(revision='W01 D',units='mm unless specified',
        scope='Analytic geometry and hypothetical perturbations only. No measured tolerances, probabilities or release decision.',
        inputs_sha256={rel:hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() for rel in PATHS},
        bounded_screening=bounded(pads,body),cable_paths=cable_paths(case+lid),
        assembly=verify(pads,holes,body,case,lid,triangle_hits_box),
        terminal=terminal(pads,holes,body),mounting=four_holes(holes,posts),pptc=fuse(pads,body)))
    out=HERE/'result.json'
    content=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if not out.exists() or out.read_text(encoding='utf-8')!=content:out.write_text(content,encoding='utf-8')
    print('PASS input correlation and analytic boundary checks. No assertion of physical fit.')
    print('3-pin scenarios',len(result['terminal']['hypotheses']),'M3 rectangle cases',len(result['mounting']['rigid_rectangular_hypotheses']),
          'PPTC projections',len(result['pptc']['hypotheses']))
    print('PASS Rev B mount regression, angular terminal bounds, 6 open + 6 intentionally blocked STL probes')
    extra=result['assembly']['connectors']
    print('PASS tilted pins, pilot depth, lid registration, LED, USB and saddle scans;',
          extra['passing'],'additional open +',extra['blocked'],'blocked STL probes')
    tilted=result['assembly']['tilted_pins']
    print('PASS D bore deviation from recommendation, D 1.45 low-bore regression, contact and blocked cases')
    print('D entry alignment at 1.5 degrees, worst model gap',tilted['models'][2]['signed_gaps']['1.5'],'mm')
    print('testing/mech/result.json')
if __name__=='__main__':main()
