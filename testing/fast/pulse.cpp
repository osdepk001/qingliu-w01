// Synthetic one-channel transients against the real firmware thresholds.
// Each phase is anchored to a measured AVR8js edge and conversion start.
// Unit system = volts, kiloohms, nanofarads and microseconds.
#include "../../firmware/fast/Capture.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace w01f;
namespace {
#ifndef W01_GRID
#define W01_GRID 4
#endif
constexpr int step=W01_GRID;  // quarter-us integration grid
constexpr double dt=1.0/step, ref=5.*470/800, lead=0.02;
struct Node {double w,p,o;};
struct Trace {
    int edge,adc[2];
} trace[12];
struct Circuit {
    double a,b,c,d,e,f,g,re;
    Circuit(double voltage, double rs, double wireC, double bias) {
        // Backward Euler at the cable and the protected pin, implicit
        // diode with a 0.32 V knee, 800 ohm tangent + shared divider.
        const double cw=wireC/dt, cp=.025/dt;
        const double x=1/(cw+1/rs+1/22.);
        a=x*cw; b=x*voltage/rs; c=x/22.;
        re=1/(cp+1/330.+(1-c)/22.);
        d=cp*re; e=re*bias/330.; f=re/22.;
        g=re/(re+.8+330.*470/800/1000);
    }
    bool next(Node& s) const {
        double w0=a*s.w+b;
        double free=d*s.p+e+f*w0;
        double drop=std::max(0.,free-ref-.32)*g;
        s.p=free-drop;
        s.w=w0+c*s.p;
        double motion=(s.p-s.o)*dt/(dt+.16);
        s.o+=std::max(-.6*dt,std::min(.6*dt,motion));
        return s.o>ref+drop/re*(330.*470/800/1000)+lead;
    }
};
struct Scenario { const char *name; double source, r; };
int code(double x){return std::min(1023,std::max(0,int(1024*x/5.)));}
struct Hits {int adc=0,latch=0,both=0;};
void scan(Scenario fault, double cable, int width) {
    const Circuit active[2]={{fault.source,fault.r,cable,5},{fault.source,fault.r,cable,0}};
    const Circuit normal[2]={{1.1,1,cable,5},{1.1,1,cable,0}};
    Hits result[2];
    // Baseline at low phase equilibrium, well before the first test event.
    for(int start=0;start<1000;start++){
        Node s={1.1*352/353.,1.1*330/353.,1.1*330/353.};
        int on=step*start,off=on+step*width;
        bool latch=false;
        unsigned above=0;
        Channel x[2];
        int high[2]={};
        for(int n=0;n<10;n++){
            int sample[2]={};
            for(int t=trace[n].edge;t<trace[n+1].edge;++t){
                bool gt=((t>=on&&t<off)?active:normal)[n&1].next(s);
                above=gt?above+1:0;
                if(above>2*step)latch=true; // require a full two-us high plateau
                for(int j=0;j<2;j++) if(t+1==trace[n].adc[j]) sample[j]=code(s.o);
            }
            for(int j=0;j<2;j++){
                if(n&1)x[j].add(high[j],sample[j]); else high[j]=sample[j];
            }
            if(n%2 && trace[n+1].edge>=off+500*step)break;
        }
        for(int j=0;j<2;j++){
            bool hit=x[j].flags()!=0;
            result[j].adc+=hit; result[j].latch+=latch; result[j].both+=latch||hit;
        }
    }
    for(int j=0;j<2;j++)
        std::printf("%s %c %.0f %d %d %d %d\n",fault.name,'A'+j,cable*1000,width,
                    result[j].adc,result[j].latch,result[j].both);
}
}
int main(){
    for(auto &t:trace){
        int e,a,b;
        if(std::scanf("%d%d%d",&e,&a,&b)!=3)return 2;
        t.edge=(e*step+8)/16;
        t.adc[0]=(a*step+8)/16+12*step;
        t.adc[1]=(b*step+8)/16+12*step;
        if(!(e>=0&&a-e>2900&&b-a>1600&&b-e<5800))return 3;
    }
    if(trace[0].edge!=0)return 4;
    for(int n=1;n<12;n++)if(std::abs(trace[n].edge-trace[n-1].edge-500*step)>step)return 5;
    for(auto s:{Scenario{"control",1.1,1},{"open",0,1e9},{"up68",5,68},{"mid68",1.1,68},
                {"down68",0,68},{"mid10",1.1,10},{"rail",5,.1},{"over",12,.1},{"step",2.3,1}})
        for(double wire:{.15,1.0})
            for(int width:{1,2,5,10,20,50,100,200,400,500,750,1000,1500,2000})
                scan(s,wire,width);
}
