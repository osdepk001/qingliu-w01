"""Local LCEDA / EasyEDA Standard writer. No external libraries or web calls."""
import itertools, json, csv, zipfile, io
from pathlib import Path
from html import escape
from design import parts, mounts, traces, digital, analog
out=Path(__file__).resolve().parent
eda=out/'eda'
eda.mkdir(exist_ok=True)
counter=itertools.count(2000)
def id_(): return 'gge'+str(next(counter))
def fmt(x): return ('%.6f'%x).rstrip('0').rstrip('.') if isinstance(x,float) else str(x)
def rec(*items): return '~'.join(map(fmt,items))
def delim(*items):return chr(96).join(items)
def pts(p):return ' '.join(fmt(q) for a in p for q in a)
def unit(mm):return fmt(mm/.254)
def px(x):return fmt(400+x/.254)
def py(y):return fmt(300+y/.254)
def coords(seq):return pts((px(x),py(y)) for x,y in seq)
def base(doc):
    return {'head':{'docType':str(doc),'editorVersion':'6.5.34','newgId':True,
                    'c_para':{},'x':400,'y':300},
            'canvas':('CA~1560~1080~#FFFFFF~yes~#D8D8D8~10~1560~1080~line~10~pixel~5~400~300' if doc==1 else
                      'CA~2400~2400~#101820~yes~#505960~5~1200~1200~dot~1~mm~1~45~visible~0.5~400~300'),
            'shape':[]}
def save(doc,name):
    (eda/(name+'.json')).write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

# Small single-line alphabet for fixed, embeddable PCB silk paths.
# Points are keyed on a 3 x 5 grid: 012 / 345 / 678 / 9ab / cde.
font=dict(zip('0123456789',
 '02ec0 31d.ce 02596ce 02ec.68 068.2e 2068ec 206ce86 02d 028602ec6 86e2'.split()))
font.update(dict(A='c305e.68',B='c01576.7bdc',C='20ce',D='c015bdc',E='20ce.67',F='20c.67',
 G='20ce87',H='0c.2e.68',I='02.1d.ce',J='2bd9',K='0c.26e',L='0ce',M='c072e',N='c0e2',
 O='159d3',P='c02576',Q='02ec0.7e',R='c02576.7e',S='2068ec',T='02.1d',U='0ce2',
 V='09db2',W='0c7e2',X='0e.c2',Y='072.7d',Z='02ce'))
font.update({'0':'02ec0.2c','2':'0286ce','3':'02ec.68','6':'206ce86','8':'02ec0.68',
 '9':'2086.2ec','A':'c315e.68','O':'02ec0','P':'c0286','R':'c0286.7e','+':'68.4a','-':'68',
 '/':'c2',' ':'','B':'c01576.7bdc','G':'206ce87','5':'2068ec','4':'068.2e'})
def glyphs(x,y,h,s):
    for pos,k in enumerate(s):
        for line in font[k].split('.'):
            if not line:continue
            def loc(n):return x+h*(pos*.93+.6*(n%3)/2),y+h*((n//3)/4-1)
            yield [loc(int(token,16)) for token in line]

pcb=base(3)
pcb['layers']=[rec(i,n,'#'+c,'true' if i in (1,2,3,4,9,10,11,12) else 'false',
                    'true' if i==1 else 'false','true') for i,(n,c) in enumerate(zip(
  'TopLayer BottomLayer TopSilkLayer BottomSilkLayer TopPasterLayer BottomPasterLayer TopSolderLayer BottomSolderLayer Ratlines BoardOutline Multi-Layer Document'.split(),
  'FF3333 3880FF FFFFA0 99AAAB 808080 800000 800080 AA00FF 6464FF FF00FF C0C0C0 FFFFFF'.split()),1)]
pcb['objects']=[]
pcb['preference']={'hideFootprints':'','hideNets':''}
pcb['DRCRULE']={k:float(unit(v)) for k,v in dict(trackWidth=.3,track2Track=.25,pad2Pad=.25,track2Pad=.25,hole2Hole=.4,holeSize=.4).items()}
ps=pcb['shape']
border=[(0,0),(90,0),(90,60),(0,60),(0,0)]
def path(layer,p,width=.18,net=''):
    return rec('TRACK',unit(width),layer,net,coords(p),id_(),0)
ps.append(path(10,border,.1))
for x,y in mounts: ps.append(rec('HOLE',px(x),py(y),unit(1.8),id_(),0))
for n,l,w,p in traces:ps.append(path(l,p,w,n))
def pcbtext(x,y,s,h=1.25,kind='L',show=True):
    d=' '.join('M '+' L '.join(px(a)+' '+py(b) for a,b in line) for line in glyphs(x,y,h,s)) if show else ''
    return rec('TEXT',kind,px(x),py(y),unit(.18 if h<2 else .33),0,'',3,'',unit(h),s,d,'' if show else 'none',id_(),0,'','')
for i,(ref,c) in enumerate(parts.items(),100):
    p=c.pins[0]
    body=[rec('LIB',px(p.x),py(p.y),delim('package',c.package,'name',c.value,''),0,'','gge'+str(i),1,'',0,'','','',''),
          pcbtext(*c.refpos,ref,kind='P'),pcbtext(*c.refpos,c.value,kind='N',show=False)]
    if ref[0]=='D':
        x,y,r=c.outline
        body.append(rec('CIRCLE',px(x),py(y),unit(r),unit(.18),3,id_(),0,''))
        body.append(pcbtext(x+3.45,y+.9,'+',1.85))
    else:
        x,y,w,h=c.outline
        body.append(path(3,[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]))
    for p in c.pins:
        body.append(rec('PAD','ELLIPSE',px(p.x),py(p.y),unit(p.dia),unit(p.dia),11,p.net,p.no,unit(p.drill/2),
                        '',0,id_(),0,'','Y',0,0,0.2,'', ''))
    ps.append('#@$'.join(body))
for x,y,s,h in [(18,4,'READY',1.45),(35.8,4,'SAMPLE',1.45),(54.5,4,'RANGE',1.45),
                (3,31,'USB',1.8),(16,31,'NANO / 5V',1.7),(38.5,26.8,'TX',1.3),(2,35,'D13',1.2),
                (48,26,'W01',3.7),(47,30,'REV D',1.25),(46,39,'WATER',1.6),(46,42,'ONLY',1.6),
                (60.6,58,'NO MEDICAL USE',1.35)]:
    ps.append(pcbtext(x,y,s,h))
for y,ch in [(12,'A'),(37,'B')]:
    for dy,label in [(0,'G'),(5.08,'+'),(10.16,'IN')]:
        ps.append(pcbtext(74.4,y+dy+.68,label,1.28))
    ps.append(pcbtext(76.5,y-3.87,'CH '+ch,1.12))
ps.append(path(3,[(40.64,24.15),(40.15,24.65),(41.13,24.65),(40.64,24.15)]))
# LCEDA Pro 4.1 imports stroke paths as filled polygons for some fonts.
# Keep editable hidden P/N metadata and place our lettering as silk strokes.
def stroke_text(shape):
    result=[]
    for e in shape.split('#@$'):
        a=e.split('~')
        if a[0]!='TEXT':
            result.append(e)
            continue
        if a[1] in ('P','N'):
            result.append(rec(*a[:11],'','none',a[13],0,'',''))
        for line in a[11].split('M ')[1:]:
            result.append(rec('TRACK',a[4],3,'',line.strip().replace(' L ',' '),id_(),0))
    return result
def in_order(items):
    # Document order is consistent even for software using ordinal annotations.
    order={ref:i for i,ref in enumerate(sorted(parts))}
    key={'gge'+str(i+100):order[r] for i,r in enumerate(parts)}
    return sorted(items,key=lambda a:key[a.split('#@$')[0].split('~')[6]] if a.startswith('LIB~') else -1)
pcb['shape']=in_order(['#@$'.join(stroke_text(s)) for s in ps if s.startswith('LIB~')] +
               [v for s in ps if not s.startswith('LIB~') for v in stroke_text(s)])
save(pcb,'PCB_W01')
with (out/'pins.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['reference','part','package','pad','function','net','x_mm','y_mm','copper_d_mm','finished_hole_mm'])
    for ref,c in parts.items():
        for p in c.pins:w.writerow([ref,c.value,c.package,p.no,p.name,p.net,fmt(p.x),fmt(p.y),p.dia,p.drill])
# Schematic. Pins end at integer 10-unit grid nodes. Net labels only on wires.
sch=base(1)
ss=sch['shape']
red='#8E3946'
blue='#103F59'
green='#08796C'
def txt(x,y,s,size=11,typ='L',col=blue,style='',align='start'):
    return rec('T',typ,x,y,0,col,'Arial',str(size)+'pt',style,'normal','','comment',s,1,align,id_(),0)
def rect(x,y,w,h,stroke=red,fill='none'):
    return rec('R',x,y,'','',w,h,stroke,1,0,fill,id_(),0)
def pl(seq,color=red):return rec('PL',pts(seq),color,1.8,0,'none',id_(),0)
def wire(*seq):ss.append(rec('W',pts(seq),green,1.8,0,'none',id_(),0))
def label(x,y,name,side='start'):
    ss.append(rec('N',x,y,0,blue,name,id_(),side,x+(4 if side=='start' else -4),y-5,'Arial','10pt',0))
def dot(x,y):ss.append(rec('J',x,y,3,green,id_(),0))
def nc(x,y):
    ss.append(rec('O',x,y,id_(),f'M{x-4},{y-4} L{x+4},{y+4} M{x-4},{y+4} L{x+4},{y-4}',red,0))
def lib(ref,x,y,body):
    c=parts[ref]
    attrs=delim('package',c.package,'name',c.value,'nameAlias','Value','Value',c.value,'pre',ref,'')
    # Keep a local, movable graphical legend in the symbol. Some Pro imports
    # drop attribute visibility, so hide automatic P/N rendering in Std too.
    merged=[]
    for entry in body:
        f=entry.split('~')
        if f[0]=='T' and f[1] in ('P','N'):
            hidden=f[:];hidden[13]=0
            f[1]='L';f[15]=id_()
            merged.extend([rec(*hidden),rec(*f)])
        else:merged.append(entry)
    body=merged
    key='gge'+str(100+list(parts).index(ref))
    ss.append('#@$'.join([rec('LIB',x,y,attrs,0,0,key,0,'','','',0,'','yes','yes'),*body]))
def pin(p,x,y,orient,length=20,show=False):
    vx,vy={180:(1,0),0:(-1,0),90:(0,1),270:(0,-1)}[orient]
    a,b=x+length*vx,y+length*vy
    path=f'M {x} {y} '+(f'h {length*vx}' if vx else f'v {length*vy}')
    return '^^'.join([rec('P','show',0,p.no,x,y,orient,id_(),0),rec(x,y),rec(path,red),
        rec(int(show),a+vx*7,b+4,0,p.name,'end' if vx<0 else 'start','Arial','10pt'),
        rec(int(show),x+vx*4,y-5,0,p.no,'start' if vx<0 else 'end','Arial','8pt'),
        rec(0,a,b),rec(0,f'M {a} {b}')])
def passive(ref,x,y,vertical=False):
    c=parts[ref]; is_d=ref.startswith('D')
    def local(dx,dy):return (x-dy,y+dx) if vertical else (x+dx,y+dy)
    a,b=local(-40,0),local(40,0)
    # R4 and R6 have the input on pad 2 (right on PCB, left on SCH).
    first,last=c.pins[::-1] if ref in ('R4','R6') else c.pins
    body=[pin(first,*a,90 if vertical else 180),pin(last,*b,270 if vertical else 0)]
    def shape(*points):body.append(pl([local(*p) for p in points]))
    if ref.startswith('F'):
        shape((-20,0),(20,0))
        shape((-15,-7),(-15,7),(15,7),(15,-7),(-15,-7))
        shape((-16,14),(-11,14),(11,-14))
    elif ref.startswith('R'):
        shape((-20,0),(-16,0),(-16,-7),(16,-7),(16,7),(-16,7),(-16,0))
        shape((16,0),(20,0))
    elif is_d:
        shape((-20,0),(-10,0),(-10,-10),(9,0),(-10,10),(-10,0))
        shape((9,-10),(9,10));shape((9,0),(20,0))
        for j in (0,8):shape((j,-9),(j+8,-17),(j+4,-17),(j+8,-17),(j+8,-13))
    else:
        for sign in (-1,1):
            shape((sign*20,0),(sign*4,0))
            shape((sign*4,-12),(sign*4,12))
    tx,ty=(x+17,y-4) if vertical else (x-21,y-20)
    body.extend([txt(tx,ty,ref,10,'P',blue,'bold'),
                 txt(tx if not is_d else x-27,ty+(19 if vertical else 47),c.value,10,'N',green)])
    lib(ref,x,y,body)

ss.extend([txt(60,58,'QINGLIU   /   W01     +     DUAL CHANNEL WATER LAB',19,'L',blue,'bold'),
           txt(60,87,'USB POWER ONLY     /     OPEN CUP EXPERIMENT     /     NO MEDICAL USE',11,'L',red),
           txt(1200,56,'REV D    01 / 01',11),pl([(60,105),(1370,105)],green),
           txt(60,145,'01     NANO CLASSIC    /    USB UP IN SYMBOL',12,'L',green,'bold')])
body=[rect(200,200,190,460,red,'#FFFDF6'),rect(265,200,60,20),
      txt(200,190,'U1',11,'P',blue,'bold'),txt(244,190,parts['U1'].value,11,'N',green)]
for j,p in enumerate(parts['U1'].pins):
    x,dx=(420,50) if j<15 else (170,-50)
    y=220+(j%15)*30
    body.append(pin(p,x,y,0 if dx>0 else 180,30,True))
    if not p.net:nc(x,y);continue
    wire((x,y),(x+dx,y));label(x+dx,y,p.net,'start' if dx>0 else 'end')
lib('U1',300,430,body)
ss.append(txt(60,720,'02     STATUS    /    ACTIVE HIGH',12,'L',green,'bold'))
for j,(net,meaning) in enumerate([('READY','D4'),('SAMPLE','D3'),('RANGE','D2')],1):
    y=780+80*(j-1)
    label(130,y,net,'end');wire((130,y),(180,y))
    passive('R'+str(j),220,y)
    wire((260,y),(370,y));label(260,y,'LED'+str(j))
    passive('D'+str(j),410,y)
    wire((450,y),(490,y));label(490,y,'GND')
for i,(ch,title) in enumerate([('A','TEST'),('B','BLANK')],1):
    y=310+(i-1)*430
    ss.append(txt(630,y-165,'0'+str(i+2)+'     INPUT '+ch+'    /    '+title,12,'L',green,'bold'))
    ref='J'+str(i)
    body=[rect(650,y-100,110,120,red,'#FFFDF6'),txt(650,y-112,ref,11,'P',blue,'bold'),
          txt(695,y-112,parts[ref].value,10,'N',green)]
    for j,p in enumerate(parts[ref].pins):
        sy=y-80+j*40
        body.append(pin(p,790,sy,0,30,True))
        wire((790,sy),(840,sy))
        label(840,sy,p.net,'end')
    lib(ref,720,y-40,body)
    wire((840,y),(900,y));passive(('R4','R6')[i-1],940,y)
    for a,b in [(980,1050),(1050,1190),(1190,1290)]:wire((a,y),(b,y))
    label(1290,y,'ADC_'+ch)
    for x,ref in [(1050,('R5','R7')[i-1]),(1190,'C'+str(i))]:
        dot(x,y);wire((x,y),(x,y+30))
        passive(ref,x,y+70,True)
        wire((x,y+110),(x,y+140))
    wire((1050,y+140),(1190,y+140));label(1190,y+140,'GND')
    # A separate resettable fuse on each connector supply. No common output bus.
    passive('F'+str(i),980,y-90)
    wire((900,y-90),(940,y-90));label(900,y-90,'V5','end')
    wire((1020,y-90),(1050,y-90));wire((1050,y-90),(1110,y-90));label(1050,y-90,'V'+ch)
    passive('C'+str(i+2),1150,y-90)
    wire((1190,y-90),(1230,y-90));label(1230,y-90,'GND')
ss.extend([pl([(600,120),(600,985)],'#AACBC9'),pl([(630,510),(1370,510)],'#AACBC9'),
           txt(630,955,'J1 / J2   ·   1 GND     2 VA / VB OUT     3 SIGNAL IN     /     REFERENCE = AVCC',10),
           txt(630,982,'WATER MODE: 4.7k SERIES + 100k BIAS AT MODULE    /    SEE HARNESS',10)])
sch['shape']=in_order(ss)
save(sch,'SCH_W01')
with zipfile.ZipFile(out/'W01_LCEDA_Std.zip','w') as z:
    for name in ('SCH_W01.json','PCB_W01.json'):
        z.writestr(zipfile.ZipInfo(name), (eda/name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
print('LCEDA Std sources and archive ready:',len(parts),'packages,',sum(len(c.pins) for c in parts.values()),'pads')
