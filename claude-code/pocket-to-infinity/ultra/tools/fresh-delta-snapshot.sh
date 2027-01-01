#!/bin/bash
# Fresh delta superseding broken delta-20261231T034900Z (91/370 parts missing).
# Scope: everything added/modified since full-delta-20261230T214330Z, i.e.
# broken-delta content (waves 3-6 + Infisical) + wave7/8 downloads + current
# catalog/ultra/reports/small trees. Combined with Dec29 501 + full-delta 404
# = entirety. Excluded: snapshots/, activated venvs (rebuildable from pins),
# __pycache__/*.pyc.
set -uo pipefail
cd ~/workspace/pocket-to-infinity
TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT=snapshots/fresh-delta-$TS
mkdir -p "$OUT"
SINCE="2026-12-30 21:43:30 UTC"
python3 - <<'PY'
import sqlite3
src=sqlite3.connect("index/catalog.sqlite")
dst=sqlite3.connect("index/catalog-snapshot.sqlite")
src.backup(dst); dst.close(); src.close()
print("catalog backup ok", flush=True)
PY
COUNTS=$(python3 - <<'PY'
import sqlite3
c=sqlite3.connect("index/catalog-snapshot.sqlite")
try:
    total=c.execute("select count(*) from records").fetchone()[0]
except Exception as e:
    total=f"unknown({e})"
print(total)
PY
)
{
echo "fresh-delta snapshot $TS"
echo "timestamp_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "supersedes: delta-20261231T034900Z BROKEN (91/370 parts missing locally, never uploaded: part0182-0248, part0252-0275; 90/372 published links expire 2027-01-02, do not rely on it)"
echo "scope: ALL Pocket content added/modified since full-delta-20261230T214330Z (references/downloads + references/installed/*/* + references/by-kind/* entry dirs newer than $SINCE, references top files), plus whole small trees (ultra,index incl consistent catalog-snapshot.sqlite,app,site-fix,downloads,staging,repo-brain,auditable-handoff-2333,pushall-stage,activated excl venv,root files,skill,sugra connector)"
echo "combined with Dec29 501-chunk + full-delta 404-chunk archives = entirety. Excluded: snapshots/, activated venvs (rebuildable, pins in archive), __pycache__/*.pyc"
echo "catalog_records_at_snapshot: $COUNTS"
echo "consistent catalog file: index/catalog-snapshot.sqlite (restore over catalog.sqlite)"
} > "$OUT/SNAPSHOT.txt"
LIST="$OUT/filelist0"
: > "$LIST"
find references/downloads -mindepth 1 -maxdepth 1 -newermt "$SINCE" -print0 >> "$LIST"
find references/installed -mindepth 2 -maxdepth 2 -newermt "$SINCE" -print0 >> "$LIST"
find references/by-kind -mindepth 1 -maxdepth 1 -newermt "$SINCE" -print0 >> "$LIST" 2>/dev/null || true
find references -maxdepth 1 -type f -newermt "$SINCE" -print0 >> "$LIST"
for p in ultra index app site-fix downloads staging repo-brain auditable-handoff-2333 pushall-stage \
         pocket.py build_invoke_registry.py build_references_and_sitefix.py install_target_classes.py \
         make-snapshot.sh DELIVERABLE-2026-12-29.md HANDOFF-PACKAGE-PLAN.md \
         REPORT.md REPORT-ACTIVATION-WAVE1.md REPORT-ACTIVATION-WAVE-U2.md \
         REPORT-ACTIVATION-WAVE-U3-PREP.md REPORT-ACTIVATION-WAVE-U3.md \
         REPORT-ACTIVATION-WAVE-U4.md REPORT-ACTIVATION-WAVE-U5.md \
         REPORT-REFERENCES-AND-SITEFIX.md REPORT-TARGET-CLASSES.md \
         SCHEDULERS-DISABLED-2026-12-29.md ULTRA-PROGRAM.md activated \
         ../custom-skills/pocket-to-infinity ../custom-connectors/custom.sugra; do
  [ -e "$p" ] && printf '%s\0' "$p" >> "$LIST"
done
# prefix entries with pocket-to-infinity/ via transform for a clean restore root
echo "top-level entries: $(tr -cd '\0' < "$LIST" | wc -c)" >> "$OUT/SNAPSHOT.txt"
echo "download dirs: $(tr '\0' '\n' < "$LIST" | grep -c '^references/downloads/')" >> "$OUT/SNAPSHOT.txt"
cat "$OUT/SNAPSHOT.txt"
tar --warning=no-file-changed --warning=no-file-removed \
  --exclude='activated/*/venv' --exclude='*/__pycache__' --exclude='*.pyc' \
  --transform 's,^\(\.\./\)\?,pocket-to-infinity/,' \
  --null -T "$LIST" -cf - \
  | zstd -T0 -3 -q \
  | split -b 50M -d -a 4 - "$OUT/pocket-fresh-delta.tar.zst.part"
PIPE=("${PIPESTATUS[@]}")
echo "tar/zstd/split exits: ${PIPE[*]}"
rm -f index/catalog-snapshot.sqlite
cd "$OUT"
ls pocket-fresh-delta.tar.zst.part* | wc -l > chunks.count
cat pocket-fresh-delta.tar.zst.part* | sha256sum | awk '{print $1"  pocket-fresh-delta.tar.zst"}' > SHA256SUMS
sha256sum pocket-fresh-delta.tar.zst.part* >> SHA256SUMS
echo "chunks: $(cat chunks.count) x 50MiB (last partial)" >> SNAPSHOT.txt
echo "bytes: $(du -sb . | cut -f1)" >> SNAPSHOT.txt
head -1 SHA256SUMS >> SNAPSHOT.txt
# verify: zstd stream integrity over reassembled parts
cat pocket-fresh-delta.tar.zst.part* | zstd -t -q && echo "zstd verify OK" >> SNAPSHOT.txt || echo "zstd verify FAIL" >> SNAPSHOT.txt
cat SNAPSHOT.txt
echo "DONE $OUT"
