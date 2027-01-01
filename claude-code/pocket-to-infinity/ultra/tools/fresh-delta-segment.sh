#!/bin/bash
# Build one segment of fresh-delta (quota-safe segmented archive set).
# Usage: fresh-delta-segment.sh <segment_index> <segment_count> <snapshot_name>
# Segments balanced by raw dir sizes in ultra/fresh-delta-dir-sizes.json
# (greedy bin-pack, deterministic). Segment 0 also carries whole small trees.
set -uo pipefail
SEG=$1; NSEG=$2; NAME=$3
cd ~/workspace/pocket-to-infinity
OUT=snapshots/$NAME/segment-$SEG
mkdir -p "$OUT"
if [ "$SEG" = "0" ]; then
python3 - <<'PY'
import sqlite3
src=sqlite3.connect("index/catalog.sqlite")
dst=sqlite3.connect("index/catalog-snapshot.sqlite")
src.backup(dst); dst.close(); src.close()
print("catalog backup ok", flush=True)
PY
fi
python3 - "$SEG" "$NSEG" "$OUT/filelist0" <<'PY'
import json, sys, os
seg, nseg, listpath = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
entries = json.load(open("ultra/fresh-delta-dir-sizes.json"))
# greedy bin-pack largest first into lightest segment (deterministic)
bins = [[] for _ in range(nseg)]; loads = [0]*nseg
for path, size in sorted(entries, key=lambda x: (-x[1], x[0])):
    i = min(range(nseg), key=lambda k: loads[k])
    bins[i].append(path); loads[i] += size
print(f"segment loads raw GiB: {[round(l/2**30,2) for l in loads]}", flush=True)
mine = sorted(bins[seg])
print(f"segment {seg}: {len(mine)} entry dirs, raw {loads[seg]/2**30:.2f} GiB", flush=True)
with open(listpath, "wb") as f:
    for p in mine:
        f.write(p.encode() + b"\0")
    if seg == 0:
        # references top files newer than full-delta
        import datetime
        cut = datetime.datetime(2026,12,30,21,43,30,tzinfo=datetime.timezone.utc).timestamp()
        for e in sorted(os.scandir("references"), key=lambda e: e.name):
            if e.is_file(follow_symlinks=False) and e.stat(follow_symlinks=False).st_mtime > cut:
                f.write(e.path.encode() + b"\0")
        for p in ["ultra","index","app","site-fix","downloads","staging","repo-brain",
                  "auditable-handoff-2333","pushall-stage","activated","pocket.py",
                  "build_invoke_registry.py","build_references_and_sitefix.py",
                  "install_target_classes.py","make-snapshot.sh","DELIVERABLE-2026-12-29.md",
                  "HANDOFF-PACKAGE-PLAN.md","REPORT.md","REPORT-ACTIVATION-WAVE1.md",
                  "REPORT-ACTIVATION-WAVE-U2.md","REPORT-ACTIVATION-WAVE-U3-PREP.md",
                  "REPORT-ACTIVATION-WAVE-U3.md","REPORT-ACTIVATION-WAVE-U4.md",
                  "REPORT-ACTIVATION-WAVE-U5.md","REPORT-REFERENCES-AND-SITEFIX.md",
                  "REPORT-TARGET-CLASSES.md","SCHEDULERS-DISABLED-2026-12-29.md",
                  "ULTRA-PROGRAM.md","../custom-skills/pocket-to-infinity",
                  "../custom-connectors/custom.sugra"]:
            if os.path.exists(p):
                f.write(p.encode() + b"\0")
PY
{
echo "fresh-delta $NAME segment $SEG of $NSEG"
echo "timestamp_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "supersedes broken delta-20261231T034900Z (91/370 parts missing, never uploaded; parts deleted 2026-12-31 after source retained, 90 published links expire 2027-01-02, do not rely)"
echo "scope: segment of ALL Pocket content added/modified since full-delta-20261230T214330Z (278 download/installed/by-kind entry dirs balanced across $NSEG segments; segment 0 also whole small trees ultra/index incl consistent catalog-snapshot.sqlite/app/site-fix/downloads/staging/repo-brain/auditable-handoff-2333/pushall-stage/activated excl venv/root files/skill/sugra)"
echo "restore: download ALL segments, verify each whole sha256, unpack each tar.zst into same root (paths pocket-to-infinity/...; skill at pocket-to-infinity/custom-skills/pocket-to-infinity, sugra at pocket-to-infinity/custom-connectors/custom.sugra). Combined with Dec29 501 + full-delta 404 = entirety."
echo "catalog_records_at_snapshot: 20175 (segment 0 index/catalog-snapshot.sqlite is consistent copy)"
} > "$OUT/SNAPSHOT.txt"
tar --warning=no-file-changed --warning=no-file-removed \
  --exclude='activated/*/venv' --exclude='*/__pycache__' --exclude='*.pyc' \
  --transform 's,^\(\.\./\)\?,pocket-to-infinity/,' \
  --null -T "$OUT/filelist0" -cf - \
  | zstd -T0 -3 -q \
  | split -b 50M -d -a 4 - "$OUT/pocket-fresh-delta-seg$SEG.tar.zst.part"
PIPE=("${PIPESTATUS[@]}")
echo "tar/zstd/split exits: ${PIPE[*]}"
[ "$SEG" = "0" ] && rm -f index/catalog-snapshot.sqlite
if [ "${PIPE[2]}" != "0" ]; then echo "BUILD FAIL segment $SEG"; exit 1; fi
cd "$OUT"
cat pocket-fresh-delta-seg$SEG.tar.zst.part* | sha256sum | awk -v n="pocket-fresh-delta-seg$SEG.tar.zst" '{print $1"  "n}' > SHA256SUMS
sha256sum pocket-fresh-delta-seg$SEG.tar.zst.part* >> SHA256SUMS
echo "chunks: $(ls pocket-fresh-delta-seg$SEG.tar.zst.part* | wc -l) x 50MiB (last partial)" >> SNAPSHOT.txt
echo "bytes: $(du -sb . | cut -f1)" >> SNAPSHOT.txt
head -1 SHA256SUMS >> SNAPSHOT.txt
cat pocket-fresh-delta-seg$SEG.tar.zst.part* | zstd -t -q && echo "zstd verify OK" >> SNAPSHOT.txt || echo "zstd verify FAIL" >> SNAPSHOT.txt
cat SNAPSHOT.txt
echo "DONE $OUT"
