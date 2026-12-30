#!/usr/bin/env python3
"""Pocket ULTRA MCP stars/maintained enrichment wave 3 (2026-12-30).

Enrich held MCP manifest (~106,796) top slice via GitHub API metadata ONLY:
(a) authenticated connector search_repositories (stars/pushed_at/license/
    archived/fork/size), intersected with held manifest repos;
(b) unauthenticated GET /repos/{owner}/{repo} for top-scored bulk-only
    corr=2 candidates, within 60/hr quota, buffer left, 403/429 hard stop.
No clone of unvetted during enrichment. Register quality slice passing
thresholds (stars>=50, pushed>=2025-12-30, known SPDX license, not
archived/fork, owner-farm cap, no x402, no dup). Download top 30 passing
quarantined shallow. Nothing executed/installed/imported.
Registry single-writer: backup, BEGIN IMMEDIATE, dedupe inside txn.
Usage: --enrich-only | --execute
"""
import collections, json, os, re, shutil, sqlite3, subprocess, sys, time
import urllib.request, urllib.error
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
DL = ROOT / "references/downloads"
CACHE = ROOT / "ultra/mcp-enrichment-wave3-enriched.json"
MANIFEST_OUT = ROOT / "ultra/mcp-enrichment-wave3-manifest.json"
ACCOUNT = "52796e9d0e2f4a70b3ce39227039c4f5"  # reppiks490
BULK = {'awesome:TensorBlock/awesome-mcp-servers', 'awesome:MobinX/awesome-mcp-list'}
GENERIC_BASE = {'harbor', 'core', 'skill', 'mcp', 'server', 'mcp-server', 'api', 'app', 'tools', 'agent'}
COPYLEFT = ('GPL', 'AGPL', 'LGPL', 'MPL', 'EPL', 'CC-BY-SA', 'EUPL', 'CDDL')
MIN_STARS = 50
MIN_PUSHED = "2025-12-30"
MAX_TOTAL_DL = 2_500_000_000
MAX_REPO = 300_000_000
DISK_FLOOR = 45 * 1024**3

def srcs(x): return [s for s in str(x.get('source', '')).split(';') if s]
def repo_of(u):
    m = re.match(r'https?://github\.com/([^/]+)/([^/#?]+)', str(u))
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None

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
rec_before = con0.execute("select count(*),max(idx) from records").fetchone()
inv_before = con0.execute(
    "select count(*) from invoke_registry where invoke_status like 'invocable_now%' "
    "or invoke_status='public_api_no_key'").fetchone()[0] + 1000
con0.close()

# owner-farm cap: owners with >=8 entries in bulk-only corr=2 pool
corr2 = [x for x in man if len(srcs(x)) == 2]
bulk_only = [x for x in corr2
             if not [a for a in srcs(x) if a.startswith('awesome:') and a not in BULK]
             and not (set(srcs(x)) & {'smithery:public-listing', 'glama:public-listing'}
                      and 'official-mcp-registry' in srcs(x))]
farm_owners = {o for o, c in collections.Counter(
    repo_of(x['url']).split('/')[0] for x in bulk_only if repo_of(x['url'])).items() if c >= 8}
print(f"records_before={rec_before} invocable_before={inv_before} "
      f"manifest={len(man)} bulk_only={len(bulk_only)} farm_owners={len(farm_owners)}", flush=True)

# ---------------- enrichment ----------------
def slim(i, via):
    return dict(full_name=i['full_name'], stars=i.get('stargazers_count'),
                pushed_at=i.get('pushed_at'), created_at=i.get('created_at'),
                license=(i.get('license') or {}).get('spdx_id'),
                archived=i.get('archived'), fork=i.get('fork'),
                size_kb=i.get('size'), language=i.get('language'),
                description=(i.get('description') or '')[:400],
                html_url=i.get('html_url'), via=via)

def search(q, page):
    args = json.dumps({"query": q, "perPage": 100, "page": page, "sort": "stars",
                       "order": "desc", "minimal_output": False})
    out = subprocess.run(['/opt/hatch/bin/github', 'call-read-tool', '--account', ACCOUNT,
                          '--name', 'search_repositories', '--arguments-json', args],
                         capture_output=True, text=True, timeout=180)
    blob = out.stdout + out.stderr
    if out.returncode != 0:
        if '429' in blob or 'rate limit' in blob.lower() or '403' in blob:
            raise SystemExit(f"HARD STOP rate limit on search {q} p{page}: {blob[:400]}")
        raise SystemExit(f"search failed {q} p{page}: {blob[:400]}")
    d = json.loads(out.stdout)
    return json.loads(d['result']['content'][0]['text'])

def enrich():
    if CACHE.exists():
        data = json.load(open(CACHE))
        print(f"cache hit: {len(data['enriched'])} enriched", flush=True)
        return data
    enriched = {}
    # GitHub search exposes only first 1000 results: band by stars
    queries = [("mcp server stars:>=262 archived:false fork:false", 10),
               ("mcp server stars:180..261 archived:false fork:false", 10),
               ("mcp server stars:130..179 archived:false fork:false", 10),
               ("mcp server stars:100..129 archived:false fork:false", 10)]
    for kw in ["finance", "trading", "stock market", "search", "database sql",
               "browser automation", "memory knowledge", "security", "data analysis",
               "pdf document", "excel spreadsheet", "crypto", "news research", "quant"]:
        queries.append((f"mcp {kw} stars:>=30 archived:false fork:false", 1))
    calls = 0
    for q, pages in queries:
        for page in range(1, pages + 1):
            j = search(q, page); calls += 1
            items = j['items']
            for i in items:
                k = i['full_name'].lower()
                if k not in enriched:
                    enriched[k] = slim(i, f"search:{q} p{page}")
            print(f"search {q!r} p{page}: total={j['total_count']} items={len(items)} "
                  f"stars {items[0]['stargazers_count'] if items else '-'}.."
                  f"{items[-1]['stargazers_count'] if items else '-'} enriched_uniq={len(enriched)}",
                  flush=True)
            if len(items) < 100:
                break
            time.sleep(2.5)  # search rate respect (30/min auth)
    # direct unauthenticated API: top-scored bulk-only candidates not yet enriched
    KW = {'finance': 5, 'stock': 5, 'market': 4, 'trading': 5, 'fred': 5, 'sec': 4,
          'edgar': 5, 'search': 3, 'browser': 3, 'memory': 3, 'database': 3, 'data': 2,
          'quant': 5, 'crypto': 2, 'news': 3, 'research': 3, 'pdf': 2, 'excel': 2,
          'postgres': 3, 'sql': 3}
    def score(x):
        txt = (x['name'] + ' ' + x['category'] + ' ' + str(x['description'])).lower()
        return sum(v for k, v in KW.items() if k in txt)
    cand = [x for x in bulk_only
            if repo_of(x['url']) not in enriched
            and repo_of(x['url']) not in reg_repos
            and repo_of(x['url']).split('/')[0] not in farm_owners
            and 'x402' not in str(x['description']).lower()]
    cand.sort(key=score, reverse=True)
    direct = 0; direct_fail = []
    for x in cand[:40]:
        r = repo_of(x['url'])
        req = urllib.request.Request(f"https://api.github.com/repos/{r}",
                                     headers={'User-Agent': 'pocket-ultra-enrichment',
                                              'Accept': 'application/vnd.github+json'})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                remaining = resp.headers.get('X-RateLimit-Remaining')
                i = json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                print(f"HARD STOP direct API {e.code} at {r}; stopping direct lane", flush=True)
                direct_fail.append([r, f"http_{e.code}_hard_stop"]); break
            direct_fail.append([r, f"http_{e.code}"]); print(f"direct {r} HTTP {e.code}", flush=True)
            continue
        enriched[r] = slim(i, "direct-api:/repos")
        direct += 1
        print(f"direct {r}: stars={i.get('stargazers_count')} pushed={i.get('pushed_at')} "
              f"lic={(i.get('license') or {}).get('spdx_id')} remaining={remaining}", flush=True)
        if remaining is not None and int(remaining) <= 8:
            print("direct quota buffer reached; stopping", flush=True); break
        time.sleep(1.0)
    data = dict(enriched=enriched, search_calls=calls, direct_ok=direct,
                direct_fail=direct_fail, enriched_at="2026-12-30")
    json.dump(data, open(CACHE, 'w'), indent=1)
    print(f"enriched total uniq={len(enriched)} search_calls={calls} direct_ok={direct}", flush=True)
    return data

data = enrich()
enriched = data['enriched']

# ---------------- filter ----------------
stats = collections.Counter()
stats['enriched_uniq'] = len(enriched)
passing = []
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
    passing.append((r, e, x))
stats['passing'] = len(passing)
passing.sort(key=lambda t: t[1]['stars'], reverse=True)
print(dict(stats), flush=True)
print("passing stars range:", passing[0][1]['stars'] if passing else None,
      passing[-1][1]['stars'] if passing else None, flush=True)
print("top20:", [(e['full_name'], e['stars'], e['license']) for _, e, _ in passing[:20]], flush=True)
print("licenses:", collections.Counter(e['license'] for _, e, _ in passing).most_common(), flush=True)
print("categories:", collections.Counter(x['category'] for _, _, x in passing).most_common(12), flush=True)
print("corr:", collections.Counter(len(srcs(x)) for _, _, x in passing), flush=True)

if '--enrich-only' in sys.argv:
    json.dump(dict(stats=dict(stats), passing=[e['full_name'] for _, e, _ in passing]),
              open(ROOT / 'ultra/mcp-enrichment-wave3-filter-preview.json', 'w'), indent=1)
    sys.exit(0)

# ---------------- download top 30 ----------------
downloads = {}
total_dl = 0
env = dict(os.environ, GIT_LFS_SKIP_SMUDGE='1', GIT_TERMINAL_PROMPT='0')
dl_candidates = [t for t in passing if (t[1]['size_kb'] or 0) * 1024 <= MAX_REPO][:30]
for r, e, x in dl_candidates:
    dest = DL / e['full_name'].replace('/', '-')
    if dest.exists() and any(dest.iterdir()):
        sz = sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())
        downloads[r] = (str(dest), sz, 'already_present'); continue
    free = shutil.disk_usage(ROOT).free
    if free < DISK_FLOOR or total_dl > MAX_TOTAL_DL:
        downloads[r] = (None, 0, f'deferred_disk_or_cap_free_{free}'); continue
    try:
        res = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', 'clone', '--depth', '1',
                              '--no-tags', '--single-branch', e['html_url'], str(dest)],
                             capture_output=True, text=True, timeout=180, env=env)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        downloads[r] = (None, 0, 'clone_timeout_180s_removed'); print('DL timeout', r, flush=True); continue
    if res.returncode != 0 or not dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
        downloads[r] = (None, 0, 'clone_failed: ' + res.stderr.strip()[-200:])
        print('DL fail', r, res.stderr.strip()[-200:], flush=True); continue
    sz = sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())
    if sz > MAX_REPO:
        shutil.rmtree(dest, ignore_errors=True)
        downloads[r] = (None, 0, f'deferred_size_{sz}_removed')
        print('DL oversize removed', r, sz, flush=True); continue
    total_dl += sz
    downloads[r] = (str(dest), sz, 'cloned_quarantined')
    print('DL ok', r, sz, 'total', total_dl, flush=True)

# ---------------- registration, single-writer ----------------
con = sqlite3.connect(DB, timeout=120)
con.execute("PRAGMA busy_timeout=120000")
backup = ROOT / "ultra/catalog-pre-mcp-enrichment-wave3-backup.sqlite"
if backup.exists():
    backup = ROOT / "ultra/catalog-pre-mcp-enrichment-wave3-backup-2.sqlite"
b = sqlite3.connect(backup); con.backup(b); b.close()
print('backup', backup, flush=True)
con.execute("BEGIN IMMEDIATE")
nxt = con.execute("select max(idx) from records").fetchone()[0] + 1
start_idx = nxt
added = dup_txn = dl_added = 0
try:
    for r, e, x in passing:
        name, url = e['full_name'], e['html_url']
        if con.execute("select 1 from records where lower(name)=lower(?) or "
                       "(lower(url)=lower(?) and url<>'')", (name, url)).fetchone():
            dup_txn += 1; continue
        kind = 'mcp' if (x['category'].startswith('mcp')
                         or 'official-mcp-registry' in srcs(x)) else 'frontier'
        dl_path, dl_bytes, dl_note = downloads.get(r, (None, 0, 'not_in_top_batch'))
        study = any(e['license'].upper().startswith(c) for c in COPYLEFT)
        lic_note = f"license {e['license']}" + (" STUDY-ONLY copyleft" if study else "")
        if dl_path:
            blocker = (f"quarantined download; activation vet pending; {lic_note}; "
                       f"stars {e['stars']} pushed {str(e['pushed_at'])[:10]}; not keyless-verified - "
                       "provider API key/OAuth may be required if it wraps a third-party service")
            status = 'downloaded_quarantined_pending_vet_activation'; dl_added += 1
        else:
            blocker = (f"catalog only; quarantined download + activation vet pending; {lic_note}; "
                       f"stars {e['stars']} pushed {str(e['pushed_at'])[:10]}; not keyless-verified - "
                       "provider API key/OAuth may be required if it wraps a third-party service")
            if dl_note not in ('not_in_top_batch',):
                blocker += f"; download note: {dl_note}"
            status = 'known_oss_package_or_mcp_server_downloadable'
        desc = f"mcp-enrichment-wave3: {e['description'] or x.get('description','')}"[:900]
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (nxt, kind, name, desc, x['category'], '', blocker[:500], e['license'], url, '',
                     f"mcp enrichment wave3 2026-12-30; stars={e['stars']} pushed={e['pushed_at']} "
                     f"license={e['license']} via {e['via']}; manifest source {x['source']}; "
                     f"{'downloaded quarantined' if dl_path else 'catalog only'}; not executed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (nxt, kind, name,
                     'downloaded_quarantined' if dl_path else 'metadata_only_catalog',
                     dl_path or '', url, e['license'], int(dl_bytes or 0),
                     json.dumps([dict(type='mcp-enrichment-wave3', source=x['source'],
                                      category=x['category'], stars=e['stars'],
                                      pushed_at=e['pushed_at'], via=e['via'],
                                      download_note=dl_note)]),
                     status, blocker[:600],
                     json.dumps(dict(source='mcp-enrichment-wave3', corroboration=srcs(x),
                                     thresholds=f"stars>={MIN_STARS},pushed>={MIN_PUSHED},known_spdx",
                                     study_only=study))))
        nxt += 1; added += 1
    con.commit()
except Exception:
    con.rollback(); raise
after = con.execute("select count(*),max(idx) from records").fetchone()
inv_after = con.execute(
    "select count(*) from invoke_registry where invoke_status like 'invocable_now%' "
    "or invoke_status='public_api_no_key'").fetchone()[0] + 1000
con.close()
result = dict(stats=dict(stats), search_calls=data['search_calls'], direct_ok=data['direct_ok'],
              direct_fail=data['direct_fail'], records_before=rec_before, records_after=after,
              idx_range=[start_idx, nxt - 1], added=added, dup_in_txn=dup_txn,
              downloaded_registered=dl_added, downloaded_bytes_new=total_dl,
              invocable_before=inv_before, invocable_after=inv_after,
              downloads={k: v for k, v in downloads.items()},
              top30=[e['full_name'] for _, e, _ in dl_candidates],
              passing=[dict(name=e['full_name'], stars=e['stars'], pushed_at=e['pushed_at'],
                            license=e['license'], category=x['category']) for _, e, x in passing],
              backup=str(backup), disk_free=shutil.disk_usage(ROOT).free)
json.dump(result, open(MANIFEST_OUT, 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in result.items() if k not in ('downloads', 'passing')},
                 indent=1, default=str))
