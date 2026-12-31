#!/usr/bin/env python3
"""Register MCP wave6: stars10-14 candidates catalog-only + lane A/C download flips.
Single-writer, backup, BEGIN IMMEDIATE, dup assert in txn. Nothing executed."""
import json, shutil, sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DB=ROOT/"index/catalog.sqlite"
EN=json.load(open(ROOT/"ultra/mcp-wave6-enrichment.json"))
A=json.load(open(ROOT/"ultra/mcp-wave6-downloads.json"))
C=json.load(open(ROOT/"ultra/mcp-wave6-solo.json"))
COPY=('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM','ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL','SOURCE-AVAILABLE','CUSTOM','NOASSERTION')
def study(lic): return any(c in str(lic).upper() for c in COPY)
con=sqlite3.connect(DB,timeout=120); con.execute("PRAGMA busy_timeout=120000")
backup=ROOT/"ultra/catalog-pre-mcp-wave6-backup.sqlite"
b=sqlite3.connect(backup); con.backup(b); b.close()
inv=lambda: con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%' or invoke_status='public_api_no_key'").fetchone()[0]+1000
before=con.execute("select count(*),max(idx) from records").fetchone(); inv_b=inv()
assert before==(18223,18223), before
assert inv_b==2333, inv_b
con.execute("BEGIN IMMEDIATE")
nxt=con.execute("select max(idx) from records").fetchone()[0]+1; start=nxt
assert start==18224, start
added=dup=study_n=0
try:
    for x in EN['candidates']:
        name,url=x['full_name'],x['html_url']
        if con.execute("select 1 from records where lower(name)=lower(?) or (lower(url)=lower(?) and url<>'')",(name,url)).fetchone():
            dup+=1; continue
        so=bool(x.get('study_only')) or study(x['license']); study_n+=so
        kind='mcp' if str(x.get('category','')).startswith('mcp') or 'official-mcp-registry' in str(x.get('source','')) else 'frontier'
        lic_note=f"license {x['license']}"+(" STUDY-ONLY" if so else "")
        blocker=(f"catalog only; quarantined download + activation vet pending; {lic_note}; "
                 f"stars {x['stars']} pushed {str(x['pushed'])[:10]}; not keyless-verified - provider API key/OAuth may be required")
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (nxt,kind,name,f"mcp-wave6: {x.get('description','')}"[:900],x.get('category','mcp'),'',blocker[:500],
             str(x['license'])[:120],url,'',
             f"mcp wave6 2026-12-30 stars10-14 enrichment; stars={x['stars']} pushed={str(x['pushed'])[:10]} license={x['license']} via {x.get('via','')}; manifest source {x.get('source','')}; catalog only; not executed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (nxt,kind,name,'metadata_only_catalog','',url,str(x['license'])[:120],0,
             json.dumps([dict(type='mcp-wave6',band='10-14',source=x.get('source',''),category=x.get('category','mcp'),stars=x['stars'],pushed_at=str(x['pushed'])[:10],via=x.get('via',''))]),
             'known_oss_package_or_mcp_server_downloadable',blocker[:600],
             json.dumps(dict(source='mcp-wave6',band='10-14',study_only=so))))
        nxt+=1; added+=1
    assert dup==0 and added==406, (added,dup)
    # downloads A+C unique by idx (C wins solomd; A failures have no path)
    downloads={}
    for x in A['downloads']:
        if x.get('path'):
            downloads[x['idx']]=dict(repo=x['repo'],path=x['path'],bytes=int(x['size']),license=x.get('license'),study_only=bool(x.get('study_only')) or study(x.get('license')),lane='A')
    for x in C['entries']:
        if x['status']=='downloaded_quarantined' and x.get('path'):
            assert x['idx'] not in downloads, x
            downloads[x['idx']]=dict(repo=x['repo'],path=x['path'],bytes=int(x['actual_bytes']),license=x.get('license'),study_only=study(x.get('license')),lane='C-solo')
    assert len(downloads)==62, len(downloads)
    dl_upd=0; dl_study=0
    for idx,d in sorted(downloads.items()):
        row=con.execute("select name,blocker,vet_flags from invoke_registry where idx=?",(idx,)).fetchone()
        assert row, (idx,d)
        blocker=row[1].replace('catalog only; quarantined download + activation vet pending','quarantined download; activation vet pending')
        if d['study_only'] and 'STUDY-ONLY' not in blocker:
            blocker=(blocker+f"; STUDY-ONLY license {d['license']}")
        try: vf=json.loads(row[2] or '{}')
        except Exception: vf={}
        vf['wave6_download']=dict(path=d['path'],bytes=d['bytes'],lane=d['lane'],license=d['license'],study_only=d['study_only'])
        if d['study_only']: vf['study_only']=True; dl_study+=1
        con.execute("update invoke_registry set download_status='downloaded_quarantined',installed_path=?,bytes=?,invoke_status='downloaded_quarantined_pending_vet_activation',blocker=?,vet_flags=? where idx=?",
                    (d['path'],d['bytes'],blocker[:600],json.dumps(vf),idx))
        dl_upd+=1
    con.commit()
except Exception:
    con.rollback(); raise
after=con.execute("select count(*),max(idx) from records").fetchone(); inv_a=inv()
# verify flips
flipped=con.execute("select count(*) from invoke_registry where vet_flags like '%wave6_download%' and download_status='downloaded_quarantined'").fetchone()[0]
con.close()
assert after==(18629,18629) and inv_a==2333 and flipped==62,(after,inv_a,flipped)
res=dict(before=before,after=after,idx_range=[start,nxt-1],added=added,dup=dup,study_only=study_n,
         downloads_updated=dl_upd,downloads_study_only=dl_study,downloads_bytes=sum(d['bytes'] for d in downloads.values()),
         invocable_before=inv_b,invocable_after=inv_a,backup=str(backup),disk_free=shutil.disk_usage(ROOT).free)
json.dump(res,open(ROOT/"ultra/mcp-wave6-register-result.json",'w'),indent=1,default=str)
print(json.dumps(res,indent=1,default=str))
