"""Independent read-back of the actual ZIP. Only for the primitive subset in Rev D."""
from pathlib import Path
import math, json, csv, itertools, zipfile, collections, sys, hashlib

D=Path(__file__).resolve().parent
# This contract is intentionally independent of design.py and pins.csv. A
# consistent but wrong edit in every exported file must still be rejected.
VALUES = {
    'U1':'Nano Classic 5V', 'J1':'INPUT A', 'J2':'INPUT B',
    'D1':'GREEN', 'D2':'BLUE', 'D3':'AMBER',
    'R1':'1k', 'R2':'1k', 'R3':'1k', 'R4':'4.7k', 'R5':'22k',
    'R6':'4.7k', 'R7':'22k', 'C1':'4.7u', 'C2':'4.7u', 'C3':'100n',
    'C4':'100n', 'F1':'PPTC 50mA', 'F2':'PPTC 50mA',
}
# Library package, pin count, pitch, outer diameter, finished hole (mm).
FOOTPRINTS = {
    'U':('NANO-2X15-P2.54-W15.24',30,2.54,1.80,1.05),
    'J':('TERM-3P-P5.08-R',3,5.08,3.00,1.50),
    'D':('LED-D5-P2.54-A1',2,2.54,1.80,1.00),
    'R':('AXIAL-P10.16',2,10.16,1.80,.90),
    'C':('MLCC-P2.54',2,2.54,1.75,.90),
    'F':('PPTC-RADIAL-P5.08',2,5.08,1.75,.90),
}
EXPECTED = {
    'READY':'U1.7 R1.1','SAMPLE':'U1.6 R2.1','RANGE':'U1.5 R3.1',
    'LED1':'R1.2 D1.1','LED2':'R2.2 D2.1','LED3':'R3.2 D3.1',
    'V5':'U1.27 F1.1 F2.1','VA':'F1.2 J1.2 C3.1','VB':'F2.2 J2.2 C4.1',
    'GND':'U1.4 U1.29 J1.1 J2.1 D1.2 D2.2 D3.2 R5.2 R7.2 C1.2 C2.2 C3.2 C4.2',
    'IN_A':'J1.3 R4.2','IN_B':'J2.3 R6.2',
    'ADC_A':'R4.1 R5.1 C1.1 U1.19','ADC_B':'R6.1 R7.1 C2.1 U1.20',
}
REQUIRED = {f'{ref}.{i}': '' for ref in VALUES for i in range(1, FOOTPRINTS[ref[0]][1]+1)}
REQUIRED.update({p: net for net, pins in EXPECTED.items() for p in pins.split()})
# Independent of the drawing generator, including every unused Nano pin.
PIN_NAMES = {
    'U': 'TX RX RST GND D2 D3 D4 D5 D6 D7 D8 D9 D10 D11 D12 D13 3V3 AREF A0 A1 A2 A3 A4 A5 A6 A7 5V RST GND VIN',
    'J': '- + SIG', 'D': 'A K', 'R': '1 2', 'F': '1 2', 'C': '1 2',
}
FUNCTIONS = {f'{ref}.{n}': label for ref in VALUES
             for n, label in enumerate(PIN_NAMES[ref[0]].split(), 1)}
RULES_MM = dict(trackWidth=.30, track2Track=.25, pad2Pad=.25,
                track2Pad=.25, hole2Hole=.40, holeSize=.40)
# Fixed board markings are strokes. Lock their reviewed geometry, not object IDs.
SILK_SHA = 'ced1f69d90a66857efc7749cddf015b0de102ad6a7c185cd7f1f2b4bc683024b'


class Violation(ValueError):
    """The category is checked by the in-memory fault-injection tests."""
    def __init__(self, code, detail):
        self.code = code
        super().__init__(f'{code}: {detail}')


def need(test, code, detail):
    if not test:
        raise Violation(code, detail)


def readpins():
    with (D/'pins.csv').open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


P=lambda a,b:(float(a),float(b))
def xy(s):
    values = list(map(float,s.replace(',',' ').split()))
    need(len(values) >= 4 and len(values) % 2 == 0 and all(map(math.isfinite, values)),
         'PATH', s)
    return list(zip(values[::2], values[1::2]))
def mm(x):return round(float(x)*.254,5)
def loc(x,y):return mm(float(x)-400),mm(float(y)-300)
def readzip(source=None):
    with zipfile.ZipFile(source or D/'W01_LCEDA_Std.zip') as z:
        need(sorted(z.namelist()) == ['PCB_W01.json', 'SCH_W01.json'],
             'ZIP_MEMBERS', z.namelist())
        docs=[]
        for name,doc in [('SCH_W01.json','1'),('PCB_W01.json','3')]:
            data=z.read(name)
            entry=json.loads(data)
            need(entry['head']['docType']==doc, 'DOC_TYPE', name)
            if doc=='3':
                rules=entry.get('DRCRULE',{})
                need({k:mm(v) for k,v in rules.items()} == RULES_MM, 'RULES', rules)
                layers=[tuple(s.split('~')[:2]) for s in entry['layers']]
                need(layers == list(zip(map(str,range(1,13)),
                     'TopLayer BottomLayer TopSilkLayer BottomSilkLayer TopPasterLayer BottomPasterLayer TopSolderLayer BottomSolderLayer Ratlines BoardOutline Multi-Layer Document'.split())),
                     'LAYER_MAP', layers)
            need(data==(D/'eda'/name).read_bytes(), 'ZIP_SOURCE', name)
            docs.append(entry['shape'])
        return docs
def split(shape):
    return [part.split('~') for part in shape.split('#@$')]
def reference(group,kind):
    idx={'T':12,'TEXT':10}[kind]
    names=[e[idx] for e in group if e[:2]==[kind,'P']]
    assert len(names)==1,names
    return names[0]


def component(group, kind, packages):
    """Read both library attributes and text fields, including fixed SCH legends."""
    ref = reference(group, kind)
    need(ref in VALUES and ref not in packages, 'COMPONENT', f'{kind} {ref}')
    expected = VALUES[ref]
    header = group[0]
    kv = header[3].split(chr(96))
    if kv[-1] == '':
        kv.pop()
    need(len(kv) % 2 == 0 and len(set(kv[::2])) * 2 == len(kv), 'ATTRIBUTES', ref)
    fields = dict(zip(kv[::2], kv[1::2]))
    package = fields.get('package')
    need(package == FOOTPRINTS[ref[0]][0], 'PACKAGE', f'{kind} {ref} {package}')
    index = 12 if kind == 'T' else 10
    names = [e[index] for e in group if e[:2] == [kind,'N']]
    need(fields.get('name') == expected and names == [expected],
         'VALUE', f'{kind} {ref}: name={fields.get("name")} N={names} expected={expected}')
    if kind == 'T':
        need(fields.get('pre') == ref, 'REFERENCE', ref)
        need(fields.get('Value') == expected and fields.get('nameAlias') == 'Value',
             'VALUE', f'SCH {ref} Value={fields.get("Value")}')
        visible = [e[12] for e in group if e[:2] == ['T','L'] and e[13] == '1']
        need(sorted(visible) == sorted((ref, expected)), 'LEGEND', f'{ref} {visible}')
    packages[ref] = (header[6], package, expected)
    return ref


def check_components(packages, where):
    mismatch = set(VALUES) ^ set(packages)
    need(not mismatch, 'COMPONENT', f'{where}: {sorted(mismatch)}')
    ids = [row[0] for row in packages.values()]
    need(all(ids) and len(set(ids)) == len(ids), 'IDENTIFIER', where)


def check_nets(nets, where):
    diff = sorted(k for k in set(nets) | set(REQUIRED) if nets.get(k) != REQUIRED.get(k))
    need(not diff, 'NET', f'{where}: {diff}')


def dist(a,b,c):
    # point C to segment AB
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((c[0]-a[0])*dx+(c[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
    return math.hypot(a[0]+dx*t-c[0],a[1]+dy*t-c[1])
def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
def gap(a,b,c,d):
    if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0:return 0.
    return min(dist(a,b,c),dist(a,b,d),dist(c,d,a),dist(c,d,b))
class Union:
    def __init__(self):self.roots={}
    def root(self,x):
        while x!=self.roots.setdefault(x,x):x=self.roots[x]
        return x
    def join(self,x,y):self.roots[self.root(x)]=self.root(y)
def schematic(shapes, functions=None):
    if functions is None:
        functions = {}
    conn=Union(); pads={};ncs=set();labels={};packages={};links=[];junctions=set()
    for sh in shapes:
        g=split(sh);e=g[0];t=e[0]
        if t=='LIB':
            r=component(g,'T',packages)
            for seg in sh.split('#@$')[1:]:
                if seg.startswith('P~'):
                    h,dot,path,name,num,*_=seg.split('^^')
                    a=h.split('~');p=P(*dot.split('~'))
                    assert p==P(*a[4:6]) and a[3]==num.split('~')[4]
                    assert p==P(*path.split()[1:3])
                    assert p not in pads
                    key=r+'.'+a[3]
                    need(key not in functions, 'DUPLICATE_PIN', key)
                    pads[p]=key
                    functions[key]=name.split('~')[4]
                    need(functions[key] == FUNCTIONS.get(key), 'PIN_NAME', (key,functions[key]))
        elif t=='W':
            a,b=xy(e[1])
            need(a!=b and (a,b) not in links and (b,a) not in links,'SCH_SEGMENT',(a,b))
            conn.join(a,b);links.append((a,b))
        elif t in ('O','J'):
            at=P(*e[1:3])
            used=ncs if t=='O' else junctions
            need(at not in used, 'NC' if t=='O' else 'JUNCTION', at)
            used.add(at)
        elif t=='N':
            at=P(*e[1:3])
            need(at not in labels and e[5] in EXPECTED, 'LABEL', (at,e[5]))
            labels[at]=e[5]
        else:assert t in ('T','J','PL')
    check_components(packages, 'SCH')
    need(ncs == {p for p,k in pads.items() if not REQUIRED.get(k)} and
         not ncs.intersection(conn.roots), 'NC', 'missing or misplaced NC marker')
    need(set(labels)<=conn.roots.keys(), 'SCH_OPEN', 'label off wire')
    # Reject undetected intersections, dangling endpoints and unlabeled components.
    for (a,b),(c,d) in itertools.combinations(links,2):
        need(gap(a,b,c,d)>0 or {a,b}&{c,d}, 'SCH_CROSS', (a,b,c,d))
        for p in (c,d):
            need(p in (a,b) or dist(a,b,p)>0, 'SCH_CROSS', p)
        for p in (a,b):
            need(p in (c,d) or dist(c,d,p)>0, 'SCH_CROSS', p)
    for a,b in links:
        need(all(p in (a,b) or dist(a,b,p)>0 for p in pads),'SCH_CROSS',(a,b))
    ends=collections.Counter(p for pair in links for p in pair)
    need(all(n>1 or p in labels or p in pads for p,n in ends.items()), 'SCH_OPEN', 'dangling wire')
    names=collections.defaultdict(set)
    for p,n in labels.items():names[conn.root(p)].add(n)
    for p in ends:
        group=names[conn.root(p)]
        need(bool(group), 'SCH_OPEN', f'unlabeled wire at {p}')
        need(len(group)==1, 'SCH_SHORT', f'{p}: {sorted(group)}')
    need(junctions=={p for p,n in ends.items() if n>2}, 'JUNCTION', junctions)
    terminals={conn.root(p) for p in pads if p in ends}
    need(all(conn.root(p) in terminals for p in ends), 'SCH_ORPHAN', 'wire group without a pin')
    need(all(p in ends or p in ncs for p in pads), 'SCH_OPEN', 'pin off wire')
    nets={key:('' if p in ncs else next(iter(names[conn.root(p)]))) for p,key in pads.items()}
    check_nets(nets, 'SCH')
    return nets, packages


def trace_graph(copper):
    """Rev D is routed to exact vertices. Only plated pads can join layers.

    Test centerlines independently of overlap of the outer copper shapes.
    A copper sliver, duplicate segment or dangling branch must not pass.
    """
    graph=Union()
    degree=collections.Counter()
    segments=set()
    pads={}
    for a,b,_,layer,net,ref in copper:
        if ref:
            pads[net,a]=ref
            graph.join((net,'1',a),(net,'2',a))
            continue
        edge=(layer,net,min(a,b),max(a,b))
        need(a!=b and edge not in segments,'SEGMENT',edge)
        segments.add(edge)
        u,v=(net,layer,a),(net,layer,b)
        graph.join(u,v)
        degree.update([u,v])
    for (net,layer,pt),count in degree.items():
        need(count>1 or (net,pt) in pads,'STUB',(net,layer,pt))
    roots=collections.defaultdict(set)
    for k in list(graph.roots):
        roots[k[0]].add(graph.root(k))
    for net,groups in roots.items():
        need(len(groups)==1,'CENTERLINE',net)
    return len(segments)


def board(shapes, geometry=None, stats=None):
    if geometry is None:
        geometry = {}
    copper=[];nets={};packages={};holes=[];drills=[];edges=[];pc={};silk=[];ink=[]
    for sh in shapes:
        group=split(sh)
        r=None
        if group[0][0]=='LIB':
            r=component(group,'TEXT',packages)
            group.pop(0)
        for s in group:
            t=s[0]
            if t=='HOLE':holes.append((*loc(*s[1:3]),mm(s[3])))
            elif t=='TRACK':
                path=[loc(*p) for p in xy(s[4])]
                if s[2]=='3':ink.append(tuple(s[:5]))
                if s[2] in ('1','2'):
                    width=.64 if s[3] in ('GND','V5','VA','VB') else .38
                    need(mm(s[1])==width,'TRACE_WIDTH',(s[3],mm(s[1]),width))
                for a,b in zip(path,path[1:]):
                    if s[2]=='10':edges.append((a,b))
                    elif s[2]=='3':silk.append((a,b,mm(s[1])/2))
                    else:
                        assert s[2] in ('1','2') and mm(s[1])>=.3 and s[3]
                        need(s[3] in EXPECTED, 'NET', f'unknown trace net {s[3]}')
                        x,y=abs(a[0]-b[0]),abs(a[1]-b[1])
                        assert x==0 or y==0 or abs(x-y)<.0001,(a,b)
                        copper.append((a,b,mm(s[1])/2,s[2],s[3],''))
            elif t=='PAD':
                need(r is not None, 'COMPONENT', 'orphan pad')
                need(s[1]=='ELLIPSE' and s[4]==s[5] and s[6]=='11' and s[15]=='Y'
                     and s[13]=='0' and not s[14],'PAD_TYPE',(r,s[8]))
                p=loc(*s[2:4]);key=r+'.'+s[8]
                need(key not in nets, 'DUPLICATE_PIN', key)
                outer,hole=mm(s[4]),mm(2*float(s[9]))
                need((outer,hole)==FOOTPRINTS[r[0]][3:], 'PAD_SIZE', f'{key}: {outer}, {hole}')
                geometry[key]=(*p,outer,hole)
                nets[key]=s[7];pc[key]=p
                copper.append((p,p,mm(s[4])/2,'11',s[7] or key,key))
                drills.append((p,mm(s[9]),key))
                assert mm(s[4])/2-mm(s[9])>=.30
            elif t=='TEXT' and s[11]:
                for seg in s[11].split('M ')[1:]:
                    path=[loc(*p) for p in xy(seg.replace(' L ',' '))]
                    silk.extend((a,b,mm(s[4])/2) for a,b in zip(path,path[1:]))
            elif t=='CIRCLE':
                ink.append(tuple(s[:6]))
                x,y=loc(*s[1:3]);rad=mm(s[3]);w=mm(s[4])/2
                ring=[(x+rad*math.cos(k*math.pi/40),y+rad*math.sin(k*math.pi/40)) for k in range(81)]
                silk.extend((a,b,w) for a,b in zip(ring,ring[1:]))
            else:assert t=='TEXT'
    check_components(packages, 'PCB')
    check_nets(nets, 'PCB')
    for r in packages:
        pitch=FOOTPRINTS[r[0]][2]
        measured=math.dist(pc[r+'.1'],pc[r+'.2'])
        need(math.isclose(pitch, measured, abs_tol=.00001), 'PITCH', f'{r}: {measured}')
    assert edges==[((0,0),(90,0)),((90,0),(90,60)),((90,60),(0,60)),((0,60),(0,0))]
    need(len(holes)==4 and set(holes)=={(x,y,1.8) for x in [5,85] for y in [5,55]}, 'MOUNT', holes)
    for i,x in enumerate([22,40,58],1):
        assert pc['D%d.1'%i]==(x+1.27,10) and pc['D%d.2'%i]==(x-1.27,10)
    for j,y in enumerate([12,37],1):
        for k in range(3):assert pc['J%d.%d'%(j,k+1)]==(82,round(y+5.08*k,2))
    for k in range(15):
        assert pc['U1.'+str(15-k)]==(round(5.08+2.54*k,2),22.38)
        assert pc['U1.'+str(16+k)]==(round(5.08+2.54*k,2),37.62)
    min_gap=min_silk=min_wall=min_axis=math.inf;joined=Union()
    for i,(a,b,w,l,n,ref) in enumerate(copper):
        for p in (a,b):
            x,y=p;min_wall=min(min_wall,x-w,y-w,90-x-w,60-y-w)
        for x,y,_ in holes:min_axis=min(min_axis,dist(a,b,(x,y))-w)
        if ref:
            for c,d,v in silk:
                space=dist(c,d,a)-w-v
                min_silk=min(min_silk,space)
                if space<.15-1e-5: raise Violation('SILK', (ref,round(space,3),c,d))
        for j,(c,d,v,m,q,ref2) in enumerate(copper[:i]):
            if m!=l and '11' not in [l,m]:continue
            space=gap(a,b,c,d)-w-v
            if n==q:
                if space<=0:joined.join(i,j)
            else:
                min_gap=min(space,min_gap)
                if space <= 0:
                    raise Violation('SHORT', (n,q,a,b,c,d))
                if space<.25-1e-5:
                    raise Violation('CLEARANCE', (n,q,round(space,3),a,b,c,d))
    assert min_gap>=.25-1e-5 and min_wall>=.5 and min_axis>=4 and min_silk>=.15-1e-5
    for (p,r,_),(q,v,_) in itertools.combinations(drills,2):assert math.dist(p,q)-r-v>=.4
    paths=collections.defaultdict(set)
    for i,(_,_,_,_,net,_) in enumerate(copper):paths[net].add(joined.root(i))
    for net, roots in paths.items():
        need(len(roots)==1, 'OPEN', f'{net}: {len(roots)} disconnected copper groups')
    segments=trace_graph(copper)
    checksum=hashlib.sha256(json.dumps(sorted(ink),separators=(',',':')).encode('ascii')).hexdigest()
    need(checksum==SILK_SHA,'SILK_CONTENT','fixed Rev D stroke geometry changed')
    if stats is not None:
        stats.update(trace_segments=segments, silk_primitives=len(ink), silk_sha256=checksum)
    assert all(n in nets.values() or n in nets for n in paths)
    return nets,packages,dict(copper_mm=min_gap,edge_mm=min_wall,mount_axis_mm=min_axis,silk_pad_mm=min_silk)

def validate(sch, pcb, rows):
    """Pure check used by normal read-back and in-memory negative cases."""
    if not __debug__:
        raise RuntimeError('Run without -O or PYTHONOPTIMIZE.')
    functions, geometry = {}, {}
    a, pack_a = schematic(sch, functions)
    stats={}
    b, pack_b, mins = board(pcb, geometry, stats)
    need(a == b, 'NET', 'SCH / PCB')
    need(pack_a == pack_b, 'IDENTIFIER', 'SCH / PCB')
    tab = {}
    for row in rows:
        ref = row['reference']
        key = ref + '.' + row['pad']
        need(key in a and key not in tab, 'CSV_PIN', key)
        need(row['part'] == pack_a[ref][2], 'CSV_VALUE', key)
        need(row['package'] == pack_a[ref][1], 'CSV_PACKAGE', key)
        need(row['function'] == functions[key], 'CSV_FUNCTION', key)
        info = tuple(float(row[k]) for k in ('x_mm', 'y_mm', 'copper_d_mm', 'finished_hole_mm'))
        need(info == geometry[key], 'CSV_GEOMETRY', key)
        tab[key] = row['net']
    check_nets(tab, 'CSV')
    return dict(
        status='PASS', scope='Rev D JSON primitive readback only, not native EDA DRC or bench validation',
        packages=len(pack_a), pads=len(a), nets=len(EXPECTED), NC=sum(not v for v in a.values()),
        min_distances={k: round(x,4) for k,x in mins.items()}, connections=EXPECTED.copy(),
        components={r: dict(value=pack_a[r][2], package=pack_a[r][1])
                    for r in sorted(pack_a)},
        pins_cross_checked=len(tab),pin_functions=len(functions),**stats)


def main():
    report=validate(*readzip(), readpins())
    (D/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    if not __debug__:sys.exit('Run without -O or PYTHONOPTIMIZE.')
    main()
