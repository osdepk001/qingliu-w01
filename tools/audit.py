"""W01 local cross-checks. Does not start a server, EDA client or hardware."""
from pathlib import Path
from html.parser import HTMLParser
from decimal import Decimal
from collections import defaultdict
import hashlib, csv, json, re, sqlite3, sys
from xml.etree import ElementTree
if not __debug__:sys.exit('Remove -O.')
root=Path(__file__).resolve().parent.parent
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[];self.ids=set()
    def handle_starttag(self,t,attrs):
        for k,v in attrs:
            if k in ('src','href') and v:self.links.append((t,k,v))
            if k=='id':
                assert v not in self.ids,v
                self.ids.add(v)
docs={}
for folder in ['.','mechanical','docs','dashboard','testing','testing/water','testing/fast']:
    for p in (root/folder).glob('*.html'):
        parser=Links();s=p.read_text('utf-8');parser.feed(s)
        assert 'Content-Security-Policy' in s,p
        docs[p]=parser
links=0
for p,parser in docs.items():
    for t,k,v in parser.links:
        if v.startswith('https://'):
            assert t=='a' and k=='href' and p.name in ('guide.html','parts.html'),v
            continue
        if v.startswith('data:'):continue
        file,_,frag=v.partition('#')
        target=(p.parent/file).resolve() if file else p
        assert target.exists() and root in target.parents,(p.name,v)
        if frag:assert frag in docs[target].ids,frag
        links+=1
for folder in ['mechanical','electronics','mechanical/water','electronics/water','mechanical/fast','electronics/fast']:
    for p in (root/folder).glob('*.svg'):ElementTree.parse(p)
print('PASS',len(docs),'HTML files,',links,'local targets, SVG syntax')
with (root/'docs/bom.csv').open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))[1:]
assert len(rows)==52 and all(len(r)==15 and r[13] for r in rows)
groups=defaultdict(Decimal);refs=set()
for group,ref,name,package,spec,n,unit,cost,total,note,*candidate in rows:
    assert Decimal(n)*Decimal(cost)==Decimal(total)
    groups[group]+=Decimal(total)
    if re.fullmatch(r'[UCRDFJ][0-9]( [UCRDFJ][0-9])*',ref):refs.update(ref.split())
with (root/'electronics/pins.csv').open() as f:
    assert refs=={r['reference'] for r in csv.DictReader(f)}
assert groups=={'共用主机':Decimal('62.94'),'干测附件':Decimal('5.10'),'水实验':Decimal('205.53'),'辅助盒':Decimal('7.56')},groups
print('PASS 52 BOM items, 19 host and 8 water-board references, all configurations together CNY',sum(groups.values()))
by_ref={row[1]:row for row in rows}
assert len(by_ref)==len(rows)
for ident,ohms in [('HS1 HS2','4.7'),('HB1 HB2','10'),('R5 R7','22'),('R4 R6','4.7')]:
    row=by_ref[ident]
    assert row[5]=='2' and row[4].startswith(ohms+' kΩ')
assert '1.50' in by_ref['J1 J2'][4]
assert 'Rev D' in by_ref['PCB'][3]
assert '绝缘支撑' not in by_ref and '48 × 56 × 1.6 mm' in by_ref['E-PCB'][4]
for ident,n in [('E-PCB',1),('W1 W2',2),('W3 W4',2),('E 板紧固',8),('E 板垫片',4),('E 板扎带',4)]:
    assert by_ref[ident][0]=='水实验' and int(by_ref[ident][5])==n
assert by_ref['HB1 HB2'][10:13]==['','',''] and not by_ref['HB1 HB2'][14]
water_case=json.loads((root/'mechanical/water/validation.json').read_text())
for part in ['water_case','water_lid']:
    r=by_ref[part]
    mesh=water_case['parts'][part]
    assert r[0]=='水实验' and r[3]==part+'.stl' and r[5]=='1'
    assert mesh['manifold'] and mesh['intersections']==0
    assert r[4].startswith(' × '.join('%g'%x for x in mesh['size_mm'])+' mm')
    assert ('%.2f cm³'%mesh['solid_cm3']) in r[4]
    assert (Decimal(str(mesh['solid_cm3']))*Decimal('0.15')).quantize(Decimal('.01'))==Decimal(r[7])
assert '63.67' in by_ref['case'][4]
print('PASS E 10k bias, 4.7k series, 22k shunts, 1.50 mm terminal bores and both case BOMs')
record=json.loads((root/'mechanical/validation.json').read_text())
assert len(record['parts'])==5 and record['board_fit']['nano_centerline']
assert all(v['manifold'] and not v['intersections'] for v in record['parts'].values())
review=json.loads((root/'electronics/review.json').read_text())
hex_path='firmware/build/W01.hex'
hex_file=root/hex_path
hashes=review['sha256']
assert review['revision']=='W01 Rev D' and len(hashes)==22 and hex_path in hashes
assert all(re.fullmatch('[0-9a-f]{64}',digest) for digest in hashes.values())
assert not hex_file.is_symlink(), 'Expected a local HEX file, not a symbolic link'
has_hex=hex_file.exists()
if has_hex:
    assert hex_file.is_file(), 'Expected a regular HEX file'
    lines=hex_file.read_text(encoding='ascii').splitlines()
    end=0
    for row in lines:
        assert re.fullmatch(':[0-9A-Fa-f]{10,}',row), 'Invalid Intel HEX record'
        a=bytes.fromhex(row[1:])
        assert sum(a)%256==0 and len(a)==a[0]+5, 'Intel HEX checksum or length mismatch'
        if a[3]==0:
            assert int.from_bytes(a[1:3],'big')==end, 'Noncontiguous Intel HEX address'
            end+=a[0]
        else:assert row==lines[-1]==':00000001FF'
    assert end==3886 and lines.count(':00000001FF')==1 and lines[-1]==':00000001FF'
    print('PASS Intel HEX checksums, contiguous application bytes:',end)
else:
    print('SKIP firmware/build/W01.hex is absent. No HEX checksum or build hash verified.')
    print('Build with AVR_TOOLCHAIN and AVR_CORE via sh tools/build-local.sh for full verification.')
checked=0
for path,digest in hashes.items():
    if path==hex_path and not has_hex:continue
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest, ('Changed since Rev D review',path)
    checked+=1
assert checked==(22 if has_hex else 21)
print('PASS review hashes ('+str(checked)+')', 'including the local HEX build' if has_hex else 'source package only')

assert review['pcbCheck']['issues']==0 and review['pcbCheck']['items']==126
assert all(review['schCheck'][x]==0 for x in ('fatal','errors','warnings','info'))
assert review['importReview']['channelIdUpdates']==19 and review['importReview']['otherChangesApplied']==0
