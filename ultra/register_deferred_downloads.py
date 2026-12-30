#!/usr/bin/env python3
"""Register T-014 deferred downloads (51) quarantined. Single-writer:
backup first, BEGIN IMMEDIATE, re-check max idx/counts inside transaction,
dedupe by url/name, never touch existing rows (Lane 1 flips preserved)."""
import json, sqlite3
from pathlib import Path
ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
MF = ROOT / "ultra/deferred-downloads-wave-manifest.json"
con = sqlite3.connect(DB, timeout=60); con.execute("PRAGMA busy_timeout=60000")
before = con.execute("select count(*),max(idx) from records").fetchone()
inv_before = con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%'").fetchone()[0]
print("before records", before, "invocable_now_rows", inv_before)
backup = ROOT / "ultra/catalog-pre-deferred-downloads-backup.sqlite"
if not backup.exists():
    b = sqlite3.connect(backup); con.backup(b); b.close(); print("backup", backup)
else:
    print("backup exists, keeping", backup)
data = json.loads(MF.read_text())
con.execute("BEGIN IMMEDIATE")
try:
    cur = con.execute("select count(*),max(idx) from records").fetchone()
    print("inside-txn records", cur)
    nxt = cur[1] + 1; reg = []
    for rec in data["results"]:
        repo, url = rec["full_repo"], rec["url"]
        dup = con.execute("select idx from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (url, repo)).fetchone()
        if dup:
            reg.append({"repo": repo, "idx": dup[0], "already": True})
            print("already", repo, dup[0]); continue
        idx = nxt; nxt += 1
        desc = f"deferred-downloads T-014 ({rec['group']}): {rec['why']}"
        if rec.get("study_only"):
            desc += f" | STUDY-ONLY ({rec.get('study_only_reason')}) — do not embed without license review"
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx, "frontier", repo, desc, rec.get("category", ""), "",
             "quarantined; vet activation per-item after review; no execution"
             + (f"; STUDY-ONLY {rec.get('study_only_reason')}" if rec.get("study_only") else ""),
             rec["license"], url, rec["head"],
             "deferred_downloads_T014_quarantined; shallow clone downloaded; not executed/installed"))
        vet = rec["vet"]
        vet_flags = json.dumps(dict(files_scanned=vet.get("files_scanned"), flags=vet.get("flags"),
            install_hooks=vet.get("install_hooks"), manifest_sha256=rec.get("manifest_sha256"),
            file_count=rec.get("file_count")))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx, "frontier", repo, "downloaded_shallow_clone", rec["path"], url + ".git",
             rec["license"], rec["bytes"], json.dumps([dict(type="repository", head=rec["head"])]),
             "downloaded_quarantined_pending_vet_activation",
             "vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable"
             + (f"; STUDY-ONLY {rec.get('study_only_reason')}" if rec.get("study_only") else ""), vet_flags))
        con.execute("INSERT INTO ref_install VALUES (?,?,?,?,?)",
            (idx, "deferred_downloads_T014_quarantined", "downloaded_quarantined",
             json.dumps(vet.get("flags")), rec.get("manifest_sha256")))
        reg.append({"repo": repo, "idx": idx}); print("registered", repo, idx)
    con.commit()
except Exception:
    con.rollback(); raise
after = con.execute("select count(*),max(idx) from records").fetchone()
inv_after = con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%'").fetchone()[0]
print("after records", after, "invocable_now_rows", inv_after)
data["registered"] = reg; data["registry_db_written"] = True
data["records_before"] = before; data["records_after"] = after
MF.write_text(json.dumps(data, indent=1))
con.close()
print(json.dumps(reg))
