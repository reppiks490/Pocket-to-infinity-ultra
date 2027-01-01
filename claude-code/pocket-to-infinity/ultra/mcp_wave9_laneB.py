#!/usr/bin/env python3
"""Pocket wave9: stars:1 remainder + s2:pre2024 + truncated 2026 halves.
Metadata only via GitHub search connector (reppiks490 explicit), intersect
held manifest, same filters as wave8 lane B: stars1-4, pushed>=2025-12-30
(in query + filter), known SPDX, not archived/fork/farm/x402/dup,
copyleft study_only. Registry read-only, no downloads, no registry writes.
Sub-bands by created month/quarter/two-month, splitting recursively
(month->half-month->week, longer->calendar months) when total>1000 so no
leaf band is search-cap truncated unless a week still exceeds 1000.
Priority: s2:pre2024, s1 2026 months Dec->Jan, s1 2025H2/H1, 2024,
pre2024, then truncated s4 2026 quarters, s3 2026 two-month, s2 2026
months, as the call cap allows. Hard stop on any search failure
(incl. 429/rate limit), no retry. Cache resumable."""
import calendar, collections, datetime, json, re, shutil, sqlite3, subprocess, time
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DB=ROOT/"index/catalog.sqlite"
CACHE=ROOT/"ultra/mcp-wave9-enriched.json"; OUT=ROOT/"ultra/mcp-wave9-enrichment.json"
ACCOUNT="52796e9d0e2f4a70b3ce39227039c4f5"  # reppiks490 (verified via accounts)
BULK={'awesome:TensorBlock/awesome-mcp-servers','awesome:MobinX/awesome-mcp-list'}
GENERIC={'harbor','core','skill','mcp','server','mcp-server','api','app','tools','agent'}
MIN_PUSHED="2025-12-30"; MAX_CALLS=190; PACE_S=2.5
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
# prior candidates (wave8 not yet registered; 5-7 for safety) + wave8 enriched set
prior_cands=set(); prior_by_wave={}
for w in (5,6,7,8):
    p=ROOT/f'ultra/mcp-wave{w}-enrichment.json'
    if p.exists():
        cs={c['full_name'].lower() for c in json.load(open(p)).get('candidates',[])}
        prior_by_wave[w]=len(cs); prior_cands|=cs
wave8_enriched=set()
p8=ROOT/'ultra/mcp-wave8-enriched.json'
if p8.exists(): wave8_enriched=set(json.load(open(p8)).get('enriched',{}).keys())
print(f"records={rec_at_read} manifest={len(man)} repos={len(man_by)} farm={len(farm)} prior_cands={prior_by_wave} wave8_enriched={len(wave8_enriched)}",flush=True)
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
def save():
    tmp=CACHE.with_suffix('.json.tmp')
    with open(tmp,'w') as f: json.dump(cache,f,separators=(',',':'))
    tmp.replace(CACHE)
D=datetime.date
def month_range(y,m): return (D(y,m,1),D(y,m,calendar.monthrange(y,m)[1]))
def label(star,a,b):
    if a is None: return f"s{star}:pre{b.year+1}"
    if a==month_range(a.year,a.month)[0] and b==month_range(a.year,a.month)[1] and a.year==b.year and a.month==b.month:
        return f"s{star}:{a.year}-{a.month:02d}"
    return f"s{star}:{a.isoformat()}..{b.isoformat()}"
def children(a,b):
    """Split a created range; None if cannot split further (<=7 days)."""
    if a is None: return None
    days=(b-a).days+1
    if days>31:  # calendar months, newest first
        out=[]; y,m=b.year,b.month
        while (y,m)>=(a.year,a.month):
            s,e=month_range(y,m); out.append((max(s,a),min(e,b)))
            m-=1
            if m==0: y,m=y-1,12
        return out
    if days>15:  # half months
        mid=a+datetime.timedelta(days=14)
        return [(mid+datetime.timedelta(days=1),b),(a,mid)]
    if days>7:  # weeks
        out=[]; s=a
        while s<=b:
            e=min(s+datetime.timedelta(days=6),b); out.append((s,e)); s=e+datetime.timedelta(days=1)
        return list(reversed(out))
    return None
def run_band(star,a,b):
    band=label(star,a,b)
    if band in cache['completed_bands']: print(band,"cached",flush=True); return
    qual=f"created:<={b.isoformat()}" if a is None else f"created:{a.isoformat()}..{b.isoformat()}"
    q=f"mcp server stars:{star} pushed:>={MIN_PUSHED} archived:false fork:false {qual}"
    page=1; total=None; new_here=0
    while True:
        if cache['search_calls']>=MAX_CALLS: raise HardStop(f"call cap {MAX_CALLS} at {band} p{page}")
        j=search(q,page); cache['search_calls']+=1; total=j['total_count']; items=j['items']
        for it in items:
            k=it['full_name'].lower()
            if k not in enriched: enriched[k]=slim(it,f"search:{q} p{page}"); new_here+=1
        print(f"{band} p{page} total={total} items={len(items)} uniq={len(enriched)} calls={cache['search_calls']}",flush=True); save()
        if page==1 and total>1000:
            ch=children(a,b)
            if ch:
                print(f"{band} total={total}>1000 split into {len(ch)}",flush=True)
                cache['bands']=[x for x in cache['bands'] if x['band']!=band]+[dict(band=band,query=q,total_count=total,pages=1,split=True)]
                save(); time.sleep(PACE_S)
                for ca,cb in ch: run_band(star,ca,cb)
                cache['completed_bands'].append(band); save(); return
        if not items or page*100>=min(total,1000): break
        page+=1; time.sleep(PACE_S)
    cache['bands']=[x for x in cache['bands'] if x['band']!=band]+[dict(band=band,query=q,total_count=total,pages=page,truncated=bool(total and total>1000),new_items=new_here)]
    cache['completed_bands'].append(band); save(); time.sleep(PACE_S)
QUEUE=[]
QUEUE.append((2,None,D(2023,12,31)))                                   # s2:pre2024
for m in range(12,0,-1): QUEUE.append((1,)+month_range(2026,m))        # s1 2026 Dec->Jan
QUEUE += [(1,D(2025,7,1),D(2025,12,31)),(1,D(2025,1,1),D(2025,6,30)),
          (1,D(2024,1,1),D(2024,12,31)),(1,None,D(2023,12,31))]        # s1 older
for qtr in ((10,12),(7,9),(4,6),(1,3)):                               # s4 2026 quarters
    QUEUE.append((4,D(2026,qtr[0],1),month_range(2026,qtr[1])[1]))
for a,b in ((11,12),(9,10),(7,8),(5,6),(3,4),(1,2)):                  # s3 2026 two-month
    QUEUE.append((3,D(2026,a,1),month_range(2026,b)[1]))
for m in range(12,0,-1): QUEUE.append((2,)+month_range(2026,m))        # s2 2026 months
try:
    for star,a,b in QUEUE: run_band(star,a,b)
except HardStop as e:
    hard_stop=str(e); print("HARD STOP",hard_stop,flush=True); save()
stats=collections.Counter(); stats['enriched_uniq']=len(enriched); cands=[]
for r,e in enriched.items():
    if r in wave8_enriched: stats['already_in_wave8_enriched']+=1; continue
    stats['new_vs_wave8']+=1
    if 'evilginx2' in r: stats['evilginx2']+=1; continue
    x=man_by.get(r)
    if x is None: stats['not_in_manifest']+=1; continue
    stats['in_manifest']+=1
    if r in prior_cands: stats['already_prior_candidate']+=1; continue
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
      category=x['category'],source=x['source'],via=e['via'],band='1-4-wave9',created_at=e['created_at']))
cands.sort(key=lambda c:(-c['stars'],c['full_name'].lower()))
stats['candidates']=len(cands); stats['candidates_study_only']=sum(1 for c in cands if c['study_only'])
stats['candidates_permissive']=len(cands)-stats['candidates_study_only']
print(dict(stats),flush=True); print(collections.Counter(c['license'] for c in cands).most_common(),flush=True)
print('cand stars',dict(sorted(collections.Counter(c['stars'] for c in cands).items(),reverse=True)),flush=True)
res=dict(wave=9,lane='B-stars1-remainder',date='2026-12-31',stats=dict(stats),search_calls=cache['search_calls'],
 call_cap=MAX_CALLS,bands=cache['bands'],completed_bands=cache['completed_bands'],hard_stop=hard_stop,
 thresholds='stars1-4,pushed>=2025-12-30,known_spdx,not_archived_fork,farm_cap,no_x402,no_dup_vs_registry_and_prior_candidates,copyleft_study_only; sub-banded created month/quarter/two-month splitting to half-month/week when total>1000; priority s2:pre2024,s1,s4-trunc,s3-trunc,s2-trunc',
 held_manifest_entries=len(man),held_manifest_repos=len(man_by),farm_owners=len(farm),
 prior_candidate_counts=prior_by_wave,wave8_enriched=len(wave8_enriched),
 registry_records_at_read=list(rec_at_read),registry_written=False,code_downloaded=False,candidates=cands,
 candidate_licenses=dict(collections.Counter(c['license'] for c in cands)),
 candidate_stars=dict(sorted(collections.Counter(c['stars'] for c in cands).items(),reverse=True)),
 disk_free_end=shutil.disk_usage(ROOT).free)
json.dump(res,open(OUT,'w'),indent=1)
meta={k:v for k,v in res.items() if k!='candidates'}
json.dump(meta,open(ROOT/'ultra/mcp-wave9-enrichment-meta.json','w'),indent=1)
for i in range(0,max(len(cands),1),200):
    json.dump(cands[i:i+200],open(ROOT/f'ultra/mcp-wave9-candidates-part{i//200}.json','w'),indent=1)
print(f"WROTE {OUT} candidates={len(cands)} calls={cache['search_calls']} hard_stop={hard_stop}",flush=True)
