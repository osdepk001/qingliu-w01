"""W01 / rev D. Units mm, top view, Y down. One source for both EDA sheets."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Pin:
    no: int
    name: str
    net: str
    x: float
    y: float
    dia: float
    drill: float

@dataclass
class Component:
    value: str
    package: str
    pins: list
    outline: tuple    # x, y, w, h. LED uses centre + radius
    refpos: tuple

parts = {}
mounts = [(5,5),(85,5),(85,55),(5,55)]
# Classic Nano viewed from above, USB left. 1 = TX, 16 = D13.
digital = "D12 D11 D10 D9 D8 D7 D6 D5 D4 D3 D2 GND RST RX TX".split()
analog  = "D13 3V3 AREF A0 A1 A2 A3 A4 A5 A6 A7 5V RST GND VIN".split()
use = dict(D4="READY",D3="SAMPLE",D2="RANGE",GND="GND",A0="ADC_A",A1="ADC_B",**{"5V":"V5"})
pins = []
for row, labels in enumerate([digital,analog]):
    for i,name in enumerate(labels):
        pins.append(Pin(16+i if row else 15-i, name, use.get(name,""),
                        round(5.08+2.54*i,2), (22.38,37.62)[row],1.80,1.05))
parts['U1'] = Component('Nano Classic 5V','NANO-2X15-P2.54-W15.24',pins,(0.7,20.45,44.3,19.1),(4,26))
def pair(ref,value,package,a,b,xy,dia,drill,box,label):
    legs = ('A','K') if ref[0]=='D' else ('1','2')
    parts[ref]=Component(value,package,[Pin(i+1,legs[i],n,*xy[i],dia,drill)
                                for i,n in enumerate((a,b))],box,label)
def resistor(i,x,y,a,b,value):
    pair('R'+str(i),value,'AXIAL-P10.16',a,b,[(x,y),(x+10.16,y)],1.8,0.9,
         (x+1.58,y-1.35,7,2.7),(x+3.98,y+0.64))
for i,(x,net,col) in enumerate([(22,'READY','GREEN'),(40,'SAMPLE','BLUE'),(58,'RANGE','AMBER')],1):
    anode = 'LED'+str(i)
    resistor(i,x-8.89,16.5,net,anode,'1k')
    pair('D'+str(i),col,'LED-D5-P2.54-A1',anode,'GND',[(x+1.27,10),(x-1.27,10)],
         1.8,1,(x,10,3.05),(x-7.2,10.7))

for i,(ch,y) in enumerate([('A',12),('B',37)],1):
    comps = [Pin(j+1,name,net,82,y+5.08*j,3,1.50)
             for j,(name,net) in enumerate([('-','GND'),('+','V'+ch),('SIG','IN_'+ch)])]
    parts['J'+str(i)] = Component('INPUT '+ch,'TERM-3P-P5.08-R',comps,
                                  (77.5,y-2.54,9.6,15.24),(78.1,y+3.18))
    resistor(4 if i==1 else 6,48,49 if i==1 else 55,'ADC_'+ch,'IN_'+ch,'4.7k')
    resistor(5 if i==1 else 7,27,55 if i==1 else 49,'ADC_'+ch,'GND','22k')
    cx,gx = (12.7,10.16) if i==1 else (21.5,24.04)
    pair('C'+str(i),'4.7u','MLCC-P2.54','ADC_'+ch,'GND',[(cx,44.5),(gx,44.5)],
         1.75,.9,(min(cx,gx)-1.45,42.9,5.44,3.2),(min(cx,gx),48.5))
    pair('C'+str(i+2),'100n','MLCC-P2.54','V'+ch,'GND',[(71.7,y+5.08),(71.7,y+2.54)],
         1.75,.9,(70.1,y+1.09,3.2,5.44),(70.4,y-0.1))
    fx,fy = (62.35,17.08) if i==1 else (48,35.3)
    pair('F'+str(i),'PPTC 50mA','PPTC-RADIAL-P5.08','V5','V'+ch,[(fx,fy),(round(fx+5.08,2),fy)],
         1.75,.90,(fx-1.56,fy-1.65,8.2,3.3),(fx+1.56,fy+.6))

traces = []
def track(net,layer,*points):
    width = .64 if net in ('V5','VA','VB','GND') else .38
    traces.append((net,layer,width,points))
track('READY',1,(25.40,22.38),(25.40,20.4),(23,18),(14.61,18),(13.11,16.5))
track('SAMPLE',1,(27.94,22.38),(27.94,19.67),(31.11,16.5))
track('RANGE',1,(30.48,22.38),(30.48,20.48),(32,18.96),(46.65,18.96),(49.11,16.5))
for i,x in enumerate([23.27,41.27,59.27],1):
    track('LED'+str(i),1,(x,16.5),(x,10))
track('GND',2,(20.73,10),(20.73,6),(38.73,6),(56.73,6),(56.73,10))
track('GND',2,(38.73,6),(38.73,10),(38.73,16.67),(33.02,22.38),(33.02,30),
      (38.1,35.08),(38.1,37.62),(38.1,41))
track('GND',1,(38.1,37.62),(38.1,41),(37.16,41.94),(37.16,49))
track('GND',2,(37.16,49),(37.16,55))
track('GND',2,(10.16,44.5),(10.16,42),(11.16,41),(20.54,41),(24.04,44.5),
      (27.54,41),(38.1,41))
track('GND',2,(38.1,37.62),(45.72,30),(60,30),(69.7,20.3),(69.7,16.54),
      (71.7,14.54),(74.24,12),(82,12))
track('GND',2,(60,30),(69.54,39.54),(71.7,39.54),(74.24,37),(82,37))
track('V5',1,(33.02,37.62),(33.02,34.02),(36.04,31),(48,31),(54,31),(62.35,22.65),(62.35,17.08))
track('V5',1,(48,31),(48,35.3))
track('VA',1,(67.43,17.08),(71.7,17.08),(82,17.08))
track('VB',2,(53.08,35.3),(59.86,42.08),(71.7,42.08),(82,42.08))
track('IN_A',1,(82,22.16),(73.16,22.16),(58.16,37.16),(58.16,49))
track('IN_B',1,(82,47.16),(74,47.16),(66.16,55),(58.16,55))
track('ADC_A',1,(12.7,37.62),(12.7,44.5),(12.7,47),(20.7,55),(27,55),
      (29,53),(39,53),(43,49),(48,49))
track('ADC_B',1,(15.24,37.62),(15.24,39.24),(20.5,44.5),(21.5,44.5),(26,49),(27,49))
track('ADC_B',2,(27,49),(29,47),(39,47),(47,55),(48,55))
