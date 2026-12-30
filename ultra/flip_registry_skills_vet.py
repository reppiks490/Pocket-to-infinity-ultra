#!/usr/bin/env python3
"""Flip ECC records to vetted-data-only statuses after skills-bundle vet.
Data-only: nothing becomes invocable; skill text must never be auto-loaded
as agent instructions. Reads ultra/skills-bundle-vet-results.json."""
import collections, json, shutil, sqlite3
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
STATUS = {
    "clean": "vetted_data_only_clean",
    "suspicious": "vetted_data_only_suspicious",
    "malicious-pattern": "injection_flagged_do_not_load",
    "metadata-only": "vetted_metadata_only",
}
BLOCKER = {
    "clean": "Skills-bundle prompt-injection vet 2026-12-29: no strong or suspicious pattern in skill text. "
             "DATA ONLY: do not auto-load as agent instructions; per-item human/agent review before any use. "
             "Hooks/MCP/scripts in artifact remain quarantined, never auto-enable. See ultra/skills-bundle-vet.md",
    "suspicious": "Skills-bundle prompt-injection vet 2026-12-29: no strong injection pattern; context-dependent "
                  "signals present (see vet_flags). DATA ONLY: do not auto-load as agent instructions; "
                  "per-item review of flagged signals required before any use. Hooks/MCP/scripts remain "
                  "quarantined, never auto-enable. See ultra/skills-bundle-vet.md",
    "malicious-pattern": "Skills-bundle prompt-injection vet 2026-12-29: STRONG injection pattern (see vet_flags). "
                         "DO NOT LOAD as instructions. See ultra/skills-bundle-vet.md",
    "metadata-only": "Skills-bundle prompt-injection vet 2026-12-29: no skill text on disk to vet (missing/stale "
                     "snapshot or repository record). Metadata only, not activatable. See ultra/skills-bundle-vet.md",
}

def main():
    results = json.loads((ROOT / "ultra/skills-bundle-vet-results.json").read_text())
    ecc = results["bundles"]["affaan-m/ECC"]["records"]
    assert len(ecc) == 1070, len(ecc)
    backup = ROOT / "ultra/catalog-pre-skills-vet-backup.sqlite"
    if not backup.exists():
        shutil.copy2(DB, backup)
        print("backup", backup)
    db = sqlite3.connect(DB, timeout=60)
    db.execute("BEGIN IMMEDIATE")
    flipped = collections.Counter()
    for r in ecc:
        idx, cls = r["idx"], r["class"]
        row = db.execute("select source,invoke_status,vet_flags from invoke_registry where idx=?",
                         (idx,)).fetchone()
        assert row and row[0] == "https://github.com/affaan-m/ECC.git", (idx, row)
        try:
            vet = json.loads(row[2] or "{}")
        except Exception:
            vet = {"prior_vet_flags_raw": row[2]}
        if "skills_bundle_vet" not in vet:
            vet = {"artifact_scan": vet} if vet else {}
        vet["skills_bundle_vet"] = {
            "date": "2026-12-29", "class": cls,
            "strong": r.get("strong", {}), "suspicious": r.get("suspicious", {}),
            "defensive_mentions": r.get("defensive_mentions", {}),
            "report": "ultra/skills-bundle-vet.md",
            "scanner": "ultra/skills_bundle_vet.py",
            "policy": "data-only; never auto-load as instructions; hooks/mcp/scripts quarantined",
        }
        db.execute("update invoke_registry set invoke_status=?,blocker=?,vet_flags=? where idx=?",
                   (STATUS[cls], BLOCKER[cls], json.dumps(vet), idx))
        db.execute("""update ref_install set installed_status=
                      case when installed_status like '%_vetted_%' then installed_status
                           else installed_status || ? end where idx=?""",
                   ("_vetted_data_only" if cls != "malicious-pattern" else "_injection_flagged", idx))
        flipped[cls] += 1
    db.commit()
    print("flipped", dict(flipped), "total", sum(flipped.values()))
    for row in db.execute("""select invoke_status,count(*) from invoke_registry
                             where source='https://github.com/affaan-m/ECC.git' group by 1"""):
        print(row)
    for row in db.execute("""select f.installed_status,count(*) from records r
                             join invoke_registry i on i.idx=r.idx join ref_install f on f.idx=r.idx
                             where i.source='https://github.com/affaan-m/ECC.git' group by 1"""):
        print(row)
    print("invocable ECC (must be 0)", db.execute(
        """select count(*) from invoke_registry where source='https://github.com/affaan-m/ECC.git'
           and (invoke_status like 'invocable_now%' or invoke_status='public_api_no_key')""").fetchone()[0])

if __name__ == "__main__":
    main()
