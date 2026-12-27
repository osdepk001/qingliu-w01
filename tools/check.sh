#!/bin/sh
set -eu
unset CDPATH PYTHONOPTIMIZE
cd "$(dirname "$0")/.."
python3 -B electronics/verify.py
python3 -B electronics/test_faults.py
python3 -B electronics/analog.py
sh firmware/test.sh
node dashboard/test.cjs
# POSIX pipelines propagate the last exit code only. Check both producers first.
work=$(mktemp -d "${TMPDIR:-/tmp}/w01-inputs.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
sh firmware/test.sh --example > "$work/example"
node dashboard/test.cjs --firmware < "$work/example"
sh firmware/test.sh --gaps > "$work/gaps"
node dashboard/test.cjs --gaps < "$work/gaps"
python3 -B mechanical/check.py
node mechanical/test_viewer.cjs
python3 -B tools/sync_cost.py --self-test
python3 -B tools/sync_cost.py --check
python3 -B tools/parts.py --check
python3 -B electronics/water/check.py
python3 -B mechanical/water/casework.py
python3 -B testing/water/model.py
python3 -B testing/water/report.py --check
python3 -B testing/water/verify.py
python3 -B electronics/fast/generate.py --check
python3 -B electronics/fast/check.py
python3 -B mechanical/fast/casework.py
python3 -B docs/cost-f.py --check
sh firmware/fast/test.sh
python3 -B testing/fast/model.py
python3 -B testing/fast/drive.py --self-test
python3 -B testing/fast/receive.py --self-test
node testing/fast/decoder-test.cjs
python3 -B testing/fast/report.py --check
python3 -B testing/fast/verify.py
python3 -B tools/audit.py
