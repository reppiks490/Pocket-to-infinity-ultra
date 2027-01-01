#!/bin/bash
set -euo pipefail
cd ~/workspace/pocket-to-infinity
TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT=snapshots/snapshot-$TS
mkdir -p "$OUT"
echo "snapshot $TS" > "$OUT/SNAPSHOT.txt"
date -u +"timestamp_utc %Y-%m-%dT%H:%M:%SZ" >> "$OUT/SNAPSHOT.txt"
echo "note: first snapshot; Wave U2 may add delta after this timestamp; 10pct trigger publishes updated release" >> "$OUT/SNAPSHOT.txt"
tar --warning=no-file-changed --warning=no-file-removed --zstd -cf - \
  --exclude='activated/*/venv' --exclude='*/__pycache__' --exclude='*.pyc' \
  references activated app index ultra pocket.py REPORT*.md ULTRA-PROGRAM.md HANDOFF-PACKAGE-PLAN.md SCHEDULERS-DISABLED-2026-12-29.md repo-brain \
  | split -b 1900M -d -a 3 - "$OUT/pocket-archive.tar.zst.part"
cd "$OUT"
cat pocket-archive.tar.zst.part* | sha256sum | awk '{print $1"  pocket-archive.tar.zst"}' > SHA256SUMS
sha256sum pocket-archive.tar.zst.part* >> SHA256SUMS
ls -lh >> SNAPSHOT.txt
sha256sum -c SHA256SUMS
echo "DONE $OUT"
ls -lh
