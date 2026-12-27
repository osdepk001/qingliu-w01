// Exhaust all possible minimum/maximum pairs and all two-channel status bits.
#include "../W01/W01Core.h"
#include <cassert>
#include <cstdio>
#include <cstring>

int main() {
  using namespace w01;
  static_assert(kProfile == 16 && kLow == 120 && kHigh == 560, "E profile");
  for (unsigned lo=0; lo<1024; ++lo) {
    for (unsigned hi=lo; hi<1024; ++hi) {
      Channel c;
      c.add(lo);
      for(unsigned i=1;i<kSamples;++i)c.add(hi);
      assert(c.range()==((lo<121?1:0)|(hi>559?2:0)));
      assert(c.low==lo && c.high==hi);
    }
  }
  for(unsigned mask=0;mask<16;++mask) {
    Window w;
    w.begin(UINT32_MAX,0);
    for (unsigned i=0;i<kSamples;i++) {
      w.a.add(!i&&(mask&1)?120:i==15&&(mask&2)?560:350);
      w.b.add(!i&&(mask&4)?0:i==15&&(mask&8)?1023:350);
    }
    assert(w.flags()==mask);
    Row row; row.format(UINT32_MAX,w);
    char buf[kMaxCsvBytes+1]={};
    assert(row.len<=kMaxCsvBytes);
    memcpy(buf,row.bytes,row.len);
    unsigned flag=0;
    assert(sscanf(buf,"%*u,%*u,%*u,%*u,%u,",&flag)==1 && flag==16+mask);
  }
  Window w;
  w.begin(UINT32_MAX,0);
  for(unsigned i=0;i<kSamples;i++){w.a.add(1023);w.b.add(1023);}
  Row row; row.format(UINT32_MAX,w);
  assert(row.len==61 && row.bytes[59]=='\r' && row.bytes[60]=='\n');
  puts("PASS E profile, 524800 min/max pairs, 16 masks, profile bit and 61-byte frame");
}
