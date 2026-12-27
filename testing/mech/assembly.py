"""Assembled Rev D geometry measured from the two STL triangle soups.

Units are mm and degrees. No CAD imports, external packages or hardware.
Nominal gauges and deliberately exaggerated cases are separate from process limits.
"""
import math
from itertools import product

TOL = 2e-5


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compare(actual, expected, label):
    require(len(actual) == len(expected) and all(abs(x-y)<TOL for x,y in zip(actual,expected)),
            (label,actual,expected))


def scan(triangles, axis, fixed, low=-200, high=200):
    """Intersect an axis line with actual facets, using barycentric coordinates.
    Fixed coordinates are in increasing axis order, omitting the scan axis.
    Split edges give repeated crossings, which are collapsed. Coplanar facets
    are excluded. Test lines run clear of all feature boundaries.
    """
    i, j = [n for n in range(3) if n != axis]
    u, v = fixed
    crosses = []
    for a,b,c in triangles:
        if not (min(a[i], b[i], c[i]) <= u <= max(a[i], b[i], c[i]) and
                min(a[j], b[j], c[j]) <= v <= max(a[j], b[j], c[j])):
            continue
        bi,bj = b[i]-a[i],b[j]-a[j]
        ci,cj = c[i]-a[i],c[j]-a[j]
        det = bi*cj-bj*ci
        if abs(det)<1e-10:
            continue
        s = ((u-a[i])*cj-(v-a[j])*ci)/det
        t = (bi*(v-a[j])-bj*(u-a[i]))/det
        if min(s,t,1-s-t) < -1e-8:
            continue
        x = a[axis]+s*(b[axis]-a[axis])+t*(c[axis]-a[axis])
        if low <= x <= high:
            crosses.append(x)
    result = []
    for value in sorted(crosses):
        if not result or abs(result[-1]-value)>TOL:
            result.append(value)
    return result


def ring(lid, center, radius):
    """Aperture through the entire lid, using the actual annular wall facets."""
    floor, top = 40., 42.4
    faces = [t for t in lid if all(abs(math.dist(v[:2],center)-radius)<TOL for v in t)]
    require(len(faces)==96, ('unexpected aperture wall', center))
    # Check both rim contours are the same 48-gon, not just sampled points.
    rim = {z:{p[:2] for tri in faces for p in tri if abs(p[2]-z)<TOL} for z in [floor,top]}
    require(rim[floor]==rim[top] and len(rim[top])==48, ('aperture rims',center))
    radii = []
    for tri in faces:
        edge = set(p[:2] for p in tri)
        require(len(edge)==2, 'aperture side is not vertical')
        a,b = edge
        dx,dy = b[0]-a[0],b[1]-a[1]
        length = math.hypot(dx,dy)
        near = abs(dx*(center[1]-a[1])-dy*(center[0]-a[0]))/length
        compare([near,length],[radius*math.cos(math.pi/48),2*radius*math.sin(math.pi/48)],'polygon facet')
        radii.append(near)
    require(not scan(lid,2,center),('blocked aperture',center))
    return min(radii),max(math.dist(center,p) for p in rim[top])


def rigid_array_check(p,stack,dp,yaw,e,bore):
    """The middle pin is registered at the entry face, not all three axes.
    Check the directional lower bound independently: rotate the four long
    edges of each pin in 3D and intersect each line with both PCB faces.
    """
    orientations=[(.52,1.02),(1.02,.52)]
    def bound(beta):
        a,b=map(math.radians,[yaw,beta])
        def radius(x,y):
            upright=math.hypot(x/2+p*math.sin(a),y/2+dp+p*(1-math.cos(a)))
            array=math.hypot(x/2,p+dp+y/2)
            return upright+array*(1/math.cos(b)-1)
        return bore/2-e-max(radius(*xy) for xy in orientations)-stack*math.tan(b)

    def direct(beta,azimuth,angle,pitch_delta,x,y):
        b,h,t=map(math.radians,[beta,azimuth,angle])
        nx,ny=math.cos(h),math.sin(h)
        sb,cb,st,ct=math.sin(b),math.cos(b),math.sin(t),math.cos(t)
        largest=0.
        for k,u,v in product([-1,0,1],[-x/2,x/2],[-y/2,y/2]):
            v+=k*(p+pitch_delta)
            # Project into the tilt direction and its perpendicular, then
            # rotate the pin edge's starting point and its depth vector.
            along=u*nx+v*ny
            across=v*nx-u*ny
            z0=-along*sb
            for z in (0.,stack):
                q=along*cb+(z-z0)/cb*sb
                xx,yy=q*nx-across*ny,q*ny+across*nx
                largest=max(largest,math.hypot(xx*ct-yy*st,xx*st+yy*ct-k*p))
        return bore/2-largest-e

    # At 4 degrees the previous fixed-axis estimate remained positive.
    # This witness is a physical corner in the rigid-pin model, not just
    # a negative conservative bound. Reverse tilt direction and yaw, too.
    witness=direct(4.,65.,-yaw,dp,.52,1.02)
    compare([witness,direct(4.,115.,yaw,dp,.52,1.02)],[-.00688967444]*2,
            'oblique rigid terminal interference')
    compare([bound(a) for a in (1.5,2.5,3.7,4.)],
            [.07240404,.04116629,.00145102,-.00886251],'rigid-array gap bound')
    require(0>witness>bound(4.) and bound(3.7)>0,'tilt witness signs')
    for beta in [0.,1.5,2.5,3.7,4.,5.]:
        low=bound(beta)
        for phi,theta,delta,(x,y) in product(range(360),[-yaw,yaw],[-dp,dp],orientations):
            require(direct(beta,phi,theta,delta,x,y)>=low-1e-12,
                    ('invalid rigid-array bound',beta,phi,theta,delta,x,y))


def terminal_tilt(pads,body):
    """Rigid 3-pin terminal. Pitch along local Y, yaw around Z, lean around local Y.
    A horizontal slice of a tilted pin grows in local X by sec(beta).
    """
    p = pads['J1','2'][1]-pads['J1','1'][1]
    stack = 1.6
    dp, yaw, e, bore = .01,.15,.02,1.45
    t = math.radians(yaw)
    models = []
    bores=[1.45,1.28,1.50,1.30]
    for actual_bore,(x,y),ref in product(bores,[(.52,1.02),(1.02,.52)],['entry','midplane']):
        zref = 0 if ref=='entry' else stack/2
        extent = stack-zref

        def gap(beta):
            b = math.radians(beta)
            along = x/(2*math.cos(b))+p*math.sin(t)+extent*math.tan(b)
            across = y/2+dp+p*(1-math.cos(t))
            return actual_bore/2-e-math.hypot(along,across)

        def explicit(beta):
            # Independent transform of all 24 corners, measured in the PCB frame.
            b=math.radians(beta)
            radii=[]
            for k,u,v,z in product([-1,0,1],[-x/2,x/2],[-y/2,y/2],[0.,stack]):
                X=u/math.cos(b)+(z-zref)*math.tan(b)
                Y=k*(p+dp)+v
                Xp=X*math.cos(t)-Y*math.sin(t)
                Yp=X*math.sin(t)+Y*math.cos(t)-k*p
                radii.append(math.hypot(Xp,Yp))
            return actual_bore/2-max(radii)-e

        lo,hi = 0.,30.
        for _ in range(54):
            mid=(lo+hi)/2
            if gap(mid)>0:
                lo=mid
            else:
                hi=mid
        values=[0.,1.,1.5,2.5,4.,4.5,5.,hi-.01,hi,hi+.01]
        compare([gap(a) for a in values],[explicit(a) for a in values],'tilted-pin corner check')
        require(gap(hi-.01)>0 and abs(gap(hi))<1e-9 and gap(hi+.01)<0,'contact signs')
        models.append(dict(finished_bore=actual_bore,section_xy=[x,y],alignment=ref,first_contact_deg=hi,
                           at_contact_minus_zero_plus_001_deg=[gap(a) for a in values[-3:]],
                           signed_gaps={str(a):gap(a) for a in values[:-3]}))
    now=models[:4]
    before=models[4:8]
    require(before[2]['signed_gaps']['1.5']<0<before[3]['signed_gaps']['1.5'],
            'missing previous tilt interference witness')
    require(min(m['signed_gaps']['2.5'] for m in now)>.052,'old worst case still blocked')
    require(now[2]['signed_gaps']['4.0']>0>now[2]['signed_gaps']['5.0'],'new failure witness')
    # Preserve the archived scenario where EACH pin centre at entry is
    # registered. A rigid terminal with only its middle pin registered needs
    # the additional pitch term tested separately below and in fit.html.
    r0=min(m['signed_gaps']['0.0'] for m in now)
    def allowance(angle):
        alpha=math.radians(angle)
        return r0-math.hypot(.52,1.02)/2*(1/math.cos(alpha)-1)-stack*math.tan(alpha)
    bounds={str(a):allowance(a) for a in [1.,1.5,2.5,4.,4.5,5.]}
    require(bounds['4.0']>0>bounds['4.5'],'tilt estimate')
    rigid_array_check(p,stack,dp,yaw,e,bore)
    require(bounds['4.0']>.00286,'fixed-axis positive control')
    # Model-only extreme: use the largest pitch, offset and yaw errors in the
    # original planar table simultaneously with the larger assumed pin cross section.
    # Do not attribute their values to the supplier.
    stress=[]
    for actual_bore,beta in product([1.45,1.50],[0.,1.5,2.5]):
        x,y=1.02,.52
        b=math.radians(beta)
        a=math.radians(1.)
        largest=0.
        for k,u,v,z in product([-1,0,1],[-x/2,x/2],[-y/2,y/2],[0.,stack]):
            X=u/math.cos(b)+z*math.tan(b)
            Y=k*(p+.04)+v
            largest=max(largest,math.hypot(X*math.cos(a)-Y*math.sin(a),
                                          X*math.sin(a)+Y*math.cos(a)-k*p))
        stress.append(dict(bore=actual_bore,tilt_deg=beta,gap=actual_bore/2-largest-.06))
    require(stress[0]['gap']<0<stress[3]['gap'] and stress[4]['gap']<0,'missed combined failure')
    unknown=[]
    for k,cap in [('J1','C3'),('J2','C4')]:
        x,y,w,h=body[k]
        pin=pads[k,'2'][0]
        depth=8.15
        limits=[depth-(x+w-pin),pin-x]
        compare(limits,[3.05,4.5],'terminal body registration')
        require(body[cap][1] < pads[k,'2'][1] < body[cap][1]+body[cap][3], 'terminal pair Y alignment')
        cap_edge=body[cap][0]+body[cap][2]
        min_back=pin-depth-cap_edge
        require(min_back>0,'depth-only counterexample reached capacitor')
        unknown.append(dict(ref=k,depth_assumption=depth,back_edge_to_axis_for_guide=limits,
                            rear_gap_to_cap_if_pin_at_front=min_back))
    return dict(model='Cylindrical straight bore. Rigid rectangular pins lean about local pitch axis. '
                      'Entry or midplane registered. +0.01 pitch error and worst radial residual.',
                thickness=stack,finished_min_bore=bore,yaw_deg=yaw,abs_pitch_delta=dp,
                extra_radial_offset=e,models=now,complete_tilt_matrix=models,
                unknown_direction_lower_bounds=bounds,full_thickness_lean_1deg_lower_bound=bounds['1.0'],
                combined_counterexample=dict(section_xy=[1.02,.52],pitch_delta=.04,yaw=1.,
                     extra_radial_offset=.06,registration='entry',cases=stress),
                terminal_depth_registration=unknown)


def wall_features(mesh):
    records = []
    for key,xc,yrange,bottom,top,tab_x in [
        ('USB',-4.5,[16.,44.],11.,38.,[-5.4,-3.6]),
        ('J1',94.5,[6.5,27.5],10.,26.,[93.6,95.4]),
        ('J2',94.5,[31.5,52.5],10.,26.,[93.6,95.4])]:
        a,b = yrange
        c=(a+b)/2
        z=scan(mesh,2,[xc,c+.13])
        compare(z,[0.,bottom,top,42.4],key+' sill and tongue')
        y=scan(mesh,1,[xc,(bottom+top)/2],a-1,b+1)
        compare(y,yrange,key+' width')
        y_tab=scan(mesh,1,[xc,(top+40)/2],a-1,b+1)
        compare(y_tab,[a,a+.9,b-.9,b],key+' tab registration')
        x_tab=scan(mesh,0,[c+.13,(top+40)/2],tab_x[0]-1,tab_x[1]+1)
        compare(x_tab,tab_x,key+' tab thickness')
        records.append(dict(ref=key,y_edges=y,z_clearance=z[1:3],tongue_x=x_tab,
                            tongue_y=y_tab[1:3],tongue_side_gaps=[y_tab[1]-y_tab[0],y_tab[-1]-y_tab[-2]]))
    return records


def fastening(case,lid,holes,windows):
    screws=[]
    lid_axes=list(product([10.,80.],[-6.,66.]))
    rad=[]
    for group, positions, z, thickness in [('pcb',[h[:2] for h in holes],10.4,2.1),
                                          ('lid',lid_axes,40.,2.4)]:
        for x,y in positions:
            cuts=scan(case,2,(x+.13,y+.07))
            compare(cuts,[0.,2.4],'blind bore bottom')
            ring_z=scan(case,2,(x+2.3,y+.07))
            compare(ring_z,[0.,z],'boss surface')
            diam=[]
            for h,r in [(z-.37,1.25),(z-.175,1.425)]:
                section=scan(case,0,(y,h),x-2,x+2)
                compare(section,[x-r,x+r],'pilot bore and lead-in')
                diam.append(section[-1]-section[0])
            if group=='lid':
                edge,outer=ring(lid,(x,y),2.)
                rad.append(edge)
                plate=scan(lid,2,(x+2.3,y+.07))
                compare(plate,[40.,42.4],'lid plane')
            depth=ring_z[-1]-cuts[-1]
            inserted=8-thickness
            screws.append(dict(group=group,xy=[x,y],pilot_diameters_neck_and_midbevel=diam,
                               blind_depth=depth,nominal_screw_insert=inserted,
                               max_engaged_before_thread_runout=inserted-.35,
                               room_to_bottom=depth-inserted))
    # Lid rigid-body displacement is affine on the plane. Extrapolate the two
    # same-Y screw lines to cover every tongue corner. No small-angle assumption.
    extension=max(abs(x-45.)/35 for w in windows for x in w['tongue_x'])
    require(all(-6<=y<=66 for w in windows for y in w['tongue_y']),'invalid extrapolation')
    compare([extension],[1.44],'lid corner ratio')
    gap=min(g for w in windows for g in w['tongue_side_gaps'])
    # The 48-gon fits inside a radius-2 circle: any successful fit bounds screw
    # centre offset by 0.50, even though 0.4957 guarantees fit in all directions.
    shaft=1.5
    cases=[]
    for displacement,loss in [(.5,0.),(.3,.3)]:
        bound=gap-extension*displacement-loss
        require(bound>0,'lid tongue clearance')
        cases.append(dict(max_offset_at_each_screw=displacement,combined_edge_loss=loss,
                          minimum_tab_gap_bound=bound))
    head_margin=2.85-2.-.5
    require(head_margin>0 and 2.3-2.-.35<0,'head bearing witness')
    return dict(screws=screws,assumed_M3x8_under_head=8,model_thread_pitch=.5,
                thread_engagement_not_tested=True,nominal_lid_inscribed_radius=min(rad),
                lid_screw_guaranteed_clear_offset_below=min(rad)-shaft,
                nominal_head_od=5.7,worst_head_radial_overlap_at_offset_05=head_margin,
                head_counterexample=dict(od=4.6,offset=.35,shaft_gap=min(rad)-shaft-.35,
                                         minimum_radial_overlap=2.3-2.-.35),
                pcb_wrong_length_cases=[dict(length=L,washer=w,nominal_bottom_gap=8-(L-1.6-w))
                                        for L,w in [(8,.5),(10,.5),(10.,0),(12.,.5)]],
                tongue_rigid_motion=dict(extrapolation=extension,cases=cases))


def sight(lid,pads):
    positions=[]
    for ref in ('D1','D2','D3'):
        p,q=pads[ref,'1'],pads[ref,'2']
        xy=[(p[k]+q[k])/2 for k in (0,1)]
        a,r=ring(lid,xy,4.5)
        positions.append(dict(ref=ref,centre_xy=xy,outer_radius=r,inscribed_radius=a))
    min_r=min(p['inscribed_radius'] for p in positions)
    require(4.49036<=min_r<4.49037,'recheck the fit calculator aperture bound')
    require(min_r-2.5-1.99>0>min_r-2.5-1.995 and 4.5-2.5-1.995>0,
            'LED near-edge visibility counterexample')
    # All three centres lie inside both screw rectangles. For a rigid 2D body
    # displacement of any such point is a convex combination of screw offsets.
    require(all(10<=s['centre_xy'][0]<=80 and 5<=s['centre_xy'][1]<=55 for s in positions),
            'LED outside common screw rectangle')
    offset=.5+.3
    projections=[]
    for tip in [10.,22.,23.,24.]:
        distance=42.4-12.-tip
        z_gap=40.-12.-tip
        def half(radius,shift):
            return math.degrees(math.atan2(min_r-shift-radius,distance))
        projections.append(dict(tip_above_pcb=tip,gap_to_cover=z_gap,
            centred_tip_cone_deg=half(0,0),offset_tip_cone_deg=half(0,offset),
            offset_full_d5_disk_deg=half(2.5,offset)))
    require(min_r-offset-2.5>1.18,'vertical sight clearance')
    return dict(holes=positions,combined_rigid_pose_bound=offset,disk_diameter=5.,
                vertical_full_disk_margin=min_r-offset-2.5,geometric_half_angles=projections,
                scope='A flat top-plane disk and point source only, excluding LED lean, glare and luminous intensity.')


def paths(mesh,pads,body,windows,hits):
    probes=[]
    # Each probe starts in known free space and spans the complete travel or
    # through-channel. Include negative checks of the same faces, not only corners.
    def gauge(name,lo,hi,expected):
        count=sum(hits(t,lo,hi) for t in mesh)
        require((count==0)==expected,(name,count))
        probes.append(dict(name=name,low=lo,high=hi,expected_clear=expected,triangle_hits=count))
    nx,ny,nw,nh=body['U1']
    centre=ny+nh/2
    compare([nx,centre,nw,nh],[.7,30.,44.3,19.1],'Nano model changed')
    for name,yl,yh,zl,zh,ok in [('opening',16.1,43.9,11.1,37.9,True),
                               ('high edge',16.1,43.9,11.1,38.1,False),
                               ('wide',15.9,44.1,11.1,37.9,False),
                               ('low edge',16.1,43.9,10.9,37.9,False)]:
        gauge('USB '+name,(-8.,yl,zl),(-.6,yh,zh),ok)
    # Overmold lower shoulder below the metal receptacle. The second
    # overtravel example models a different socket recess and overmold reach.
    usb=[]
    for end in [-.6,1.0]:
        lo,hi=[-10.,centre-9,20.7],[end,centre+9,23.5]
        gauge('USB shoulder to x='+str(end),lo,hi,True)
        nz=[22.,23.6]
        overlap=min(hi[2],nz[1])-max(lo[2],nz[0])
        require(overlap>0,'USB height hypothesis')
        usb.append(dict(end_x=end,wall_clear=True,nano_signed_x_gap=nx-end,
                        height_overlap=overlap,nano_interference=end>nx))
    saddles=[]
    for ref,c in [('J1',17.08),('J2',42.08)]:
        w=next(a for a in windows if a['ref']==ref)
        top=w['z_clearance'][1]
        # Outside the channel, through its centre, and at each roof shoulder.
        deck=scan(mesh,2,(101.4,c+.17))
        compare(deck,[0.,13.6],'saddle top')
        y=scan(mesh,1,(101.4,12.),c-9,c+9)
        compare(y,[c-8.5,c+8.5],'saddle width')
        x=scan(mesh,0,(c+.17,8.3),100.,108.)
        compare(x,[103.2,107.6],'tie width')
        for dx in [0.,-1.67,1.67]:
            cuts=scan(mesh,2,(105.4+dx,c+.17))
            compare(cuts,[0.,6.4,11.6-abs(dx),13.6],'tie roof profile')
        for suffix,z1,z2,clear in [('straight clearance',13.7,25.9,True),
                                   ('low lead',13.55,15.55,False),('high lead',24.05,26.05,False)]:
            gauge(ref+' '+suffix,(87.3,c-6.2,z1),(112,c+6.2,z2),clear)
        for k in [1,2,3]:
            yy=pads[ref,str(k)][1]
            gauge(ref+' wire '+str(k),(87.3,yy-1,14.95),(112.,yy+1,16.95),True)
        for half,contact in [(1.25,False),(1.76,True)]:
            gauge(ref+' roof '+str(half),(105.4-half,c-9.1,9.),
                  (105.4+half,c+9.1,10.2),not contact)
        centers=[pads[ref,str(k)][1] for k in [1,2,3]]
        width=min(min(centers)-y[0],y[-1]-max(centers))-1.
        compare([width,(y[0]+y[-1])/2],[2.42,centers[1]],'straight wire over deck')
        # Recover both tangent curves from actual STL vertices. A 7.5 degree
        # segment has a maximum radial approximation error of 0.00514 mm.
        curves=[]
        for origin,angles in [(107.6,range(13)),(99.6+2.4*(math.sqrt(2)-1),range(12,19))]:
            rim=[]
            for k in angles:
                theta=math.radians(k*7.5)
                a=origin+2.4*math.cos(theta)
                b=11.2+2.4*math.sin(theta)
                for yc in y:
                    require(any(math.dist((a,yc,b),v)<TOL for tri in mesh for v in tri),
                            ('saddle edge fillet missing',ref,k,yc))
                rim.append([a,b])
            curves.append(dict(center=[origin,11.2],radius=2.4,segments=len(rim)-1,
                               max_chord_sag=2.4*(1-math.cos(math.radians(3.75)))))
        saddles.append(dict(ref=ref,saddle_y=y,top_z=deck[-1],tie_slot_x=x,
                            tangent_curves=curves,tie_rect_z=[6.4,9.4],
                            wire_centers_y=centers,signed_lateral_change=[0.,0.,0.],
                            rev_c_parallel_route_edge_gap=.84,
                            straight_clear_height=top-deck[-1],round_wire_od=2.,
                            straight_center_z_open_interval=[deck[-1]+1,top-1],
                            outer_wire_edge_to_saddle_edge=width,
                            cable_floor_clearance_at_z_15_95=15.95-deck[-1]-1.))
    require(sum(probe['expected_clear'] for probe in probes)==13 and len(probes)==22,'incomplete window checks')
    return dict(wall_probes=probes,usb_hypothetical_shoulder=usb,
                saddle_routes=saddles,passing=sum(r['expected_clear'] for r in probes),
                blocked=sum(not r['expected_clear'] for r in probes))


def verify(pads,holes,body,case,lid,hits):
    mesh=case+lid
    windows=wall_features(mesh)
    return dict(measured_openings=windows,tilted_pins=terminal_tilt(pads,body),
                fastening=fastening(case,lid,holes,windows),led=sight(lid,pads),
                connectors=paths(mesh,pads,body,windows,hits))
