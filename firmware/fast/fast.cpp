// W01 F. Teaching signals only. ATmega328P, 16 MHz classic Nano.
// Bare-metal image, with a single timer ISR and a transmit-only foreground.
// No USB/serial receiver, dynamic allocation, or control of external loads.
#include <avr/io.h>
#include <avr/interrupt.h>
#include "Capture.h"

#if !defined(__AVR_ATmega328P__) || F_CPU != 16000000UL
#error "W01 F expects the ATmega328P at 16 MHz."
#endif

using namespace w01f;
namespace {
constexpr uint8_t drive = _BV(PD5) | _BV(PD6);
constexpr uint8_t trips = _BV(INTF0) | _BV(INTF1);
constexpr uint8_t lamp = _BV(PB5);
Mailbox box;
Frame group;
uint16_t edge = 250; // first excitation 1 ms after the timer starts
uint16_t ledTicks, highA, highB;
uint8_t phase;
bool sampling;

inline void warn() {
  ledTicks = kHold;
  PORTB |= lamp;
}

// Masking INT0/1 prevents an interrupt storm. Read the rising-edge latches
// and current levels. Write only observed flags (W1C), never EIFR |= bits.
// Repeated edges on one input can merge; these are occurrence bits, not counts.
inline void captureTrips() {
  const uint8_t seen = EIFR & trips;
  EIFR = seen;
  const uint8_t active = seen | ((PIND >> PD2) & 3);
  if (active) {
    box.pending |= active << 6;
    warn();
  }
}

void reject() {
  warn();
  captureTrips();
  PORTD &= uint8_t(~drive);
  box.skip(resync(edge, phase, TCNT1));
  OCR1A = edge;
  phase = 0;
  sampling = false;
  group = Frame{};
}

inline bool readADC(uint8_t channel, uint16_t& value) {
  if (ADCSRA & _BV(ADSC)) return false;
  ADMUX = _BV(REFS0) | channel;
  const uint16_t start = TCNT1;
  ADCSRA |= _BV(ADSC);
  while (ADCSRA & _BV(ADSC)) {
    if (uint16_t(TCNT1 - start) >= 33) return false;
  }
  value = ADC;
  return value <= 1023;
}
} // namespace

ISR(TIMER1_COMPA_vect) {
  if (!sampling) {
    if (!onTime(TCNT1, edge)) { reject(); return; }
    if (phase & 1) PORTD &= uint8_t(~drive);
    else PORTD |= drive;
    OCR1A = edge + kTrigger;
    sampling = true;
    if (ledTicks && !--ledTicks) PORTB &= uint8_t(~lamp);
    captureTrips();
    return;
  }

  uint16_t a, b;
  if (!onTime(TCNT1, uint16_t(edge + kTrigger)) ||
      !readADC(0, a) || !readADC(1, b) ||
      uint16_t(TCNT1 - edge) > kDone) {
    reject();
    return;
  }
  edge += kHalf;
  OCR1A = edge;
  sampling = false;
  captureTrips();
  if (!(phase & 1)) {
    highA = a;
    highB = b;
    if (a >= kPeak || b >= kPeak) warn();
  } else {
    group.a.add(highA, a);
    group.b.add(highB, b);
    if (group.flags()) warn();
  }
  if (++phase == kPhases) {
    if (!box.publish(group)) warn();
    group = Frame{};
    phase = 0;
  }
}

int main() {
  cli();
  // Clear timer overrides from a previous boot stage.
  TCCR0A = TCCR0B = TCCR1A = TCCR1B = TCCR2A = TCCR2B = 0;
  TIMSK0 = TIMSK1 = TIMSK2 = 0;
  PORTD = 0;
  DDRD = drive;
  DDRB = lamp;
  PORTB = 0;
  EIMSK = 0;
  EICRA = _BV(ISC01) | _BV(ISC00) | _BV(ISC11) | _BV(ISC10);
  EIFR = trips;
  DIDR0 = _BV(ADC0D) | _BV(ADC1D);
  ADMUX = _BV(REFS0);
  ADCSRB = 0;
  ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
  // The first conversion is deliberately unused. It has 1 ms to settle.
  UCSR0B = 0;
  UCSR0A = _BV(U2X0);
  UBRR0 = 51;
  UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);
  UCSR0B = _BV(TXEN0);
  TCNT1 = 0;
  OCR1A = edge;
  TIFR1 = _BV(OCF1A);
  TIMSK1 = _BV(OCIE1A);
  TCCR1B = _BV(CS11) | _BV(CS10);
  sei();

  const char header[] =
      "profile,seq,ms,ha,la,pa,dna,dxa,hb,lb,pb,dnb,dxb,flags,crc16\r\n";
  const char* data = header;
  uint8_t left = sizeof(header)-1;
  Row row;
  Frame out;
  for (;;) {
    if (left) {
      if (UCSR0A & _BV(UDRE0)) {
        UDR0 = *data++;
        --left;
      }
    } else if (box.take(out)) {
      row.format(out);
      data = row.bytes;
      left = row.len;
    }
  }
}
