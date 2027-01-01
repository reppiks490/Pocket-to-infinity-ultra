#!/usr/bin/env python3
"""Pocket ULTRA wave5 (2026-12-30). No registry writes here; register script single-writer.
1) Download batch ~40 from wave4 669 + remaining wave3 553, stars order,
   API size <=300MB (solo-large skipped/noted), shallow quarantined clones.
2) Stars 15-29 enrichment: search metadata only, intersect held manifest,
   thresholds stars>=15 pushed>=2025-12-30 known SPDX not archived/fork/
   farm/x402/dup/anomaly-held. 429/403 hard stop.
Nothing executed from downloads. evilginx2 never.
"""
import collections, concurrent.futures, json, os, re, shutil, sqlite3, subprocess, time
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"; DL = ROOT / "references/downloads"
CACHE = ROOT / "ultra/mcp-wave5-enriched.json"
OUT_DL = ROOT / "ultra/mcp-wave5-downloads.json"
OUT_EN = ROOT / "ultra/mcp-wave5-enrichment.json"
ACCOUNT = "52796e9d0e2f4a70b3ce39227039c4f5"
BULK = {'awesome:TensorBlock/awesome-mcp-servers', 'awesome:MobinX/awesome-mcp-list'}
GENERIC_BASE = {'harbor','core','skill','mcp','server','mcp-server','api','app','tools','agent'}
MIN_PUSHED = "2025-12-30"; MAX_TOTAL_DL = 2_500_000_000; MAX_REPO = 300_000_000
DISK_FLOOR = 45 * 1024**3; TARGET_OK = 40; MAX_ATTEMPTS = 55

def srcs(x): return [s for s in str(x.get('source','')).split(';') if s]
def repo_of(u):
    m = re.match(r'https?://github\.com/([^/]+)/([^/#?]+)', str(u))
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None

disk_start = shutil.disk_usage(ROOT).free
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
idx_by_repo = {}
for idx, name, url in con0.execute("select idx,name,url from records"):
    r = repo_of(url or '')
    if r: idx_by_repo[r] = idx
    if name and '/' in name: idx_by_repo.setdefault(name.lower(), idx)
con0.close()
corr2 = [x for x in man if len(srcs(x)) == 2]
bulk_only = [x for x in corr2 if not [a for a in srcs(x) if a.startswith('awesome:') and a not in BULK]
    and not (set(srcs(x)) & {'smithery:public-listing','glama:public-listing'} and 'official-mcp-registry' in srcs(x))]
farm_owners = {o for o,c in collections.Counter(repo_of(x['url']).split('/')[0] for x in bulk_only if repo_of(x['url'])).items() if c >= 8}
print(f"records={rec_at_read} manifest_repos={len(man_by_repo)} farm={len(farm_owners)} disk_free={disk_start}", flush=True)

# ---------- 1) downloads ----------
A = json.load(open(ROOT/'ultra/mcp-wave4-laneA.json')); B = json.load(open(ROOT/'ultra/mcp-wave4-laneB.json'))
w3 = json.load(open(ROOT/'ultra/mcp-enrichment-wave3-manifest.json'))
w3e = json.load(open(ROOT/'ultra/mcp-enrichment-wave3-enriched.json'))['enriched']
done = {k.lower() for k,v in w3['downloads'].items() if v[0]} | {k.lower() for k,v in A['downloads'].items() if v[0]}
pool = []
for p in w3['passing']:
    if p['name'].lower() not in done:
        e = w3e.get(p['name'].lower(), {})
        pool.append(dict(full_name=p['name'], stars=p['stars'], size_kb=e.get('size_kb'),
                         html_url=e.get('html_url') or f"https://github.com/{p['name']}", origin='wave3-remaining'))
for c in A['candidates']:
    pool.append(dict(full_name=c['full_name'], stars=c['stars'], size_kb=c.get('size_kb'),
                     html_url=c['html_url'], origin='wave4-laneA'))
for sec in ('anomalies','no_license'):
    for x in B[sec]:
        if x['verdict'] == 'register':
            pool.append(dict(full_name=x['full_name'], stars=x['stars'], size_kb=x.get('size_kb'),
                             html_url=x['html_url'], origin=f'wave4-laneB-{sec}'))
# dedupe by repo, keep highest stars
seen = {}
for p in pool:
    k = p['full_name'].lower()
    if 'evilginx2' in k: continue
    if k not in seen or p['stars'] > seen[k]['stars']: seen[k] = p
pool = sorted(seen.values(), key=lambda p: -p['stars'])
skipped_large = [dict(full_name=p['full_name'], stars=p['stars'], size_kb=p['size_kb'],
                      origin=p['origin'], note='solo_large_over_300MB_skip')
                 for p in pool if (p['size_kb'] or 0)*1024 > MAX_REPO]
# known actual-oversize from wave4 (API size understated)
known_oversize = {'redhat-et/ripwire'}
eligible = [p for p in pool if (p['size_kb'] or 0)*1024 <= MAX_REPO and p['full_name'].lower() not in known_oversize]
print(f"pool={len(pool)} eligible={len(eligible)} skipped_large={len(skipped_large)}", flush=True)

env = dict(os.environ, GIT_LFS_SKIP_SMUDGE='1', GIT_TERMINAL_PROMPT='0')
def clone_one(p):
    name = p['full_name']; dest = DL / name.replace('/','-')
    if dest.exists() and any(dest.iterdir()):
        sz = sum(f.stat().st_size for f in dest.rglob('*') if f.is_file())
        return name, [str(dest), sz, 'already_present']
    try:
        res = subprocess.run(['git','-c','core.hooksPath=/dev/null','clone','--depth','1','--no-tags',
                              '--single-branch', p['html_url'], str(dest)],
                             capture_output=True, text=True, timeout=180, env=env)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        return name, [None, 0, 'clone_timeout_180s_removed']
    if res.returncode != 0 or not dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
        return name, [None, 0, 'clone_failed: ' + res.stderr.strip()[-200:]]
    sz = sum(f.stat().st_size for f in dest.rglob('*') if f.is_file())
    if sz > MAX_REPO:
        shutil.rmtree(dest, ignore_errors=True)
        return name, [None, 0, f'oversize_{sz}_removed']
    return name, [str(dest), sz, 'cloned_quarantined']

downloads = {}; download_idx = {}; total_new = 0; attempts = successes = 0
i = 0
while successes < TARGET_OK and attempts < MAX_ATTEMPTS and i < len(eligible):
    if shutil.disk_usage(ROOT).free < DISK_FLOOR:
        print('disk floor stop', flush=True); break
    if total_new > MAX_TOTAL_DL:
        print('cap stop', total_new, flush=True); break
    chunk = eligible[i:i+4]; i += len(chunk)
    # trim chunk to remaining target+slack for failures
    chunk = chunk[:max(1, min(4, TARGET_OK - successes + 2))]
    for p in chunk: download_idx[p['full_name']] = idx_by_repo.get(p['full_name'].lower())
    attempts += len(chunk)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for name, val in ex.map(clone_one, chunk):
            downloads[name] = val
            if val[0]:
                successes += 1
                if val[2] == 'cloned_quarantined': total_new += val[1]
            print(f"DL {name} {val[2]} {val[1]} successes={successes} total_new={total_new}", flush=True)

dl_result = dict(wave=5, date='2026-12-30', pool=len(pool), eligible=len(eligible),
    skipped_large=skipped_large, known_oversize_skipped=sorted(known_oversize),
    downloads=downloads, download_idx=download_idx, attempts=attempts, successes=successes,
    failures=sum(1 for v in downloads.values() if not v[0]), bytes_new=total_new,
    cap_bytes=MAX_TOTAL_DL, disk_floor_bytes=DISK_FLOOR,
    disk_free_start=disk_start, disk_free_after_dl=shutil.disk_usage(ROOT).free,
    remaining_pool_after=len(pool)-successes)
json.dump(dl_result, open(OUT_DL,'w'), indent=1)
print(f"DL done successes={successes} attempts={attempts} bytes_new={total_new}", flush=True)

# ---------- 2) enrichment stars 15-29 ----------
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
        raise HardStop(f"search failed {q} p{page}: {blob[:400]}")
    d = json.loads(out.stdout)
    return json.loads(d['result']['content'][0]['text'])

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
        print(f"search {q!r} p{page}: total={total} items={len(items)} enriched_uniq={len(enriched)}", flush=True)
        if len(items) < 100 or page*100 >= min(total, 1000): break
        page += 1; time.sleep(2.5)
    cache['bands'] = [b for b in cache['bands'] if b['band'] != band] + [dict(band=band, query=q, total_count=total, pages=page)]
    cache['completed_bands'].append(band); json.dump(cache, open(CACHE,'w'), indent=1); time.sleep(2.5)

try:
    for lo in (15, 20, 25):
        run_band(f"{lo}..{lo+4}")
except HardStop as e:
    hard_stop = str(e); print("HARD STOP enrichment:", hard_stop, flush=True)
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
    if (e['stars'] or 0) < 15 or (e['stars'] or 0) > 29: stats['outside_15_29'] += 1; continue
    if str(e['pushed_at'] or '')[:10] < MIN_PUSHED: stats['stale_pushed'] += 1; continue
    if not e['license'] or e['license'] == 'NOASSERTION': stats['no_known_license'] += 1; continue
    if str(e['created_at'] or '')[:10] >= '2026-11-01' and (e['stars'] or 0) > 1000:
        stats['star_velocity_anomaly_held'] += 1; continue
    candidates.append(dict(full_name=e['full_name'], stars=e['stars'], pushed=e['pushed_at'],
        license=e['license'], size_kb=e['size_kb'], language=e['language'],
        description=e['description'] or str(x.get('description',''))[:400], html_url=e['html_url'],
        category=x['category'], source=x['source'], via=e['via'], band='15-29', created_at=e['created_at']))
candidates.sort(key=lambda c: -c['stars'])
stats['candidates'] = len(candidates)
print(dict(stats), flush=True)
print("licenses:", collections.Counter(c['license'] for c in candidates).most_common(), flush=True)
en_result = dict(wave=5, date='2026-12-30', stats=dict(stats), search_calls=cache['search_calls'],
    bands=cache['bands'], completed_bands=cache['completed_bands'], hard_stop=hard_stop,
    thresholds='stars15-29,pushed>=2025-12-30,known_spdx,not_archived_fork,owner_farm_cap,no_x402,no_dup,star_velocity_anomaly_held',
    held_manifest_entries=len(man), held_manifest_repos=len(man_by_repo), farm_owners=len(farm_owners),
    candidates=candidates,
    candidate_licenses=dict(collections.Counter(c['license'] for c in candidates)),
    candidate_categories=dict(collections.Counter(c['category'] for c in candidates)),
    disk_free_end=shutil.disk_usage(ROOT).free)
json.dump(en_result, open(OUT_EN,'w'), indent=1)
print(f"WROTE {OUT_DL} {OUT_EN} candidates={len(candidates)}", flush=True)
