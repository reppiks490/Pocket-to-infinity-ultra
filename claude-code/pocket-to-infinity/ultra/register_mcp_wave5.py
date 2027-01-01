#!/usr/bin/env python3
"""Register MCP wave5: stars15-29 candidates catalog-only, download status
updates, vet verdicts. Single-writer, backup, BEGIN IMMEDIATE, dup check in txn."""
import json, shutil, sqlite3
from pathlib import Path
ROOT = Path.home()/"workspace/pocket-to-infinity"; DB = ROOT/"index/catalog.sqlite"
EN = json.load(open(ROOT/"ultra/mcp-wave5-enrichment.json"))
DL = json.load(open(ROOT/"ultra/mcp-wave5-downloads.json"))
VET = json.load(open(ROOT/"ultra/mcp-wave5-vet.json"))
COPY = ('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM','ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL','SOURCE-AVAILABLE','CUSTOM')
def study(lic): return any(c in str(lic).upper() for c in COPY)
con = sqlite3.connect(DB, timeout=120); con.execute("PRAGMA busy_timeout=120000")
backup = ROOT/"ultra/catalog-pre-mcp-wave5-backup.sqlite"
b = sqlite3.connect(backup); con.backup(b); b.close()
inv = lambda: con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%' or invoke_status='public_api_no_key'").fetchone()[0] + 1000
before = con.execute("select count(*),max(idx) from records").fetchone(); inv_b = inv()
con.execute("BEGIN IMMEDIATE")
nxt = con.execute("select max(idx) from records").fetchone()[0] + 1; start = nxt
added = dup = study_n = 0
try:
    for x in EN['candidates']:
        name, url = x['full_name'], x['html_url']
        if con.execute("select 1 from records where lower(name)=lower(?) or (lower(url)=lower(?) and url<>'')", (name, url)).fetchone():
            dup += 1; continue
        so = study(x['license']); study_n += so
        kind = 'mcp' if str(x.get('category','')).startswith('mcp') or 'official-mcp-registry' in str(x.get('source','')) else 'frontier'
        lic_note = f"license {x['license']}" + (" STUDY-ONLY" if so else "")
        blocker = (f"catalog only; quarantined download + activation vet pending; {lic_note}; "
                   f"stars {x['stars']} pushed {str(x['pushed'])[:10]}; not keyless-verified - provider API key/OAuth may be required")
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (nxt, kind, name, f"mcp-wave5: {x.get('description','')}"[:900], x.get('category','mcp'), '', blocker[:500],
             str(x['license'])[:120], url, '',
             f"mcp wave5 2026-12-30 stars15-29 enrichment; stars={x['stars']} pushed={str(x['pushed'])[:10]} license={x['license']} via {x.get('via','')}; manifest source {x.get('source','')}; catalog only; not executed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (nxt, kind, name, 'metadata_only_catalog', '', url, str(x['license'])[:120], 0,
             json.dumps([dict(type='mcp-wave5', band='15-29', source=x.get('source',''), category=x.get('category','mcp'), stars=x['stars'], pushed_at=str(x['pushed'])[:10], via=x.get('via',''))]),
             'known_oss_package_or_mcp_server_downloadable', blocker[:600],
             json.dumps(dict(source='mcp-wave5', band='15-29', study_only=so))))
        nxt += 1; added += 1
    dl_upd = 0
    for repo, (path, byts, note) in DL['downloads'].items():
        idx = DL['download_idx'].get(repo)
        if not path or idx is None: continue
        row = con.execute("select blocker,vet_flags from invoke_registry where idx=?", (idx,)).fetchone()
        if not row: continue
        blocker = row[0].replace('catalog only; quarantined download + activation vet pending',
                                 'quarantined download; activation vet pending')
        try: vf = json.loads(row[1] or '{}')
        except Exception: vf = {}
        vf['wave5_download'] = dict(path=path, bytes=byts, note=note)
        con.execute("update invoke_registry set download_status='downloaded_quarantined',installed_path=?,bytes=?,invoke_status='downloaded_quarantined_pending_vet_activation',blocker=?,vet_flags=? where idx=?",
                    (path, int(byts or 0), blocker[:600], json.dumps(vf), idx))
        dl_upd += 1
    vet_upd = 0
    for r in VET['repos']:
        idx = r.get('idx')
        if idx is None: continue
        row = con.execute("select blocker,vet_flags from invoke_registry where idx=?", (idx,)).fetchone()
        if not row: continue
        try: vf = json.loads(row[1] or '{}')
        except Exception: vf = {}
        vf['wave5_activation_vet'] = dict(verdict=r['verdict'], blocker=r.get('blocker'))
        blocker = (row[0] + f"; wave5 vet {r['verdict']}: {r.get('blocker','')}")[:600]
        con.execute("update invoke_registry set blocker=?,vet_flags=? where idx=?", (blocker, json.dumps(vf), idx))
        vet_upd += 1
    con.commit()
except Exception:
    con.rollback(); raise
after = con.execute("select count(*),max(idx) from records").fetchone(); inv_a = inv(); con.close()
res = dict(before=before, after=after, idx_range=[start, nxt-1], added=added, dup=dup, study_only=study_n,
           downloads_updated=dl_upd, vet_updated=vet_upd, invocable_before=inv_b, invocable_after=inv_a,
           backup=str(backup), disk_free=shutil.disk_usage(ROOT).free)
json.dump(res, open(ROOT/"ultra/mcp-wave5-register-result.json",'w'), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
