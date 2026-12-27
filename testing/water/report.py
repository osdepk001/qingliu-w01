"""Render a standalone E simulation explorer from the archived receiver data."""
import json
import sys
from pathlib import Path

folder=Path(__file__).resolve().parent
def read(name):
    return json.loads((folder/name).read_text())

wave=read('steps.json')
emu=read('emulation.json')
vectors=read('vectors.json')
limits={r['id']:r['counts'] for r in vectors['cases']}
groups=[]
for n,case in enumerate(wave['scenarios']):
    series=[]
    for i,r in enumerate(emu['samples'][26*n:26*(n+1)]):
        assert r['id'].split('/')[0]==case['id'] and r['seq']==n*26+i
        series.append([r['seq'],r['min0'],r['a'],r['max0'],r['flags']&3])
    assert len(series)==26
    changes=[[seq-26*n, bool(on & 1)] for seq,mask,on,off in emu['transitions']
             if 26*n<=seq<26*(n+1) and ((on|off)&1)]
    assert [x[1] for x in changes]==[True,False]
    groups.append(dict(id=case['id'],rows=series,limits=limits[case['id']],
                       start=changes[0][0],end=changes[1][0]))
assert len(groups)==7 and wave['fault_start']==5 and wave['restore']==17
text=(folder/'report.tpl').read_text().replace('@@DATA@@',json.dumps(groups,separators=(',',':')))
target=folder/'index.html'
if '--check' in sys.argv:
    assert target.read_text()==text,'Run python3 -B testing/water/report.py'
else:
    target.write_text(text)
print('PASS 7 interactive traces, 182 A0 groups and alert boundaries')
