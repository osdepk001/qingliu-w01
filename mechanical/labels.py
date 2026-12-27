"""Optional A4 panel markings, same axes as the lid. No CAD changes."""
from build import HERE,MAIN,AUX,CLEARANCE,LED_WINDOW
def write():
    ink='#133a4b'
    pale='#edf6f5'
    gray='#48697a'
    teal='#08796f'
    edge='#5b808b'
    a=['''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<title>清流 W01 Rev D · 面盖标识和干区接线卡</title>
<rect width="210" height="297" fill="white"/>
<g font-family="PingFang SC,Microsoft YaHei,sans-serif">''']
    def txt(x,y,s,size=3,col=ink,w=400,align='start'):
        a.append(f'<text x="{x}" y="{y}" fill="{col}" font-weight="{w}" text-anchor="{align}" font-size="{size}">{s}</text>')
    def rect(x,y,w,h,r=0,col='white',stroke='none',lw=.2):
        a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}" stroke="{stroke}" stroke-width="{lw}"/>')
    def dot(x,y,r,c,stroke='none',lw=.16):
        a.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{stroke}" stroke-width="{lw}"/>')
    def line(x,y,u,v,c=edge,lw=.2):
        a.append(f'<path d="M{x},{y} L{u},{v}" stroke="{c}" stroke-width="{lw}" fill="none"/>')
    def start(x,y):
        a.append(f'<g transform="translate({x} {y})">')
    def end():a.append('</g>')
    def screws(spec):
        x0,y0,x1,y1,_=spec['rect']
        for x,y in spec['bosses']:
            xx,yy=x-x0,y-y0
            dot(xx,yy,3.8,'white',edge)
            dot(xx,yy,CLEARANCE/2,'none','#9aaeb5')
            line(xx-1,yy,xx+1,yy)
            line(xx,yy-1,xx,yy+1)
    txt(12,15,'清流 W01　面盖标识与干区接线卡',5.7,ink,650)
    txt(12,22,'REV D　/　选用标识　·　尺寸单位为毫米',3,gray)
    line(147,14,197,14,teal,.35)
    line(147,12,147,16,teal)
    line(197,12,197,16,teal)
    txt(172,12,'50 mm',3,teal,600,'middle')
    txt(197,22,'A4　100% 原始尺寸打印',3,gray,400,'end')
    txt(12,32,'01　主机面盖　102 × 88',3.5,ink,600)
    txt(130,32,'02　调理板盒　68 × 88',3.5,ink,600)
    start(12,36)
    rect(0,0,102,88,6,'#f5f9fa',edge,.22)
    rect(3,3,96,82,4,'none','#b2cacc',.22)
    txt(51,10,'清流  W01　 /　双路采集',3.5,ink,650,'middle')
    for j,((x,y),col,msg) in enumerate(zip(MAIN['leds'],['#00976d','#147ec2','#ce811d'],['启动','采样','范围'])):
        x-=MAIN['rect'][0];y-=MAIN['rect'][1]
        dot(x,y,6.4,col)
        dot(x,y,5.2,'white',edge)
        dot(x,y,LED_WINDOW/2,'none','#b2cacc')
        txt(x,35,f'D{j+1}  '+msg,2.55,ink,550,'middle')
    rect(3,36.5,13.4,15,1.5,ink)
    txt(9.7,43.5,'USB',3.25,'white',650,'middle')
    txt(9.7,48.2,'←',4,'white',600,'middle')
    for k,mid in enumerate([31.08,56.08]):
        rect(79,mid-9,20,18,2,[teal,ink][k])
        txt(89,mid-2.2,'J'+str(k+1)+'   '+('A' if k==0 else 'B')+'  →',3.3,'white',650,'middle')
        txt(89,mid+4,'G / + / IN',2.8,'white',450,'middle')
    rect(21.6,43,50,19,2,'#dfefef')
    txt(46.6,49.8,'清水与食盐水教学',3.7,teal,650,'middle')
    txt(46.6,56.4,'仅限干区　·　断电接线',2.8,ink,450,'middle')
    txt(51,72,'右侧端子从上到下均为  G　+　IN',3,ink,600,'middle')
    txt(51,81,'非医疗用途　/　REV D',2.75,gray,450,'middle')
    screws(MAIN);end()
    start(130,36)
    rect(0,0,68,88,4.8,'#f6fafb',edge,.22)
    txt(34,8.2,'W01　/　调理板盒',3.4,ink,650,'middle')
    for j,cy in enumerate([23,65]):
        col=[teal,ink][j]
        rect(4,cy-10.5,60,21,2.2,col)
        txt(10,cy+3.2,'AB'[j],9,'white',650)
        txt(24,cy-.9,'试验通道' if j==0 else '空白对照',3.8,'white',650)
        txt(24,cy+5.3,'主板 J'+str(j+1)+'　/　探头 '+'AB'[j],2.8,'white')
    txt(34,43,'仅限干区　·　按标记识别线束',3,ink,550,'middle')
    txt(34,49,'两块板分别绝缘固定',2.8,gray,400,'middle')
    txt(34,82,'非医疗用途　/　REV D',2.65,gray,450,'middle')
    screws(AUX);end()
    txt(12,136,'03　干区接线卡　/　主板元件面朝上，USB 朝左',3.5,ink,600)
    start(12,141)
    rect(0,0,186,74,3,'white',edge,.22)
    for k in range(2):
        x=4+k*91
        col=[teal,ink][k]
        rect(x,4,87,48,2,pale)
        rect(x,4,87,11,2,col)
        txt(x+5,11,'J'+str(k+1)+'    /    '+('A　试验杯' if k==0 else 'B　空白对照杯'),4,'white',650)
        for j,(lab,sig) in enumerate([('G','GND　公共地'),('+',('VA' if k==0 else 'VB')+'　供电输出'),('IN',('IN_A' if k==0 else 'IN_B')+'　模拟信号输入')]):
            y=22+11*j
            dot(x+7,y,3.25,'white',col,.25)
            txt(x+7,y+1.1,str(j+1),3.1,col,650,'middle')
            txt(x+15,y+1.15,['上','中','下'][j],3.2,gray)
            txt(x+25,y+1.2,lab,3.5,col,650)
            txt(x+39,y+1.1,sig,3.1,ink)
    txt(93,60,'断开 USB 后再接线。两端子的正极各自供电，禁止外部反向供电。',3.5,ink,600,'middle')
    txt(93,67,'仅连接兼容调理板的三线口，探头经调理板接入。电子部件始终远离液体。',3.1,gray,400,'middle')
    end()
    txt(12,227,'04　杯位标识　/　置于接水盘外的干燥桌面',3.5,ink,600)
    for j in range(2):
        x=12+j*95
        col=[teal,ink][j]
        rect(x,232,91,22,2,'white',col,.28)
        rect(x+3,235,16,16,2,col)
        txt(x+11,246.4,'AB'[j],9.2,'white',650,'middle')
        txt(x+24,245.6,['试验杯　/　一条凸线','空白对照杯　/　两条凸线'][j],4.2,col,650)
    txt(12,266,'使用方法',3.6,ink,650)
    txt(12,272,'可直接照图做标记。贴面前先比对孔位，沿外框裁切，将白色圆区挖空，露出灯窗和螺钉。',3,gray)
    txt(12,278,'不要遮盖开口或压在线束上。辅助盒固定后核对 A、B 方向，放置顺序相反时同步更改标记。',3,gray)
    txt(12,284,'纸样不提供防液保护。以电路板丝印、引脚表和实际接头极性为准。',3,gray)
    a.append('</g></svg>')
    (HERE/'labels.svg').write_text('\n'.join(a)+'\n',encoding='utf-8')
if __name__=='__main__':write()
