#!/usr/bin/env python3
"""Register MCP wave9 stars:1 candidates catalog-only. Single-writer,
backup, BEGIN IMMEDIATE, dup assert in txn. Nothing downloaded or executed;
invocable must be unchanged. Copyleft = study-only."""
import json, shutil, sqlite3
from pathlib import Path
ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
EN = json.load(open(ROOT / "ultra/mcp-wave9-enrichment.json"))
COPY = ('GPL', 'AGPL', 'LGPL', 'MPL', 'EPL', 'CC-BY-SA', 'EUPL', 'CDDL',
        'POLYFORM', 'ELASTIC', 'FSL', 'BUSL', 'COMMONS CLAUSE',
        'NONCOMMERCIAL', 'SOURCE-AVAILABLE', 'CUSTOM', 'NOASSERTION')
def study(lic): return any(c in str(lic).upper() for c in COPY)
con = sqlite3.connect(DB, timeout=120)
con.execute("PRAGMA busy_timeout=120000")
backup = ROOT / "ultra/catalog-pre-mcp-wave9-backup.sqlite"
b = sqlite3.connect(backup); con.backup(b); b.close()
inv = lambda: con.execute(
    "select count(*) from invoke_registry where invoke_status like 'invocable_now%' "
    "or invoke_status='public_api_no_key'").fetchone()[0] + 1000
before = con.execute("select count(*),max(idx) from records").fetchone()
inv_b = inv()
print("before", before, "invocable", inv_b, "candidates", len(EN['candidates']))
con.execute("BEGIN IMMEDIATE")
try:
    before_txn = con.execute("select count(*),max(idx) from records").fetchone()
    assert before_txn == before, (before, before_txn)
    nxt = before_txn[1] + 1; start = nxt
    added = dup = study_n = 0
    for x in EN['candidates']:
        name, url = x['full_name'], x['html_url']
        if con.execute("select 1 from records where lower(name)=lower(?) "
                       "or (lower(url)=lower(?) and url<>'')", (name, url)).fetchone():
            dup += 1; continue
        so = bool(x.get('study_only')) or study(x['license']); study_n += so
        lic_note = f"license {x['license']}" + (" STUDY-ONLY" if so else "")
        blocker = (f"catalog only; quarantined download + activation vet pending; {lic_note}; "
                   f"stars {x['stars']} pushed {str(x['pushed'])[:10]}; "
                   f"not keyless-verified - provider API key/OAuth may be required")
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (nxt, 'mcp', name, f"mcp-wave9: {x.get('description','')}"[:900],
             x.get('category', 'mcp'), '', blocker[:500], str(x['license'])[:120], url, '',
             f"mcp wave9 2026-12-31 stars1 enrichment; stars={x['stars']} "
             f"pushed={str(x['pushed'])[:10]} license={x['license']} via {x.get('via','')}; "
             f"manifest source {x.get('source','')}; catalog only; not executed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (nxt, 'mcp', name, 'metadata_only_catalog', '', url, str(x['license'])[:120], 0,
             json.dumps([dict(type='mcp-wave9', band='stars1', source=x.get('source', ''),
                              category=x.get('category', 'mcp'), stars=x['stars'],
                              pushed_at=str(x['pushed'])[:10], via=x.get('via', ''))]),
             'known_oss_package_or_mcp_server_downloadable', blocker[:600],
             json.dumps(dict(source='mcp-wave9', band='stars1', study_only=so))))
        nxt += 1; added += 1
    assert dup == 0 and added == len(EN['candidates']), (added, dup, len(EN['candidates']))
    con.commit()
except Exception:
    con.rollback(); raise
after = con.execute("select count(*),max(idx) from records").fetchone()
inv_a = inv()
assert after == (before[0] + added, before[1] + added), after
assert inv_a == inv_b, (inv_b, inv_a)
status = dict(con.execute("select invoke_status,count(*) from invoke_registry group by 1").fetchall())
con.close()
res = dict(before=before, after=after, idx_range=[start, nxt - 1], added=added, dup=dup,
           study_only=study_n, invocable_before=inv_b, invocable_after=inv_a,
           backup=str(backup), disk_free=shutil.disk_usage(ROOT).free,
           invoke_status_counts=status)
json.dump(res, open(ROOT / "ultra/mcp-wave9-register-result.json", 'w'), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
