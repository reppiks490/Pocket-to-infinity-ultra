#!/usr/bin/env python3
"""Register HF wave2 manifest (683). Single-writer: backup, BEGIN IMMEDIATE,
idx from current max in txn, dedupe by URL (name collisions w/ distinct URL kept,
noted). Honest statuses; nothing invocable added."""
import json, sqlite3
from pathlib import Path
ROOT = Path.home() / "workspace/pocket-to-infinity"; DB = ROOT / "index/catalog.sqlite"
items = json.load(open(ROOT / "ultra/hf-wave2-manifest.json"))
assert len(items) == 683, len(items)
con = sqlite3.connect(DB, timeout=180); con.execute("PRAGMA busy_timeout=180000")
print("before", con.execute("select count(*),max(idx) from records").fetchone())
backup = ROOT / "ultra/catalog-pre-hf-wave2-backup.sqlite"
if not backup.exists():
    b = sqlite3.connect(backup); con.backup(b); b.close(); print("backup", backup)
else:
    print("backup exists", backup)
con.execute("BEGIN IMMEDIATE")
nxt = con.execute("select max(idx) from records").fetchone()[0] + 1
start = nxt; added = dup = name_coll = 0; dup_list = []
try:
    for t in items:
        name = str(t["name"]); url = str(t.get("url") or "")
        if url and con.execute("select 1 from records where lower(url)=lower(?)", (url,)).fetchone():
            dup += 1; dup_list.append((name, url)); continue
        if con.execute("select 1 from records where lower(name)=lower(?)", (name,)).fetchone():
            name_coll += 1
        ks = t.get("kind_suggested")
        kind = {"model": "model", "dataset": "ecosystem"}.get(ks, "frontier")
        idx = nxt; nxt += 1
        dl = t.get("downloaded_path"); dl = None if dl in (None, "None", "") else str(dl)
        if dl and not dl.startswith("/"): dl = str(ROOT / dl)
        flags = t.get("license_flags") or []
        blocker = str(t.get("blocker") or "catalog only; vet/activation per-item")
        if flags: blocker = ("[" + ",".join(flags) + "] " + blocker)
        desc = f"hf-wave2 {ks}: {t.get('description','')}"[:900]
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx, kind, name, desc, str(t.get("category") or ""), "", blocker[:500],
             str(t.get("license") or "unknown"), url, "",
             f"discovery hf-wave2 2026-12-30 {ks}; {'downloaded quarantined code/config only' if dl else 'metadata only'}; not executed"))
        status = "downloaded_quarantined_pending_vet_activation" if dl else "metadata_only_no_source_repo"
        try: byt = int(t.get("size_bytes") or 0)
        except Exception: byt = 0
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx, kind, name, "downloaded_quarantined" if dl else "metadata_only_catalog", dl or "", url,
             str(t.get("license") or "unknown"), byt,
             json.dumps([dict(type="hf-wave2", kind_suggested=ks, popularity=str(t.get("popularity"))[:200],
                              weights_data_bytes=t.get("weights_data_bytes"),
                              weights_command=t.get("weights_command"))]),
             status, blocker[:600],
             json.dumps(dict(source="hf-wave2", license_flags=flags,
                             weights_data_bytes=t.get("weights_data_bytes")))))
        added += 1
    con.commit()
except Exception:
    con.rollback(); raise
print("added", added, "dup_url", dup, dup_list, "name_collisions_distinct_url", name_coll)
print("idx_range", start, nxt - 1)
print("after", con.execute("select count(*),max(idx) from records").fetchone())
print("invocable", con.execute(
    "select count(*) from invoke_registry where invoke_status like 'invocable_now%' "
    "or invoke_status='public_api_no_key'").fetchone()[0] + 1000)
con.close()
