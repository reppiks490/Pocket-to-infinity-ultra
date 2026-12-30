#!/usr/bin/env python3
"""Flip sampled-bundle skill records to vetted-data-only statuses.

Sample-vet flip (approved 2026-12-30) for the bundles vetted report-only in
ultra/skills-bundle-vet.md / ultra/skills-bundle-vet-results.json:
  ruvnet/ruflo, K-Dense-AI/scientific-agent-skills, paperclipai/paperclip,
  TencentCloud/Octop, mem0ai/mem0, anthropics/claude-plugins-official,
  NVIDIA/OpenShell  (829 records; ECC already flipped separately).

Guard: ONLY rows still 'downloaded_quarantined_pending_vet_activation' flip.
Anything else (invocable_now / activated by a U-wave, already
injection_flagged_do_not_load, already vetted_*, ...) is skipped untouched
and reported -- e.g. mem0's 56 were activated by U2 and paperclip's 2
malicious-pattern records were flipped by the continuation, so both sets
skip. Data-only: nothing becomes invocable; skill text must never be
auto-loaded as agent instructions. Nothing is executed from skill text.

Usage:
  python3 ultra/flip_registry_skills_vet_sampled.py --dry-run   # counts only
  python3 ultra/flip_registry_skills_vet_sampled.py             # backup + flip
"""
import argparse, collections, json, shutil, sqlite3, sys
from datetime import datetime
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
RESULTS = ROOT / "ultra/skills-bundle-vet-results.json"
QUARANTINED = "downloaded_quarantined_pending_vet_activation"
# Sampled bundles only -- ECC (affaan-m/ECC) was flipped by
# flip_registry_skills_vet.py and must not be re-flipped here.
BUNDLES = [
    "ruvnet/ruflo",
    "K-Dense-AI/scientific-agent-skills",
    "paperclipai/paperclip",
    "TencentCloud/Octop",
    "mem0ai/mem0",
    "anthropics/claude-plugins-official",
    "NVIDIA/OpenShell",
]
STATUS = {
    "clean": "vetted_data_only_clean",
    "suspicious": "vetted_data_only_suspicious",
    "malicious-pattern": "injection_flagged_do_not_load",
    "metadata-only": "vetted_metadata_only",
}
BLOCKER = {
    "clean": "Skills-bundle prompt-injection vet 2026-12-29 (sampled bundles, flipped 2026-12-30): no strong or suspicious pattern in skill text. "
             "DATA ONLY: do not auto-load as agent instructions; per-item human/agent review before any use. "
             "Hooks/MCP/scripts in artifact remain quarantined, never auto-enable. See ultra/skills-bundle-vet.md",
    "suspicious": "Skills-bundle prompt-injection vet 2026-12-29 (sampled bundles, flipped 2026-12-30): no strong injection pattern; context-dependent "
                  "signals present (see vet_flags). DATA ONLY: do not auto-load as agent instructions; "
                  "per-item review of flagged signals required before any use. Hooks/MCP/scripts remain "
                  "quarantined, never auto-enable. See ultra/skills-bundle-vet.md",
    "malicious-pattern": "Skills-bundle prompt-injection vet 2026-12-29 (sampled bundles, flipped 2026-12-30): STRONG injection pattern (see vet_flags). "
                         "DO NOT LOAD as instructions. See ultra/skills-bundle-vet.md",
    "metadata-only": "Skills-bundle prompt-injection vet 2026-12-29 (sampled bundles, flipped 2026-12-30): no skill text on disk to vet (missing/stale "
                     "snapshot). Metadata only, not activatable. See ultra/skills-bundle-vet.md",
}


def load_targets():
    """Return [(bundle, record), ...]; abort on any missing/invalid class,
    duplicate idx, or missing bundle -- fail closed before any DB write."""
    results = json.loads(RESULTS.read_text())
    bundles = results.get("bundles", {})
    targets, problems, seen = [], [], {}
    for bundle in BUNDLES:
        records = bundles.get(bundle, {}).get("records")
        if records is None:
            problems.append(f"bundle missing from results json: {bundle}")
            continue
        for r in records:
            idx, cls = r.get("idx"), r.get("class")
            if not isinstance(idx, int):
                problems.append(f"{bundle}: record without integer idx: {r!r:.200}")
                continue
            if cls not in STATUS:
                problems.append(f"{bundle} idx {idx}: missing/invalid class {cls!r}")
                continue
            if idx in seen:
                problems.append(f"idx {idx} duplicated: {seen[idx]} and {bundle}")
                continue
            seen[idx] = bundle
            targets.append((bundle, r))
    return targets, problems


def classify(db, targets):
    """Split targets into flip candidates vs skipped; collect mismatches.
    A row flips only if it exists, its source matches the bundle, and its
    invoke_status is still the quarantined status. Every other status is
    a skip (reported, untouched). Missing row / source mismatch = problem."""
    flip, skipped, problems = [], [], []
    for bundle, r in targets:
        idx = r["idx"]
        row = db.execute(
            "select source,invoke_status,vet_flags from invoke_registry where idx=?",
            (idx,)).fetchone()
        if row is None:
            problems.append(f"{bundle} idx {idx}: no invoke_registry row")
            continue
        expected_source = f"https://github.com/{bundle}.git"
        if row[0] != expected_source:
            problems.append(
                f"{bundle} idx {idx}: source mismatch {row[0]!r} != {expected_source!r}")
            continue
        if row[1] == QUARANTINED:
            flip.append((bundle, r, row[2]))
        else:
            skipped.append((bundle, r, row[1]))
    return flip, skipped, problems


def report(flip, skipped, verb):
    by_bundle_class = collections.Counter((b, r["class"]) for b, r, _ in flip)
    by_class = collections.Counter(r["class"] for _, r, _ in flip)
    print(f"{verb}: {len(flip)} records")
    for bundle in BUNDLES:
        parts = {cls: by_bundle_class[(bundle, cls)] for cls in STATUS
                 if by_bundle_class[(bundle, cls)]}
        if parts:
            print(f"  {bundle}: {sum(parts.values())} {parts}")
    print(f"  by class: {dict(by_class)}")
    print(f"  -> statuses: { {STATUS[c]: n for c, n in by_class.items()} }")
    skip_counter = collections.Counter((b, status, r["class"]) for b, r, status in skipped)
    print(f"skipped (not {QUARANTINED}, untouched): {len(skipped)}")
    for (bundle, status, cls), n in sorted(skip_counter.items()):
        print(f"  {bundle}: {n} x status={status} class={cls}")


def backup_db():
    """Pre-flip backup, never overwriting an earlier one: canonical name
    first, timestamped name if that already exists (so the backup is
    always the immediate pre-flip state)."""
    backup = ROOT / "ultra/catalog-pre-skills-vet-sampled-backup.sqlite"
    if backup.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = ROOT / f"ultra/catalog-pre-skills-vet-sampled-backup-{stamp}.sqlite"
    shutil.copy2(DB, backup)
    print("backup", backup)
    return backup


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true",
                    help="print counts by bundle/class and skips; write nothing, no backup")
    args = ap.parse_args()

    targets, problems = load_targets()
    print(f"sampled-bundle records in results json: {len(targets)} "
          f"across {len(BUNDLES)} bundles")

    if args.dry_run:
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=60)
    else:
        db = sqlite3.connect(DB, timeout=60)
    flip, skipped, db_problems = classify(db, targets)
    problems += db_problems
    if problems:
        print("PROBLEMS (missing/mismatched; aborting, nothing written):", file=sys.stderr)
        for p in problems:
            print(" ", p, file=sys.stderr)
        return 1
    print("missing/mismatched results: 0")

    if args.dry_run:
        report(flip, skipped, "would flip")
        print("dry-run: no backup, no writes")
        return 0

    report(flip, skipped, "flipping")
    backup_db()
    # Re-classify inside the write transaction so a status change between
    # the report above and BEGIN IMMEDIATE (e.g. a U-wave activation)
    # is honoured by the guard, not overwritten.
    db.execute("BEGIN IMMEDIATE")
    flip, skipped, problems = classify(db, targets)
    if problems:
        db.rollback()
        print("PROBLEMS after BEGIN IMMEDIATE (rolled back):", problems, file=sys.stderr)
        return 1
    flipped = collections.Counter()
    for bundle, r, prior_vet_flags in flip:
        idx, cls = r["idx"], r["class"]
        try:
            vet = json.loads(prior_vet_flags or "{}")
        except Exception:
            vet = {"prior_vet_flags_raw": prior_vet_flags}
        if "skills_bundle_vet" not in vet:
            vet = {"artifact_scan": vet} if vet else {}
        vet["skills_bundle_vet"] = {
            "date": "2026-12-29", "flipped": "2026-12-30", "class": cls,
            "bundle": bundle,
            "strong": r.get("strong", {}), "suspicious": r.get("suspicious", {}),
            "defensive_mentions": r.get("defensive_mentions", {}),
            "sha256": r.get("sha256"),
            "report": "ultra/skills-bundle-vet.md",
            "scanner": "ultra/skills_bundle_vet.py",
            "policy": "data-only; never auto-load as instructions; hooks/mcp/scripts quarantined",
        }
        cur = db.execute(
            "update invoke_registry set invoke_status=?,blocker=?,vet_flags=? "
            "where idx=? and invoke_status=?",
            (STATUS[cls], BLOCKER[cls], json.dumps(vet), idx, QUARANTINED))
        assert cur.rowcount == 1, (idx, cur.rowcount)
        db.execute("""update ref_install set installed_status=
                      case when installed_status like '%_vetted_%'
                             or installed_status like '%_injection_flagged'
                           then installed_status
                           else installed_status || ? end where idx=?""",
                   ("_vetted_data_only" if cls != "malicious-pattern"
                    else "_injection_flagged", idx))
        flipped[cls] += 1
    db.commit()
    print("flipped", dict(flipped), "total", sum(flipped.values()))
    print(f"skipped in-transaction (untouched): {len(skipped)}")

    idxs = [r["idx"] for _, r, _ in flip]
    if idxs:
        ph = ",".join("?" * len(idxs))
        for row in db.execute(
                f"select invoke_status,count(*) from invoke_registry "
                f"where idx in ({ph}) group by 1", idxs):
            print(row)
        invocable = db.execute(
            f"""select count(*) from invoke_registry where idx in ({ph})
                and (invoke_status like 'invocable_now%'
                     or invoke_status='public_api_no_key')""", idxs).fetchone()[0]
        print("invocable in flipped set (must be 0)", invocable)
        assert invocable == 0
        still_quarantined = db.execute(
            f"select count(*) from invoke_registry where idx in ({ph}) "
            f"and invoke_status=?", idxs + [QUARANTINED]).fetchone()[0]
        print("still quarantined in flipped set (must be 0)", still_quarantined)
        assert still_quarantined == 0
        for row in db.execute(
                f"select installed_status,count(*) from ref_install "
                f"where idx in ({ph}) group by 1", idxs):
            print(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
