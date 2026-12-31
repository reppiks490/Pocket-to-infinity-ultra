#!/usr/bin/env python3
"""Register MCP wave4 lanes A+B, apply download + laneC updates. Single-writer."""
import json, shutil, sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DB=ROOT/"index/catalog.sqlite"
A=json.load(open(ROOT/"ultra/mcp-wave4-laneA.json"))
B=json.load(open(ROOT/"ultra/mcp-wave4-laneB.json"))
C=json.load(open(ROOT/"ultra/mcp-wave4-laneC.json"))
COPY=('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM','ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL','SOURCE-AVAILABLE','CUSTOM')
def study(lic,reason=''):
    t=(str(lic)+' '+str(reason)).upper()
    return any(c in t for c in COPY) or 'STUDY-ONLY' in t or 'STUDY ONLY' in t
cands=[]
for x in A['candidates']:
    cands.append(dict(name=x['full_name'],url=x['html_url'],desc=x.get('description',''),
        cat=x.get('category','mcp'),lic=x.get('license'),stars=x.get('stars'),
        pushed=str(x.get('pushed',''))[:10],src=x.get('source',''),via=x.get('via',''),
        lane='A stars30-99',band=x.get('band'),reason=''))
for sec in ('anomalies','no_license'):
    for x in B[sec]:
        if x['verdict']!='register': continue
        lic=x.get('license') or x.get('license_found')
        cands.append(dict(name=x['full_name'],url=x['html_url'],desc=x.get('description',''),
            cat=x.get('category','mcp'),lic=lic,stars=x.get('stars'),
            pushed=str(x.get('pushed',''))[:10],src=x.get('source',''),via=f'laneB manual vet {sec}',
            lane=f'B {sec}',band=None,reason=x.get('reason','')))
con=sqlite3.connect(DB,timeout=120); con.execute("PRAGMA busy_timeout=120000")
backup=ROOT/"ultra/catalog-pre-mcp-wave4-backup.sqlite"
b=sqlite3.connect(backup); con.backup(b); b.close()
inv=lambda: con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%' or invoke_status='public_api_no_key'").fetchone()[0]+1000
before=con.execute("select count(*),max(idx) from records").fetchone(); inv_b=inv()
con.execute("BEGIN IMMEDIATE")
nxt=con.execute("select max(idx) from records").fetchone()[0]+1; start=nxt
added=dup=study_n=0
try:
    for x in cands:
        if con.execute("select 1 from records where lower(name)=lower(?) or (lower(url)=lower(?) and url<>'')",(x['name'],x['url'])).fetchone():
            dup+=1; continue
        so=study(x['lic'],x['reason']); study_n+=so
        kind='mcp' if str(x['cat']).startswith('mcp') or 'official-mcp-registry' in str(x['src']) else 'frontier'
        lic_note=f"license {x['lic']}"+(" STUDY-ONLY" if so else "")
        blocker=(f"catalog only; quarantined download + activation vet pending; {lic_note}; "
                 f"stars {x['stars']} pushed {x['pushed']}; not keyless-verified - provider API key/OAuth may be required")
        if x['reason']: blocker+=f"; manual vet: {x['reason'][:220]}"
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (nxt,kind,x['name'],f"mcp-wave4: {x['desc']}"[:900],x['cat'],'',blocker[:500],
             str(x['lic'])[:120],x['url'],'',
             f"mcp wave4 2026-12-30 lane {x['lane']}; stars={x['stars']} pushed={x['pushed']} license={x['lic']} via {x['via']}; manifest source {x['src']}; catalog only; not executed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (nxt,kind,x['name'],'metadata_only_catalog','',x['url'],str(x['lic'])[:120],0,
             json.dumps([dict(type='mcp-wave4',lane=x['lane'],band=x['band'],source=x['src'],category=x['cat'],stars=x['stars'],pushed_at=x['pushed'],via=x['via'])]),
             'known_oss_package_or_mcp_server_downloadable',blocker[:600],
             json.dumps(dict(source='mcp-wave4',lane=x['lane'],study_only=so,manual_vet_reason=x['reason'][:400]))))
        nxt+=1; added+=1
    # lane A downloads: update already-registered wave3 records
    dl_upd=0
    for repo,(path,byts,note) in A['downloads'].items():
        idx=A['download_idx'].get(repo)
        if not path or idx is None: continue
        row=con.execute("select blocker,vet_flags from invoke_registry where idx=?",(idx,)).fetchone()
        if not row: continue
        blocker=row[0].replace('catalog only; quarantined download + activation vet pending','quarantined download; activation vet pending')
        try: vf=json.loads(row[1] or '{}')
        except Exception: vf={}
        vf['wave4_download']=dict(path=path,bytes=byts,note=note)
        con.execute("update invoke_registry set download_status='downloaded_quarantined',installed_path=?,bytes=?,invoke_status='downloaded_quarantined_pending_vet_activation',blocker=?,vet_flags=? where idx=?",
                    (path,int(byts or 0),blocker[:600],json.dumps(vf),idx))
        dl_upd+=1
    # lane C verdicts: record, no flips (PASS=0)
    c_upd=0
    for r in C['repos']:
        idx=r.get('idx')
        if idx is None: continue
        row=con.execute("select blocker,vet_flags from invoke_registry where idx=?",(idx,)).fetchone()
        if not row: continue
        try: vf=json.loads(row[1] or '{}')
        except Exception: vf={}
        vf['wave4_activation_vet']=dict(verdict=r['verdict'],entrypoint=r.get('entrypoint'),blocker=r.get('blocker'))
        blocker=(row[0]+f"; wave4 vet {r['verdict']}: {r.get('blocker','')}")[:600]
        con.execute("update invoke_registry set blocker=?,vet_flags=? where idx=?",(blocker,json.dumps(vf),idx))
        c_upd+=1
    con.commit()
except Exception:
    con.rollback(); raise
after=con.execute("select count(*),max(idx) from records").fetchone(); inv_a=inv(); con.close()
res=dict(before=before,after=after,idx_range=[start,nxt-1],added=added,dup=dup,study_only=study_n,
         downloads_updated=dl_upd,laneC_updated=c_upd,invocable_before=inv_b,invocable_after=inv_a,
         backup=str(backup),disk_free=shutil.disk_usage(ROOT).free)
json.dump(res,open(ROOT/"ultra/mcp-wave4-register-result.json",'w'),indent=1,default=str)
print(json.dumps(res,indent=1,default=str))
