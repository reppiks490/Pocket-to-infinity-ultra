#!/usr/bin/env python3
"""Pocket ULTRA wave4 lane A (2026-12-30). NO registry writes (parent single-writer).

1) MCP stars 30-99 enrichment: authenticated connector search_repositories,
   star-banded 'mcp server' queries 30..34 ... 95..99 (each total <1000),
   paced 2.5s, 429/403 hard-stops enrichment lane. Intersect held manifest,
   exclude already-registered (catalog.sqlite read-only). Wave3 thresholds
   except stars>=30: pushed>=2025-12-30, known SPDX, not archived/fork,
   owner-farm cap, no x402, no dup, star-velocity anomaly held.
2) Download next batch from wave3's 583 catalog-only passers: stars order,
   skip API size >300MB, target 30 successes (max 36 attempts), cap ~2.5GB,
   disk floor 45G, shallow quarantined clones to references/downloads/
   (depth1, no-tags, single-branch, GIT_LFS_SKIP_SMUDGE=1, hooksPath=/dev/null,
   180s timeout, partials/oversize removed). Nothing executed.
Output: ultra/mcp-wave4-laneA.json
"""
import collections, json, os, re, shutil, sqlite3, subprocess, time
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
DL = ROOT / "references/downloads"
CACHE = ROOT / "ultra/mcp-wave4-laneA-enriched.json"
OUT = ROOT / "ultra/mcp-wave4-laneA.json"
ACCOUNT = "52796e9d0e2f4a70b3ce39227039c4f5"  # reppiks490
BULK = {'awesome:TensorBlock/awesome-mcp-servers', 'awesome:MobinX/awesome-mcp-list'}
GENERIC_BASE = {'harbor', 'core', 'skill', 'mcp', 'server', 'mcp-server', 'api', 'app', 'tools', 'agent'}
MIN_STARS = 30
MIN_PUSHED = "2025-12-30"
MAX_TOTAL_DL = 2_500_000_000
MAX_REPO = 300_000_000
DISK_FLOOR = 45 * 1024**3
TARGET_DL_OK = 30
MAX_DL_ATTEMPTS = 36

def srcs(x): return [s for s in str(x.get('source', '')).split(';') if s]
def repo_of(u):
    m = re.match(r'https?://github\.com/([^/]+)/([^/#?]+)', str(u))
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None

disk_start = shutil.disk_usage(ROOT).free
man = json.load(open(ROOT / 'ultra/discovery-mcp-awesome-manifest.json'))
man_by_repo = {}
for x in man:
    r = repo_of(x['url'])
    if r:
        cur = man_by_repo.get(r)
        if cur is None or len(srcs(x)) > len(srcs(cur)):
            man_by_repo[r] = x

con0 = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
names0 = {r[0].lower() for r in con0.execute("select name from records") if r[0]}
urls0 = {r[0].lower().rstrip('/').removesuffix('.git')
         for r in con0.execute("select url from records where url is not null and url<>''")}
reg_repos = {repo_of(u) for u in urls0} - {None}
rec_at_read = con0.execute("select count(*),max(idx) from records").fetchone()
idx_by_repo = {}
for idx, name, url in con0.execute("select idx,name,url from records"):
    r = repo_of(url or '')
    if r:
        idx_by_repo[r] = idx
    if name and '/' in name:
        idx_by_repo.setdefault(name.lower(), idx)
con0.close()

corr2 = [x for x in man if len(srcs(x)) == 2]
bulk_only = [x for x in corr2
             if not [a for a in srcs(x) if a.startswith('awesome:') and a not in BULK]
             and not (set(srcs(x)) & {'smithery:public-listing', 'glama:public-listing'}
                      and 'official-mcp-registry' in srcs(x))]
farm_owners = {o for o, c in collections.Counter(
    repo_of(x['url']).split('/')[0] for x in bulk_only if repo_of(x['url'])).items() if c >= 8}
print(f"records_at_read={rec_at_read} manifest={len(man)} manifest_repos={len(man_by_repo)} "
      f"farm_owners={len(farm_owners)} disk_free={disk_start}", flush=True)

# ---------------- enrichment: stars 30..99 bands ----------------
def slim(i, via):
    return dict(full_name=i['full_name'], stars=i.get('stargazers_count'),
                pushed_at=i.get('pushed_at'), created_at=i.get('created_at'),
                license=(i.get('license') or {}).get('spdx_id'),
                archived=i.get('archived'), fork=i.get('fork'),
                size_kb=i.get('size'), language=i.get('language'),
                description=(i.get('description') or '')[:400],
                html_url=i.get('html_url'), via=via)

class HardStop(Exception):
    pass

def search(q, page):
    args = json.dumps({"query": q, "perPage": 100, "page": page, "sort": "stars",
                       "order": "desc", "minimal_output": False})
    out = subprocess.run(['/opt/hatch/bin/github', 'call-read-tool', '--account', ACCOUNT,
                          '--name', 'search_repositories', '--arguments-json', args],
                         capture_output=True, text=True, timeout=180)
    blob = out.stdout + out.stderr
    if out.returncode != 0:
        if '429' in blob or 'rate limit' in blob.lower() or '403' in blob:
            raise HardStop(f"rate limit on search {q} p{page}: {blob[:400]}")
        raise HardStop(f"search failed {q} p{page}: {blob[:400]}")
    d = json.loads(out.stdout)
    return json.loads(d['result']['content'][0]['text'])

if CACHE.exists():
    cache = json.load(open(CACHE))
else:
    cache = dict(enriched={}, bands=[], search_calls=0, completed_bands=[])
enriched = cache['enriched']
hard_stop = None
try:
    for lo in range(30, 100, 5):
        hi = lo + 4
        band = f"{lo}..{hi}"
        if band in cache['completed_bands']:
            print(f"band {band} cached, skip", flush=True)
            continue
        q = f"mcp server stars:{band} archived:false fork:false"
        page = 1
        total = None
        while True:
            j = search(q, page)
            cache['search_calls'] += 1
            total = j['total_count']
            items = j['items']
            for i in items:
                k = i['full_name'].lower()
                if k not in enriched:
                    enriched[k] = slim(i, f"search:{q} p{page}")
            print(f"search {q!r} p{page}: total={total} items={len(items)} "
                  f"stars {items[0]['stargazers_count'] if items else '-'}.."
                  f"{items[-1]['stargazers_count'] if items else '-'} enriched_uniq={len(enriched)}",
                  flush=True)
            if len(items) < 100 or page * 100 >= min(total, 1000):
                break
            page += 1
            time.sleep(2.5)
        cache['bands'] = [b for b in cache['bands'] if b['band'] != band] + [
            dict(band=band, query=q, total_count=total, pages=page)]
        cache['completed_bands'].append(band)
        json.dump(cache, open(CACHE, 'w'), indent=1)
        time.sleep(2.5)
except HardStop as e:
    hard_stop = str(e)
    print("HARD STOP enrichment:", hard_stop, flush=True)
    json.dump(cache, open(CACHE, 'w'), indent=1)

# ---------------- filter (wave3 thresholds, stars>=30) ----------------
stats = collections.Counter()
stats['enriched_uniq'] = len(enriched)
candidates = []
for r, e in enriched.items():
    x = man_by_repo.get(r)
    if x is None:
        stats['not_in_manifest'] += 1; continue
    stats['in_manifest'] += 1
    if r in reg_repos or e['full_name'].lower() in names0 or \
            str(e['html_url']).lower().rstrip('/') in urls0:
        stats['already_registered'] += 1; continue
    base = r.split('/')[-1]
    if base in names0 and base not in GENERIC_BASE:
        stats['basename_dup'] += 1; continue
    if r.split('/')[0] in farm_owners:
        stats['owner_farm'] += 1; continue
    if 'x402' in (str(x['description']) + ' ' + str(e['description'])).lower():
        stats['x402'] += 1; continue
    if e['archived'] or e['fork']:
        stats['archived_or_fork'] += 1; continue
    if (e['stars'] or 0) < MIN_STARS:
        stats['below_stars'] += 1; continue
    if str(e['pushed_at'] or '')[:10] < MIN_PUSHED:
        stats['stale_pushed'] += 1; continue
    if not e['license'] or e['license'] == 'NOASSERTION':
        stats['no_known_license'] += 1; continue
    if str(e['created_at'] or '')[:10] >= '2026-11-01' and (e['stars'] or 0) > 1000:
        stats['star_velocity_anomaly_held'] += 1; continue
    candidates.append(dict(
        full_name=e['full_name'], stars=e['stars'], pushed=e['pushed_at'],
        license=e['license'], size_kb=e['size_kb'], language=e['language'],
        description=e['description'] or str(x.get('description', ''))[:400],
        html_url=e['html_url'], category=x['category'], source=x['source'],
        via=e['via'], band=('30-49' if e['stars'] < 50 else '50-99'),
        created_at=e['created_at']))
candidates.sort(key=lambda c: c['stars'], reverse=True)
stats['candidates'] = len(candidates)
stats['candidates_30_49'] = sum(1 for c in candidates if c['stars'] < 50)
stats['candidates_50_99'] = sum(1 for c in candidates if c['stars'] >= 50)
print(dict(stats), flush=True)
print("candidate stars range:", candidates[0]['stars'] if candidates else None,
      candidates[-1]['stars'] if candidates else None, flush=True)
print("licenses:", collections.Counter(c['license'] for c in candidates).most_common(), flush=True)
print("categories:", collections.Counter(c['category'] for c in candidates).most_common(12), flush=True)
print("top15:", [(c['full_name'], c['stars'], c['license']) for c in candidates[:15]], flush=True)

# ---------------- downloads: next batch from wave3 583 catalog-only ----------------
w3 = json.load(open(ROOT / 'ultra/mcp-enrichment-wave3-manifest.json'))
w3_enriched = json.load(open(ROOT / 'ultra/mcp-enrichment-wave3-enriched.json'))['enriched']
dl_ok_before = {k for k, v in w3['downloads'].items() if v[0]}
catalog_only = [p for p in w3['passing'] if p['name'].lower() not in dl_ok_before]
skipped_large = []
eligible = []
for p in catalog_only:
    en = w3_enriched.get(p['name'].lower(), {})
    if (en.get('size_kb') or 0) * 1024 > MAX_REPO:
        skipped_large.append(dict(full_name=p['name'], stars=p['stars'],
                                  size_kb=en.get('size_kb'), note='skipped_api_size_over_300MB'))
    else:
        eligible.append((p, en))
print(f"wave3 catalog_only={len(catalog_only)} eligible={len(eligible)} "
      f"skipped_large={len(skipped_large)}", flush=True)

downloads = {}
download_idx = {}
total_new = 0
attempts = successes = 0
env = dict(os.environ, GIT_LFS_SKIP_SMUDGE='1', GIT_TERMINAL_PROMPT='0')
for p, en in eligible:
    if successes >= TARGET_DL_OK or attempts >= MAX_DL_ATTEMPTS:
        break
    name = p['name']
    r = name.lower()
    dest = DL / name.replace('/', '-')
    download_idx[name] = idx_by_repo.get(r)
    if dest.exists() and any(dest.iterdir()):
        sz = sum(f.stat().st_size for f in dest.rglob('*') if f.is_file())
        downloads[name] = [str(dest), sz, 'already_present']
        successes += 1
        print('DL already_present', name, sz, flush=True)
        continue
    free = shutil.disk_usage(ROOT).free
    if free < DISK_FLOOR:
        downloads[name] = [None, 0, f'deferred_disk_floor_free_{free}']
        print('DL deferred disk floor', name, free, flush=True)
        break
    if total_new > MAX_TOTAL_DL:
        downloads[name] = [None, 0, 'deferred_batch_cap_2.5GB']
        print('DL deferred cap', name, total_new, flush=True)
        break
    attempts += 1
    try:
        res = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', 'clone', '--depth', '1',
                              '--no-tags', '--single-branch', en['html_url'], str(dest)],
                             capture_output=True, text=True, timeout=180, env=env)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        downloads[name] = [None, 0, 'clone_timeout_180s_removed']
        print('DL timeout', name, flush=True)
        continue
    if res.returncode != 0 or not dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
        downloads[name] = [None, 0, 'clone_failed: ' + res.stderr.strip()[-200:]]
        print('DL fail', name, res.stderr.strip()[-200:], flush=True)
        continue
    sz = sum(f.stat().st_size for f in dest.rglob('*') if f.is_file())
    if sz > MAX_REPO:
        shutil.rmtree(dest, ignore_errors=True)
        downloads[name] = [None, 0, f'oversize_{sz}_removed']
        print('DL oversize removed', name, sz, flush=True)
        continue
    total_new += sz
    successes += 1
    downloads[name] = [str(dest), sz, 'cloned_quarantined']
    print(f'DL ok {name} {sz} total_new={total_new} successes={successes}', flush=True)

disk_end = shutil.disk_usage(ROOT).free
result = dict(
    lane='A', wave=4, date='2026-12-30',
    note='no registry writes; parent registers single-writer; nothing executed',
    catalog_records_at_read=list(rec_at_read),
    disk_free_start=disk_start, disk_free_end=disk_end,
    enrichment=dict(
        stats=dict(stats), search_calls=cache['search_calls'],
        bands=sorted(cache['bands'], key=lambda b: int(b['band'].split('.')[0])),
        completed_bands=cache['completed_bands'], hard_stop=hard_stop,
        thresholds='stars>=30,pushed>=2025-12-30,known_spdx,not_archived_fork,'
                   'owner_farm_cap,no_x402,no_dup,star_velocity_anomaly_held',
        held_manifest_entries=len(man), held_manifest_repos=len(man_by_repo),
        farm_owners=len(farm_owners)),
    candidates=candidates,
    candidate_counts=dict(
        total=len(candidates),
        band_30_49=stats['candidates_30_49'], band_50_99=stats['candidates_50_99'],
        licenses=dict(collections.Counter(c['license'] for c in candidates)),
        categories=dict(collections.Counter(c['category'] for c in candidates))),
    downloads=downloads,
    download_idx=download_idx,
    download_stats=dict(
        wave3_catalog_only=len(catalog_only), eligible_le_300MB=len(eligible),
        skipped_large=skipped_large, attempts=attempts, successes=successes,
        failures=sum(1 for v in downloads.values() if not v[0]),
        bytes_new=total_new,
        bytes_total_incl_present=sum(v[1] for v in downloads.values()),
        cap_bytes=MAX_TOTAL_DL, disk_floor_bytes=DISK_FLOOR,
        remaining_catalog_only_after=len(catalog_only) - successes))
json.dump(result, open(OUT, 'w'), indent=1)
print(json.dumps({k: v for k, v in result.items()
                  if k not in ('candidates', 'downloads', 'download_idx')},
                 indent=1, default=str)[:4000], flush=True)
print('WROTE', OUT, flush=True)
