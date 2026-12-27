// Qingliu W01 Rev D. Passive water experiment logger, no actuator outputs.
#include <Arduino.h>
#include "W01Core.h"

constexpr uint8_t kReadyLed = 4;
constexpr uint8_t kSampleLed = 3;
constexpr uint8_t kRangeLed = 2;
static_assert(SERIAL_TX_BUFFER_SIZE > w01::kMaxCsvBytes,
              "Nano TX ring must fit one row plus its reserved slot");

w01::Window windowData;
uint32_t sequence = 0;
uint32_t flashStartMs = 0;
uint32_t windowTickMs = 0;
bool flashing = false;

void setup() {
  pinMode(kReadyLed, OUTPUT);
  pinMode(kSampleLed, OUTPUT);
  pinMode(kRangeLed, OUTPUT);
  digitalWrite(kSampleLed, LOW);
  digitalWrite(kRangeLed, LOW);
  analogReference(DEFAULT);  // Classic Nano: AVcc
  Serial.begin(38400UL);
  Serial.println(F("seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16"));
  const uint32_t tick = millis();
  windowData.startMs = w01::sampleMs(tick, micros());
  digitalWrite(kReadyLed, HIGH);
}

void dropWindow() {
  windowData.pairs = 0;
  flashing = false;  // A previous 20 ms pulse may extend into this group.
  digitalWrite(kSampleLed, LOW);
  digitalWrite(kRangeLed, HIGH);
}

void completeWindow() {
  windowData.pairs = 0;
  digitalWrite(kRangeLed, windowData.flags() ? HIGH : LOW);
  digitalWrite(kSampleLed, HIGH);
  flashing = true;
  flashStartMs = millis();
  // The MCU queue has a single producer. There is no USB delivery ACK.
  if (Serial.availableForWrite() < w01::kMaxCsvBytes) return;
  w01::Row row;
  row.format(sequence - 1, windowData);
  Serial.write(reinterpret_cast<const uint8_t*>(row.bytes), row.len);
}

void loop() {
  const uint32_t ms = millis();
  if (flashing && ms - flashStartMs >= w01::kFlashMs) {
    digitalWrite(kSampleLed, LOW);
    flashing = false;
  }

  if (windowData.pairs == 0) {
    // Compare integer ms from the fine clock so a skipped Timer0 millisecond
    // cannot cause cumulative phase drift. A late loop never replays samples.
    const uint32_t startUs = micros();
    const uint32_t startMs = w01::sampleMs(ms, startUs);
    if (startMs - windowData.startMs < w01::kIntervalMs) return;
    windowTickMs = ms;  // both ends of the watchdog use uncorrected ticks
    ++sequence;  // A discarded window consumes its ID, including on TX overflow.
    // Anchor the pair grid after timestamp arithmetic, just before A0.
    windowData.begin(startMs, micros());
    // A pause between the timestamp and the pair grid must not silently
    // move an entire group. Unsigned subtraction also covers micros() wrap.
    if (windowData.startUs - startUs > w01::kLateUs) {
      dropWindow();
      return;
    }
  } else if (ms - windowTickMs >= w01::kWindowTimeoutMs) {
    dropWindow();
    return;
  }

  // Use absolute offsets so one late pair cannot shift all subsequent pairs.
  const uint32_t offset = w01::kPairUs * windowData.pairs;
  const uint32_t elapsed = micros() - windowData.startUs;
  if (elapsed < offset) return;
  if (elapsed - offset > w01::kLateUs) {
    dropWindow();
    return;
  }

  (void)analogRead(A0);
  const int a = analogRead(A0);
  (void)analogRead(A1);
  const int b = analogRead(A1);
  if (a < 0 || a > 1023 || b < 0 || b > 1023 ||
      micros() - windowData.startUs > offset + w01::kFinishUs ||
      millis() - windowTickMs >= w01::kWindowTimeoutMs) {
    dropWindow();
    return;
  }
  windowData.a.add(static_cast<uint16_t>(a));
  windowData.b.add(static_cast<uint16_t>(b));
  if (++windowData.pairs == w01::kSamples) completeWindow();
}
