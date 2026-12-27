#!/bin/sh
# Offline ATmega328P Nano build. Only uses the two local directories supplied.
set -eu
export LC_ALL=C
unset CDPATH
if [ "$#" -ne 2 ]; then
  echo "Usage: sh firmware/build_avr.sh <avr-toolchain-root> <arduino-avr-platform-root>" >&2
  exit 2
fi
bin=$(cd "$1/bin" && pwd)
platform=$(cd "$2" && pwd)
core="$platform/cores/arduino"
variant="$platform/variants/eightanaloginputs"
for exe in avr-gcc avr-g++ avr-gcc-ar avr-objcopy avr-size; do
  if [ ! -x "$bin/$exe" ]; then
    echo "Missing executable: $bin/$exe" >&2
    exit 2
  fi
done
if [ ! -f "$core/Arduino.h" ] || [ ! -f "$variant/pins_arduino.h" ]; then
  echo "Expected cores/arduino and variants/eightanaloginputs under $platform" >&2
  exit 2
fi

cd "$(dirname "$0")"
mkdir -p build
TMPDIR=$(mktemp -d "$PWD/build/.avr.XXXXXXXX")
export TMPDIR
trap 'rm -rf "$TMPDIR"' EXIT
mkdir "$TMPDIR/obj"

w01_compile() {
  compiler=$1
  shift
  "$bin/$compiler" -c -Os -ffunction-sections -fdata-sections \
    -mmcu=atmega328p -DF_CPU=16000000L -DARDUINO=10819 \
    -DARDUINO_AVR_NANO -DARDUINO_ARCH_AVR \
    -I"$core" -I"$variant" "$@"
}

w01_compile_cpp() {
  w01_compile avr-g++ -std=gnu++11 -fpermissive -fno-exceptions \
    -fno-threadsafe-statics -flto "$@"
}

# The sketch includes Arduino.h and declares helpers before use. No IDE
# prototype-generation step is required for this specific sketch.
for src in "$core"/*.c "$core"/*.cpp "$core"/*.S; do
  [ -f "$src" ] || continue
  obj="$TMPDIR/obj/${src##*/}.o"
  case "$src" in
    *.c)   w01_compile avr-gcc -std=gnu11 -flto -fno-fat-lto-objects "$src" -o "$obj" ;;
    *.cpp) w01_compile_cpp "$src" -o "$obj" ;;
    *.S)   w01_compile avr-gcc -x assembler-with-cpp "$src" -o "$obj" ;;
  esac
done
"$bin/avr-gcc-ar" rcs "$TMPDIR/core.a" "$TMPDIR/obj/"*.o
# Build both variants from one scheduler. Publish only after both pass.
for profile in W01 W01E; do
  case "$profile" in
    W01)  set -- ;;
    W01E) set -- -DW01_WATER_E=1 ;;
  esac
  w01_compile_cpp -Wall -Wextra "$@" -x c++ W01/W01.ino -o "$TMPDIR/W01.o"
  "$bin/avr-gcc" -Os -flto -fuse-linker-plugin -Wl,--gc-sections \
    -mmcu=atmega328p "$TMPDIR/W01.o" "$TMPDIR/core.a" -lm -o "$TMPDIR/$profile.elf"
  "$bin/avr-objcopy" -O ihex -R .eeprom "$TMPDIR/$profile.elf" "$TMPDIR/$profile.hex"
  (
    cd "$TMPDIR"
    "$bin/avr-size" "$profile.elf" > "$profile.size.txt"
    awk 'NR == 2 {
      flash = $1 + $2
      sram = $2 + $3
      printf "Application flash %d / 30720 bytes\n", flash
      printf "Static SRAM %d / 2048 bytes (excludes stack and heap)\n", sram
      if (flash > 30720 || sram > 2048 || flash <= 0) exit 1
    } END { if (NR < 2) exit 1 }' "$profile.size.txt" > limits.txt
    cat limits.txt >> "$profile.size.txt"
  )
done
for file in W01.hex W01.size.txt W01E.hex W01E.size.txt; do
  mv "$TMPDIR/$file" "build/$file"
done
cat build/W01.size.txt build/W01E.size.txt
echo "Built W01.hex (D / dry) and W01E.hex (E / water adapter). No device access."
