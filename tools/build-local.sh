#!/bin/sh
# Use caller-supplied local paths. Do not fetch tools or open a serial port.
set -eu
unset CDPATH
if [ "$#" -eq 2 ]; then
  AVR_TOOLCHAIN=$1
  AVR_CORE=$2
elif [ "$#" -ne 0 ]; then
  echo 'Usage: sh tools/build-local.sh [AVR_TOOLCHAIN AVR_CORE]' >&2
  exit 2
fi
if [ -z "${AVR_TOOLCHAIN:-}" ] || [ -z "${AVR_CORE:-}" ]; then
  echo 'Set AVR_TOOLCHAIN (contains bin/avr-g++) and AVR_CORE (contains cores/arduino/).' >&2
  echo 'Example: AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh' >&2
  exit 2
fi
sh "$(dirname "$0")/../firmware/build_avr.sh" "$AVR_TOOLCHAIN" "$AVR_CORE"
sh "$(dirname "$0")/../firmware/fast/build.sh" "$AVR_TOOLCHAIN"
