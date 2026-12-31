#!/usr/bin/env python3
"""Pocket ULTRA wave6 lane B (2026-12-30): stars 10-14 enrichment only.
Adapted from mcp_wave5.py enrichment logic. Search metadata only, intersect
held manifest ultra/discovery-mcp-awesome-manifest.json, thresholds
stars 10-14, pushed>=2025-12-30, known SPDX, not archived/fork/farm/x402/
dup/anomaly-held, copyleft flagged study_only. Registry read-only, NO writes.
429/403/any search failure = hard stop, no retry. evilginx2 never.
Writes ultra/mcp-wave6-enrichment.json + ultra/mcp-wave6-enriched.json cache.
"""
import collections, json, re, shutil, sqlite3, subprocess, time
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
CACHE = ROOT / "ultra/mcp-wave6-enriched.json"
OUT_EN = ROOT / "ultra/mcp-wave6-enrichment.json"
ACCOUNT = "52796e9d0e2f4a70b3ce39227039c4f5"
BULK = {'awesome:TensorBlock/awesome-mcp-servers', 'awesome:MobinX/awesome-mcp-list'}
GENERIC_BASE = {'harbor','core','skill','mcp','server','mcp-server','api','app','tools','agent'}
MIN_PUSHED = "2025-12-30"
COPY = ('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM','ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL','SOURCE-AVAILABLE','CUSTOM')
def study(lic): return any(c in str(lic).upper() for c in COPY)

def srcs(x): return [s for s in str(x.get('source','')).split(';') if s]
def repo_of(u):
    m = re.match(r'https?://github\.com/([^/]+)/([^/#?]+)', str(u))
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None

man = json.load(open(ROOT/'ultra/discovery-mcp-awesome-manifest.json'))
man_by_repo = {}
for x in man:
    r = repo_of(x['url'])
    if r and (r not in man_by_repo or len(srcs(x)) > len(srcs(man_by_repo[r]))):
        man_by_repo[r] = x
con0 = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
names0 = {r[0].lower() for r in con0.execute("select name from records") if r[0]}
urls0 = {r[0].lower().rstrip('/').removesuffix('.git') for r in con0.execute("select url from records where url is not null and url<>''")}
reg_repos = {repo_of(u) for u in urls0} - {None}
rec_at_read = con0.execute("select count(*),max(idx) from records").fetchone()
con0.close()
corr2 = [x for x in man if len(srcs(x)) == 2]
bulk_only = [x for x in corr2 if not [a for a in srcs(x) if a.startswith('awesome:') and a not in BULK]
    and not (set(srcs(x)) & {'smithery:public-listing','glama:public-listing'} and 'official-mcp-registry' in srcs(x))]
farm_owners = {o for o,c in collections.Counter(repo_of(x['url']).split('/')[0] for x in bulk_only if repo_of(x['url'])).items() if c >= 8}
print(f"records={rec_at_read} manifest_entries={len(man)} manifest_repos={len(man_by_repo)} farm={len(farm_owners)}", flush=True)

def slim(it, via):
    return dict(full_name=it['full_name'], stars=it.get('stargazers_count'), pushed_at=it.get('pushed_at'),
        created_at=it.get('created_at'), license=(it.get('license') or {}).get('spdx_id'),
        archived=it.get('archived'), fork=it.get('fork'), size_kb=it.get('size'),
        language=it.get('language'), description=(it.get('description') or '')[:400],
        html_url=it.get('html_url'), via=via)
class HardStop(Exception): pass
def search(q, page):
    args = json.dumps({"query":q,"perPage":100,"page":page,"sort":"stars","order":"desc","minimal_output":False})
    out = subprocess.run(['/opt/hatch/bin/github','call-read-tool','--account',ACCOUNT,
                          '--name','search_repositories','--arguments-json',args],
                         capture_output=True, text=True, timeout=180)
    blob = out.stdout + out.stderr
    if out.returncode != 0:
        raise HardStop(f"search failed rc={out.returncode} {q} p{page}: {blob[:500]}")
    try:
        d = json.loads(out.stdout)
        j = json.loads(d['result']['content'][0]['text'])
    except Exception as e:
        raise HardStop(f"search unparseable {q} p{page}: {e}: {blob[:500]}")
    if not isinstance(j, dict) or 'total_count' not in j or 'items' not in j:
        raise HardStop(f"search error payload {q} p{page}: {str(j)[:500]}")
    return j

cache = json.load(open(CACHE)) if CACHE.exists() else dict(enriched={}, bands=[], search_calls=0, completed_bands=[])
enriched = cache['enriched']; hard_stop = None
def run_band(band):
    if band in cache['completed_bands']:
        print(f"band {band} cached", flush=True); return
    q = f"mcp server stars:{band} archived:false fork:false"
    page = 1; total = None
    while True:
        j = search(q, page); cache['search_calls'] += 1; total = j['total_count']; items = j['items']
        if total > 1000 and '..' in band:
            lo, hi = map(int, band.split('..'))
            if hi > lo:
                print(f"band {band} total={total} >1000, splitting to singletons", flush=True)
                cache['bands'] = [b for b in cache['bands'] if b['band'] != band] + [dict(band=band, query=q, total_count=total, pages=0, split=True)]
                json.dump(cache, open(CACHE,'w'), indent=1)
                for s in range(hi, lo-1, -1):
                    run_band(str(s))
                cache['completed_bands'].append(band); json.dump(cache, open(CACHE,'w'), indent=1)
                return
        for it in items:
            k = it['full_name'].lower()
            if k not in enriched: enriched[k] = slim(it, f"search:{q} p{page}")
        print(f"search {q!r} p{page}: total={total} items={len(items)} enriched_uniq={len(enriched)} calls={cache['search_calls']}", flush=True)
        json.dump(cache, open(CACHE,'w'), indent=1)
        if len(items) < 100 or page*100 >= min(total, 1000): break
        page += 1; time.sleep(2.5)
    cache['bands'] = [b for b in cache['bands'] if b['band'] != band] + [dict(band=band, query=q, total_count=total, pages=page)]
    cache['completed_bands'].append(band); json.dump(cache, open(CACHE,'w'), indent=1); time.sleep(2.5)

try:
    run_band("10..14")
except HardStop as e:
    hard_stop = str(e); print("HARD STOP enrichment (no retry):", hard_stop, flush=True)
    json.dump(cache, open(CACHE,'w'), indent=1)

stats = collections.Counter(); stats['enriched_uniq'] = len(enriched); candidates = []
for r, e in enriched.items():
    if 'evilginx2' in r: stats['evilginx2_excluded'] += 1; continue
    x = man_by_repo.get(r)
    if x is None: stats['not_in_manifest'] += 1; continue
    stats['in_manifest'] += 1
    if r in reg_repos or e['full_name'].lower() in names0 or str(e['html_url']).lower().rstrip('/') in urls0:
        stats['already_registered'] += 1; continue
    base = r.split('/')[-1]
    if base in names0 and base not in GENERIC_BASE: stats['basename_dup'] += 1; continue
    if r.split('/')[0] in farm_owners: stats['owner_farm'] += 1; continue
    if 'x402' in (str(x['description']) + ' ' + str(e['description'])).lower(): stats['x402'] += 1; continue
    if e['archived'] or e['fork']: stats['archived_or_fork'] += 1; continue
    if (e['stars'] or 0) < 10 or (e['stars'] or 0) > 14: stats['outside_10_14'] += 1; continue
    if str(e['pushed_at'] or '')[:10] < MIN_PUSHED: stats['stale_pushed'] += 1; continue
    if not e['license'] or e['license'] == 'NOASSERTION': stats['no_known_license'] += 1; continue
    if str(e['created_at'] or '')[:10] >= '2026-11-01' and (e['stars'] or 0) > 1000:
        stats['star_velocity_anomaly_held'] += 1; continue
    candidates.append(dict(full_name=e['full_name'], stars=e['stars'], pushed=e['pushed_at'],
        license=e['license'], study_only=study(e['license']), size_kb=e['size_kb'], language=e['language'],
        description=e['description'] or str(x.get('description',''))[:400], html_url=e['html_url'],
        category=x['category'], source=x['source'], via=e['via'], band='10-14', created_at=e['created_at']))
candidates.sort(key=lambda c: (-c['stars'], c['full_name'].lower()))
stats['candidates'] = len(candidates)
stats['candidates_study_only'] = sum(1 for c in candidates if c['study_only'])
stats['candidates_permissive'] = len(candidates) - stats['candidates_study_only']
print(dict(stats), flush=True)
print("licenses:", collections.Counter(c['license'] for c in candidates).most_common(), flush=True)
en_result = dict(wave=6, lane='B', date='2026-12-30', stats=dict(stats), search_calls=cache['search_calls'],
    bands=cache['bands'], completed_bands=cache['completed_bands'], hard_stop=hard_stop,
    thresholds='stars10-14,pushed>=2025-12-30,known_spdx,not_archived_fork,owner_farm_cap,no_x402,no_dup_vs_registry_readonly,star_velocity_anomaly_held,copyleft_study_only_flagged',
    held_manifest='ultra/discovery-mcp-awesome-manifest.json',
    held_manifest_entries=len(man), held_manifest_repos=len(man_by_repo), farm_owners=len(farm_owners),
    registry_records_at_read=list(rec_at_read), registry_written=False,
    candidates=candidates,
    candidate_licenses=dict(collections.Counter(c['license'] for c in candidates)),
    candidate_categories=dict(collections.Counter(c['category'] for c in candidates)),
    candidate_stars=dict(sorted(collections.Counter(c['stars'] for c in candidates).items(), reverse=True)),
    disk_free_end=shutil.disk_usage(ROOT).free)
json.dump(en_result, open(OUT_EN,'w'), indent=1)
print(f"WROTE {OUT_EN} {CACHE} candidates={len(candidates)} calls={cache['search_calls']} hard_stop={hard_stop}", flush=True)
