// Rev D host-only UART and GPIO declarations. No actual ports are accessed.
#pragma once
#include <stdint.h>
#include <string>
#define F(s) s
#define SERIAL_TX_BUFFER_SIZE 64
constexpr uint8_t A0=14, A1=15, OUTPUT=1, DEFAULT=1, HIGH=1, LOW=0;
uint32_t millis();
uint32_t micros();
void analogReference(uint8_t);
void pinMode(uint8_t,uint8_t);
void digitalWrite(uint8_t,uint8_t);
int analogRead(uint8_t);

struct SerialModel {
    int pending=0, cut=-1, lastRoom=-1;
    uint64_t lastUs=0, remainder=0;
    bool frozen=false;
    std::string bytes;
    void begin(unsigned long);
    int availableForWrite();
    void drain();
    void write(const uint8_t* source,size_t n);
    void println(const char* text) {
        const std::string s=std::string(text)+"\r\n";
        write(reinterpret_cast<const uint8_t*>(s.data()),s.size());
    }
};
extern SerialModel Serial;
