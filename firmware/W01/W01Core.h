#ifndef QINGLIU_W01_CORE_H
#define QINGLIU_W01_CORE_H

#include <stdint.h>

namespace w01 {

constexpr uint8_t kSamples = 16;
constexpr uint16_t kAdcMax = 1023;
// The E adapter shifts the valid ADC range. Its profile bit is covered by
// the CRC and never participates in the D2 range LED decision.
#if defined(W01_WATER_E) && W01_WATER_E != 0 && W01_WATER_E != 1
#error "W01_WATER_E must be 0 (dry) or 1 (E water adapter)"
#endif
#if defined(W01_WATER_E) && W01_WATER_E == 1
constexpr uint16_t kLow = 120;
constexpr uint16_t kHigh = 560;
constexpr uint8_t kProfile = 16;
#else
constexpr uint8_t kProfile = 0;
constexpr uint16_t kLow = 5;
constexpr uint16_t kHigh = 1018;
#endif
constexpr uint32_t kIntervalMs = 100;
constexpr uint32_t kFlashMs = 20;
constexpr uint32_t kPairUs = 6250;
constexpr uint32_t kLateUs = 500;
constexpr uint32_t kFinishUs = 1500;
constexpr uint32_t kWindowTimeoutMs = 100;
static_assert(1UL * kAdcMax * kSamples + kSamples / 2 <= 65535UL,
              "ADC accumulator too small");
static_assert(kPairUs*kSamples == kIntervalMs*1000UL && kFinishUs < kPairUs &&
              (kSamples-1)*kPairUs + kFinishUs + 3000UL < kWindowTimeoutMs*1000UL,
              "Sampling window timing conflict");

inline uint16_t roundedMean(uint16_t sum) {
  return static_cast<uint16_t>((sum + kSamples / 2) / kSamples);
}

// AVR Timer0 updates millis() only on each 1024 us overflow. At 16 MHz
// micros() resolves the remainder at 4 us intervals. Subtract modulo 2^32
// first, so both clocks can wrap independently. Read coarse before fine.
inline uint32_t sampleMs(uint32_t coarse, uint32_t fine) {
  const uint32_t residual = fine - coarse*uint32_t(1000);
  return coarse + residual / 1000U;
}

struct Channel {
  uint16_t sum = 0;
  uint16_t low = kAdcMax;
  uint16_t high = 0;

  void add(uint16_t value) {
    sum += value;
    if (value < low) low = value;
    if (value > high) high = value;
  }

  uint8_t range() const {
    return (low <= kLow ? 1 : 0) | (high >= kHigh ? 2 : 0);
  }
};

struct Window {
  Channel a, b;
  uint32_t startMs = 0;
  uint32_t startUs = 0;
  uint8_t pairs = 0;

  void begin(uint32_t ms, uint32_t us) {
    a = Channel{};
    b = Channel{};
    startMs = ms;
    startUs = us;
    pairs = 0;
  }

  uint8_t flags() const { return a.range() | (b.range() << 2); }
};

// CRC-16/IBM-3740 (CCITT-FALSE), over the nine ASCII decimal fields.
inline uint16_t crc16(const char* data, uint8_t count) {
  uint16_t crc = 0xFFFF;
  while (count--) {
    crc ^= static_cast<uint16_t>(static_cast<uint8_t>(*data++)) << 8;
    for (uint8_t bit = 0; bit < 8; ++bit) {
      crc = static_cast<uint16_t>((crc << 1) ^ ((crc & 0x8000) ? 0x1021 : 0));
    }
  }
  return crc;
}

// Two uint32 fields, six ADC fields, flags, nine commas, four hex, CRLF.
// This is a byte span, not a NUL-terminated string.
constexpr uint8_t kMaxCsvBytes = 2*10 + 6*4 + 2 + 9 + 4 + 2;

struct Row {
  char bytes[kMaxCsvBytes];
  uint8_t len = 0;

  void decimal(uint32_t value) {
    if (len) bytes[len++] = ',';
    char reversed[10];
    uint8_t count = 0;
    do {
      reversed[count++] = '0' + (value % 10);
      value /= 10;
    } while (value);
    while (count) bytes[len++] = reversed[--count];
  }

  void format(uint32_t id, const Window& w) {
    len = 0;
    decimal(id);
    decimal(w.startMs);
    decimal(roundedMean(w.a.sum));
    decimal(roundedMean(w.b.sum));
    decimal(kProfile | w.flags());
    decimal(w.a.low);
    decimal(w.a.high);
    decimal(w.b.low);
    decimal(w.b.high);
    const uint16_t crc = crc16(bytes, len);
    bytes[len++] = ',';
    for (int8_t shift = 12; shift >= 0; shift -= 4) {
      uint8_t digit = (crc >> shift) & 15;
      bytes[len++] = digit < 10 ? '0' + digit : 'A' + digit - 10;
    }
    bytes[len++] = '\r';
    bytes[len++] = '\n';
  }
};

}  // namespace w01
#endif
