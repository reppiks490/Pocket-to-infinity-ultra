#!/bin/sh
# Run from a clean environment. On Linux see README.md for network isolation.
set -eu
cd "$(dirname "$0")"
case "${1:-}" in
  ""|--full) ;;
  *) echo "Usage: sh verify.sh [--full]" >&2; exit 2 ;;
esac
node --version
python3 -I -B --version
python3 -I -B build.py --check
node tests/sensor.mjs
node tests/temporal.mjs
node tests/spectral.mjs
node tests/core.mjs
node tests/proof.mjs
node tests/benchmark.mjs
node tests/transport.mjs
python3 -I -B tests/documents.py
if [ "${1:-}" = --full ]; then
 python3 -I -B tests/reference.py
 python3 -I -B tests/phone.py
fi
