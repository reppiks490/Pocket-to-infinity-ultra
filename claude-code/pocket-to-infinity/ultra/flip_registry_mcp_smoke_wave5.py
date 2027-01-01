#!/usr/bin/env python3
"""Flip PASS-only MCP smoke wave4+5 records to invocable_now.
Single-writer: backup first, BEGIN IMMEDIATE, busy_timeout retry.
Only rows still downloaded_quarantined_pending_vet_activation flip;
any other status (incl. skill-text invocable rows) is protected.
Also records FAIL verdicts in blocker/vet_flags for attempted candidates
without changing their invoke_status."""
import json, sqlite3, time
from pathlib import Path
ROOT = Path.home() / "workspace/pocket-to-infinity"
results = json.loads((ROOT / "ultra/mcp-smoke-wave5-results.json").read_text())["results"]
passed = [r for r in results if r["status"] == "pass"]
failed = [r for r in results if r["status"] != "pass"]
print("pass", len(passed), [r["name"] for r in passed])
print("fail", len(failed), [r["name"] for r in failed])

db = sqlite3.connect(ROOT / "index/catalog.sqlite", timeout=120)
db.execute("PRAGMA busy_timeout=120000")
bak = ROOT / "ultra/catalog-pre-mcp-smoke-wave5-backup.sqlite"
if not bak.exists():
    b = sqlite3.connect(bak); db.backup(b); b.close(); print("backup", bak)
else:
    print("backup exists", bak)

def invocable_counts():
    return dict(db.execute(
        "select invoke_status,count(*) from invoke_registry "
        "where invoke_status like 'invocable_now%' or invoke_status='public_api_no_key' "
        "group by 1").fetchall())

for attempt in range(10):
    try:
        db.execute("BEGIN IMMEDIATE"); break
    except sqlite3.OperationalError as e:
        print("lock retry", attempt, e); time.sleep(5)
else:
    raise SystemExit("could not acquire write lock")

before_rows = db.execute("select count(*) from invoke_registry").fetchone()[0]
before_inv = invocable_counts()
before_total = sum(before_inv.values())
print("in-txn rows", before_rows, "invocable_now+public", before_total, before_inv)

flipped, protected, fail_noted = {}, {}, []
for r in passed:
    idx = r["idx"]
    row = db.execute("select name,kind,invoke_status,entrypoint,blocker,vet_flags "
                     "from invoke_registry where idx=?", (idx,)).fetchone()
    assert row, idx
    name, kind, status, old_ep, old_blocker, old_vet = row
    if status != "downloaded_quarantined_pending_vet_activation" or kind == "skill":
        protected[idx] = (name, kind, status); continue
    slug = r["slug"]
    entry = json.dumps([{
        "type": "python_venv", "package": slug, "pinned": r.get("route"),
        "python": str(ROOT / "activated" / slug / "venv/bin/python"),
        "smoke": str(ROOT / "activated" / slug / "smoke.py"),
        "lockfile": str(ROOT / "activated" / slug / "requirements.lock.txt"),
        "wave": "MCP-SMOKE-WAVE4+5",
        "smoke_evidence": (r.get("smoke_output") or "")[:400]}])
    blocker = ("Activated MCP smoke wave4+5 (Da approved 2026-12-31 00:01 CT): "
               "sandboxed offline initialize/tools-list PASS, scrubbed env, no keys, "
               "no real service calls in smoke. Run: pocket.py invoke "
               f"{idx} --run. Qualification: {r['qualification']}")
    vet = {}
    try:
        vet = json.loads(old_vet or "{}")
    except Exception:
        vet = {"prior_vet_flags_unparsed": (old_vet or "")[:200]}
    vet["mcp_smoke_wave5"] = {"verdict": "PASS", "slug": slug,
                              "evidence": (r.get("smoke_output") or "")[:400]}
    db.execute("update invoke_registry set invoke_status='invocable_now',"
               "entrypoint=?,blocker=?,vet_flags=? where idx=?",
               (entry, blocker, json.dumps(vet), idx))
    flipped[idx] = name

for r in failed:
    idx = r["idx"]
    row = db.execute("select name,kind,invoke_status,blocker,vet_flags "
                     "from invoke_registry where idx=?", (idx,)).fetchone()
    if not row:
        continue
    name, kind, status, old_blocker, old_vet = row
    if status != "downloaded_quarantined_pending_vet_activation" or kind == "skill":
        protected[idx] = (name, kind, status); continue
    vet = {}
    try:
        vet = json.loads(old_vet or "{}")
    except Exception:
        vet = {}
    if vet.get("mcp_smoke_wave5", {}).get("verdict") == "FAIL":
        continue
    err = (r.get("error") or r["stage"])[-600:]
    vet["mcp_smoke_wave5"] = {"verdict": "FAIL", "stage": r["stage"], "error": err}
    note = f"; mcp-smoke-wave5 FAIL ({r['stage']}): {err[:300]}"
    db.execute("update invoke_registry set blocker=?,vet_flags=? where idx=?",
               ((old_blocker or "") + note, json.dumps(vet), idx))
    fail_noted.append(idx)

after_rows = db.execute("select count(*) from invoke_registry").fetchone()[0]
after_inv = invocable_counts()
after_total = sum(after_inv.values())
assert after_rows == before_rows, (before_rows, after_rows)
db.commit()
out = {"flipped": flipped, "protected_not_overwritten": protected,
       "fail_noted": fail_noted,
       "registry_rows_before_after": [before_rows, after_rows],
       "invocable_before": before_total, "invocable_after": after_total,
       "invocable_components_before": before_inv,
       "invocable_components_after": after_inv,
       "backup": str(bak)}
(ROOT / "ultra/mcp-smoke-wave5-flip-result.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
