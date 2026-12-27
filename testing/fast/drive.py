"""Check externally obtained, nonclinical bench data. Never accesses a device.

Inputs are independent measurements at one steady operating point per row.
No bundled measurement is treated as evidence of a physical qualification.
"""
import argparse,csv,io,math,sys
from pathlib import Path
FIELDS='channel,point,rail_V,unloaded_V,sink_uA,at_sink_V,source_uA,at_source_V,uncertainty_mV'
POINTS={'low':(0,.15),'mid':(.95,1.25),'high':(2.15,2.30)}
def check(text):
    data=csv.reader(io.StringIO(text),strict=True)
    if next(data,None)!=FIELDS.split(','):raise ValueError('需要原始表头')
    seen=set()
    for lineno,row in enumerate(data,2):
        if len(row)!=9:raise ValueError('第 %d 行列数错误'%lineno)
        ch,k=row[:2]
        if ch not in ('A','B') or k not in POINTS or (ch,k) in seen:
            raise ValueError('第 %d 行通道、点名或重复错误'%lineno)
        seen.add((ch,k))
        v,y,i,a,j,b,u=map(float,row[2:])
        if not all(math.isfinite(z) for z in (v,y,i,a,j,b,u)):
            raise ValueError('非有限数值')
        if not (4.5<=v<=5.25 and POINTS[k][0]<=y<=POINTS[k][1] and
                0<=u<=2 and 0<=a<=2.32 and 0<=b<=2.32):
            raise ValueError('第 %d 行超出模型域'%lineno)
        # Current is the magnitude at the output terminal. Source current near
        # zero volts is not physically meaningful; permit exactly zero there.
        if not 15.2<=i<=17 or not ((k=='low' and y<=.015 and j==0 and b==y) or
                                   max(.01,1e6*y/348480)<=j<=8):
            raise ValueError('第 %d 行负载覆盖不足或超出核验域'%lineno)
        for mag,drop in [(i,a-y),(j,y-b)]:
            if mag and (drop*1000 < -u or abs(drop)*1000+u>mag):
                raise ValueError('第 %d 行超出 1 kΩ 静态假设或极性不符'%lineno)
    if len(seen)!=6:raise ValueError('需要 A、B 两路各三个独立点')
    return len(seen)
def fixture():
    rows=[FIELDS]
    for c in 'AB':
        for p,y in zip(POINTS,[.08,1.1,2.28]):
            rows.append('%s,%s,5,%g,16,%g,7,%g,1'%(c,p,y,y+.008,y-.0035))
    return '\n'.join(rows)+'\n'
def test():
    s=fixture()
    if check(s)!=6:raise AssertionError()
    bad=[s.replace(',16,',',14,'),s.replace(',16,',',nan,'),s.replace(',7,',',6,'),
         s.replace('2.288','2.31'),s.replace('1.108','1.03'),s.replace(',5,',',4.1,'),
         s.replace('B,low','A,low'),s.rsplit('\n',2)[0],s.replace('1.0965','1.01'),
         s.replace(',7,',',0,'),s.replace('0.088','inf'),s+'\n',s.replace('point','x')]
    for n,t in enumerate(bad):
        try:check(t)
        except ValueError:continue
        raise AssertionError(n)
    print('PASS F static load file gate, six synthetic points and',len(bad),'rejections. No measurements.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--self-test',action='store_true')
    g.add_argument('--header',action='store_true')
    g.add_argument('--file',type=Path)
    a=p.parse_args()
    if a.self_test:test()
    elif a.header:print(FIELDS)
    else:
        try:
            if not a.file.is_file() or a.file.stat().st_size>16384:raise ValueError('仅限小型普通文件')
            n=check(a.file.read_text(encoding='utf-8-sig'))
        except (ValueError,OSError,csv.Error) as exc:sys.exit('数据不足或不满足假设。'+str(exc))
        print(n,'个记录符合指定静态假设。来源、动态响应和实物安全仍需独立核实。')
