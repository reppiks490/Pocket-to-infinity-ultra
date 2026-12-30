#!/usr/bin/env python3
import sqlite3, json, hashlib, collections, re
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
REF=ROOT/"references"; FIX=ROOT/"site-fix"
(REF/"by-kind").mkdir(parents=True,exist_ok=True); FIX.mkdir(parents=True,exist_ok=True)
db=sqlite3.connect(ROOT/"index/catalog.sqlite"); db.row_factory=sqlite3.Row
rows=[dict(r) for r in db.execute("select * from records where kind not in ('local','remote') order by idx")]
assert len(rows)==8326, len(rows)
seen=collections.Counter((r['kind'],r['name']) for r in rows)
def classify(r):
    if r['url']: return 'B_code_or_weights_after_vet'
    if r['kind'] in ('skill','plugin','mcp','workflow'): return 'A_text_library_installed'
    if r['kind'] in ('tool','plugin_lead'): return 'C_not_installable_as_is_host_or_lead'
    return 'D_already_local_or_unknown'
manifest=[]; queue=[]
for r in rows:
    cls=classify(r)
    flags=[]
    if not r['url']: flags.append('no_source_url')
    if not r['license']: flags.append('no_license_in_catalog')
    if 'archived' in (r['status'] or ''): flags.append('archived_snapshot')
    if seen[(r['kind'],r['name'])]>1: flags.append('duplicate_name_kind')
    if r['kind']=='model': flags.append('model_weights_large')
    if r['kind']=='tool': flags.append('requires_connected_host_app')
    if r['kind']=='plugin_lead': flags.append('directory_lead_requires_plugin_host')
    rec={**r,'class':cls,'flags':flags,
         'installed_status':'library_metadata_installed_quarantined' if cls.startswith('A') else ('queued_not_installed' if cls.startswith('B') else 'metadata_indexed_not_activatable')}
    rec['record_sha256']=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
    manifest.append(rec)
    if cls.startswith('B'): queue.append(rec)
# write library
with open(REF/"install-manifest.jsonl","w") as f:
    for m in manifest: f.write(json.dumps(m)+"\n")
for kind in sorted(set(r['kind'] for r in rows)):
    with open(REF/"by-kind"/f"{kind}.jsonl","w") as f:
        for m in manifest:
            if m['kind']==kind: f.write(json.dumps(m)+"\n")
with open(REF/"code-install-queue.jsonl","w") as f:
    for m in queue: f.write(json.dumps(m)+"\n")
summary={
 'total_references':len(rows),
 'by_class':dict(collections.Counter(m['class'] for m in manifest)),
 'by_kind':dict(collections.Counter(r['kind'] for r in rows)),
 'with_url':sum(bool(r['url']) for r in rows),'without_url':sum(not r['url'] for r in rows),
 'with_license':sum(bool(r['license']) for r in rows),'archived_snapshot':sum('archived' in (r['status'] or '') for r in rows),
 'duplicate_name_kind_records':sum(seen[(r['kind'],r['name'])]>1 for r in rows),
 'unique_github_repos':len(set(re.match(r'https://github.com/([^/]+/[^/]+)',r['url']).group(1).lower() for r in rows if r['url'] and 'github.com/' in r['url'])),
 'hosts':dict(collections.Counter((r['url'].split('/')[2] if r['url'] else 'none') for r in rows)),
 'github_size_sample':{'n':24,'median_kb':21671,'mean_kb':153799,'max_kb':1113912,'projected_237_repos_median_gb':5.0,'projected_237_repos_mean_gb':35.6,'note':'GitHub API size field (KB, incl. history); shallow clones smaller, dependencies/models extra. Sampled 2026-12-29, stopped well under rate limit.'},
}
(REF/"classification-summary.json").write_text(json.dumps(summary,indent=1))
(REF/"README.md").write_text("# Pocket references — quarantined library\n\nAll 8,326 reference records installed as metadata/text library (install-manifest.jsonl + by-kind/*.jsonl), hashed per record. NOT activated: skill/plugin text is untrusted data, never auto-loaded as instructions. Class B (408 with source URLs) is queued in code-install-queue.jsonl for per-item vet before any clone/install/execute. Class C (host tools/plugin leads) cannot be installed locally — they need connected host apps/accounts.\n")
# index table
db.execute("DROP TABLE IF EXISTS ref_install")
db.execute("CREATE TABLE ref_install(idx INTEGER PRIMARY KEY,class TEXT,installed_status TEXT,flags TEXT,record_sha256 TEXT)")
db.executemany("INSERT INTO ref_install VALUES(?,?,?,?,?)",[(m['idx'],m['class'],m['installed_status'],','.join(m['flags']),m['record_sha256']) for m in manifest])
db.commit()
# hashes
lines=[]
for p in sorted(REF.rglob('*')):
    if p.is_file() and p.name!='SHA256SUMS.txt':
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(REF)}")
(REF/"SHA256SUMS.txt").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,indent=1))
