#!/usr/bin/env python3
"""Pocket ULTRA MCP wave8 lane A downloads (2026-12-31).

Next batch from pool 1,679 (wave6 remaining) + wave6 406 catalog-only,
stars order (older pool first; all older eligible stars >> wave6 max 14,
zeus-options-terminal 857 retry at head). Excludes anything already
downloaded_quarantined/already_present in registry (incl. wave6 solo 19)
and solo-large >300MB (lane C). Disk guardrail: stop/review below
40GiB free. Nothing executed (shallow clone, hooks disabled, LFS skipped).
Copyleft/source-available/NOASSERTION = study_only. NO registry writes.
evilginx2 never.
"""
import concurrent.futures, json, os, re, shutil, sqlite3, subprocess
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"; DL = ROOT / "references/downloads"
OUT = ROOT / "ultra/mcp-wave8-downloads.json"
MAX_REPO = 300_000_000; MAX_TOTAL_DL = 2_500_000_000
DISK_FLOOR = 40 * 1024**3
TARGET_OK = 43; MAX_ATTEMPTS = 56
COPY = ('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM',
        'ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL',
        'SOURCE-AVAILABLE','CUSTOM','NOASSERTION')
def study(lic): return any(c in str(lic or '').upper() for c in COPY)
def repo_of(u):
    m = re.match(r'https?://github\.com/([^/]+)/([^/#?]+)', str(u or ''))
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None

disk_start = shutil.disk_usage(ROOT).free
con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
rec_at_read = con.execute("select count(*),max(idx) from records").fetchone()
reg = {}
for idx, name, url, lic in con.execute("select idx,name,url,license from records"):
    r = repo_of(url)
    if r: reg[r] = (idx, lic)
    if name and '/' in name: reg.setdefault(name.lower(), (idx, lic))
dl_status = {r[0]: r[1] for r in con.execute("select idx,download_status from invoke_registry")}
con.close()
already_dl = {r for r,(idx,_) in reg.items()
              if str(dl_status.get(idx,'')).startswith(('downloaded','already'))}

# rebuild older pool exactly as wave6, minus all successes through wave6
A = json.load(open(ROOT/'ultra/mcp-wave4-laneA.json'))
B = json.load(open(ROOT/'ultra/mcp-wave4-laneB.json'))
w3 = json.load(open(ROOT/'ultra/mcp-enrichment-wave3-manifest.json'))
w3e = json.load(open(ROOT/'ultra/mcp-enrichment-wave3-enriched.json'))['enriched']
w5dl = json.load(open(ROOT/'ultra/mcp-wave5-downloads.json'))
w5en = json.load(open(ROOT/'ultra/mcp-wave5-enrichment.json'))
w6dl = json.load(open(ROOT/'ultra/mcp-wave6-downloads.json'))
w6en = json.load(open(ROOT/'ultra/mcp-wave6-enrichment.json'))
w6solo = json.load(open(ROOT/'ultra/mcp-wave6-solo.json'))
w7dl = json.load(open(ROOT/'ultra/mcp-wave7-downloads.json'))
w7en = json.load(open(ROOT/'ultra/mcp-wave7-enrichment.json'))
w7solo = json.load(open(ROOT/'ultra/mcp-wave7-solo.json'))
done = {k.lower() for k, v in w3['downloads'].items() if v[0]} | \
       {k.lower() for k, v in A['downloads'].items() if v[0]} | \
       {k.lower() for k, v in w5dl['downloads'].items() if v[0]} | \
       {d['repo'].lower() for d in w6dl['downloads'] if d.get('path')} | \
       {e['repo'].lower() for e in w6solo['entries'] if e['status']=='downloaded_quarantined'} | \
       {d['repo'].lower() for d in w7dl['downloads'] if d.get('path')} | \
       {e['repo'].lower() for e in w7solo['entries'] if e['status']=='downloaded_quarantined'}
pool = []
for p in w3['passing']:
    if p['name'].lower() not in done:
        e = w3e.get(p['name'].lower(), {})
        pool.append(dict(full_name=p['name'], stars=p['stars'], size_kb=e.get('size_kb'),
                         html_url=e.get('html_url') or f"https://github.com/{p['name']}",
                         origin='wave3-remaining', license=e.get('license')))
for c in A['candidates']:
    pool.append(dict(full_name=c['full_name'], stars=c['stars'], size_kb=c.get('size_kb'),
                     html_url=c['html_url'], origin='wave4-laneA', license=c.get('license')))
for sec in ('anomalies', 'no_license'):
    for x in B[sec]:
        if x['verdict'] == 'register':
            pool.append(dict(full_name=x['full_name'], stars=x['stars'], size_kb=x.get('size_kb'),
                             html_url=x['html_url'], origin=f'wave4-laneB-{sec}',
                             license=x.get('license')))
seen = {}
for p in pool:
    k = p['full_name'].lower()
    if 'evilginx2' in k or k in done: continue
    if k not in seen or p['stars'] > seen[k]['stars']: seen[k] = p
older = sorted(seen.values(), key=lambda p: -p['stars'])
older_names = {p['full_name'].lower() for p in older}
def cat(cands, origin):
    return [dict(full_name=c['full_name'], stars=c['stars'], size_kb=c.get('size_kb'),
                 html_url=c['html_url'], origin=origin, license=c.get('license'))
            for c in sorted(cands, key=lambda c: -c['stars'])
            if 'evilginx2' not in c['full_name'].lower()
            and c['full_name'].lower() not in older_names
            and c['full_name'].lower() not in done]
wave5_cat = cat(w5en['candidates'], 'wave5-catalog-only')
wave5_names = {p['full_name'].lower() for p in wave5_cat}
wave6_cat = [p for p in cat(w6en['candidates'], 'wave6-catalog-only')
             if p['full_name'].lower() not in wave5_names]
wave6_names = {p['full_name'].lower() for p in wave6_cat}
wave7_cat = [p for p in cat(w7en['candidates'], 'wave7-catalog-only')
             if p['full_name'].lower() not in wave5_names and p['full_name'].lower() not in wave6_names]
queue_all = older + wave5_cat + wave6_cat + wave7_cat
queue = [p for p in queue_all if p['full_name'].lower() not in already_dl]
known_oversize = {'leularia/aria-icons','servosity/msp-skills','genomoncology/biomcp'}  # lane C solo retry wave8
skipped_large = [dict(repo=p['full_name'], stars=p['stars'], size_kb=p['size_kb'],
                      origin=p['origin'], note='solo_large_over_300MB_skip')
                 for p in queue if (p['size_kb'] or 0) * 1024 > MAX_REPO]
eligible = [p for p in queue if (p['size_kb'] or 0) * 1024 <= MAX_REPO
            and p['full_name'].lower() not in known_oversize]
print(f"records={rec_at_read} older={len(older)} wave5cat={len(wave5_cat)} "
      f"wave6cat={len(wave6_cat)} queue={len(queue)} eligible={len(eligible)} "
      f"skipped_large={len(skipped_large)} disk_free={disk_start}", flush=True)
print("head:", [(p['full_name'], p['stars']) for p in eligible[:5]], flush=True)

env = dict(os.environ, GIT_LFS_SKIP_SMUDGE='1', GIT_TERMINAL_PROMPT='0')
def clone_one(p, timeout=180):
    name = p['full_name']; dest = DL / name.replace('/', '-')
    idx, reg_lic = reg.get(name.lower(), (None, None))
    lic = reg_lic or p.get('license')
    base = dict(idx=idx, repo=name, path=None, size=0, status=None,
                license=lic, study_only=study(lic), stars=p['stars'],
                origin=p['origin'], html_url=p['html_url'],
                size_kb_api=p.get('size_kb'),
                registry_download_status_before=dl_status.get(idx))
    if dest.exists() and any(dest.iterdir()):
        base.update(path=str(dest),
                    size=sum(f.stat().st_size for f in dest.rglob('*') if f.is_file()),
                    status='already_present')
        return base
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    try:
        res = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', 'clone',
                              '--depth', '1', '--no-tags', '--single-branch',
                              p['html_url'], str(dest)],
                             capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        base.update(status=f'clone_timeout_{timeout}s_removed'); return base
    if res.returncode != 0 or not dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
        base.update(status='clone_failed: ' + res.stderr.strip()[-200:]); return base
    sz = sum(f.stat().st_size for f in dest.rglob('*') if f.is_file())
    if sz > MAX_REPO:
        shutil.rmtree(dest, ignore_errors=True)
        base.update(status=f'oversize_{sz}_removed'); return base
    base.update(path=str(dest), size=sz, status='cloned_quarantined')
    return base

downloads = []; total_new = 0; attempts = successes = 0; stop_reason = None
def write_out(state):
    ok = [d for d in downloads if d['path']]
    json.dump(dict(
        wave=8, lane='A', date='2026-12-31', state=state,
        records_at_read=list(rec_at_read),
        pool_older=len(older), pool_wave5_catalog=len(wave5_cat),
        pool_wave6_catalog=len(wave6_cat), pool_wave7_catalog=len(wave7_cat), pool_total=len(queue),
        eligible=len(eligible), skipped_large=skipped_large,
        known_oversize_skipped=sorted(known_oversize),
        downloads=downloads, attempts=attempts, successes=successes,
        failures=sum(1 for d in downloads if not d['path']),
        study_only_successes=sum(1 for d in ok if d['study_only']),
        bytes_new=total_new, gb_new=round(total_new / 1e9, 3),
        bytes_on_disk_successes=sum(d['size'] for d in ok),
        cap_bytes=MAX_TOTAL_DL, disk_floor_bytes=DISK_FLOOR,
        disk_free_start=disk_start, disk_free_after=shutil.disk_usage(ROOT).free,
        stop_reason=stop_reason,
        remaining_pool_after=len(queue) - successes,
        registry_written=False,
        note='nothing executed; shallow quarantined clones, hooks disabled, LFS skipped; '
             'copyleft/source-available/NOASSERTION study_only=true; coordinator single-writer registers'),
        open(OUT, 'w'), indent=1)

i = 0
while not stop_reason and successes < TARGET_OK and attempts < MAX_ATTEMPTS and i < len(eligible):
    if shutil.disk_usage(ROOT).free < DISK_FLOOR:
        stop_reason = 'disk_floor_40GiB_review'; print(stop_reason, flush=True); break
    if total_new > MAX_TOTAL_DL:
        stop_reason = 'cap_2.5GB'; print(stop_reason, total_new, flush=True); break
    chunk = eligible[i:i+4]; i += len(chunk)
    chunk = chunk[:max(1, min(4, TARGET_OK - successes + 2))]
    attempts += len(chunk)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for d in ex.map(clone_one, chunk):
            downloads.append(d)
            if d['path']:
                successes += 1
                if d['status'] == 'cloned_quarantined': total_new += d['size']
            print(f"DL {d['repo']} {d['status']} {d['size']} successes={successes} "
                  f"total_new={total_new} study_only={d['study_only']}", flush=True)
    write_out('in_progress')
if successes >= TARGET_OK: stop_reason = stop_reason or 'target_reached'
write_out('complete')
print(f"DONE successes={successes} attempts={attempts} failures={attempts-successes} "
      f"bytes_new={total_new} gb={total_new/1e9:.3f} stop={stop_reason} "
      f"disk_free={shutil.disk_usage(ROOT).free} wrote={OUT}", flush=True)
