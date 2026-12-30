#!/usr/bin/env python3
"""HF wave2: remaining 683 from scout cache. Code/config only, NO weights.
HF kinds: tree API, file-by-file allowlist, no LFS, <=3MB/file, <=40MB/repo.
Paper impl: git clone --depth 1 LFS-skip, <=150MB post, weight files stripped+recorded.
Paper: metadata only. Nothing executed. Checkpoint manifest after each batch.
429 from a provider = hard stop that provider (remaining -> metadata/blocked)."""
import json, os, re, shutil, subprocess, sys, threading, time, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
ULTRA = ROOT / "ultra"; QUAR = ROOT / "references/downloads"
UA = {"User-Agent": "pocket-to-infinity-discovery/1.0"}
OUT = ULTRA / "hf-wave2-manifest.json"
WEIGHT_EXT = (".safetensors",".bin",".pt",".pth",".onnx",".gguf",".ckpt",".h5",".msgpack",
              ".parquet",".arrow",".zip",".tar",".gz",".mp4",".wav",".flac",".jpg",".jpeg",".png")
STRIP_EXT = (".safetensors",".bin",".pt",".pth",".onnx",".gguf",".ckpt",".h5",".msgpack",".parquet",".arrow")
CODE_EXT = (".py",".md",".json",".yaml",".yml",".toml",".txt",".cfg",".ini",".sh",".js",".ts",
            ".tsx",".jsx",".html",".css",".jinja",".jinja2",".template",".xml",".gitattributes",".gitignore")
lock = threading.Lock(); state = {"hf_429": False, "dl_bytes": 0, "done": 0}
TOTAL_CAP = 9_000_000_000

def slug(s): return re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-")[:90]
def dir_size(p):
    s = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try: s += os.path.getsize(os.path.join(dp, f))
            except OSError: pass
    return s
def disk_free(): return shutil.disk_usage(ROOT).free

def license_flag(lic):
    l = str(lic or "unknown").lower()
    flags = []
    if any(x in l for x in ("gpl", "agpl", "lgpl")): flags.append("copyleft-study-only")
    if "cc-by-nc" in l or "noncommercial" in l or "-nc" in l: flags.append("non-commercial-study-only")
    if "cc-by-sa" in l: flags.append("sharealike-study-only")
    if "openrail" in l or "rail" in l: flags.append("use-restricted-rail-study-only")
    if l in ("other",) or "apple-amlr" in l: flags.append("custom-license-vet-study-only")
    if "unknown" in l: flags.append("license-unknown-vet-before-use")
    return flags

def tree_files(c, max_pages=10):
    plural = {"model":"models","dataset":"datasets","space":"spaces"}[c["kind_suggested"]]
    url = f"https://huggingface.co/api/{plural}/{c['name']}/tree/main?recursive=true"
    files = []; truncated = False
    for i in range(max_pages):
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            files += json.load(r); link = r.headers.get("Link") or ""
        m = re.search(r'<([^>]+)>;\s*rel="next"', link)
        if not m: break
        if i == max_pages - 1: truncated = True
        url = m.group(1)
    return files, truncated

def hf_item(c):
    k = c["kind_suggested"]; dest_name = f"hf-{k}-" + slug(c["name"]); dest = QUAR / dest_name
    rel = f"references/downloads/{dest_name}"
    cmd = (f"huggingface-cli download {c['name']}" if k == "model" else
           f"huggingface-cli download --repo-type {k} {c['name']}")
    c["weights_command"] = cmd
    if state["hf_429"]:
        c["blocker"] = f"HF API 429 hard-stop; metadata only; weights/data size unmeasured; fetch: {cmd}"; return c
    try:
        files, truncated = tree_files(c)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            state["hf_429"] = True
            c["blocker"] = f"HF API 429 hard-stop; metadata only; fetch: {cmd}"; return c
        c["blocker"] = f"HF tree HTTP {e.code}; metadata only; fetch: {cmd}"; return c
    except Exception as e:
        c["blocker"] = f"HF tree failed: {e}; metadata only; fetch: {cmd}"; return c
    weights = code = 0; nfiles = 0
    for f in files:
        if f.get("type") != "file": continue
        nfiles += 1; size = f.get("size") or 0
        if f.get("lfs") or f["path"].lower().endswith(WEIGHT_EXT): weights += size
        else: code += size
    c["weights_data_bytes"] = weights; c["tree_files"] = nfiles; c["tree_truncated"] = truncated
    wgb = round(weights / 1e9, 3)
    over = " [weights >10GB: explicit owner decision, excluded]" if weights > 10_000_000_000 else ""
    if dest.exists() and (dest / "POCKET-QUARANTINE-NOTE.txt").exists():
        c["downloaded_path"] = rel; c["size_bytes"] = dir_size(dest)
        c["blocker"] = f"code/config only quarantined (already present); weights/data NOT downloaded: {wgb}GB — fetch: {cmd}{over}"
        return c
    if disk_free() < 45_000_000_000 or state["dl_bytes"] > TOTAL_CAP:
        c["blocker"] = f"disk/total cap guard; metadata only; weights/data {wgb}GB — fetch: {cmd}{over}"; return c
    dest.mkdir(parents=True, exist_ok=True); got = nf = skipped = 0
    try:
        for f in files:
            if f.get("type") != "file" or f.get("lfs"): skipped += 1; continue
            path = f["path"]; size = f.get("size") or 0; base = os.path.basename(path).lower()
            if not (path.lower().endswith(CODE_EXT) or base in ("license","dockerfile","makefile","requirements","notice") or "." not in base):
                skipped += 1; continue
            if size > 3_000_000 or got + size > 40_000_000 or nf >= 600: skipped += 1; continue
            if ".." in path.split("/"): continue
            raw = f"{c['url']}/resolve/main/" + urllib.parse.quote(path)
            req = urllib.request.Request(raw, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as resp: blob = resp.read(3_000_001)
            if len(blob) > 3_000_000: skipped += 1; continue
            outp = dest / path; outp.parent.mkdir(parents=True, exist_ok=True)
            outp.write_bytes(blob); got += len(blob); nf += 1
    except urllib.error.HTTPError as e:
        if e.code == 429: state["hf_429"] = True
        shutil.rmtree(dest, ignore_errors=True)
        c["blocker"] = f"HF download HTTP {e.code}; metadata only; weights/data {wgb}GB — fetch: {cmd}{over}"; return c
    except Exception as e:
        shutil.rmtree(dest, ignore_errors=True)
        c["blocker"] = f"HF code download failed: {e}; weights/data {wgb}GB — fetch: {cmd}{over}"; return c
    if nf == 0:
        shutil.rmtree(dest, ignore_errors=True)
        c["blocker"] = f"no code/config files in tree; nothing downloaded; weights/data {wgb}GB — fetch: {cmd}{over}"; return c
    (dest / "POCKET-QUARANTINE-NOTE.txt").write_text(
        f"Source: {c['url']}\nCode/config only ({nf} files, {got} bytes, {skipped} skipped). "
        f"Weights/data/LFS NOT downloaded ({weights} bytes). Fetch: {cmd}\nNothing executed. Vet before activation.\n")
    sz = dir_size(dest); c["downloaded_path"] = rel; c["size_bytes"] = sz; c["code_files"] = nf
    with lock: state["dl_bytes"] += sz
    c["blocker"] = (f"code/config only quarantined, not executed; weights/data NOT downloaded: {wgb}GB — fetch: {cmd}{over}"
                    + ("; tree truncated at 10 pages, weights size is lower bound" if truncated else ""))
    return c

def paper_item(c):
    gh = c.get("_github") or ""
    m = re.search(r"github\.com/([^/]+/[^/#?]+)", gh)
    if not m:
        c["blocker"] = "paper implementation without parseable GitHub repo; metadata only"; return c
    repo = m.group(1).removesuffix(".git"); dest_name = "paper-" + slug(repo); dest = QUAR / dest_name
    rel = f"references/downloads/{dest_name}"; c["weights_command"] = f"git clone --depth 1 https://github.com/{repo}.git"
    if dest.exists():
        c["downloaded_path"] = rel; c["size_bytes"] = dir_size(dest)
        c["blocker"] = f"paper implementation quarantined (already present), not executed; arXiv:{c.get('_arxiv')}"; return c
    if disk_free() < 45_000_000_000 or state["dl_bytes"] > TOTAL_CAP:
        c["blocker"] = f"disk/total cap guard; metadata only; clone: {c['weights_command']}"; return c
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git","clone","--depth","1","--quiet",f"https://github.com/{repo}.git",str(dest)],
                           env=env, timeout=180, capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True); c["blocker"] = f"git clone timed out 180s; removed; clone: {c['weights_command']}"; return c
    if r.returncode != 0:
        shutil.rmtree(dest, ignore_errors=True)
        c["blocker"] = f"git clone failed rc={r.returncode}: {(r.stderr or '')[:180]}; clone: {c['weights_command']}"; return c
    if dir_size(dest) > 150_000_000:
        sz = dir_size(dest); shutil.rmtree(dest, ignore_errors=True)
        c["blocker"] = f"clone {round(sz/1e6)}MB exceeds 150MB cap; removed; clone: {c['weights_command']}"; return c
    # strip weight/data blobs (code/config only), record bytes
    stripped = 0; nstrip = 0
    for dp, dns, fs in os.walk(dest):
        if ".git" in dp.split(os.sep): continue
        for f in fs:
            if f.lower().endswith(STRIP_EXT):
                p = os.path.join(dp, f)
                try: stripped += os.path.getsize(p); os.remove(p); nstrip += 1
                except OSError: pass
    c["weights_data_bytes"] = stripped; c["stripped_weight_files"] = nstrip
    (dest / "POCKET-QUARANTINE-NOTE.txt").write_text(
        f"Source: https://github.com/{repo} arXiv:{c.get('_arxiv')}\nShallow clone, LFS skipped, "
        f"{nstrip} weight/data files stripped ({stripped} bytes). Nothing executed. Vet before activation.\n")
    sz = dir_size(dest); c["downloaded_path"] = rel; c["size_bytes"] = sz
    with lock: state["dl_bytes"] += sz
    c["blocker"] = (f"paper implementation quarantined, not executed; arXiv:{c.get('_arxiv')}; "
                    f"LFS skipped, {nstrip} weight files stripped ({round(stripped/1e6,2)}MB)")
    return c

def main():
    scout = json.load(open(ULTRA / "tmp/discovery-hf-pwc-scout.json"))
    man = json.load(open(ULTRA / "discovery-hf-pwc-manifest.json"))
    mk = {(x["name"].lower(), x["url"].lower()) for x in man}
    rem = [dict(x) for x in scout["new"] if (x["name"].lower(), str(x.get("url","")).lower()) not in mk]
    assert len(rem) == 683, len(rem)
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    # resume: merge prior checkpoint results by url
    prior = {}
    if OUT.exists():
        for x in json.load(open(OUT)): prior[x["url"].lower()] = x
    todo = []
    for c in rem:
        p = prior.get(c["url"].lower())
        if p and (p.get("downloaded_path") or p.get("blocker")) and not limit:
            c.update({k: p.get(k) for k in ("downloaded_path","size_bytes","blocker","weights_data_bytes",
                      "weights_command","tree_files","tree_truncated","code_files","stripped_weight_files")})
        else: todo.append(c)
    if limit: todo = todo[:limit]
    print(f"remaining={len(rem)} todo={len(todo)} disk_free_gb={disk_free()/1e9:.1f}", flush=True)
    hf = [c for c in todo if c["kind_suggested"] in ("model","dataset","space")]
    pp = [c for c in todo if c["kind_suggested"] == "paper_implementation"]
    for c in todo:
        if c["kind_suggested"] == "paper":
            c["blocker"] = "no linked code repo; paper only (metadata)"
    def run(items, fn, workers, label):
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(fn, c): c for c in items}
            for fut in as_completed(futs):
                c = futs[fut]
                try: fut.result()
                except Exception as e: c["blocker"] = f"unexpected: {e}"
                with lock:
                    state["done"] += 1
                    if state["done"] % 25 == 0:
                        print(f"{label} done={state['done']} dl_gb={state['dl_bytes']/1e9:.2f} "
                              f"disk_free_gb={disk_free()/1e9:.1f} hf429={state['hf_429']}", flush=True)
                        save(rem)
    run(hf, hf_item, 10, "hf")
    save(rem)
    run(pp, paper_item, 6, "paper")
    for c in rem: c["license_flags"] = license_flag(c.get("license"))
    save(rem)
    dl = [c for c in rem if c.get("downloaded_path")]
    print(json.dumps({"downloaded": len(dl), "dl_gb": round(sum(c.get("size_bytes") or 0 for c in dl)/1e9,3),
                      "hf_429": state["hf_429"], "disk_free_gb": round(disk_free()/1e9,1)}), flush=True)

def save(rem):
    fields = ["name","url","kind_suggested","category","description","popularity","license","license_flags",
              "downloaded_path","size_bytes","blocker","weights_data_bytes","weights_command",
              "tree_files","tree_truncated","code_files","stripped_weight_files","_arxiv","_github","_score"]
    tmp = OUT.with_suffix(".tmp.json")
    tmp.write_text(json.dumps([{f: c.get(f) for f in fields} for c in rem], indent=1))
    tmp.replace(OUT)

if __name__ == "__main__": main()
