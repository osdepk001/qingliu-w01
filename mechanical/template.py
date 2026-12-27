"""Render an A4 dry fit paper guide directly from board and case coordinates."""
from build import MAIN,TIE_Y,WALL,TOP,CLEARANCE,PILOT,LED_WINDOW,HERE
from fit import placed_board

def write():
    b=placed_board()
    out=['''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<title>W01 Rev D · 实寸纸模</title>
<rect width="210" height="297" fill="white"/>
<g font-family="PingFang SC,Microsoft YaHei,sans-serif" fill="#163a4d">''']
    def text(x,y,s,size=3,anchor='start',color='#163a4d',weight=400):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{s}</text>')
    def line(x,y,a,b,color='#82a5ad',w=.15):
        out.append(f'<path d="M{x} {y} L{a} {b}" fill="none" stroke="{color}" stroke-width="{w}"/>')
    def rect(x,y,w,h,r=0,fill='none',stroke='#206579',sw=.2):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def circle(x,y,d,fill='none',stroke='#206579',w=.16):
        out.append(f'<circle cx="{x}" cy="{y}" r="{d/2}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')
    def cross(x,y,r=2.4):
        line(x-r,y,x+r,y);line(x,y-r,x,y+r)
    def ticks(x,y,w,h):
        for i in range(0,w+1,5): line(x+i,y,x+i,y+(1.25 if i%10 else 2.5))
        line(x,y,x+w,y,'#186e74',.24);line(x,y,x,y+h,'#186e74',.24)
        for i in range(0,h+1,5): line(x,y+i,x+(1.25 if i%10 else 2.5),y+i)
    teal='#087a72'
    text(12,15,'清流 W01　试装纸模',6.4,weight=650)
    text(12,21,'REV D   /   1 : 1   /   毫米　·　断电校对，仅供核对大致尺寸与方向',3,color='#536f7e')
    text(196,14,'A4　100% 原始尺寸打印',3.4,'end',teal,600)
    text(196,20,'关闭页眉页脚与自动缩放',3,'end')
    line(12,26,198,26)
    text(12,34,'01　主板元件面 · 90 × 60',4,weight=650)
    text(123,34,'引脚和安装孔',4,weight=650)
    out.append('<g transform="translate(19,40)">')
    rect(0,0,90,60,0,'#fafdfd','#15394b',.24)
    for x,y,d in b['mounts']:
        circle(x,y,7.6,'#f4f7f7','#879ca3')
        circle(x,y,6.5,'white','#6a9695')
        circle(x,y,d,'white','#1c4050')
        cross(x,y)
    for key,p in b['parts'].items():
        if key[0]=='D':
            x,y,r=p['body']
            circle(x,y,r*2,'#e8f6f3')
            text(x-4.2,y+.9,key,2.3,'end')
            text(x+4.4,y+.95,'+',3,'middle',teal)
        else:
            x,y,w,h=p['body']
            rect(x,y,w,h,.3,'#edf5f6','#6796a1',.18)
            if key=='U1':
                text(22.85,29,'U1   /   NANO',2.8,'middle',teal,600)
                text(22.85,33.2,'← USB',2.7,'middle',teal)
                for xx,yy,s in [(5.08,26.65,'D12'),(5.08,34.75,'D13'),(40.64,26.65,'TX'),(40.64,34.75,'VIN')]:
                    text(xx,yy,s,2.25,'middle')
            elif key[0]=='F':text(x+w/2,y-1,key,2.15,'middle')
            elif key[0]=='R': text(x+w/2,y+h/2+.75,key,2.05,'middle')
            elif key[0]=='J':
                text(x-1.5,y+h/2+1,key,2.65,'end')
                for j,c in enumerate(['G','+','IN']):text(x+7.6,y+3.35+j*5.08,c,1.95,'middle')
            elif key[0]=='C':
                if w>h:text(x+w/2,y+h+2.9,key,2.15,'middle')
                else:text(x+w/2,y-1,key,2.15,'middle')
        for x,y,d,h,_ in p['pads'].values():
            circle(x,y,d,'#d2ab68','none')
            circle(x,y,h,'white','#143b4d',.12)
            circle(x,y,.12,'#0f4357','none')
    out.append('</g>')
    for k,s in enumerate(['元件　　孔径　　相邻脚距','U1　　  1.05　　 2.54 × 15.24','R1–7　  0.90　　 10.16','C1–4　  0.90　　 2.54','D1–3　  1.00　　 2.54','J1–2　  1.50　　 5.08','F1–2　  0.90　　 5.08','板孔　　 3.60　　 80 × 50','外圈为 Ø7.6 柱，内圈为 Ø6.5 垫片。','端子孔大于推荐 Ø1.30，先试焊。','纸模不能判断孔径公差和插合松紧。']):
        text(123,42+5.75*k,s,2.9,color=teal if k==0 else '#183d51',weight=600 if k==0 else 400)
    line(12,106,198,106)
    text(12,114,'02　盒体与盖板 · 顶视叠图',4,weight=650)
    text(123,114,'装配核对',4,weight=650)
    out.append('<g transform="translate(19,134)">')
    x0,y0,x1,y1,r=MAIN['rect']
    rect(x0,y0,x1-x0,y1-y0,r,'#e3eef0')
    rect(x0+WALL,y0+WALL,x1-x0-2*WALL,y1-y0-2*WALL,r-WALL,'white')
    rect(0,0,90,60,0,'none','#9dafb6')
    for x,y in MAIN['bosses']:
        circle(x,y,2*MAIN['radius'],'#e8f6f3')
        circle(x,y,CLEARANCE,'white')
        circle(x,y,PILOT,'white','#345c75')
        cross(x,y)
    for x,y,d in b['mounts']:
        circle(x,y,7.6,'#e8f6f3')
        circle(x,y,d,'white')
        circle(x,y,PILOT,'white','#345c75')
        cross(x,y)
    for n,(x,y) in enumerate(MAIN['leds']):
        circle(x,y,LED_WINDOW,'#eff7f7')
        circle(x,y,5,'white')
        cross(x,y,3.25)
        text(x,y+9,['D1','D2','D3'][n],2.5,'middle')
    for n,(side,a,z,*_) in enumerate(MAIN['windows']):
        rect(x0 if side=='L' else x1-WALL,a,WALL,z-a,0,'#4fbbb0','none')
        text(2 if n==0 else 88,(a+z)/2+.8,['USB','J1','J2'][n],2.8,'start' if n==0 else 'end',teal)
    for lo,hi in TIE_Y:
        rect(96,lo,14,hi-lo,0,'#e6f1f0')
        rect(103.2,lo,4.4,hi-lo,0,'#c1e2df')
        for j in [-1,0,1]:
            y=(lo+hi)/2+j*5.08
            line(94.5,y,110,y,teal,.21)
    text(45,32,'←　80　→',3.5,'middle',teal,600)
    text(45,39,'板孔中心距　80 × 50',2.8,'middle')
    text(45,45,'盖孔中心距　70 × 72',2.8,'middle')
    out.append('</g>')
    for k,s in enumerate(['四个板孔全部对中后再装螺钉。','M3 对 Ø3.6 板孔单边余 0.30。','先试装，禁止强拉主板或扩铣焊孔。','USB 窗净宽 28，Z 为 11–38。','端子窗口各宽 21，Z 为 10–26。','三个观察窗 Ø9，灯身 Ø5。','扎带孔 4.4 × 3.0，顶部另留斜顶。']):
        text(132,123+6*k,s,2.9)
    ticks(132,167,60,30)
    text(162,177,'横 60 mm',3,'middle',teal)
    text(136,196,'纵 30 mm',3,color=teal)
    line(12,214,198,214)
    text(12,222,'03　双杯中心距与外沿检查',4,weight=650)
    for x in [58,143]:
        cross(x,252,4)
        for y in (239,265):
            line(x,y-2,x,y+2,teal)
        text(x,233,'杯位 '+('A' if x==58 else 'B'),2.7,'middle',teal)
    line(58,239,143,239)
    text(100.5,237,'85',2.8,'middle')
    for x in [62.5,138.5]:line(x,263,x,267,teal)
    line(62.5,265,138.5,265)
    text(100.5,263,'76',2.8,'middle')
    text(100.5,253,'中心十字为名义位置',3,'middle')
    text(12,277,'杯底 Ø65 时两杯中心可能靠近到 76。杯身及上沿建议不超过 Ø74，探头夹分别朝外。',3)
    text(12,284,'仅供干区试装。打印与纸张变形会造成误差，最终以卡尺、实物和厂商尺寸图为准。',3,color=teal)
    out.append('</g></svg>')
    (HERE/'template.svg').write_text('\n'.join(out)+'\n',encoding='utf-8')
if __name__=='__main__': write()
