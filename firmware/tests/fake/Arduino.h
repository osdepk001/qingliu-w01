#pragma once
#include <cassert>
#include <stdint.h>
#include <string>

constexpr uint8_t A0=14, A1=15, LOW=0, HIGH=1, DEFAULT=1, OUTPUT=1;
#define F(literal) (literal)
#define SERIAL_TX_BUFFER_SIZE 64
uint32_t millis();
uint32_t micros();
void pinMode(uint8_t, uint8_t);
void digitalWrite(uint8_t, uint8_t);
void analogReference(uint8_t);
int analogRead(uint8_t);

struct FakeSerial {
  unsigned long baud=0;
  int room=63;
  unsigned spaceQueries=0, writes=0;
  std::string buffer;
  int availableForWrite() { ++spaceQueries; return room; }
  void begin(unsigned long speed) { baud=speed; }
  void write(const uint8_t* data, size_t n) {
    ++writes;
    assert(room>=0);
    assert(n <= static_cast<size_t>(room));
    room-=static_cast<int>(n);
    buffer.append(reinterpret_cast<const char*>(data),n);
  }
  void println(const char* s) {
    std::string text=std::string(s)+"\r\n";
    write(reinterpret_cast<const uint8_t*>(text.data()),text.size());
  }
};
extern FakeSerial Serial;
