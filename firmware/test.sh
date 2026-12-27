#!/bin/sh
set -eu
unset CDPATH
cd "$(dirname "$0")"
if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != "--example" ] && [ "$1" != "--gaps" ]; }; then
  echo "Usage: sh firmware/test.sh [--example|--gaps]" >&2
  exit 2
fi
TMPDIR=$(mktemp -d "$PWD/.test.XXXXXXXX")
export TMPDIR
trap 'rm -rf "$TMPDIR"' EXIT
"${CXX:-c++}" -std=c++11 -Wall -Wextra -Werror -Wpedantic \
  -Itests/fake tests/test.cpp -o "$TMPDIR/test-w01"
"$TMPDIR/test-w01" "$@"
if [ "$#" -eq 0 ]; then
  "${CXX:-c++}" -std=c++11 -Wall -Wextra -Werror -Wpedantic \
    -DW01_WATER_E=1 tests/water.cpp -o "$TMPDIR/test-water"
  "$TMPDIR/test-water"
fi
