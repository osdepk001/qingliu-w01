"""Check the F electrical and mechanical build against its simulation inputs."""
import csv,hashlib,json
from pathlib import Path
if not __debug__:raise SystemExit('Disable -O')
base=Path(__file__).resolve().parents[2]
def read(path):return json.loads((base/path).read_text())
def sha(path):return hashlib.sha256((base/path).read_bytes()).hexdigest()
report=read('testing/fast/review.json')
files=report['sha256']
assert {'testing/fast/decoder.js','testing/fast/avr/timing.json','testing/fast/pulse.cpp',
        'docs/bom-f.csv','electronics/fast/W01F_LCEDA_Std.zip','mechanical/fast/fast_case.stl',
        'firmware/build/W01F.hex','firmware/fast/Capture.h','firmware/fast/fast.cpp'}<=files.keys()
hexfile='firmware/build/W01F.hex'
built=(base/hexfile).is_file()
assert all((base/('firmware/build/'+name+'.hex')).is_file()==built for name in ['W01','W01E'])
for name,digest in files.items():
    if not built and name==hexfile:continue
    f=base/name
    assert f.is_file() and base in f.resolve().parents and not f.is_symlink() and sha(name)==digest,name
timing=read('testing/fast/avr/timing.json')
assert files[hexfile]==timing['sha256']
assert timing['frames']==41 and timing['conversions_retained']==6560
if built:
    end=0
    rows=(base/hexfile).read_text().splitlines()
    assert rows[-1]==':00000001FF'
    for row in rows[:-1]:
        a=bytes.fromhex(row[1:])
        assert row[0]==':' and a[3]==0 and len(a)==a[0]+5 and sum(a)%256==0
        assert int.from_bytes(a[1:3],'big')==end
        end+=a[0]
    assert end==timing['bytes']==2992
board=read('electronics/fast/checks.json')
box=read('mechanical/fast/validation.json')
assert board['devices']==21 and board['nets']==17 and len(board['injected_faults_rejected'])==37
assert box['bom_sha256']==files['docs/bom-f.csv'] and box['bom']['rows']==40
assert box['board_sha256']==files['electronics/fast/eda/PCB_W01F.json']
assert all(x['manifold'] and x['intersections']==0 for x in box['parts'].values())
with (base/'electronics/fast/pins.csv').open() as f:
    pins=list(csv.DictReader(f))
assert len(pins)==84
net={r['reference']+'.'+r['pad']:r['net'] for r in pins}
for i,ch in enumerate('AB'):
    u=str
    def part(k,p):return 'R'+str(i+k)+'.'+str(p)
    assert net[part(1,1)]==net['W'+u(1+i)+'.3']=='SIG_'+ch
    assert net[part(1,2)]==net[part(3,1)]==net['D'+u(i+1)+'.1']==net['U2.'+u(3+2*i)]=='P_'+ch
    assert net[part(3,2)]==net['U1.'+u(i+8)]=='BIAS_'+ch
    assert net[part(7,1)]==net['U2.'+u(1+6*i)]==net['U2.'+u(2+4*i)]==net['U3.'+u(3+2*i)]=='OUT_'+ch
    assert net[part(7,2)]==net['U1.'+u(19+i)]=='ADC_'+ch
    assert net['U3.'+u(1+6*i)]==net['U1.'+u(5+i)]=='TRIP_'+ch
assert all(net[k]=='CLAMP' for k in ['D1.2','D2.2','R5.2','R6.1','U3.2','U3.6'])
assert net['R5.1']=='V5' and net['R6.2']=='GND'
assert [board['values']['R'+str(n)] for n in range(1,9)]==['22k','22k','330k','330k','330R','470R','1k','1k']
print('PASS F signal chain and thresholds, 84 pads, 40 BOM rows,',len(files),'digests,',
      'HEX checked' if built else 'source-only. Rebuild D/E/F to verify firmware.')
