#!/bin/sh
# Compile only, no upload. Requires the AVR toolchain and avr-libc, not Arduino.
set -eu
unset CDPATH
export LC_ALL=C
if [ "$#" -ne 1 ]; then
  echo "Usage: sh firmware/fast/build.sh <avr-toolchain-root>" >&2
  exit 2
fi
bin=$(cd "$1/bin" && pwd)
cd "$(dirname "$0")"
mkdir -p ../build
stage=$(mktemp -d ../build/.avr.XXXXXXXX)
trap 'rm -rf "$stage"' EXIT
"$bin/avr-g++" -std=gnu++11 -Os -Wall -Wextra -Werror -flto -fno-exceptions \
  -fno-threadsafe-statics -ffunction-sections -fdata-sections \
  -mmcu=atmega328p -DF_CPU=16000000UL -Wl,--gc-sections fast.cpp -o "$stage/W01F.elf"
(
  cd "$stage"
  "$bin/avr-objcopy" -O ihex -R .eeprom W01F.elf W01F.hex
  "$bin/avr-size" W01F.elf > W01F.size.txt
  awk 'NR == 2 {
    flash = $1 + $2
    sram = $2 + $3
    printf "Application flash %d / 30720 bytes\n", flash
    printf "Static SRAM %d / 2048 bytes (excludes stack and heap)\n", sram
    if (flash > 30720 || sram > 1024 || flash <= 0) exit 1
  } END { if (NR < 2) exit 1 }' W01F.size.txt > limits.txt
  cat limits.txt >> W01F.size.txt
  mv W01F.hex W01F.size.txt ..
)
cat ../build/W01F.size.txt
