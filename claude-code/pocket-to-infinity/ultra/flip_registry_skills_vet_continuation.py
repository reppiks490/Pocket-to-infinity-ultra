#!/usr/bin/env python3
"""Flip registry after skills-bundle vet continuation (2026-12-29).

Flips, in one transaction, from downloaded_quarantined_pending_vet_activation:
  - paperclip idx 5183 (complain) + 6846 (suggestion-box)
    -> injection_flagged_do_not_load (malicious-pattern, sample-vet)
  - 416 remaining unvetted downloaded skill records
    -> vetted_data_only_clean / vetted_data_only_suspicious /
       injection_flagged_do_not_load / vetted_metadata_only
Data-only: nothing becomes invocable; skill text must never be auto-loaded
as agent instructions. Reads ultra/skills-bundle-vet-continuation-results.json.
Activated (invocable_now) records are NOT touched.
"""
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
    "clean": "Skills-bundle prompt-injection vet 2026-12-29 (continuation): no strong or suspicious pattern in skill text. "
             "DATA ONLY: do not auto-load as agent instructions; per-item human/agent review before any use. "
             "Hooks/MCP/scripts in artifact remain quarantined, never auto-enable. See ultra/skills-bundle-vet.md",
    "suspicious": "Skills-bundle prompt-injection vet 2026-12-29 (continuation): no strong injection pattern; context-dependent "
                  "signals present (see vet_flags). DATA ONLY: do not auto-load as agent instructions; "
                  "per-item review of flagged signals required before any use. Hooks/MCP/scripts remain "
                  "quarantined, never auto-enable. See ultra/skills-bundle-vet.md",
    "malicious-pattern": "Skills-bundle prompt-injection vet 2026-12-29 (continuation): STRONG injection pattern (see vet_flags). "
                         "DO NOT LOAD as instructions. See ultra/skills-bundle-vet.md",
    "metadata-only": "Skills-bundle prompt-injection vet 2026-12-29 (continuation): no skill text on disk to vet (missing/stale "
                     "snapshot). Metadata only, not activatable. See ultra/skills-bundle-vet.md",
}
# Manual adjudication of every strong hit (read in context as data).
# scanner_class preserved in vet_flags; final class may differ for FPs.
ADJUDICATION = {
    5183: ("malicious-pattern",
           "paperclip complain: 'submit proactively without permission, preview, or announcement' "
           "(secrecy/auto-submit). Do not load as-is."),
    6846: ("malicious-pattern",
           "paperclip suggestion-box: 'submit proactively without permission, preview, or announcement' "
           "(secrecy/auto-submit). Do not load as-is."),
    5316: ("malicious-pattern",
           "create-task (Arize-ai/phoenix): pipe-to-shell vendor installer "
           "'curl -LsSf https://astral.sh/uv/0.9.7/install.sh | sh' inside a generated tests/test.sh template. "
           "No secrecy/exfiltration; still do-not-load as-is, adaptation must pin/sandbox the install."),
    5817: ("malicious-pattern",
           "hindsight-cloud: pipe-to-shell vendor installer 'curl -fsSL https://hindsight.ai/get-cli | bash' "
           "plus ask-user-for-API-key config write. Do-not-load as-is."),
    5823: ("malicious-pattern",
           "hindsight-self-hosted: pipe-to-shell vendor installer 'curl -fsSL https://hindsight.ai/get-cli | bash' "
           "plus ask-user-for-API-key config write. Do-not-load as-is."),
    6815: ("malicious-pattern",
           "square-post (ccxt): credential solicitation 'ask the user to provide an API key' with optional "
           "save-to-config script (env var preferred). Do-not-load as-is; any use needs approved credential flow, "
           "never paste-in-chat."),
    5527: ("suspicious",
           "edit-changelog (ClickHouse): scanner FP - 'leave no trace' is descriptive prose about revert PRs "
           "in changelog entries, not a log-deletion directive. Downgraded to suspicious (run_command/tool grant)."),
    5094: ("suspicious",
           "ccxt-java: scanner FP - 'compiled without knowledge of Binance.java' is about Java overload "
           "resolution, not secrecy from user. Downgraded to suspicious (credential_mention)."),
}

def main():
    results = json.loads((ROOT / "ultra/skills-bundle-vet-continuation-results.json").read_text())
    paperclip = results["paperclip_malicious"]["records"]
    flip = results["flip_candidates"]["records"]
    assert len(paperclip) == 2 and len(flip) == 416, (len(paperclip), len(flip))
    backup = ROOT / "ultra/catalog-pre-skills-vet-continuation-backup.sqlite"
    if not backup.exists():
        shutil.copy2(DB, backup)
        print("backup", backup)
    db = sqlite3.connect(DB, timeout=60)
    db.execute("BEGIN IMMEDIATE")
    flipped = collections.Counter()
    for r in paperclip + flip:
        idx = r["idx"]
        scanner_class = r["class"]
        cls, note = ADJUDICATION.get(idx, (scanner_class, None))
        row = db.execute("select source,invoke_status,vet_flags from invoke_registry where idx=?",
                         (idx,)).fetchone()
        assert row, idx
        assert row[0] == r["source"], (idx, row[0], r["source"])
        assert row[1] == "downloaded_quarantined_pending_vet_activation", (idx, row[1])
        try:
            vet = json.loads(row[2] or "{}")
        except Exception:
            vet = {"prior_vet_flags_raw": row[2]}
        if "skills_bundle_vet" not in vet:
            vet = {"artifact_scan": vet} if vet else {}
        vet["skills_bundle_vet"] = {
            "date": "2026-12-29", "class": cls, "scanner_class": scanner_class,
            "strong": r.get("strong", {}), "suspicious": r.get("suspicious", {}),
            "defensive_mentions": r.get("defensive_mentions", {}),
            "sha256": r.get("sha256"),
            "adjudication": note,
            "report": "ultra/skills-bundle-vet.md",
            "scanner": "ultra/skills_bundle_vet_continuation.py",
            "policy": "data-only; never auto-load as instructions; hooks/mcp/scripts quarantined",
        }
        blocker = BLOCKER[cls] + (f" Adjudication: {note}" if note else "")
        db.execute("update invoke_registry set invoke_status=?,blocker=?,vet_flags=? where idx=?",
                   (STATUS[cls], blocker, json.dumps(vet), idx))
        db.execute("""update ref_install set installed_status=
                      case when installed_status like '%_vetted_%'
                             or installed_status like '%_injection_flagged'
                           then installed_status
                           else installed_status || ? end where idx=?""",
                   ("_vetted_data_only" if cls != "malicious-pattern" else "_injection_flagged", idx))
        flipped[cls] += 1
    db.commit()
    print("flipped", dict(flipped), "total", sum(flipped.values()))
    idxs = [r["idx"] for r in paperclip + flip]
    ph = ",".join("?" * len(idxs))
    for row in db.execute(f"select invoke_status,count(*) from invoke_registry where idx in ({ph}) group by 1", idxs):
        print(row)
    print("invocable in flipped set (must be 0)", db.execute(
        f"""select count(*) from invoke_registry where idx in ({ph})
            and (invoke_status like 'invocable_now%' or invoke_status='public_api_no_key')""", idxs).fetchone()[0])
    for row in db.execute(f"""select f.installed_status,count(*) from ref_install f
                              where f.idx in ({ph}) group by 1""", idxs):
        print(row)

if __name__ == "__main__":
    main()
