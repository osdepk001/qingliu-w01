#!/bin/sh
set -eu
unset CDPATH
cd "$(dirname "$0")"
dir=$(mktemp -d "${TMPDIR:-/tmp}/w01-fast.XXXXXXXX")
trap 'rm -rf "$dir"' EXIT
"${CXX:-c++}" -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -UNDEBUG \
    regression.cpp -o "$dir/test"
"$dir/test"
