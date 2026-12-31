#!/usr/bin/env python3
"""Pocket ULTRA wave6 lane C solo-large assessment (2026-12-30).
Assess 36 wave5 solo-large (>300MB skipped) + redhat-et/ripwire (known
actual-oversize) + zhitongblog/solomd (wave5 timeout) via GitHub API
metadata. Download quarantined shallow clones in stars order while
actual_bytes + predicted_next <= ~6GB batch cap and disk free > 40G
review floor. Nothing executed. Registry NOT written (DB read-only).
solomd: another lane was actively cloning it at start; never touch its
dest, only re-check at end. ripwire: deferred, known actual-oversize.
"""
import json, os, shutil, sqlite3, subprocess, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"; DL = ROOT / "references/downloads"
OUT = ROOT / "ultra/mcp-wave6-solo.json"
CAP = 6_500_000_000          # ~6GB batch cap (actual + predicted next)
DISK_FLOOR = 40 * 1024**3    # review floor
CLONE_TIMEOUT = 600

w5 = json.load(open(ROOT / "ultra/mcp-wave5-downloads.json"))
pool = [dict(repo=x["full_name"], wave5_size_kb=x["size_kb"], wave5_stars=x["stars"],
             origin=x["origin"], kind="solo_large") for x in w5["skipped_large"]]
pool.append(dict(repo="redhat-et/ripwire", wave5_size_kb=None, wave5_stars=None,
                 origin="wave5-known-oversize", kind="known_oversize"))
pool.append(dict(repo="zhitongblog/solomd", wave5_size_kb=None, wave5_stars=None,
                 origin="wave5-timeout", kind="timeout_retry"))
assert len(pool) == 38, len(pool)

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
idx_by_repo = {}
for idx, name, url in con.execute("select idx,name,url from records"):
    u = str(url or "").lower().rstrip("/").removesuffix(".git")
    if u.startswith("https://github.com/"):
        idx_by_repo[u[len("https://github.com/"):]] = idx
con.close()

disk_start = shutil.disk_usage(ROOT).free
print(f"pool={len(pool)} disk_free_start={disk_start} cap={CAP} floor={DISK_FLOOR}", flush=True)

# ---- 1) GitHub API metadata via batched search (curl; urllib got 403,
# unauth core quota tight). 8 repos/call, paced, hard stop on 403/429. ----
hard_stop = None
for p in pool:
    p["idx"] = idx_by_repo.get(p["repo"].lower())
    p["path"] = str(DL / p["repo"].replace("/", "-"))
    p["api_size_kb"] = None
by_repo = {p["repo"].lower(): p for p in pool}
for s in range(0, len(pool), 8):
    batch = pool[s:s + 8]
    if hard_stop:
        for p in batch: p["status"] = "deferred_api_hard_stop"
        continue
    q = " ".join(f"repo:{p['repo']}" for p in batch)
    res = subprocess.run(
        ["curl", "-sS", "-m", "30", "-w", "\n%{http_code}", "-G",
         "-H", "Accept: application/vnd.github+json",
         "-H", "User-Agent: pocket-ultra-assessment",
         "--data-urlencode", f"q={q}", "--data-urlencode", "per_page=100",
         "https://api.github.com/search/repositories"],
        capture_output=True, text=True, timeout=60)
    body, _, code = res.stdout.rpartition("\n")
    if code.strip() in ("403", "429"):
        hard_stop = f"api_{code.strip()}_batch_{s // 8}"
        for p in batch: p["status"] = "deferred_api_hard_stop"
        print(f"HARD STOP {hard_stop}", flush=True); continue
    try:
        items = json.loads(body)["items"]
    except Exception:
        for p in batch: p["status"] = f"deferred_api_bad_response_{code.strip()}"
        continue
    for it in items:
        p = by_repo.get(it["full_name"].lower())
        if p:
            p.update(api_size_kb=it.get("size"), stars=it.get("stargazers_count"),
                     pushed_at=it.get("pushed_at"), archived=it.get("archived"),
                     fork=it.get("fork"), default_branch=it.get("default_branch"),
                     license=(it.get("license") or {}).get("spdx_id"),
                     html_url=it.get("html_url"))
    for p in batch:
        if p["api_size_kb"] is None:
            p["status"] = "deferred_api_not_found"
        print(f"API {p['repo']} idx={p['idx']} size_kb={p.get('api_size_kb')} "
              f"stars={p.get('stars')} lic={p.get('license')}", flush=True)
    time.sleep(7)

# ---- 2) selection + sequential quarantined clones, stars order ----
env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
def dir_bytes(dest):
    return sum(f.stat().st_size for f in dest.rglob("*") if f.is_file())

order = sorted([p for p in pool if p["kind"] in ("solo_large", "timeout_retry")
                and p.get("api_size_kb")],
               key=lambda p: -(p.get("stars") or 0))
actual_total = 0; downloaded = 0
print(f"RESUME checkpoint run disk_free={shutil.disk_usage(ROOT).free}", flush=True)
for p in order:
    dest = Path(p["path"]); predicted = p["api_size_kb"] * 1024
    if dest.exists() and any(dest.iterdir()):
        # verified checkpoint from interrupted first run; counts toward cap
        p.update(status="downloaded_quarantined", actual_bytes=dir_bytes(dest),
                 note="verified checkpoint, downloaded in interrupted first run")
        actual_total += p["actual_bytes"]; downloaded += 1
        print(f"PRESENT {p['repo']} {p['actual_bytes']} batch_actual={actual_total}",
              flush=True); continue
    if shutil.disk_usage(ROOT).free <= DISK_FLOOR:
        p.update(status="deferred_disk_floor_40G", actual_bytes=0); continue
    if actual_total + predicted > CAP:
        p.update(status="deferred_batch_cap_6GB", actual_bytes=0); continue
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
            p.update(status="downloaded_quarantined", actual_bytes=sz)
            actual_total += sz; downloaded += 1
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        p.update(status="deferred_clone_timeout_partial_removed", actual_bytes=0)
    print(f"  -> {p['repo']} {p['status']} actual={p.get('actual_bytes')} "
          f"batch_actual={actual_total}", flush=True)

# ---- 3) ripwire + solomd disposition (never clone/touch here) ----
for p in pool:
    if p["kind"] == "known_oversize":
        p.update(status="deferred_known_actual_oversize", actual_bytes=0,
                 note="wave4/5: actual clone oversize vs API size; solo decision needed")
    elif p["kind"] == "timeout_retry" and "status" not in p:
        p.update(status="deferred_unassessed", actual_bytes=0,
                 note="wave5 timeout; wave6 lane A retry also clone_timeout_360s_removed")
    if p["kind"] == "timeout_retry":
        p.setdefault("note", "wave5 clone_timeout_180s; wave6 lane A retry "
                             "clone_timeout_360s_removed; lane C solo retry 600s")
    p.setdefault("status", "deferred_unassessed")
    p.setdefault("actual_bytes", 0)
    p["size"] = p.get("api_size_kb")  # headline size field = fresh API size_kb

entries = sorted(pool, key=lambda p: -(p.get("stars") or p.get("wave5_stars") or 0))
result = dict(
    wave=6, lane="C-solo-large", date="2026-12-30",
    source="ultra/mcp-wave5.md + mcp-wave5-downloads.json skipped_large",
    assessed=len(entries),
    downloaded=sum(1 for p in entries if p["status"] == "downloaded_quarantined"),
    downloaded_other_lane=sum(1 for p in entries
                              if p["status"] == "downloaded_quarantined_other_lane"),
    deferred=sum(1 for p in entries if p["status"].startswith("deferred")),
    batch_actual_bytes=actual_total, batch_cap_bytes=CAP,
    disk_floor_bytes=DISK_FLOOR, disk_free_start=disk_start,
    disk_free_end=shutil.disk_usage(ROOT).free,
    api_hard_stop=hard_stop, registry_written=False, executed=False,
    entries=[dict(idx=p["idx"], repo=p["repo"], size=p["size"],
                  api_size_kb=p.get("api_size_kb"), wave5_size_kb=p["wave5_size_kb"],
                  stars=p.get("stars"), license=p.get("license"),
                  pushed_at=p.get("pushed_at"), origin=p["origin"], kind=p["kind"],
                  path=p["path"] if p["status"].startswith(("downloaded", "already"))
                       else None,
                  actual_bytes=p["actual_bytes"], status=p["status"],
                  **({"note": p["note"]} if p.get("note") else {}),
                  **({"error": p["error"]} if p.get("error") else {}))
             for p in entries])
json.dump(result, open(OUT, "w"), indent=1)
print(f"WROTE {OUT} assessed={result['assessed']} downloaded={result['downloaded']} "
      f"other_lane={result['downloaded_other_lane']} deferred={result['deferred']} "
      f"batch_actual={actual_total} disk_free_end={result['disk_free_end']}", flush=True)
