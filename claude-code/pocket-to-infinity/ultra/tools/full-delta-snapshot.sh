#!/bin/bash
set -euo pipefail
cd ~/workspace/pocket-to-infinity
TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT=snapshots/full-delta-$TS
mkdir -p "$OUT"
SINCE="2026-12-30 02:18:38 UTC"
{
echo "full-delta snapshot $TS"
echo "timestamp_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "scope: ALL Pocket VM content added/modified since Dec29 snapshot-20261230T021838Z (entry dirs under references/downloads + references/installed/*/* newer than snapshot, references top files), plus whole small trees (ultra,index,app,site-fix,downloads,staging,repo-brain,export-stage,activated excl venv,root files,skill,connector)"
echo "combined with Dec29 501-chunk archive = entirety. Excluded: snapshots/ (parts50 duplicate of linked chunks), activated venvs (rebuildable, pins in smoke/requirements+reports), __pycache__/*.pyc"
echo "catalog_records_at_snapshot: $(python3 pocket.py counts 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["total"])' 2>/dev/null || echo unknown)"
} > "$OUT/SNAPSHOT.txt"
python3 - <<'PY'
import sqlite3
src=sqlite3.connect("index/catalog.sqlite")
dst=sqlite3.connect("index/catalog-snapshot.sqlite")
src.backup(dst); dst.close(); src.close()
print("catalog backup ok")
PY
LIST="$OUT/filelist0"
: > "$LIST"
# post-snapshot entry dirs (depth-limited, fast)
find references/downloads -mindepth 1 -maxdepth 1 -newermt "$SINCE" -print0 >> "$LIST"
find references/installed -mindepth 2 -maxdepth 2 -newermt "$SINCE" -print0 >> "$LIST"
find references/by-kind -mindepth 1 -maxdepth 1 -newermt "$SINCE" -print0 >> "$LIST" 2>/dev/null || true
find references -maxdepth 1 -type f -newermt "$SINCE" -print0 >> "$LIST"
# whole small trees + root files
for p in ultra index app site-fix downloads staging repo-brain export-stage-20261230 \
         pocket.py pocket.py.bak-pre-invoke pocket.py.bak-pre-ultra4-invoke \
         build_invoke_registry.py build_references_and_sitefix.py install_target_classes.py \
         make-snapshot.sh DELIVERABLE-2026-12-29.md HANDOFF-PACKAGE-PLAN.md \
         REPORT.md REPORT-ACTIVATION-WAVE1.md REPORT-ACTIVATION-WAVE-U2.md \
         REPORT-ACTIVATION-WAVE-U3-PREP.md REPORT-ACTIVATION-WAVE-U3.md \
         REPORT-ACTIVATION-WAVE-U4.md REPORT-ACTIVATION-WAVE-U5.md \
         REPORT-REFERENCES-AND-SITEFIX.md REPORT-TARGET-CLASSES.md \
         SCHEDULERS-DISABLED-2026-12-29.md ULTRA-PROGRAM.md activated \
         ../custom-skills/pocket-to-infinity ../custom-connectors/custom.sugra; do
  [ -e "$p" ] && printf '%s\0' "$p" >> "$LIST"
done
echo "top-level entries: $(tr -cd '\0' < "$LIST" | wc -c)" >> "$OUT/SNAPSHOT.txt"
tar --warning=no-file-changed --warning=no-file-removed \
  --exclude='activated/*/venv' --exclude='*/__pycache__' --exclude='*.pyc' \
  --null -T "$LIST" -cf - \
  | zstd -T0 -3 -q \
  | split -b 50M -d -a 4 - "$OUT/pocket-full-delta.tar.zst.part"
rm -f index/catalog-snapshot.sqlite
cd "$OUT"
cat pocket-full-delta.tar.zst.part* | sha256sum | awk '{print $1"  pocket-full-delta.tar.zst"}' > SHA256SUMS
sha256sum pocket-full-delta.tar.zst.part* >> SHA256SUMS
echo "chunks: $(ls pocket-full-delta.tar.zst.part* | wc -l)" >> SNAPSHOT.txt
du -sh . >> SNAPSHOT.txt
cat SNAPSHOT.txt
head -1 SHA256SUMS
echo "DONE $OUT"
