// Host-only arithmetic and queue checks for the independent F1 image.
#include "Capture.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>

#ifdef NDEBUG
#error "Do not disable assertions."
#endif
using namespace w01f;

static void arithmetic() {
  assert(kPairs == 40 && kPhases == 80 && kHold >= 2002);
  for (unsigned n = 0; n <= 40*1023; ++n)
    assert(Channel::mean(n) == std::lround(n / 40.0));
  for (int h = 0; h < 1024; ++h) {
    for (int l = 0; l < 1024; ++l) {
      Channel c;
      c.add(h, l);
      assert(c.sumHi == h && c.sumLo == l && c.peak == std::max(h, l));
      assert(c.dn == h-l && c.dx == h-l);
      int status = (h > 579 || l > 579) + 2*(h-l < 26 || h-l > 119);
      assert(c.flags() == status);
      c.add(310, 246);
      assert(c.flags() == status);
      assert(c.dn == std::min(h-l,64) && c.dx == std::max(h-l,64));
    }
  }
}

static void checkLine(const Frame& f, unsigned status) {
  Row row;
  row.format(f);
  assert(row.len > 0 && row.len <= 89 && f.flags() == status);
  char prefix[100] = {}, expected[100] = {};
  int n = std::snprintf(prefix,sizeof(prefix),
      "F1,%lu,%lu,%u,%u,%u,%d,%d,%u,%u,%u,%d,%d,%u",
      static_cast<unsigned long>(f.seq),
      static_cast<unsigned long>((40ull*f.seq) & 0xffffffffULL),
      (f.a.sumHi+20u)/40u, (f.a.sumLo+20u)/40u, unsigned(f.a.peak),
      f.a.dn, f.a.dx, (f.b.sumHi+20u)/40u, (f.b.sumLo+20u)/40u,
      unsigned(f.b.peak), f.b.dn, f.b.dx, status);
  int size = std::snprintf(expected,sizeof(expected),"%s,%04X\r\n",
                           prefix,unsigned(crc16(prefix, n)));
  assert(size == row.len && std::memcmp(row.bytes,expected,row.len) == 0);
}

static void rows() {
  assert(crc16("123456789",9) == 0x29b1);
  for (unsigned mask = 0; mask < 256; ++mask) {
    Frame f;
    f.seq = UINT32_MAX;
    f.loss = mask & 0xf0;
    const unsigned hi[] = {579,580,144,1023};
    const unsigned lo[] = {460,554,119,0};
    for (int i = 0; i < 40; ++i) {
      f.a.add(hi[mask&3], lo[mask&3]);
      f.b.add(hi[(mask>>2)&3], lo[(mask>>2)&3]);
    }
    checkLine(f,mask);
  }
  Frame f;
  for (int i=0; i<40; ++i) {
    f.a.add(0,1023);
    f.b.add(1023,0);
  }
  const uint32_t seq[] = {0u,1u,107374182u,107374183u,UINT32_MAX-1,UINT32_MAX};
  for (auto n : seq) { f.seq=n; checkLine(f,15); }
  // Deliberately inconsistent data to force the upper byte bound. Real
  // extrema and means are correlated, so not all columns grow at once.
  f.a.sumHi = 40920;
  f.b = f.a;
  f.loss = 240;
  checkLine(f,255);
  Row row;
  row.format(f);
  assert(row.len == 89);
}

static void deadlines() {
  assert(kHalf == 125 && kLate == 4 && kTrigger == 49 && kDone == 114);
  const uint16_t origins[] = {0,1,50000,65534,65535};
  for (auto t0 : origins) {
    for (unsigned dt=0; dt<=65535; ++dt) {
      assert(onTime(uint16_t(t0+dt),t0) == (dt <= 4));
    }
  }
  for (int phase = 0; phase < 80; ++phase) {
    for (unsigned dt=0; dt<=65535; ++dt) {
      uint16_t start = uint16_t(65000 + phase*125);
      const unsigned count = resync(start,phase,uint16_t(start+dt));
      unsigned offset = phase*125 + dt + 25;
      unsigned oracle = std::max(1u, (offset+9999)/10000);
      assert(count == oracle);
      assert(start == uint16_t(65000 + oracle*10000));
    }
  }
}

static void queue() {
  Mailbox m;
  Frame f,out;
  m.seq = UINT32_MAX-2;
  assert(!m.take(out));
  assert(m.publish(f));
  m.pending |= 64;
  assert(!m.publish(f));
  m.skip(2);
  m.pending |= 128;
  assert(m.take(out) && out.seq == UINT32_MAX-2 && out.loss == 0);
  assert(m.publish(f) && m.take(out) && out.seq == 1 && out.loss == 240);
  assert(m.publish(f) && m.take(out) && out.seq == 2 && out.loss == 0);
  uint32_t id = 3, seed = 0x5eed933, queuedId = 0;
  uint8_t queuedFlags = 0, keep = 0;
  bool full = false;
  for (int i=0; i<1000000; ++i) {
    seed = seed*1664525u+1013904223u;
    unsigned op = seed >> 29;
    if (op < 2) {
      assert(m.take(out)==full);
      if (full) assert(out.seq==queuedId && out.loss==queuedFlags);
      full = false;
    } else if (op == 2) {
      unsigned count = 1+(seed&7);
      m.skip(count);
      id += count;
      keep |= 16;
    } else if (op == 3) {
      m.pending |= 64;
      keep |= 64;
    } else if (op == 4) {
      m.pending |= 128;
      keep |= 128;
    } else {
      assert(m.publish(f) != full);
      if (full) keep |= 32;
      else { full = true; queuedId = id; queuedFlags = keep; keep = 0; }
      ++id;
    }
    assert(m.pending==keep && m.seq==id);
  }
}

int main() {
  arithmetic();
  rows();
  deadlines();
  queue();
  std::puts("PASS F1 core, 1048576 ADC pairs, 40921 sums, 256 masks, 89-byte cap, 5242880 resync cases, 1000000 queue operations");
}
