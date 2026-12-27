#ifndef QINGLIU_W01F_CAPTURE_H
#define QINGLIU_W01F_CAPTURE_H

#include <stdint.h>

namespace w01f {

constexpr uint8_t kPairs = 40;
constexpr uint8_t kPhases = kPairs * 2;
constexpr uint16_t kPeak = 580;
constexpr int16_t kSmall = 25, kLarge = 120;
constexpr uint8_t kTiming = 16, kQueue = 32;
constexpr uint16_t kHold = 2002;  // At least 1 s, even for a late sample.
constexpr uint16_t kHalf = 125;   // Timer1 prescaler 64, tick = 4 us.
constexpr uint16_t kPeriod = kHalf * kPhases;
constexpr uint16_t kTrigger = 49;
constexpr uint16_t kLate = 4;
constexpr uint16_t kDone = 114;
static_assert(1023UL*kPairs + kPairs/2 <= 65535UL, "sum overflow");
static_assert(kPeriod == 10000 && kDone < kHalf, "timing constants");

struct Channel {
  uint16_t sumHi = 0, sumLo = 0, peak = 0;
  int16_t dn = 1023, dx = -1023;

  void add(uint16_t hi, uint16_t lo) {
    sumHi += hi;
    sumLo += lo;
    if (hi > peak) peak = hi;
    if (lo > peak) peak = lo;
    const int16_t d = static_cast<int16_t>(hi) - static_cast<int16_t>(lo);
    if (d < dn) dn = d;
    if (d > dx) dx = d;
  }

  uint8_t flags() const {
    return (peak >= kPeak ? 1 : 0) | ((dn <= kSmall || dx >= kLarge) ? 2 : 0);
  }

  static uint16_t mean(uint16_t sum) { return (sum + kPairs/2) / kPairs; }
};

struct Frame {
  Channel a, b;
  uint32_t seq = 0;
  uint8_t loss = 0;
  uint8_t flags() const { return a.flags() | (b.flags() << 2) | loss; }
};

// Producer runs only in Timer1 ISR. Consumer is the main loop. Two slots,
// one usable: never modify a frame the foreground has yet to release.
struct Mailbox {
  Frame slots[2];
  volatile uint8_t head = 0, tail = 0;
  uint8_t pending = 0;
  uint32_t seq = 0;

  void skip(uint16_t count) {
    pending |= kTiming;
    seq += count;
  }

  bool publish(Frame& frame) {
    frame.seq = seq++;
    const uint8_t next = head ^ 1;
    if (next == tail) {
      pending |= kQueue;
      return false;
    }
    frame.loss = pending;
    pending = 0;
    slots[head] = frame;
    asm volatile("" ::: "memory");
    head = next;
    return true;
  }

  bool take(Frame& frame) {
    if (tail == head) return false;
    asm volatile("" ::: "memory");
    frame = slots[tail];
    asm volatile("" ::: "memory");
    tail ^= 1;
    return true;
  }
};

inline uint16_t crc16(const char* s, uint8_t n) {
  uint16_t crc = 0xffff;
  while (n--) {
    crc ^= uint16_t(uint8_t(*s++)) << 8;
    for (uint8_t i = 0; i < 8; ++i)
      crc = uint16_t((crc << 1) ^ ((crc & 0x8000) ? 0x1021 : 0));
  }
  return crc;
}

// F1, two unsigned counters, six unsigned codes, four signed extrema,
// flags, CRC-16/IBM-3740, separators and CRLF. No NUL byte.
constexpr uint8_t kBytes = 2 + 20 + 24 + 20 + 3 + 4 + 14 + 2;
static_assert(kBytes == 89, "line budget");

struct Row {
  char bytes[kBytes];
  uint8_t len = 0;

  void number(uint32_t value, bool negative = false) {
    bytes[len++] = ',';
    if (negative) bytes[len++] = '-';
    uint8_t n = 0;
    char reverse[10];
    do {
      reverse[n++] = '0' + value % 10;
      value /= 10;
    } while (value);
    while (n) bytes[len++] = reverse[--n];
  }

  void delta(int16_t d) { number(d < 0 ? -d : d, d < 0); }

  void channel(const Channel& c) {
    number(Channel::mean(c.sumHi));
    number(Channel::mean(c.sumLo));
    number(c.peak);
    delta(c.dn);
    delta(c.dx);
  }

  void format(const Frame& f) {
    len = 0;
    bytes[len++] = 'F';
    bytes[len++] = '1';
    number(f.seq);
    number(uint32_t(f.seq * uint32_t(kPairs)));
    channel(f.a);
    channel(f.b);
    number(f.flags());
    const uint16_t crc = crc16(bytes, len);
    bytes[len++] = ',';
    for (int8_t i = 12; i >= 0; i -= 4) {
      uint8_t digit = (crc >> i) & 15;
      bytes[len++] = digit < 10 ? '0' + digit : 'A' + digit - 10;
    }
    bytes[len++] = '\r';
    bytes[len++] = '\n';
  }
};

// All comparisons use elapsed time modulo the 16-bit free-running counter.
inline bool onTime(uint16_t now, uint16_t due) {
  return uint16_t(now - due) <= kLate;
}

// Account for the aborted group, then whole expired groups. Leave at least
// 100 us before programming the next edge (also when a group just ended).
inline uint16_t resync(uint16_t& edge, uint8_t phase, uint16_t now) {
  const uint16_t remaining = (kPhases - phase) * kHalf;
  uint32_t advance = remaining;
  uint16_t lost = 1;
  const uint32_t elapsed = uint16_t(now - edge);
  while (advance < elapsed + 25) {
    advance += kPeriod;
    ++lost;
  }
  edge += uint16_t(advance);
  return lost;
}
} // namespace w01f
#endif
