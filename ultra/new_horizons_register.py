#!/usr/bin/env python3
"""Register new-horizons wave1 downloads in Pocket, continuing after
frontier wave3. Aborts if wave3 has not landed (max_idx still 9376):
wave3's script asserts max_idx==9376 before registering idx 9377+, so
inserting first would abort it. Reserve range in that case: 9407-9421
(9377-9406 reserved for wave3's 30). Backs up DB before inserting."""
import json, shutil, sqlite3, sys
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
MANIFEST = ROOT / "ultra/new-horizons-wave1-manifest.json"
REG = ROOT / "ultra/new-horizons-registry.jsonl"

def main():
    data = json.loads(MANIFEST.read_text())
    results = data["results"]
    con = sqlite3.connect(DB)
    cur_max = con.execute("select max(idx) from records").fetchone()[0]
    total = con.execute("select count(*) from records").fetchone()[0]
    print(f"before total={total} max_idx={cur_max} to_register={len(results)}")
    if cur_max == 9376:
        print("ABORT: frontier wave3 not yet landed (max_idx=9376). "
              "Reserved idx for this batch: 9407-9421 (9377-9406 = wave3). "
              "Re-run after wave3 registers.")
        con.close(); sys.exit(2)
    backup = ROOT / "ultra/catalog-pre-new-horizons-wave1-backup.sqlite"
    if not backup.exists():
        # consistent backup via sqlite backup API (safe vs concurrent readers)
        bcon = sqlite3.connect(backup); con.backup(bcon); bcon.close()
        print(f"backup {backup}")
    next_idx = cur_max + 1; registered = []
    for rec in results:
        dup = con.execute("select idx from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (rec["url"], rec["repo"])).fetchone()
        if dup:
            rec["idx"] = dup[0]; rec["already_registered"] = True; registered.append(rec)
            print(f"already {rec['repo']} idx={dup[0]}"); continue
        idx = next_idx; next_idx += 1; rec["idx"] = idx
        desc = (f"New-horizons wave1 score {rec['score']}: {rec['why']} "
                f"| stars {rec['stars']} (Dec 2026 search read)")
        if rec["study_only"]:
            desc += f" | STUDY-ONLY ({rec['study_only_reason']}) — do not embed without license review"
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx, "frontier", rec["repo"], desc, rec["category"], "",
             "quarantined; vet activation per-item after review; no execution in new-horizons wave1"
             + (f"; STUDY-ONLY {rec['study_only_reason']}" if rec["study_only"] else ""),
             rec["license"], rec["url"], rec["head"],
             "new-horizons quarantined wave1; shallow clone downloaded; not executed/installed"))
        vet_flags = json.dumps(dict(files_scanned=rec["vet"]["files_scanned"], flags=rec["vet"]["flags"],
            install_hooks=rec["vet"]["install_hooks"], manifest_sha256=rec["manifest_sha256"],
            file_count=rec["file_count"]))
        con.execute("INSERT OR REPLACE INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx, "frontier", rec["repo"], "downloaded_shallow_clone", rec["path"],
             rec["url"] + ".git", rec["license"], rec["bytes"],
             json.dumps([dict(type="repository", head=rec["head"])]),
             "downloaded_quarantined_pending_vet_activation",
             "vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable"
             + (f"; STUDY-ONLY {rec['study_only_reason']}" if rec["study_only"] else ""), vet_flags))
        con.execute("INSERT OR REPLACE INTO ref_install VALUES (?,?,?,?,?)",
            (idx, "new_horizons_wave1_quarantined", "downloaded_quarantined",
             json.dumps(rec["vet"]["flags"]), rec["manifest_sha256"]))
        registered.append(rec); print(f"registered {rec['repo']} idx={idx}")
    con.commit()
    total_after = con.execute("select count(*) from records").fetchone()[0]
    max_after = con.execute("select max(idx) from records").fetchone()[0]
    con.close()
    existing = set()
    if REG.exists():
        for l in REG.read_text().splitlines():
            if l.strip():
                try: existing.add(json.loads(l)["repo"].lower())
                except Exception: pass
    with open(REG, "a") as fh:
        for rec in registered:
            if rec["repo"].lower() in existing: continue
            fh.write(json.dumps(dict(repo=rec["repo"], url=rec["url"], kind="frontier",
                category=rec["category"], score=rec["score"], stars=rec["stars"],
                license=rec["license"], why=rec["why"],
                dedupe="NEW vs Pocket 9376 by repo URL + name + basename; beyond frontier top50/wave2/wave3/51+ queue",
                status="downloaded_quarantined_pending_vet_activation",
                installed_path=rec["path"], head=rec["head"], bytes=rec["bytes"],
                manifest_sha256=rec["manifest_sha256"], vet_flags=rec["vet"]["flags"],
                pocket_idx=rec["idx"], wave="new-horizons-1",
                study_only=rec["study_only"], study_only_reason=rec["study_only_reason"])) + "\n")
    data["registered"] = [dict(repo=r["repo"], idx=r["idx"]) for r in registered]
    data["pocket_after"] = total_after; data["max_idx_after"] = max_after
    MANIFEST.write_text(json.dumps(data, indent=1))
    print(f"DONE pocket {total}->{total_after} max_idx {cur_max}->{max_after}")

if __name__ == "__main__":
    main()
