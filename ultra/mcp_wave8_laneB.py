#!/usr/bin/env python3
"""Pocket wave8 lane B: stars 1-4 enrichment, sub-banded by created/pushed.
Search metadata only via connector, intersect held manifest, thresholds
stars 1-4, pushed>=2025-12-30 (in query + filter), known SPDX, not
archived/fork/farm/x402/dup. Copyleft study_only. Registry read-only.
Sub-bands: per star, pushed window first; if total>1000 split by created
year, then created half-year/quarter recursively (search 1000 cap).
Hard stop on any search failure, no retry. Cache resumable."""
import collections, json, re, shutil, sqlite3, subprocess, time
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DB=ROOT/"index/catalog.sqlite"
CACHE=ROOT/"ultra/mcp-wave8-enriched.json"; OUT=ROOT/"ultra/mcp-wave8-enrichment.json"
ACCOUNT="52796e9d0e2f4a70b3ce39227039c4f5"
BULK={'awesome:TensorBlock/awesome-mcp-servers','awesome:MobinX/awesome-mcp-list'}
GENERIC={'harbor','core','skill','mcp','server','mcp-server','api','app','tools','agent'}
MIN_PUSHED="2025-12-30"; MAX_CALLS=90
COPY=('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM','ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL','SOURCE-AVAILABLE','CUSTOM')
def study(l): return any(c in str(l).upper() for c in COPY)
def srcs(x): return [s for s in str(x.get('source','')).split(';') if s]
def repo_of(u):
    m=re.match(r'https?://github\.com/([^/]+)/([^/#?]+)',str(u))
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None
man=json.load(open(ROOT/'ultra/discovery-mcp-awesome-manifest.json'))
man_by={}
for x in man:
    r=repo_of(x['url'])
    if r and (r not in man_by or len(srcs(x))>len(srcs(man_by[r]))): man_by[r]=x
con=sqlite3.connect(f'file:{DB}?mode=ro',uri=True)
names0={r[0].lower() for r in con.execute("select name from records") if r[0]}
urls0={r[0].lower().rstrip('/').removesuffix('.git') for r in con.execute("select url from records where url is not null and url<>''")}
reg_repos={repo_of(u) for u in urls0}-{None}
rec_at_read=con.execute("select count(*),max(idx) from records").fetchone(); con.close()
corr2=[x for x in man if len(srcs(x))==2]
bulk_only=[x for x in corr2 if not [a for a in srcs(x) if a.startswith('awesome:') and a not in BULK]
  and not (set(srcs(x))&{'smithery:public-listing','glama:public-listing'} and 'official-mcp-registry' in srcs(x))]
farm={o for o,c in collections.Counter(repo_of(x['url']).split('/')[0] for x in bulk_only if repo_of(x['url'])).items() if c>=8}
print(f"records={rec_at_read} manifest={len(man)} repos={len(man_by)} farm={len(farm)}",flush=True)
def slim(it,via):
    return dict(full_name=it['full_name'],stars=it.get('stargazers_count'),pushed_at=it.get('pushed_at'),
      created_at=it.get('created_at'),license=(it.get('license') or {}).get('spdx_id'),
      archived=it.get('archived'),fork=it.get('fork'),size_kb=it.get('size'),language=it.get('language'),
      description=(it.get('description') or '')[:400],html_url=it.get('html_url'),via=via)
class HardStop(Exception): pass
def search(q,page):
    args=json.dumps({"query":q,"perPage":100,"page":page,"sort":"stars","order":"desc","minimal_output":False})
    out=subprocess.run(['/opt/hatch/bin/github','call-read-tool','--account',ACCOUNT,'--name','search_repositories','--arguments-json',args],capture_output=True,text=True,timeout=180)
    if out.returncode!=0: raise HardStop(f"rc={out.returncode} {q} p{page}: {(out.stdout+out.stderr)[:500]}")
    try: j=json.loads(json.loads(out.stdout)['result']['content'][0]['text'])
    except Exception as e: raise HardStop(f"unparseable {q} p{page}: {e}: {(out.stdout+out.stderr)[:500]}")
    if not isinstance(j,dict) or 'total_count' not in j: raise HardStop(f"error payload {q}: {str(j)[:500]}")
    return j
cache=json.load(open(CACHE)) if CACHE.exists() else dict(enriched={},bands=[],search_calls=0,completed_bands=[])
enriched=cache['enriched']; hard_stop=None
def save(): json.dump(cache,open(CACHE,'w'),indent=1)
# created windows: (label, qualifier or None)
WINDOWS=[("2026","created:2026-01-01..2026-12-31"),("2025","created:2025-01-01..2025-12-31"),
 ("2024","created:2024-01-01..2024-12-31"),("pre2024","created:<=2023-12-31")]
HALVES={"2026":[("2026H2","created:2026-07-01..2026-12-31"),("2026H1","created:2026-01-01..2026-06-30")],
 "2025":[("2025H2","created:2025-07-01..2025-12-31"),("2025H1","created:2025-01-01..2025-06-30")],
 "2024":[("2024H2","created:2024-07-01..2024-12-31"),("2024H1","created:2024-01-01..2024-06-30")]}
def run_band(star,label,qual):
    band=f"s{star}:{label}"
    if band in cache['completed_bands']: print(band,"cached",flush=True); return
    if cache['search_calls']>=MAX_CALLS: raise HardStop(f"call cap {MAX_CALLS} at {band}")
    q=f"mcp server stars:{star} pushed:>={MIN_PUSHED} archived:false fork:false"+(f" {qual}" if qual else "")
    page=1; total=None
    while True:
        j=search(q,page); cache['search_calls']+=1; total=j['total_count']; items=j['items']
        if total>1000 and label=="all":
            print(f"{band} total={total}>1000 split created years",flush=True)
            cache['bands'].append(dict(band=band,query=q,total_count=total,pages=0,split=True)); save()
            for lab,qq in WINDOWS: run_band(star,lab,qq)
            cache['completed_bands'].append(band); save(); return
        if total>1000 and label in HALVES:
            print(f"{band} total={total}>1000 split halves",flush=True)
            cache['bands'].append(dict(band=band,query=q,total_count=total,pages=0,split=True)); save()
            for lab,qq in HALVES[label]: run_band(star,lab,qq)
            cache['completed_bands'].append(band); save(); return
        for it in items:
            k=it['full_name'].lower()
            if k not in enriched: enriched[k]=slim(it,f"search:{q} p{page}")
        print(f"{q!r} p{page} total={total} items={len(items)} uniq={len(enriched)} calls={cache['search_calls']}",flush=True); save()
        if len(items)<100 or page*100>=min(total,1000): break
        page+=1; time.sleep(2.5)
    cache['bands']=[b for b in cache['bands'] if b['band']!=band]+[dict(band=band,query=q,total_count=total,pages=page,truncated=bool(total and total>1000))]
    cache['completed_bands'].append(band); save(); time.sleep(2.5)
try:
    for s in (4,3,2,1): run_band(s,"all",None)
except HardStop as e:
    hard_stop=str(e); print("HARD STOP",hard_stop,flush=True); save()
stats=collections.Counter(); stats['enriched_uniq']=len(enriched); cands=[]
for r,e in enriched.items():
    if 'evilginx2' in r: stats['evilginx2']+=1; continue
    x=man_by.get(r)
    if x is None: stats['not_in_manifest']+=1; continue
    stats['in_manifest']+=1
    if r in reg_repos or e['full_name'].lower() in names0 or str(e['html_url']).lower().rstrip('/') in urls0:
        stats['already_registered']+=1; continue
    base=r.split('/')[-1]
    if base in names0 and base not in GENERIC: stats['basename_dup']+=1; continue
    if r.split('/')[0] in farm: stats['owner_farm']+=1; continue
    if 'x402' in (str(x['description'])+' '+str(e['description'])).lower(): stats['x402']+=1; continue
    if e['archived'] or e['fork']: stats['archived_or_fork']+=1; continue
    if not (1<=(e['stars'] or 0)<=4): stats['outside_1_4']+=1; continue
    if str(e['pushed_at'] or '')[:10]<MIN_PUSHED: stats['stale']+=1; continue
    if not e['license'] or e['license']=='NOASSERTION': stats['no_known_license']+=1; continue
    cands.append(dict(full_name=e['full_name'],stars=e['stars'],pushed=e['pushed_at'],license=e['license'],
      study_only=study(e['license']),size_kb=e['size_kb'],language=e['language'],
      description=e['description'] or str(x.get('description',''))[:400],html_url=e['html_url'],
      category=x['category'],source=x['source'],via=e['via'],band='1-4',created_at=e['created_at']))
cands.sort(key=lambda c:(-c['stars'],c['full_name'].lower()))
stats['candidates']=len(cands); stats['candidates_study_only']=sum(1 for c in cands if c['study_only'])
print(dict(stats),flush=True); print(collections.Counter(c['license'] for c in cands).most_common(),flush=True)
res=dict(wave=8,lane='B',date='2026-12-31',stats=dict(stats),search_calls=cache['search_calls'],
 bands=cache['bands'],completed_bands=cache['completed_bands'],hard_stop=hard_stop,
 thresholds='stars1-4,pushed>=2025-12-30,known_spdx,not_archived_fork,farm_cap,no_x402,no_dup,copyleft_study_only; sub-banded created year/half when total>1000',
 held_manifest_entries=len(man),held_manifest_repos=len(man_by),farm_owners=len(farm),
 registry_records_at_read=list(rec_at_read),registry_written=False,candidates=cands,
 candidate_licenses=dict(collections.Counter(c['license'] for c in cands)),
 candidate_stars=dict(sorted(collections.Counter(c['stars'] for c in cands).items(),reverse=True)),
 disk_free_end=shutil.disk_usage(ROOT).free)
json.dump(res,open(OUT,'w'),indent=1)
print(f"WROTE {OUT} candidates={len(cands)} calls={cache['search_calls']} hard_stop={hard_stop}",flush=True)
