"""Render explicit SVG views from the two exported Std files, independent of editor fonts."""
from html import escape
import re
from verify import D, readzip, split, xy, mm, loc
sch,pcb=readzip()
def save(name,items,w,h):
    header=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Arial,sans-serif" stroke-linecap="round" stroke-linejoin="round">'
    (D/(name+'.svg')).write_text('\n'.join([header,*items,'</svg>'])+'\n',encoding='utf8')
def line(points,color,w):
    coords=' '.join('%g,%g'%p for p in points)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{w}" points="{coords}"/>'
def txt(x,y,label,size,color,weight='normal',anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight or "normal"}" text-anchor="{anchor}" fill="{color}">{escape(label)}</text>'
def circle(x,y,r,color,stroke='none',wid=0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="{wid}"/>'
view=['<rect width="100%" height="100%" fill="white"/>']
for sh in sch:
    for seg in sh.split('#@$'):
        s=seg.split('~');t=s[0]
        if t=='T' and s[13]=='1':view.append(txt(s[2],s[3],s[12],int(s[7][:-2])*1.3,s[5],s[8],s[14]))
        elif t=='R': view.append(f'<rect x="{s[1]}" y="{s[2]}" width="{s[5]}" height="{s[6]}" stroke="{s[7]}" fill="{s[10]}"/>')
        elif t in ('PL','W'):view.append(line(xy(s[1]),s[2],s[3]))
        elif t=='O':view.append(f'<path d="{s[4]}" stroke="{s[5]}" stroke-width="1.5"/>')
        elif t=='J':view.append(circle(*s[1:5]))
        elif t=='N':view.append(txt(s[8],s[9],s[5],13,s[4],'bold',s[7]))
        elif t=='P':
            fields=seg.split('^^')
            d,c=fields[2].split('~')
            view.append(f'<path d="{d}" stroke="{c}" stroke-width="1.6"/>')
            for group,sz in zip(fields[3:5],[14,11]):
                a=group.split('~')
                if a[0]=='1':view.append(txt(a[1],a[2],a[4],sz,'#573C49',anchor=a[5]))
view.append(txt(60,1020,'W01   /   NON-MEDICAL     •     PROGRAMMATIC PREVIEW     •     REVIEW IN LCEDA BEFORE FABRICATION',13,'#587481'))
save('schematic',view,1430,1050)
bg='#0b4145';ink='#edf7e9'
for variant in ('pcb','assembly'):
    v=['<rect width="100%" height="100%" fill="#f3f7f6"/>',
       txt(60,56,'W01     /     '+('PCB    •    LAYERS 1 + 2' if variant=='pcb' else 'ASSEMBLY    •    TOP VIEW'),26,'#143e45','bold'),
       txt(1140,56,'90 × 60 mm     /     REV D',19,'#143e45','normal','end'),
       '<g transform="translate(60,94) scale(12)">','<rect width="90" height="60" fill="'+bg+'"/>']
    silk=[];pads=[];holes=[];cu={1:[],2:[]}
    for sh in pcb:
        for s in split(sh):
            t=s[0]
            if t=='TRACK':
                seq=[loc(*p) for p in xy(s[4])]
                if s[2] in ('1','2'):
                    layer=int(s[2])
                    cu[layer].append(line(seq,'#fca661' if layer==1 else '#58bada',mm(s[1])))
                elif s[2]=='3':silk.append(line(seq,ink,mm(s[1])))
            if t=='HOLE':
                x,y=loc(*s[1:3]);r=mm(s[3])
                holes.extend([circle(x,y,3.25,'none','#7badae',.12),circle(x,y,r,'#f3f7f6')])
            if t=='PAD':
                x,y=loc(*s[2:4]);d=mm(s[4])/2;r=mm(s[9])
                pads.append('<g><title>'+escape(s[8]+'   '+(s[7] or 'NC'))+'</title>'+circle(x,y,d,'#efc782')+circle(x,y,r,'#142d34')+'</g>')
            if t=='CIRCLE':silk.append(circle(*loc(*s[1:3]),mm(s[3]),'none',ink,mm(s[4])))
            if t=='TEXT':
                for seg in s[11].split('M ')[1:]:
                    silk.append(line([loc(*p) for p in xy(seg.replace(' L ',' '))],ink,mm(s[4])))
    if variant=='pcb':v.extend([*cu[2],*cu[1]])
    else:
        for x,col in zip([22,40,58],['#29bd81','#569ef4','#fca920']):
            v.append(circle(x,10,2.75,col))
        for x,y in [(60.79,15.43),(46.44,33.65)]:
            v.append(f'<rect x="{x}" y="{y}" width="8.2" height="3.3" rx=".4" fill="#9b6712"/>')
        for y in [9.46,34.46]:
            v.append(f'<rect x="77.5" y="{y}" width="9.6" height="15.24" fill="#287875"/>')
        v.append('<rect x="0.7" y="20.45" width="44.3" height="19.1" fill="#235670"/>')
    v.extend([*pads,*holes,*silk,'</g>'])
    if variant=='pcb':
        for x,col,s in [(66,'#eb884c','TOP'),(236,'#3890b8','BOTTOM'),(439,'#c79449','PTH')]:
            v.extend([circle(x,861,7,col),txt(x+20,867,s,17,'#25494d','bold')])
    else:v.append(txt(60,866,'USB LEFT     /     J1 + J2     GND   •   VA / VB OUT   •   SIGNAL IN',18,'#25494d','bold'))
    v.append(txt(1140,867,'WATER ONLY    /    NO MEDICAL USE',16,'#78422e','bold','end'))
    save(variant,v,1200,900)
