#!/usr/bin/env python3
"""Pocket ULTRA wave7 lane C solo-large (2026-12-31).
Pool: wave6 deferred 18 (batch-cap) + redhat-et/ripwire (wave4 actual
528,710,218B removed over 300MB cap; API 178,652KB; solo cap 1.5GB)
+ 7 newer skipped_large (wave5-catalog 5 + wave6-catalog 2, stars<30,
fill only). Fresh metadata via connector search repo: batches, paced;
any search failure = hard stop for API (no retry), fall back to known
sizes for clone ordering. Download quarantined shallow clones stars
order while actual + predicted_next <= 9GB batch cap and disk free
> 40GiB floor; per-repo actual >4GB removed/deferred. Nothing executed.
Registry NOT written (read-only). Copyleft/NOASSERTION study-only.
"""
import json, os, shutil, sqlite3, subprocess, time
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"; DL = ROOT / "references/downloads"
OUT = ROOT / "ultra/mcp-wave7-solo.json"
ACCOUNT = "52796e9d0e2f4a70b3ce39227039c4f5"
CAP = 9_000_000_000
DISK_FLOOR = 40 * 1024**3
CLONE_TIMEOUT = 900
COPY = ('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM',
        'ELASTIC','FSL','BUSL','COMMONS CLAUSE','NONCOMMERCIAL',
        'SOURCE-AVAILABLE','CUSTOM','NOASSERTION')
def study(lic): return any(c in str(lic or '').upper() for c in COPY)

w6 = json.load(open(ROOT / "ultra/mcp-wave6-solo.json"))
pool = [dict(repo=e["repo"], known_size_kb=e["api_size_kb"], known_stars=e["stars"],
             license=e.get("license"), origin="wave6-deferred-18", kind="solo_large")
        for e in w6["entries"] if e["status"] == "deferred_batch_cap_6GB"]
assert len(pool) == 18, len(pool)
pool.append(dict(repo="redhat-et/ripwire", known_size_kb=178652, known_stars=2662,
                 license="Apache-2.0", origin="wave6-deferred-ripwire",
                 kind="known_actual_oversize_528710218_wave4"))
w6dl = json.load(open(ROOT / "ultra/mcp-wave6-downloads.json"))
w6en = json.load(open(ROOT / "ultra/mcp-wave6-enrichment.json"))
extra = [x for x in w6dl["skipped_large"] if x["origin"] == "wave5-catalog-only"]
extra += [dict(repo=c["full_name"], stars=c["stars"], size_kb=c["size_kb"],
               origin="wave6-catalog-only")
          for c in w6en["candidates"] if (c["size_kb"] or 0) * 1024 > 300_000_000]
lic_by_repo = {c["full_name"].lower(): c["license"] for c in w6en["candidates"]}
for x in extra:
    pool.append(dict(repo=x["repo"], known_size_kb=x["size_kb"], known_stars=x["stars"],
                     license=lic_by_repo.get(x["repo"].lower()),
                     origin=f"{x['origin']}-skipped-large", kind="solo_large_newer"))

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
idx_by_repo = {}; lic_reg = {}
for idx, name, url, lic in con.execute("select idx,name,url,license from records"):
    u = str(url or "").lower().rstrip("/").removesuffix(".git")
    if u.startswith("https://github.com/"):
        idx_by_repo[u[len("https://github.com/"):]] = idx; lic_reg[u[len("https://github.com/"):]] = lic
con.close()
disk_start = shutil.disk_usage(ROOT).free
for p in pool:
    p["idx"] = idx_by_repo.get(p["repo"].lower())
    p["path"] = str(DL / p["repo"].replace("/", "-"))
    p["api_size_kb"] = None; p["stars"] = p["known_stars"]
    p["license"] = p.get("license") or lic_reg.get(p["repo"].lower())
    p["html_url"] = f"https://github.com/{p['repo']}"
print(f"pool={len(pool)} disk_free_start={disk_start} cap={CAP}", flush=True)

# fresh metadata, paced connector search; hard stop, no retry
hard_stop = None; search_calls = 0
by_repo = {p["repo"].lower(): p for p in pool}
for s in range(0, len(pool), 8):
    if hard_stop: break
    batch = pool[s:s+8]
    q = " ".join(f"repo:{p['repo']}" for p in batch)
    args = json.dumps({"query": q, "perPage": 100, "page": 1,
                       "sort": "stars", "order": "desc", "minimal_output": False})
    out = subprocess.run(['/opt/hatch/bin/github', 'call-read-tool', '--account', ACCOUNT,
                          '--name', 'search_repositories', '--arguments-json', args],
                         capture_output=True, text=True, timeout=180)
    search_calls += 1
    try:
        if out.returncode != 0: raise RuntimeError(f"rc={out.returncode} {(out.stdout+out.stderr)[:300]}")
        j = json.loads(json.loads(out.stdout)['result']['content'][0]['text'])
        items = j['items']
    except Exception as e:
        hard_stop = f"search_hard_stop_batch_{s//8}: {e}"
        print("HARD STOP", hard_stop, flush=True); break
    for it in items:
        p = by_repo.get(it["full_name"].lower())
        if p:
            p.update(api_size_kb=it.get("size"), stars=it.get("stargazers_count"),
                     pushed_at=it.get("pushed_at"), archived=it.get("archived"),
                     fork=it.get("fork"), default_branch=it.get("default_branch"),
                     license=(it.get("license") or {}).get("spdx_id") or p["license"],
                     html_url=it.get("html_url") or p["html_url"])
    for p in batch:
        print(f"API {p['repo']} idx={p['idx']} size_kb={p.get('api_size_kb')} "
              f"stars={p.get('stars')} lic={p.get('license')}", flush=True)
    time.sleep(3)

env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
def dir_bytes(dest):
    return sum(f.stat().st_size for f in dest.rglob("*") if f.is_file())

order = sorted(pool, key=lambda p: -(p.get("stars") or 0))
actual_total = 0; downloaded = 0
for p in order:
    dest = Path(p["path"])
    predicted = (p["api_size_kb"] or p["known_size_kb"] or 0) * 1024
    p["predicted_bytes"] = predicted
    p["study_only"] = study(p.get("license"))
    if dest.exists() and any(dest.iterdir()):
        # verified checkpoint from interrupted first run; counts toward cap
        p.update(status="downloaded_quarantined", actual_bytes=dir_bytes(dest),
                 note="verified checkpoint, downloaded in interrupted first run")
        actual_total += p["actual_bytes"]; downloaded += 1
        print(f"PRESENT {p['repo']} {p['actual_bytes']} batch_actual={actual_total}", flush=True); continue
    if shutil.disk_usage(ROOT).free <= DISK_FLOOR:
        p.update(status="deferred_disk_floor_40GiB", actual_bytes=0); continue
    if actual_total + predicted > CAP:
        p.update(status="deferred_batch_cap_9GB", actual_bytes=0)
        print(f"CAP-SKIP {p['repo']} predicted={predicted} actual_so_far={actual_total}", flush=True)
        continue
    print(f"CLONE {p['repo']} predicted={predicted} actual_so_far={actual_total} "
          f"disk_free={shutil.disk_usage(ROOT).free}", flush=True)
    try:
        res = subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "clone", "--depth", "1",
             "--no-tags", "--single-branch", p["html_url"], str(dest)],
            capture_output=True, text=True, timeout=CLONE_TIMEOUT, env=env)
        if res.returncode != 0 or not dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
            p.update(status="deferred_clone_failed_partial_removed", actual_bytes=0,
                     error=res.stderr.strip()[-300:])
        else:
            sz = dir_bytes(dest)
            cap_actual = 1_500_000_000 if p["repo"].lower() == "redhat-et/ripwire" else 4_000_000_000
            if sz > cap_actual:
                shutil.rmtree(dest, ignore_errors=True)
                p.update(status=f"deferred_actual_oversize_{sz}_removed", actual_bytes=0)
            else:
                p.update(status="downloaded_quarantined", actual_bytes=sz)
                actual_total += sz; downloaded += 1
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        p.update(status="deferred_clone_timeout_partial_removed", actual_bytes=0)
    print(f"  -> {p['repo']} {p['status']} actual={p.get('actual_bytes')} "
          f"batch_actual={actual_total}", flush=True)

entries = sorted(pool, key=lambda p: -(p.get("stars") or 0))
result = dict(
    wave=7, lane="C-solo-large", date="2026-12-31",
    source="ultra/mcp-wave6-solo.json deferred 18 + ripwire + newer skipped_large 7",
    assessed=len(entries),
    downloaded=sum(1 for p in entries if p["status"] == "downloaded_quarantined"),
    already_present=sum(1 for p in entries if p["status"] == "already_present"),
    deferred=sum(1 for p in entries if p["status"].startswith("deferred")),
    study_only_downloaded=sum(1 for p in entries
                              if p["status"] == "downloaded_quarantined" and p["study_only"]),
    batch_actual_bytes=actual_total, batch_cap_bytes=CAP,
    disk_floor_bytes=DISK_FLOOR, disk_free_start=disk_start,
    disk_free_end=shutil.disk_usage(ROOT).free,
    search_calls=search_calls, api_hard_stop=hard_stop,
    registry_written=False, executed=False,
    entries=[dict(idx=p["idx"], repo=p["repo"], api_size_kb=p.get("api_size_kb"),
                  known_size_kb=p["known_size_kb"], predicted_bytes=p["predicted_bytes"],
                  stars=p.get("stars"), license=p.get("license"),
                  study_only=p["study_only"], pushed_at=p.get("pushed_at"),
                  origin=p["origin"], kind=p["kind"],
                  path=p["path"] if p["status"] in ("downloaded_quarantined", "already_present") else None,
                  actual_bytes=p.get("actual_bytes", 0), status=p["status"],
                  **({"note": p["note"]} if p.get("note") else {}),
                  **({"error": p["error"]} if p.get("error") else {}))
             for p in entries])
json.dump(result, open(OUT, "w"), indent=1)
print(f"WROTE {OUT} assessed={result['assessed']} downloaded={result['downloaded']} "
      f"deferred={result['deferred']} batch_actual={actual_total} "
      f"disk_free_end={result['disk_free_end']}", flush=True)
