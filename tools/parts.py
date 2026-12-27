"""Render the local, static BOM + assembly locator. --check never writes files."""
from pathlib import Path
import sys, io, csv, re, json
from html import escape as h
from sync_cost import read_bom, CSV_FILE
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'electronics'))
from design import parts
if not __debug__:sys.exit("Please disable Python -O.")
check='--check' in sys.argv
def output(name,txt,encoding='utf8'):
    f=root/name
    data=txt.encode(encoding)
    if check:assert f.read_bytes()==data, f'{name} out of date. Run python3 -B tools/parts.py'
    else:f.write_bytes(data)
with CSV_FILE.open(encoding='utf-8-sig',newline='') as f:
    (header,*rows),cost=read_bom(f)
assert len(header)==15 and len(rows)==46
mapping={}
for i,row in enumerate(rows):
    key=row[1]
    if not re.fullmatch(r'[UCRDFJ][0-9]( [UCRDFJ][0-9])*',key):continue
    assert len(key.split())==int(row[5]) and row[0]=='共用主机',key
    for ref in key.split():
        assert ref not in mapping and row[3]==parts[ref].package,ref
        mapping[ref]=i
assert set(mapping)==set(parts) and len(mapping)==19
with (root/'electronics/pins.csv').open() as f: pins=list(csv.DictReader(f))
assert len(pins)==68
values={
'Nano Classic 5V':('ATmega328P','A000005','C19189484'),
'GREEN':('绿','WP7113LGD','C6751669'),'BLUE':('蓝','WP7113LVBC/D','C6350219'),
'AMBER':('黄','WP7113LYD','C7117619'),'1k':('1 kΩ','MFR-25FBF52-1K','C1364484'),
'4.7k':('4.7 kΩ','MFR-25FBF52-4K7','C1371435'),'22k':('22 kΩ','',''),
'4.7u':('4.7 µF','FG14X7R1E475KRT00',''),'100n':('100 nF','C320C104K5R5TA','C600221'),'PPTC 50mA':('50 mA','MF-R005-2','C913267'),
'INPUT A':('5.08 mm','1729131','C91154'),'INPUT B':('5.08 mm','1729131','C91154')}
out=io.StringIO(newline='')
writer=csv.writer(out)
writer.writerow(['位号','图中值','封装','参考型号','立创编号_候选','脚数','脚群中心X_mm','脚群中心Y_mm','1脚名','1脚网络','1脚X_mm','1脚Y_mm','成品孔径_mm','方向_板左上为原点_顶视向右向下_仅手装'])
buttons=[]
for ref,i in mapping.items():
    p=parts[ref];row=rows[i]
    needle,pn,code=values[p.value]
    assert needle in row[2]+row[4] and row[11:13]==[pn,code],(ref,row)
    for pin in p.pins:
        matches=[t for t in pins if t['reference']==ref and t['pad']==str(pin.no)]
        assert len(matches)==1
        t=matches[0]
        assert [t[k] for k in ('part','package','net','function')]==[p.value,p.package,pin.net,pin.name],ref
        assert [float(t[k]) for k in ('x_mm','y_mm','finished_hole_mm')]==[round(pin.x,5),round(pin.y,5),pin.drill],ref
    x,y,*sizes=p.outline
    if len(sizes)==1:
        r=sizes[0]; x-=r;y-=r;w=l=r*2
    else:w,l=sizes
    if ref[0]=='R':x-=2;w+=4
    buttons.append(f'<button class="pad" data-index="{i}" data-ref="{ref}" title="{ref} · {h(p.value)}" aria-label="定位 {ref}" style="left:{100*x/90:.4f}%;top:{100*y/60:.4f}%;width:{100*w/90:.4f}%;height:{100*l/60:.4f}%"></button>')
    one=next(a for a in p.pins if a.no==1)
    cx,cy=[sum(getattr(a,k) for a in p.pins)/len(p.pins) for k in ('x','y')]
    direction={'D':'右 1 阳极，左 2 阴极','J':'朝右进线，顶至底 G / + / IN','U':'USB 朝左，1 脚 TX 在右上'}.get(ref[0],'无极性')
    writer.writerow([ref,p.value,p.package,pn,code,len(p.pins),f'{cx:.2f}',f'{cy:.2f}',one.name,one.net,round(one.x,5),round(one.y,5),one.drill,direction])
output('docs/placement.csv',out.getvalue(),'utf-8-sig')
entries=[]
for i,row in enumerate(rows):
    group,ref,name,pkg,spec,num,unit,_,_,note,brand,mpn,sku,test,web=map(h,row)
    label=' · '.join(t for t in [brand,mpn,sku] if t) or pkg
    assert test and (not web or web.startswith('https://'))
    info=f'<a href="{web}" target="_blank" rel="noopener noreferrer" class="web">联网查资料 ↗</a>' if web else ''
    title=f'{ref} {name}'
    entries.append(f'''<article data-group="{group}" data-index="{i}" data-board="{int(i in mapping.values())}">
<div class="line"><label title="本次已核对"><input type="checkbox" autocomplete="off" aria-label="核对 {ref}"></label>
<button class="item" aria-expanded="false" aria-controls="d{i}"><span class="ref">{ref}</span><span class="desc"><b>{name}</b><small>{label}</small></span><span class="qty">× {num} {unit}</span><span class="car">＋</span></button></div>
<div class="detail" id="d{i}"><span>{group}　/　{pkg}</span><p>{spec}。{note}</p><b>到货核对</b>　{test}。 {info}</div></article>''')
template=(root/'tools/parts.tpl').read_text()
output('docs/parts.html',template.replace('<!--pads-->',''.join(buttons)).replace('<!--entries-->','\n'.join(entries)))
print('PASS 46 BOM rows, 19 unique part references, matched quantities, values, candidates, XY and all 68 pin assignments')
