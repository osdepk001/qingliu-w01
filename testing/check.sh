#!/bin/sh
# Offline regression. No installation, no network and no connection to a physical port.
set -eu
unset CDPATH PYTHONOPTIMIZE
cd "$(dirname "$0")/.."
if [ ! -s firmware/build/W01.hex ] || [ ! -s firmware/build/W01E.hex ] || [ ! -s firmware/build/W01F.hex ]; then
    echo 'Full regression requires a local build of W01.hex, W01E.hex and W01F.hex.' >&2
    echo 'Build first: AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh' >&2
    echo 'For source checks without a HEX file, run sh tools/check.sh.' >&2
    exit 2
fi
sh tools/check.sh
python3 -B testing/fast/model.py --spice
node testing/fast/avr/run.cjs
python3 -B testing/fast/pulse.py
python3 -B testing/water/model.py --spice
python3 -B testing/water/coverage.py
node testing/emulator/run.cjs --water
python3 -B testing/water/protocol.py
python3 -B testing/analog/run.py
node testing/emulator/run.cjs
node testing/emulator/run.cjs --hum
node testing/emulator/run.cjs --events
python3 -B testing/analog/windows.py
python3 -B testing/analog/matched.py
python3 -B testing/analog/harness.py --spice
python3 -B testing/firmware/run.py --check
python3 -B testing/firmware/check_guards.py
python3 -B testing/firmware/schedule.py --check
python3 -B testing/serial/run.py
python3 -B testing/serial/streams.py
python3 -B testing/roundtrip.py
python3 -B testing/mech/run.py
node testing/emulator/run.cjs --spikes
python3 -B testing/report.py --check
python3 -B testing/serial/mutations.py
echo 'PASS W01 D, E and F simulation regressions. Physical acceptance remains open.'
