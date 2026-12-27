#!/bin/sh
set -eu
unset CDPATH
cd "$(dirname "$0")/.."
node tools/test_parts.cjs
node tools/test_cost.cjs
node dashboard/browser-test.cjs
node testing/browser.cjs
node testing/water/browser.cjs
node docs/cost-f.cjs
node testing/fast/browser.cjs
