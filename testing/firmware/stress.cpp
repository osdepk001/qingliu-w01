// Run the actual Rev D sketch against a 64-bit event clock and a persistent
// virtual TX queue. Use separate formatting, extrema and table-based CRC oracles.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include "../../firmware/W01/W01.ino"

SerialModel Serial;
static uint64_t us;
static uint32_t rng, seed, step;
static bool led[5], outputs[5], referenceSet;
static int sample[64], reads, resetRead=-1;
static uint32_t conversion[64];
static const std::string header="seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16\r\n";
struct PowerLoss {};
#define CHECK(expr) do { if (!(expr)) { \
  std::cerr<<"seed="<<seed<<" step="<<step<<" us="<<us<<" failed: "<<#expr<<"\n"; \
  std::exit(1); } } while(false)

static uint32_t pick(uint32_t n) {
    rng ^= rng<<13; rng ^= rng>>17; rng ^= rng<<5;
    return rng%n;
}
// Timer0 at 16 MHz and /64 with delivered overflow interrupts.
static uint64_t ticks(uint64_t t) { return (t/1024)*128/125; }
uint32_t millis() { return static_cast<uint32_t>(ticks(us)); }
uint32_t micros() { return static_cast<uint32_t>(us)&~3U; }
void analogReference(uint8_t mode) { CHECK(mode==DEFAULT); referenceSet=true; }
void pinMode(uint8_t pin,uint8_t mode) { CHECK(2<=pin && pin<=4 && mode==OUTPUT); outputs[pin]=true; }
void digitalWrite(uint8_t pin,uint8_t level) {
    CHECK(pin<5 && outputs[pin] && level<=1); led[pin]=level;
}
int analogRead(uint8_t pin) {
    CHECK(referenceSet && reads<64 && pin==((reads%4)<2 ? A0 : A1));
    us+=conversion[reads];
    if (reads==resetRead) throw PowerLoss{};
    return sample[reads++];
}
void SerialModel::begin(unsigned long baud) { CHECK(baud==38400); lastUs=us; }
void SerialModel::drain() {
    CHECK(us>=lastUs);
    if (!frozen) {
        uint64_t credits=(us-lastUs)*3840+remainder; // 8N1, nominal 38400
        pending-=static_cast<int>(std::min<uint64_t>(pending,credits/1000000));
        remainder=pending ? credits%1000000 : 0;
    }
    lastUs=us;
}
int SerialModel::availableForWrite() {
    drain();
    return lastRoom=63-pending;
}
void SerialModel::write(const uint8_t* src,size_t n) {
    CHECK(int(n)+pending<=63);
    for(size_t i=0;i<n;++i) {
        if(int(i)==cut) throw PowerLoss{};
        bytes+=static_cast<char>(src[i]); ++pending;
    }
}

static void boot(uint64_t epoch=0) {
    us=epoch; reads=0; resetRead=-1; referenceSet=false;
    std::fill_n(led,5,false); std::fill_n(outputs,5,false);
    Serial=SerialModel{}; sequence=0; windowData=w01::Window{};
    flashing=false; flashStartMs=0; setup();
    CHECK(Serial.bytes==header && led[4] && !led[3] && !led[2]);
    Serial.bytes.clear();
    us+=99999; loop();
    CHECK(reads==0 && Serial.bytes.empty());
}

static unsigned crc(const char* s) {
    static const unsigned table[16]={
        0,0x1021,0x2042,0x3063,0x4084,0x50A5,0x60C6,0x70E7,
        0x8108,0x9129,0xA14A,0xB16B,0xC18C,0xD1AD,0xE1CE,0xF1EF};
    unsigned r=65535;
    while(*s) {
        r ^= unsigned(*s++)<<8;
        for(int i=0;i<2;++i) r=((r<<4)&65535)^table[r>>12];
    }
    return r;
}
struct Oracle {
    unsigned lo[2]={1023,1023},hi[2]={},mean[2]={},flags=0;
    Oracle() {
        for(unsigned c=0;c<2;++c) {
            double sum=0;
            for(int j=0;j<16;++j) {
                unsigned v=sample[4*j+2*c+1];
                CHECK(v<=1023);
                sum+=v;
                lo[c]=std::min(v,lo[c]); hi[c]=std::max(v,hi[c]);
                if (v<=5) flags|=1U<<(2*c);
                if (v>=1018) flags|=2U<<(2*c);
            }
            mean[c]=static_cast<unsigned>(std::floor(sum/16.+.5));
        }
    }
    std::string line(uint32_t id,uint32_t ms) const {
        char buf[64];
        int n=std::snprintf(buf,sizeof buf,"%lu,%lu,%u,%u,%u,%u,%u,%u,%u",
            static_cast<unsigned long>(id),static_cast<unsigned long>(ms),
            mean[0],mean[1],flags,lo[0],hi[0],lo[1],hi[1]);
        CHECK(n>0 && n<=54);
        unsigned check=crc(buf);
        CHECK(std::snprintf(buf+n,sizeof(buf)-n,",%04X\r\n",check)==7);
        return std::string(buf,static_cast<size_t>(n+7));
    }
};

static uint64_t ceil4(uint64_t t) { return (t+3)&~uint64_t(3); }
static void makeNoise() {
    const int edges[]={0,5,6,1017,1018,1023};
    for(int c=0;c<2;++c) {
        int base=pick(4)==0 ? edges[pick(6)] : int(pick(1024));
        bool noisy=pick(3)!=0;
        for(int j=0;j<16;++j) {
            const int k=4*j+2*c;
            int v=base+(noisy ? int(pick(49))-24 : 0);
            if(pick(137)==0) v=pick(2) ? 1023 : 0;
            sample[k]=1023-base; // wrong first conversion
            sample[k+1]=std::max(0,std::min(1023,v));
            conversion[k]=90+pick(151); conversion[k+1]=90+pick(71);
        }
    }
}

static void run(uint32_t initial, uint32_t cycles, bool resets) {
    const uint64_t epochMs=resets ? 0 : 4000000000ULL;
    rng=seed=initial; step=0; boot(epochMs*1000);
    uint32_t sent=0, skipped=0, delayed=0, slowADC=0, restart=0, wraps=0;
    uint32_t id=0, stall=0, alerts=0, clipped=0, recovered=0, late=0, invalid=0;
    uint64_t last=epochMs, elapsed=0, totalReads=0, valid=0;
    uint64_t blueUntil=0;
    uint32_t overlap=0;
    for (step=0; step<cycles; ++step) {
        if (resets && pick(5000)==0) {
            boot(); last=0; id=0; stall=0; blueUntil=0; ++restart;
        }
        uint64_t due=(last+100)*1000;
        reads=0; Serial.bytes.clear(); Serial.lastRoom=-1;
        if (us<due) {
            us=due-1;
            loop(); CHECK(reads==0 && Serial.bytes.empty());
            us=due;
        }
        us+=pick(320);
        if (pick(401)==0) us+=801000+pick(9000000);
        us=ceil4(us);
        const uint64_t t0=us, start=t0/1000;
        CHECK(start-last>=100);
        if (start-last>180) ++delayed;
        if ((start>>32)!=(last>>32)) ++wraps;
        elapsed+=start-last; last=start;
        Serial.drain();
        if (!stall && pick(1031)==0) stall=3+pick(22);
        Serial.frozen=(stall>0);
        if (stall) --stall;
        makeNoise();
        const unsigned fault=pick(2801);
        int badPair=fault==2 ? int(pick(15))+1 : int(pick(16));
        if(fault==0) { conversion[4*badPair+pick(4)]+=1000000+pick(1700000); ++slowADC; }
        if(fault==1) { sample[4*badPair+1+2*pick(2)]=pick(2) ? -1 : 1024; ++invalid; }
        if(fault==2) ++late;
        for(int j=0;j<16;++j) {
            if(j) {
                uint64_t target=t0+j*6250;
                us=target-1; loop(); CHECK(reads==4*j);
                us=ceil4(target)+4*pick(16);
                if(fault==2 && j==badPair) us+=504;
            }
            const bool blue=ticks(us)<blueUntil;
            if(j==0 && blue) ++overlap;
            loop();
            if(fault<=2 && j==badPair) break;
            CHECK(reads==4*(j+1));
            if(j<15) CHECK(Serial.bytes.empty() && led[3]==blue);
        }
        totalReads+=reads;
        CHECK(sequence==id+1 && led[4]);
        CHECK(windowData.startMs==static_cast<uint32_t>(start));
        CHECK(windowData.startUs==static_cast<uint32_t>(t0));
        if(fault<=2) {
            CHECK(reads==4*(badPair+(fault==2 ? 0 : 1)));
            CHECK(Serial.bytes.empty() && Serial.lastRoom==-1 && led[2] && !led[3]);
            CHECK(windowData.pairs==0);
            blueUntil=0; ++id; continue;
        }
        ++valid;
        const Oracle expect;
        CHECK(led[3] && led[2]==bool(expect.flags));
        CHECK(windowData.flags()==expect.flags);
        if (expect.flags) ++alerts;
        for(int c=0;c<2;++c) {
            if(expect.lo[c]==0 || expect.hi[c]==1023) {
                ++clipped;
                if(expect.mean[c]>5 && expect.mean[c]<1018) ++recovered;
            }
        }
        if (Serial.lastRoom<61) {
            CHECK(Serial.lastRoom>=0 && Serial.bytes.empty()); ++skipped;
        } else {
            CHECK(Serial.bytes==expect.line(id,static_cast<uint32_t>(start))); ++sent;
        }
        ++id;
        blueUntil=ticks(us)+20; // overlaps the next group when on time
    }
    CHECK(sent+skipped==valid && valid+invalid+slowADC+late==cycles);
    CHECK(skipped && slowADC && invalid && late && delayed && recovered && overlap);
    CHECK(resets ? restart>0 : wraps>0);
    std::cout<<"{\"seed\":"<<initial<<",\"cycles\":"<<cycles
        <<",\"blue_overlaps_next_group\":"<<overlap
        <<",\"complete_windows\":"<<valid<<",\"raw_reads\":"<<totalReads
        <<",\"sample_time_elapsed_ms\":"<<elapsed<<",\"emitted_rows\":"<<sent
        <<",\"skipped_tx_full\":"<<skipped<<",\"intervals_over_180ms\":"<<delayed
        <<",\"conversions_over_1s\":"<<slowADC<<",\"invalid_adc_windows\":"<<invalid
        <<",\"late_windows\":"<<late<<",\"restart_count\":"<<restart
        <<",\"millis_wraps\":"<<wraps<<",\"range_flagged_pairs\":"<<alerts
        <<",\"windows_with_rail_sample\":"<<clipped
        <<",\"rail_detected_despite_normal_mean\":"<<recovered<<"}";
}

static void oneWindow(uint64_t base) {
    for(int i=0;i<16;++i) { us=ceil4(base+6250*i); loop(); }
}
static void boundaries() {
    CHECK(crc("123456789")==0x29B1);
    std::fill_n(sample,64,512);
    std::fill_n(conversion,64,104);
    std::string expected=Oracle{}.line(0,1000);
    for (int i=0;i<64;++i) {
        boot(); resetRead=i;
        try { oneWindow(1000000); CHECK(false); } catch(const PowerLoss&) {}
        CHECK(Serial.bytes.empty());
        boot(); oneWindow(1000000); CHECK(Serial.bytes==expected);
    }
    std::fill_n(sample,64,1023);
    const std::string longest=Oracle{}.line(UINT32_MAX,UINT32_MAX);
    CHECK(longest.size()==61);
    for(int k=0;k<int(longest.size());++k) {
        boot(); Serial.cut=k; sequence=UINT32_MAX;
        try { oneWindow(uint64_t(UINT32_MAX)*1000); CHECK(false); } catch(const PowerLoss&) {}
        CHECK(Serial.bytes==longest.substr(0,k));
        boot(); oneWindow(1000000); CHECK(Serial.bytes==Oracle{}.line(0,1000));
    }
    boot(); std::fill_n(sample,64,512); sample[1]=0; sample[63]=1023;
    oneWindow(1000000);
    CHECK(Serial.bytes=="0,1000,480,544,9,0,512,512,1023,F632\r\n" && led[2]);
    boot(); sample[3]=1023; sample[61]=0;
    oneWindow(1000000); CHECK(Serial.bytes==Oracle{}.line(0,1000));
    // Discard the next window on invalid input. The following ID must skip.
    sample[63]=-1; Serial.bytes.clear(); reads=0;
    oneWindow(2000000); CHECK(Serial.bytes.empty() && led[2]);
    reads=0; sample[63]=512; oneWindow(3000000);
    CHECK(Serial.bytes==Oracle{}.line(2,3000));
    std::cout<<",\"boundaries\":{\"reset_before_adc_return\":64,\"reset_before_uart_byte\":61,"
             <<"\"transient_means\":[480,544],\"transient_flags\":9,\"invalid_api_dropped\":true}";
}

static void mains() {
    // Fixed-amplitude tones. Compare actual retained-window means against a
    // 16-conversion burst; a 4-us clock cannot represent every 6250-us slot.
    std::cout<<",\"tone_sweep\":[";
    bool first=true;
    rng=0x91ab75cf;
    for(int hz: {49,50,51,59,60,61,160}) {
        int burst=0, regular=0, jitter=0;
        for(int phase=0;phase<360;++phase) {
            auto tone=[=](uint64_t t){
                return int(std::round(512+400*std::sin(6.283185307179586*(phase/360.+hz*double(t)/1e6))));
            };
            int sum=0;
            for(int j=0;j<16;++j) sum+=tone(104*(j+1));
            burst=std::max(burst,std::abs(512-(sum+8)/16));
            for (int mode=0;mode<2;++mode) {
                boot();
                for(int j=0;j<16;++j) {
                    us=ceil4(1000000+6250*j)+(mode && j ? 4*pick(11) : 0);
                    sample[4*j+1]=tone(us-1000000+104);
                    sample[4*j+3]=tone(us-1000000+312);
                    loop();
                }
                const Oracle o;
                CHECK(Serial.bytes==o.line(0,1000));
                int &peak=mode ? jitter : regular;
                for(auto value:o.mean) peak=std::max(peak,std::abs(512-int(value)));
            }
        }
        if(hz==50 || hz==60) CHECK(regular<=1 && jitter<=8);
        if(!first) std::cout<<",";
        first=false;
        std::cout<<"{\"Hz\":"<<hz<<",\"burst_peak_error\":"<<burst
                 <<",\"rev_d_peak_error\":"<<regular<<",\"jitter_peak_error\":"<<jitter<<"}";
    }
    std::cout<<"]";
}
int main() {
    std::cout<<"{\"runs\":[";
    run(0x051a7e11U,4300000,false); std::cout<<",";
    run(0x12345678U,250000,true); std::cout<<",";
    run(0x847ef9adU,250000,true); std::cout<<"]";
    boundaries(); mains();
    std::cout<<"}\n";
}
