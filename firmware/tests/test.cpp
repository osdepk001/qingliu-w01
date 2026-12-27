// Host-side contract tests on the actual sketch, with controlled timestamps.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <string>
#include "../W01/W01.ino"

#ifdef NDEBUG
#error "Tests require assertions"
#endif

FakeSerial Serial;
static uint64_t us;
static bool output[5], led[5], avcc;
static int raw[2][16], reads, slowAt=-1;
static uint64_t extraUs;
static bool nanoClock;
static unsigned afterClockReadUs, skipClockReads;
static const std::string header="seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16\r\n";

// ArduinoCore-avr 1.8.8, 16 MHz: Timer0 overflows every 1024 us, advancing
// millis by 1 and carrying another 3/125 ms. Assume no interrupt is missed.
uint32_t millis() {
  return static_cast<uint32_t>(nanoClock ? (us/1024)*128/125 : us/1000);
}
uint32_t micros() {
  const uint32_t t=static_cast<uint32_t>(nanoClock ? us/4*4 : us);
  if (skipClockReads) --skipClockReads;
  else { us+=afterClockReadUs; afterClockReadUs=0; }
  return t;
}
void pinMode(uint8_t pin, uint8_t mode) {
  assert(2<=pin && pin<=4 && mode==OUTPUT);
  output[pin]=true;
}
void digitalWrite(uint8_t pin, uint8_t value) {
  assert(pin<5 && output[pin] && value<=HIGH);
  led[pin]=value;
}
void analogReference(uint8_t mode) { assert(mode==DEFAULT); avcc=true; }
int analogRead(uint8_t pin) {
  assert(reads<64 && avcc);
  const int channel=(reads%4)/2, index=reads/4;
  assert(pin==(channel ? A1 : A0));
  us+=104+(reads==slowAt ? extraUs : 0);
  // Give every discarded conversion the opposite rail from its retained value.
  if (reads++ % 2 == 0) return raw[channel][index]<512 ? 1023 : 0;
  return raw[channel][index];
}

static void tick(uint64_t t) { assert(t>=us); us=t; loop(); }
static void boot(bool useNanoClock=false) {
  us=0; reads=0; flashing=false; flashStartMs=0; sequence=0; windowData=w01::Window{};
  nanoClock=useNanoClock; avcc=false; slowAt=-1; extraUs=0; afterClockReadUs=0; skipClockReads=0;
  std::fill_n(output,5,false); std::fill_n(led,5,false);
  Serial=FakeSerial{}; setup();
  assert(avcc && Serial.baud==38400 && Serial.buffer==header);
  assert(led[4] && !led[3] && !led[2]);
  tick(99999); assert(!reads);
}
static void fill(int a, int b) {
  std::fill_n(raw[0],16,a);
  std::fill_n(raw[1],16,b);
}

static void frame(uint64_t ms, const std::string& want, bool amber, int room=63) {
  reads=0;
  Serial.room=room;
  const auto size=Serial.buffer.size();
  const auto id=sequence;
  const bool previous=flashing;
  const uint32_t began=flashStartMs;
  auto pulse=[=](uint64_t t) {
    return previous && static_cast<uint32_t>(t/1000)-began<20;
  };
  for (int i=0;i<16;++i) {
    const uint64_t target=1000*ms+i*6250;
    if(i) {
      tick(target-1);
      assert(reads==4*i && led[3]==pulse(target-1));
    }
    tick(target);
    assert(reads==4*(i+1) && sequence==id+1);
    if (i<15) assert(Serial.buffer.size()==size && led[3]==pulse(target));
  }
  assert(led[4] && led[3] && led[2]==amber);
  tick((ms+100)*1000-1);
  assert(led[3] && reads==64 && Serial.buffer.substr(size)==want);
  assert(Serial.room==room-static_cast<int>(want.size()));
}

static void example() {
  boot(); fill(340,700);
  for(int i=0;i<7;++i) ++raw[0][i];
  for(int i=0;i<8;++i) ++raw[1][i];
  frame(100,"0,100,340,701,0,340,341,700,701,1C57\r\n",false);
  fill(5,1018); frame(200,"1,200,5,1018,9,5,5,1018,1018,2838\r\n",true);
  fill(0,0); frame(300,"2,300,0,0,5,0,0,0,0,BD86\r\n",true);
  fill(6,1017); frame(400,"3,400,6,1017,0,6,6,1017,1017,F1E9\r\n",false);
  fill(1023,0); frame(500,"4,500,1023,0,6,1023,1023,0,0,912B\r\n",true);
  fill(1023,1023); frame(600,"5,600,1023,1023,10,1023,1023,1023,1023,5532\r\n",true);
  fill(450,528); frame(1280,"6,1280,450,528,0,450,450,528,528,8397\r\n",false);
}

static void gaps() {
  boot();
  sequence=UINT32_MAX-2;
  const uint64_t first=uint64_t(UINT32_MAX)-200;
  fill(500,560); frame(first,"4294967293,4294967095,500,560,0,500,500,560,560,C910\r\n",false);
  fill(510,550); frame(first+100,"4294967294,4294967195,510,550,0,510,510,550,550,4034\r\n",false);
  fill(1023,1023); frame(first+200,"",true,60);
  fill(0,0); frame(first+300,"",true,0);
  fill(510,550); frame(first+400,"1,199,510,550,0,510,510,550,550,F658\r\n",false);
  fill(501,555); frame(first+645,"2,444,501,555,0,501,501,555,555,130A\r\n",false);
}

static void extrema() {
  boot(); fill(512,512); raw[0][0]=0; raw[1][15]=1023;
  frame(1000,"0,1000,480,544,9,0,512,512,1023,F632\r\n",true);
  boot(); fill(512,512);
  for (int j=0;j<2;++j) { raw[j][0]=0; raw[j][15]=1023; }
  frame(1000,"0,1000,512,512,15,0,1023,0,1023,E8ED\r\n",true);
  boot(); fill(1023,1023); sequence=UINT32_MAX;
  frame(UINT32_MAX,"4294967295,4294967295,1023,1023,10,1023,1023,1023,1023,D2C7\r\n",true,61);
  assert(sequence==0 && Serial.room==0);
}

static void allFlagsAndQueueSizes() {
  // Exercise all combinations including excursions to BOTH limits on the
  // same channel, with every mean still inside the ordinary range.
  for (unsigned mask=0;mask<16;++mask) {
    boot(); fill(512,512);
    for (int c=0;c<2;++c) {
      if (mask & (1U<<(2*c))) raw[c][0]=5;
      if (mask & (2U<<(2*c))) raw[c][15]=1018;
    }
    Serial.room=63;
    for(int i=0;i<16;++i) tick(1000000+6250*i);
    unsigned a,b,flags,minA,maxA,minB,maxB;
    const std::string row=Serial.buffer.substr(header.size());
    assert(std::sscanf(row.c_str(),"0,1000,%u,%u,%u,%u,%u,%u,%u,",
                       &a,&b,&flags,&minA,&maxA,&minB,&maxB)==7);
    assert(a>5 && a<1018 && b>5 && b<1018);
    assert(flags==mask && led[2]==bool(mask));
    assert(minA==(mask&1 ? 5U:512U) && maxA==(mask&2 ? 1018U:512U));
    assert(minB==(mask&4 ? 5U:512U) && maxB==(mask&8 ? 1018U:512U));
  }
  for (int room=0;room<=63;++room) {
    boot(); fill(0,0);
    frame(1000,room>=61 ? "0,1000,0,0,5,0,0,0,0,33E9\r\n":"",true,room);
    assert(sequence==1);
  }
}

static void timing() {
  // A pair may start 500 us late, but never 501 us. Include wrap in micros().
  for (unsigned lag: {500U,501U}) {
    boot(); fill(123,456);
    const uint64_t t=4294967000ULL;
    tick(t); tick(t+6250+lag);
    assert(reads==(lag==500 ? 8 : 4));
    assert(led[2]==(lag==501));
    assert(windowData.pairs==(lag==500 ? 2 : 0));
  }
  // Completion at the last allowed us vs one us beyond the bound.
  for (int duration: {1500,1501}) {
    boot(); fill(123,456);
    slowAt=3; extraUs=duration-416;
    tick(1000000);
    assert(reads==4 && windowData.pairs==(duration==1500 ? 1 : 0));
    assert(led[2]==(duration==1501) && !led[3]);
    slowAt=-1;
  }
  boot(); fill(510,550);
  tick(1000000); tick(1006250+(uint64_t(1)<<32));
  assert(reads==4 && windowData.pairs==0 && led[2] && Serial.buffer==header);
  // Any invalid retained value must drop the window. Recover on the next one.
  for (int ch=0;ch<2;++ch) for(int i=0;i<16;++i) for(int bad: {-1,1024}) {
    boot(); fill(512,512); raw[ch][i]=bad;
    for(int j=0;j<16;++j) tick(1000000+j*6250);
    assert(Serial.buffer==header && led[2] && !led[3] && sequence==1);
    assert(reads==4*(i+1));
    fill(5,1018);
    frame(2000,"1,2000,5,1018,9,5,5,1018,1018,BE16\r\n",true);
  }
}

static uint64_t nextOverflow(uint64_t thresholdMs) {
  const uint64_t t=thresholdMs*1000;
  return ((t+1023)/1024)*1024;
}

static void timer0Phases() {
  // At 16 MHz, 125 overflows span exactly 128 ms. Sweep every 4 us tick
  // of the joint cycle at startup, a micros wrap and a simultaneous wrap.
  const uint64_t turn=(uint64_t(1)<<32)*1000;
  for (uint64_t epoch:{uint64_t(0),(uint64_t(1)<<32)-64000,turn-64000}) {
    for (uint64_t t=epoch;t<epoch+128000;t+=4) {
      const uint32_t coarse=static_cast<uint32_t>((t-t%1024)/1000);
      for (unsigned lag:{0U,12U,104U}) {
        const uint32_t fine=static_cast<uint32_t>(t+lag);
        assert(w01::sampleMs(coarse,fine)==static_cast<uint32_t>((t+lag)/1000));
      }
    }
  }

  unsigned inWindow=0, inFlash=0;
  for (int p=1;p<=128;++p) {
    boot(true); fill(345,567); Serial.room=63;
    const uint64_t start=turn-1000*p, startMs=start/1000;
    sequence=UINT32_MAX;
    windowData.startMs=static_cast<uint32_t>(startMs-100);
    tick(start-4); assert(!reads && !led[3]);
    for(int i=0;i<16;++i) {
      const uint64_t target=start+6250*i;
      if (i) { tick(target-1); assert(reads==4*i); }
      tick((target+3)/4*4);
      assert(reads==4*(i+1));
    }
    assert(sequence==0 && windowData.pairs==0 && led[3] && !led[2]);
    const std::string prefix=header+"4294967295,"+std::to_string(startMs)+",345,567,0,";
    assert(Serial.buffer.compare(0,prefix.size(),prefix)==0 && Serial.writes==2);
    const uint64_t flashMs=(us-us%1024)/1000;
    const uint64_t off=nextOverflow(flashMs+20);
    if (us>=turn) ++inWindow;
    else if (off>=turn) ++inFlash;
    const uint64_t due=start+100000;
    // Follow blue through the next acquisition. A synchronous conversion
    // may delay the next poll; the light uses the time at loop entry.
    while (us<start+118000) {
      const uint64_t poll=us+4;
      if (poll==due) { assert(reads==64); reads=0; }
      tick(poll);
      assert(led[3]==(poll<off));
      if (poll==due) {
        assert(reads==4 && sequence==1 && windowData.pairs==1);
        assert(windowData.startMs-static_cast<uint32_t>(startMs)==100);
      }
    }
    assert(!led[3] && reads==12 && sequence==1);
  }
  assert(inWindow==94 && inFlash>=19 && inFlash<=21);
}

static void noCumulativeDrift() {
  // Synthetic polling jitter and timestamp arithmetic. Keep the simulated
  // pair origin distinct from the corrected millisecond decision time.
  boot(true); fill(508,612);
  for (unsigned n=1;n<=10000;++n) {
    const uint64_t due=uint64_t(n)*100000;
    Serial.room=63; Serial.buffer.clear(); reads=0;
    tick(due-1); assert(!reads);
    const uint64_t poll=due+4*(n%31);
    afterClockReadUs=40;
    tick(poll);
    assert(windowData.startMs==n*100 && windowData.startUs==poll+40);
    for (int i=1;i<16;++i) tick((poll+40+i*6250+3)/4*4);
    assert(sequence==n && reads==64 && led[3] && !led[2] && !Serial.buffer.empty());
  }
  // Early failure in a new group cancels the previous blue pulse.
  fill(600,500); raw[0][0]=-1; reads=0;
  tick(1000100000);
  assert(reads==4 && !flashing && !led[3] && led[2] && !windowData.pairs);
}

static void gridAnchorDelay() {
  // A preemption after the timestamp, before the second micros() call,
  // used to shift the entire grid without consuming the late-pair budget.
  for (bool avr: {false,true}) {
    for (uint64_t start: {uint64_t(100000),uint64_t(4294967000ULL)}) {
      for (unsigned pause: {0U,40U,500U,501U,504U,5000U}) {
        boot(avr); fill(420,421);
        afterClockReadUs=pause;
        tick(start);
        const unsigned observed=avr?pause/4*4:pause;
        const bool reject=observed>500;
        assert(sequence==1 && windowData.startMs==uint32_t(start/1000));
        assert(led[2]==reject && !led[3] && Serial.writes==1);
        if (reject) {
          assert(!reads && !windowData.pairs && Serial.buffer==header);
          tick(start+99996); assert(!reads && sequence==1);
          tick(start+100000);
          assert(reads==4 && windowData.pairs==1 && sequence==2);
          assert(windowData.startMs==uint32_t(start/1000+100));
        } else {
          assert(reads==4 && windowData.pairs==1);
          assert(windowData.startUs==uint32_t(start+observed));
        }
      }
    }
  }
}

static void quantizedPairLimits() {
  // 6250 us isn't an integral number of 4 us ticks. On odd pairs the last
  // allowed start is 498 us late and the last completion is 1498 us late.
  const uint64_t t=2048000;
  for(int slot=0;slot<16;++slot) {
    for(int fault=0;fault<3;++fault) {
      boot(true); fill(345,567); Serial.room=63;
      for(int i=0;i<16;++i) {
        const uint64_t offset=i*6250;
        uint64_t when=t+(offset+3)/4*4;
        if (i==slot) {
          const uint64_t late=t+(offset+500)/4*4+(fault==1 ? 4:0);
          if (i) when=late;
          else { skipClockReads=1; afterClockReadUs=static_cast<unsigned>(late-t); }
          slowAt=4*i+3;
          extraUs=t+(offset+1500)/4*4+(fault==2 ? 4:0)-late-416;
        }
        tick(when);
        if (i==slot && fault) break;
        assert(reads==4*(i+1));
      }
      assert(sequence==1 && !windowData.pairs && led[4]);
      if (!fault) {
        assert(Serial.writes==2 && led[3] && !led[2]);
      } else {
        assert(reads==4*(slot+(fault==2)));
        assert(!Serial.spaceQueries && Serial.writes==1 && !led[3] && led[2]);
      }
    }
  }
}

static void interruptedWindows() {
  // A whole micros() turn vanishes in the fine-grained elapsed-time test.
  // Exercise the independent millisecond timeout both before and after ADC.
  for(bool midADC:{false,true}) {
    boot(); fill(345,567); Serial.room=63;
    const uint64_t pause=uint64_t(1)<<32;
    tick(1000000);
    if (midADC) { slowAt=7; extraUs=pause; }
    tick(1006250+(midADC ? 0:pause));
    assert(reads==(midADC ? 8:4));
    assert(!windowData.pairs && sequence==1 && led[2] && !led[3]);
    assert(Serial.writes==1 && !Serial.spaceQueries);
  }

  boot(); fill(0,1023);
  // Freeze TX before the header drains, then let a warning and an invalid
  // last conversion pass. Suppressing a row cannot suppress a lamp update.
  const int blocked=Serial.room;
  assert(blocked<61);
  for(int i=0;i<16;++i) tick(1000000+6250*i);
  assert(led[2] && led[3] && Serial.spaceQueries==1 && Serial.writes==1);
  reads=0; fill(345,567); raw[1][15]=-1;
  for(int i=0;i<16;++i) {
    tick(2000000+6250*i);
    assert(!led[3] && led[2]);
  }
  assert(Serial.spaceQueries==1 && Serial.room==blocked && sequence==2);
  // A healthy window clears amber even if its row also cannot be sent.
  fill(345,567); reads=0;
  for(int i=0;i<16;++i) {
    tick(3000000+6250*i);
    assert(led[2]==(i<15) && led[3]==(i==15));
  }
  assert(Serial.spaceQueries==2 && Serial.writes==1 && sequence==3);
  Serial.room=63; tick(3099999);
  assert(led[3] && !led[2] && Serial.buffer==header);
  // A long pause while collecting discards the stale group first. Only
  // a later call may start a fresh group. No burst to fill the time gap.
  reads=0; fill(1023,0); tick(4000000); tick(4006250);
  tick(9000000);
  assert(reads==8 && !windowData.pairs && sequence==4 && led[2] && !led[3]);
  assert(Serial.spaceQueries==2 && Serial.writes==1);
  fill(345,567);
  frame(9000,"4,9000,345,567,0,345,345,567,567,F235\r\n",false);
  assert(sequence==5 && Serial.spaceQueries==3 && Serial.writes==2);
}

static void mathTests() {
  assert(w01::crc16("123456789",9)==0x29B1);
  for (unsigned n=0;n<=16U*1023U;++n)
    assert(w01::roundedMean(static_cast<uint16_t>(n))==static_cast<unsigned>(n/16.0+.5));
  for (uint16_t a=0;a<=1023;++a) for (uint16_t b=0;b<=1023;++b) {
    w01::Window w;
    w.a.add(a); w.b.add(b);
    assert(w.flags()==((a<6 ? 1 : a>1017 ? 2 : 0)+(b<6 ? 4 : b>1017 ? 8 : 0)));
  }
}

int main(int argc, char** argv) {
  mathTests();
  example();
  if (argc==2 && std::string(argv[1])=="--example") { std::cout<<Serial.buffer; return 0; }
  gaps();
  if (argc==2 && std::string(argv[1])=="--gaps") { std::cout<<Serial.buffer; return 0; }
  extrema(); allFlagsAndQueueSizes(); timing();
  timer0Phases(); noCumulativeDrift(); gridAnchorDelay(); quantizedPairLimits(); interruptedWindows();
  std::cout<<"Rev D PASS: 16,369 sums, 1,048,576 ADC pairs, min/max, CRC, 61-byte boundary, "
              "16 flag masks, 64 TX headrooms, 64 invalid ADC windows, 128 Timer0 start phases, 10,000 cadence windows, "
              "24 grid-anchor delays, 48 quantized timing cases, wrap and interrupted-window checks.\n";
}
