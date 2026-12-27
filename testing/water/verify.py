"""Verify both build profiles and the independently reviewed E inputs."""
from pathlib import Path
import hashlib
import json

if not __debug__:
    raise SystemExit("Run without -O")
root=Path(__file__).resolve().parents[2]
def load(path):
    return json.loads((root/path).read_text())

review=load('testing/water/review.json')
manifest=review['sha256']
host=load('electronics/review.json')['sha256']
hexes=['firmware/build/W01.hex','firmware/build/W01E.hex']
assert all((root/f).is_file() for f in hexes) or not any((root/f).exists() for f in hexes), 'Incomplete build'
built=(root/hexes[1]).is_file()
assert manifest[hexes[1]]==load('testing/water/emulation.json')['sha256']
assert manifest[hexes[1]]!=host[hexes[0]]
assert review['profile_bit']==16 and review['windows']==[120,560,720]
assert {'firmware/W01/W01Core.h','firmware/build_avr.sh','dashboard/index.html',
        'testing/serial/run.py','docs/bom.csv','electronics/water/W01E_LCEDA_Std.zip',
        'mechanical/water/water_case.stl','mechanical/water/water_lid.stl',
        'testing/water/steps.json','testing/water/vectors.json','testing/water/emulation.json',
        'testing/water/simulated_water.csv','testing/water/model.py'}<=set(manifest)
for f,digest in manifest.items():
    if f==hexes[1] and not built:
        continue
    assert hashlib.sha256((root/f).read_bytes()).hexdigest()==digest,f
    if f in host:
        assert host[f]==digest
if built:
    end=0
    lines=(root/hexes[1]).read_text().splitlines()
    assert lines[-1]==':00000001FF'
    for row in lines[:-1]:
        assert row.startswith(':')
        data=bytes.fromhex(row[1:])
        assert len(data)==data[0]+5 and data[0]>0 and data[3]==0 and sum(data)%256==0
        assert int.from_bytes(data[1:3],'big')==end
        end+=data[0]
    assert end==3888
    print('PASS W01E HEX checksums, addresses and E manifest',len(manifest))
else:
    print('PASS E source fingerprints only. Build both firmware images for HEX checks.')
