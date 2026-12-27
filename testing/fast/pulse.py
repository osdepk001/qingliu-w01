"""Replay positive pulses and open wires; preserve the misses as regression controls."""
from pathlib import Path
import argparse,subprocess as sp,json,tempfile,os
HERE=Path(__file__).resolve().parent
if not __debug__:raise SystemExit("No -O")
def run():
    t=json.loads((HERE/'avr/timing.json').read_text())
    assert t['clock_hz']==16000000 and len(t['first_group'])==80
    data=''.join('%d %d %d\n'%tuple(s) for s in t['first_group'][:12])
    with tempfile.TemporaryDirectory(prefix='w01f-pulse-') as tmp:
        obj=Path(tmp)/'pulse'
        sp.run([os.getenv('CXX','c++'),'-std=c++11','-Wall','-Wextra','-Werror','-O3','-ffp-contract=off',str(HERE/'pulse.cpp'),'-o',str(obj)],check=True)
        lines=sp.check_output([str(obj)],input=data,text=True).splitlines()
    result={}
    for row in lines:
        name,ch,pf,width,a,b,c=row.split()
        a,b,c=map(int,(a,b,c))
        assert min(a,b)>=0 and max(a,b)<=c<=min(1000,a+b)
        if name=='control':assert c==0
        cols=result.setdefault(name,{}).setdefault(ch+pf,{})
        assert width not in cols
        cols[width]=[a,b,c]
    assert len(lines)==9*2*2*14
    for side in ['A','B']:
        for cap in ['150','1000']:
            key=side+cap
            assert result['open'][key]['2000'][2]==1000
            for fault in ['rail','over']:
                assert result[fault][key]['20'][2]==1000
                assert result[fault][key]['20'][0]<150
                assert result[fault][key]['1'][2]<1000
            assert result['mid10'][key]['2000'][2]==0
            for fault in ['up68','mid68','down68']:
                assert result[fault][key]['2000'][2]==1000
            assert result['step'][key]['200'][2]>0
    return dict(starts=1000,columns=['adc','comparator','either'],results=result)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    obj=run()
    path=HERE/'pulse.json'
    s=json.dumps(obj,separators=(',',':'))+'\n'
    if args.write:path.write_text(s)
    assert json.loads(path.read_text())==obj
    print('PASS F pulse coverage 504000 channel decisions, 9 scenarios x 2 capacitances x 14 widths x 2 channels x 1000 starts')
