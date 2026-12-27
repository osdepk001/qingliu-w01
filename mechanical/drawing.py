"""A4 mechanical fit template. Print at 100 %, confirm with 50 mm scale."""
from build import *

def write():
    svg=['''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<title>清流 W01　装配与实寸校对</title>
<style>text{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;fill:#15394c;font-size:3px}
.h1{font-size:6.2px;font-weight:bold}.h2{font-size:3.7px;font-weight:600}.note{fill:#477184;font-size:2.7px}.dim{font-size:2.75px;fill:#00786c}.small{font-size:2.5px}
</style>
<rect width="210" height="297" fill="white"/>
<defs><pattern id="hatch" width="1.5" height="1.5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1.5" height="1.5" fill="#e8efef"/><path d="M0,0V1.5" stroke="#a4b9bb" stroke-width=".4"/></pattern></defs>''']
    def text(x,y,s,cls='',anchor='start',rot=0):
        svg.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}" transform="rotate({rot} {x} {y})">{s}</text>')
    def rec(x,y,w,h,r=0,color='none',line='#325269',lw=.3,more=''):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}" stroke="{line}" stroke-width="{lw}" {more}/>')
    def ln(x,y,u,v,color='#78949f',lw=.2,dash=''):
        svg.append(f'<path d="M{x} {y}L{u} {v}" stroke="{color}" stroke-width="{lw}" stroke-dasharray="{dash or "none"}"/>')
    def circ(x,y,r,color='none',stroke='#325269',lw=.25):
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="{lw}"/>')
    def dim(x,y,l,txt,vert=False):
        svg.append(f'<g transform="translate({x},{y}) rotate({-90 if vert else 0})">')
        for u in (0,l):
            ln(u,-1.6,u,1.6)
            ln(u-.8,.8,u+.8,-.8,'#00786c',.3)
        ln(0,0,l,0,'#00786c')
        text(l/2,-.8,txt,'dim','middle')
        svg.append('</g>')
    def cross(x,y,r):
        ln(x-r,y,x+r,y);ln(x,y-r,x,y+r)
    text(10,14,'清流 W01　机械装配与实寸校对','h1')
    text(10,20,'REV D　/　干区电子盒　·　独立双杯托　·　非医疗教学','note')
    dim(149,13,50,'50 mm')
    text(174,19,'A4 原始尺寸打印，先核尺','note','middle')
    ln(10,24,200,24)
    text(10,31,'01　主盒与主板 · 正投影叠图','h2')
    text(130,31,'02　可选调理板盒','h2')
    # Main case top view
    svg.append('<g transform="translate(17 57)">')
    x0,y0,x1,y1,r=MAIN['rect']
    rec(x0,y0,x1-x0,y1-y0,r,'url(#hatch)')
    rec(x0+WALL,y0+WALL,x1-x0-2*WALL,y1-y0-2*WALL,r-WALL,'white')
    for side,a,b,z,f in MAIN['windows']:
        rec(x0-.3 if side=='L' else x1-WALL-.3,a,WALL+.6,b-a,0,'#cfeae7','none')
    for x,y in MAIN['bosses']:
        circ(x,y,MAIN['radius'],'#e7eff2')
        circ(x,y,CLEARANCE/2,'white')
        cross(x,y,2.4)
    rec(0,0,90,60,0,'#f2faf9','#0d8075')
    for x,y in PCB_HOLES:
        circ(x,y,3.8,'none','#84acab')
        circ(x,y,MOUNT/2,'white')
        cross(x,y,2.2)
    for (x,y),col,tag in zip(LEDS,['#40c396','#30adef','#f5b344'],['D1','D2','D3']):
        circ(x,y,LED_WINDOW/2,'#fff')
        circ(x,y,2.5,col,'none')
        text(x-1,y+8,tag,'small','middle')
    rec(.7,20.45,44.3,19.1,.7,'#e7eff5')
    rec(-1,26,9,8,.6,'white')
    text(26,31,'U1　Nano','h2','middle')
    text(3.5,31,'USB','small','middle')
    for k,(xx,yy) in enumerate([(60.79,15.43),(46.44,33.65)],1):
        rec(xx,yy,8.2,3.3,.3,'#faedc0')
        text(xx+4.1,yy+2.4,'F'+str(k),'small','middle')
    text(45,-5,'上盖　4 × Ø4.0','note','middle')
    text(45,67,'主板　90 × 60　·　4 × Ø3.6','note','middle')
    text(43,46,'观察窗　3 × Ø9','small','middle')
    text(43,51,'D1 → D3　绿 / 蓝 / 琥珀','note','middle')
    for n,y in enumerate([9.46,34.46],1):
        rec(77.5,y,9.6,15.24,.4,'#d3e9e6')
        for i in range(3):
            circ(82,y+2.54+5.08*i,1.50,'#d4b577')
            circ(82,y+2.54+5.08*i,.75,'white')
        text(75,y+8.5,'J'+str(n),'','end')
    for ya,yb in TIE_Y:
        rec(96,ya,14,yb-ya,0,'#e1eeee')
        rec(TUNNEL[0][0],ya,4.4,yb-ya,0,'#9fcac7')
        for t in [x for x,z in SUPPORT if z==13.6]: ln(t,ya,t,yb)
        for k in [-1,0,1]:
            v=(ya+yb)/2+5.08*k
            ln(87.2,v,110.,v,'#18766f',.28)
    dim(-6,-19,116,'116（含过线台）')
    dim(-10,74,88,'88',True)
    dim(5,79,80,'80')
    dim(70,55,50,'50',True)
    svg.append('</g>')
    # Auxiliary case
    svg.append('<g transform="translate(133 43)">')
    rec(0,0,68,88,4.8,'url(#hatch)')
    rec(WALL,WALL,68-2*WALL,88-2*WALL,4.8-WALL,'white')
    for x,y in AUX['bosses']:
        circ(x,y,AUX['radius'],'#e7eff2')
        circ(x,y,CLEARANCE/2,'white')
        cross(x,y,2.4)
    for side,a,b,z,t in AUX['windows']:
        rec(-.3 if side=='L' else 68-WALL-.3,a,WALL+.6,b-a,0,'#cfeae7','none')
    rec(6,42.8,56,2.4,0,'url(#hatch)')
    for n,y in enumerate([6.6,49.4]):
        rec(13,y,42,32,0,'#f2faf9','#0d8075',.3,'stroke-dasharray="1.5 1"')
        text(34,y+15,'板卡 '+('A' if n==0 else 'B')+'　42 × 32','','middle')
        text(34,y+21,'待实物复核','note','middle')
    dim(0,-5,68,'68')
    dim(-4,88,88,'88',True)
    dim(7,93,54,'54')
    svg.append('</g>')
    text(10,144,'03　侧窗剖面 · 沿 J1 中脚，Y = 17.08','h2')
    text(109,144,'Z 从盒底向上量。虚线为板柱投影，端子及线材仅示意。','note')
    # 1:1 main vertical stack
    svg.append('<g transform="translate(15 151)">')
    rec(0,0,102,2.4,0,'#aad0cc');rec(0,40,102,2.4,0,'url(#hatch)')
    rec(0,31.4,2.4,8.6,0,'url(#hatch)')
    rec(99.6,32.4,2.4,7.6,0,'url(#hatch)')
    rec(.6,2.4,1.8,2.,0,'#aad0cc')
    rec(99.6,2.4,1.8,14.,0,'#aad0cc')
    for x in [11,91]:
        rec(x-3.8,32,7.6,8,0,'#f7faf9','#699297',.18,'stroke-dasharray="1 .6"')
    rec(83.5,20.4,9.6,10,0,'#d3e9e6')
    text(88.3,26.5,'J1','small','middle')
    text(8,19,'USB 窗','note')
    rec(6,30.4,90,1.6,0,'#188173')
    for loop,color in [(SUPPORT,'#d6e8e7'),(TUNNEL,'white')]:
        pts=' '.join(f'{x+6},{42.4-z}' for x,z in loop)
        svg.append(f'<polygon points="{pts}" fill="{color}" stroke="#325269" stroke-width=".25"/>')
    svg.append('<path d="M93.3 26.45 C100 26.45 105 27.8 110 27.8 H117.25" fill="none" stroke="#398373" stroke-width="1.95"/>')
    rec(110.15,26,2.5,.8,0,'#1c5464','none')
    rec(110.15,34.4,2.5,.9,0,'#1c5464','none')
    text(109,19,'扎带孔','small','middle')
    ln(109,20,111.4,33)

    text(51,12,'板面至盖内侧　28','','middle')
    text(51,19,'PCB 顶面高度　12','note','middle')
    text(51,25,'PCB 厚　1.6','note','middle')
    text(51,37,'板下　8','','middle')
    dim(-4,42.4,42.4,'42.4',True)
    svg.append('</g>')
    text(134,154,'开窗宽 × 高　/　Z 范围','h2')
    for i,s in enumerate(['USB　28 × 27　/　11–38','J1、J2　21 × 16　/　10–26','调理盒每侧两窗　24 × 23　/　3–26','主盒板柱、盖柱预留 Ø2.5 底孔','攻 M3 × 0.5 螺纹，配 M3 × 8 盘头螺钉','板上加 0.5 厚绝缘垫片，外径 ≤ 6.5']):
        text(134,161+i*6.3,s,'note' if i>2 else '')
    text(10,202,'04　定位托 · 另置于接水盘内','h2')
    text(198,202,'外廓 170 × 88 × 12.4　·　环高 10　·　杯位中心距 85','note','end')
    # The 88 mm high tray needs extra paper margin. Draw top half at 1:1 plus centrelines.
    svg.append('<g transform="translate(20 208)">')
    # Crop lower segment to keep an A4-safe drawing border at y=281.
    svg.append('<clipPath id="crop"><rect x="-1" y="-1" width="172" height="70"/></clipPath><g clip-path="url(#crop)">')
    rec(0,0,170,88,14,'#f8fbfc')
    for i,(x,y) in enumerate(CUPS):
        circ(x,y,CUP/2+WALL,'url(#hatch)')
        circ(x,y,CUP/2,'white')
        circ(x,y,35,'none','#a4c9c5')
        cross(x,y,3)
        text(x,y-13,'杯位 '+('A' if i==0 else 'B'),'h2','middle')
        text(x,y-7,'环内 Ø74　·　杯底 ≤ Ø70','note','middle')
    for x in [14,95,99]: rec(x,6,1.8,7,0,'#215a65','none')
    dim(CUPS[0][0],CUPS[0][1]+13,85,'85')
    svg.append('</g>')
    for x in range(0,170,5):
        ln(x,69,x+2.5,67.7);ln(x+2.5,67.7,x+5,69)
    svg.append('</g>')
    text(10,285,'投影单位均为 mm。杯托下半部截短显示。打印时关闭缩放和页眉页脚，示意元件仅用于核对方向。','note')
    text(10,290,'仅供清水与食盐水教学演示。盒体没有防水设计，所有电路须远离盛水区。','note')
    svg.append('</svg>')
    (HERE/'assembly.svg').write_text('\n'.join(svg)+'\n',encoding='utf-8')
if __name__=='__main__': write()
