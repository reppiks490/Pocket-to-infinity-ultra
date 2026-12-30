#!/usr/bin/env python3
"""Pocket discovery broadening: PyPI / npm / crates.io top+trending scout.
Registry READ-ONLY. Downloads quarantined, unpacked safely, never executed/imported.
Sources (keyless public APIs):
 - PyPI: ecosyste.ms registry listing sorted by last-month downloads (PyPI search
   itself is bot-challenged; pypistats/ecosyste downloads are the popularity signal),
   classified into categories by name/description/keywords.
 - npm: registry.npmjs.org/-/v1/search keyword queries, monthly downloads.
 - crates.io: /api/v1/crates keyword/category/q queries, recent (90d) downloads.
"""
import concurrent.futures, hashlib, io, json, math, os, re, shutil, sqlite3, sys, tarfile, time
import urllib.parse, urllib.request, zipfile
from collections import Counter, defaultdict

ROOT = os.path.expanduser("~/workspace/pocket-to-infinity")
QUAR = os.path.join(ROOT, "references/downloads/packages-discovery-20261230")
MANIFEST = os.path.join(ROOT, "ultra/discovery-packages-manifest.json")
REPORT = os.path.join(ROOT, "ultra/discovery-packages-report.md")
SCRATCH = "/tmp/pocket-discovery-packages"
UA = {"User-Agent": "PocketDiscovery/1.0 (pocket-to-infinity research)", "Accept": "application/json"}
MAX_ARCHIVE = 25 * 1024 * 1024
DOWNLOAD_TARGET_PER_ECO = 30
MANIFEST_CAP = {"pypi": 300, "npm": 300, "crates": 180}
GENERIC = {"sdk","api","cli","core","server","client","tools","tool","agent","agents","mcp","data","app","lib","js","ts","py","rs","utils","util","common","base","main","index","test","tests","docs","example","examples","plugin","plugins","framework","library","package","service","services","platform","engine","runtime","ai","ml","web","http","json","config","types","type","node","python","rust"}

def get_json(url, timeout=40, retries=2):
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:
            last = e; time.sleep(1.5 * (i + 1))
    raise last

def norm(s):
    if not s: return ""
    s = str(s).strip().lower().lstrip("@")
    s = re.sub(r"[_\s.]+", "-", s)
    return re.sub(r"[^a-z0-9/@-]+", "-", s).strip("-/")

def gh_pair(url):
    if not url: return None
    m = re.search(r"github\.com[/:]([^/\s]+)/([^/\s#?]+)", str(url))
    if not m: return None
    repo = re.sub(r"\.git$", "", m.group(2))
    return norm(m.group(1)) + "/" + norm(repo)

# ---------- registry dedupe (read-only) ----------
def registry_sets():
    con = sqlite3.connect(f"file:{ROOT}/index/catalog.sqlite?mode=ro", uri=True)
    exact, segment, pairs, urls = set(), set(), set(), set()
    rows = con.execute("select name,url from records").fetchall()
    rows += [(r[0], None) for r in con.execute("select name from invoke_registry").fetchall()]
    con.close()
    for name, url in rows:
        if name:
            exact.add(norm(name))
            for part in re.split(r"[/:]", str(name)):
                p = norm(part)
                if len(p) >= 3 and p not in GENERIC: segment.add(p)
            # dotted tool names: last component only if distinctive
            if "." in str(name):
                p = norm(str(name).rsplit(".", 1)[-1])
                if len(p) >= 5 and p not in GENERIC: segment.add(p)
        if url:
            urls.add(str(url).lower().rstrip("/"))
            gp = gh_pair(url)
            if gp: pairs.add(gp)
            for part in re.split(r"[/:?#]", str(url)):
                p = norm(part)
                if len(p) >= 4 and p not in GENERIC: segment.add(p)
    act = os.path.join(ROOT, "activated")
    if os.path.isdir(act):
        for d in os.listdir(act):
            segment.add(norm(d)); exact.add(norm(d))
    return exact, segment, pairs, urls

EXACT, SEGMENT, PAIRS, URLS = registry_sets()
def is_dup(c):
    full = norm(c["name"])
    if full in EXACT: return "registry exact name"
    if c.get("repo") and gh_pair(c["repo"]) in PAIRS: return "registry github repo"
    if c["url"].lower().rstrip("/") in URLS: return "registry url"
    if "/" not in c["name"] and full in SEGMENT and full not in GENERIC:
        return "registry name segment"
    if c["name"].startswith("@") and any(("/package/" + c["name"].lower()) in u for u in URLS):
        return "registry npm url"
    return None

# ---------- category relevance ----------
CAT_TOKENS = {
 "mcp": [r"\bmcp\b", r"model context protocol"],
 "quant": [r"\bquant", r"trading", r"backtest", r"\bfinance\b", r"financial", r"portfolio", r"stock market", r"market data", r"\bfutures\b", r"options pricing", r"cryptocurrency exchange", r"algorithmic trading", r"\bbroker\b", r"order book", r"technical analysis"],
 "agents": [r"\bagent", r"\bllm\b", r"langchain", r"openai", r"anthropic", r"\brag\b", r"embedding", r"vector (db|database|store|search)", r"prompt", r"chatbot", r"autogen", r"crewai", r"ai assistant", r"generative ai", r"\bgpt\b", r"large language model", r"ai framework", r"agent framework"],
 "media": [r"\bvideo\b", r"\baudio\b", r"\bimage\b", r"ffmpeg", r"youtube", r"speech", r"\bocr\b", r"music", r"photo", r"media processing", r"transcri", r"subtitle", r"\bpdf\b", r"document processing"],
 "data": [r"\bdata\b", r"database", r"\bsql\b", r"\betl\b", r"dataframe", r"analytics", r"parquet", r"apache arrow", r"data pipeline", r"warehouse", r"\bcsv\b", r"spreadsheet", r"data validation", r"data quality", r"time series", r"stream processing", r"\borm\b", r"postgres", r"sqlite", r"mongodb", r"redis", r"kafka", r"duckdb"],
 "devtools": [r"\bcli\b", r"command.line", r"\bsdk\b", r"api client", r"testing", r"\blinter\b", r"formatter", r"developer tool", r"devtools", r"http client", r"\bgit\b", r"docker", r"kubernetes", r"observability", r"logging", r"debug", r"build tool", r"package manager", r"code generation", r"static analysis", r"\baws\b", r"azure", r"google cloud", r"\bapi\b", r"web framework", r"\bserver\b", r"authentication", r"\boauth\b"],
}
CAT_ORDER = ["mcp", "quant", "agents", "media", "data", "devtools"]
def classify(text):
    t = " " + (text or "").lower() + " "
    scores = {}
    for cat, pats in CAT_TOKENS.items():
        n = sum(1 for p in pats if re.search(p, t))
        if n: scores[cat] = n
    if not scores: return None, 0, scores
    best = max(CAT_ORDER, key=lambda c: (scores.get(c, 0) * (3 if c in ("mcp","quant") else 2 if c in ("agents","media") else 1), -CAT_ORDER.index(c)))
    return best, scores[best], scores

candidates = {}   # (eco, normname) -> dict
stats = Counter()
def add(c):
    key = (c["ecosystem"], norm(c["name"]))
    old = candidates.get(key)
    if old is None:
        candidates[key] = c
    else:
        # keep higher relevance, then popularity; merge category if stronger
        if (c["relevance"], c["pop"]) > (old["relevance"], old["pop"]):
            c["pop"] = max(c["pop"], old["pop"]); candidates[key] = c
        else:
            old["pop"] = max(old["pop"], c["pop"])

# ---------- PyPI via ecosyste.ms top-by-downloads ----------
def scout_pypi(pages=25):
    def fetch(page):
        url = f"https://packages.ecosyste.ms/api/v1/registries/pypi.org/packages?per_page=100&page={page}&sort=downloads&order=desc"
        return get_json(url, timeout=60)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        for page, rows in enumerate(ex.map(fetch, range(1, pages + 1)), 1):
            stats["pypi_raw"] += len(rows)
            for r in rows:
                text = f"{r.get('name')} {r.get('description') or ''} {' '.join(r.get('keywords_array') or [])}"
                cat, rel, _ = classify(text)
                if not cat: stats["pypi_unclassified"] += 1; continue
                stats["pypi_relevant"] += 1
                add({"name": r["name"], "ecosystem": "pypi", "category": cat, "relevance": rel,
                     "description": (r.get("description") or "")[:400],
                     "url": r.get("registry_url") or f"https://pypi.org/project/{r['name']}/",
                     "repo": r.get("repository_url"), "license": r.get("licenses"),
                     "pop": r.get("downloads") or 0, "pop_period": "downloads last month (ecosyste.ms)",
                     "version": r.get("latest_release_number")})
            print(f"pypi page {page} done, candidates={len(candidates)}", flush=True)

# ---------- npm search ----------
NPM_QUERIES = {
 "agents": ["keywords:ai-agent", "keywords:llm", "keywords:agent-framework", "ai agent framework"],
 "quant": ["keywords:trading", "keywords:finance", "keywords:quantitative-finance", "trading bot finance"],
 "data": ["keywords:etl", "keywords:data-pipeline", "keywords:database", "keywords:analytics"],
 "devtools": ["keywords:cli", "keywords:devtools", "keywords:linter"],
 "media": ["keywords:video", "keywords:audio", "keywords:image-processing", "keywords:ffmpeg"],
 "mcp": ["keywords:mcp", "keywords:model-context-protocol"],
}
def scout_npm():
    jobs = [(cat, q) for cat, qs in NPM_QUERIES.items() for q in qs]
    def fetch(job):
        cat, q = job
        url = "https://registry.npmjs.org/-/v1/search?" + urllib.parse.urlencode(
            {"text": q, "size": 100, "popularity": 1.0, "quality": 0.0, "maintenance": 0.0})
        return cat, q, get_json(url)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for cat, q, d in ex.map(fetch, jobs):
            objs = d.get("objects", [])
            stats["npm_raw"] += len(objs)
            for o in objs:
                p = o["package"]; monthly = (o.get("downloads") or {}).get("monthly") or 0
                text = f"{p['name']} {p.get('description') or ''} {' '.join(p.get('keywords') or [])}"
                ccat, rel, scores = classify(text)
                if monthly < 5000: stats["npm_below_threshold"] += 1; continue
                if cat not in scores and not q.startswith("keywords:"):
                    stats["npm_irrelevant"] += 1; continue
                if cat not in scores: rel = 1  # keyword-tagged by publisher
                else: rel = scores[cat]
                stats["npm_relevant"] += 1
                links = p.get("links") or {}
                add({"name": p["name"], "ecosystem": "npm", "category": cat, "relevance": rel,
                     "description": (p.get("description") or "")[:400],
                     "url": links.get("npm") or f"https://www.npmjs.com/package/{p['name']}",
                     "repo": links.get("repository"), "license": p.get("license"),
                     "pop": monthly, "pop_period": "downloads last month (npm search)",
                     "version": p.get("version")})
            print(f"npm {cat} {q!r} -> {len(objs)}", flush=True)

# ---------- crates.io ----------
CRATES_QUERIES = [
 ("agents", "keyword", "agent"), ("agents", "keyword", "llm"), ("agents", "q", "ai agent"),
 ("quant", "keyword", "trading"), ("quant", "keyword", "finance"), ("quant", "keyword", "quant"),
 ("quant", "q", "backtesting"), ("quant", "q", "trading bot"),
 ("data", "keyword", "etl"), ("data", "keyword", "database"), ("data", "category", "database"),
 ("devtools", "keyword", "cli"), ("devtools", "category", "development-tools"),
 ("devtools", "category", "command-line-utilities"),
 ("media", "keyword", "video"), ("media", "keyword", "audio"), ("media", "keyword", "image"),
 ("media", "category", "multimedia"),
 ("mcp", "keyword", "mcp"), ("mcp", "q", "model context protocol"),
]
def scout_crates():
    for cat, kind, q in CRATES_QUERIES:
        params = {"per_page": 100, kind: q}
        if kind in ("keyword", "category"): params["sort"] = "recent-downloads"
        url = "https://crates.io/api/v1/crates?" + urllib.parse.urlencode(params)
        try: d = get_json(url)
        except Exception as e:
            print("crates query failed", cat, kind, q, e, flush=True); stats["crates_query_failures"] += 1; continue
        rows = d.get("crates", [])
        stats["crates_raw"] += len(rows)
        for r in rows:
            recent = r.get("recent_downloads") or 0
            text = f"{r['name']} {r.get('description') or ''}"
            ccat, rel, scores = classify(text)
            if recent < 2000: stats["crates_below_threshold"] += 1; continue
            if cat not in scores and kind == "q":
                stats["crates_irrelevant"] += 1; continue
            rel = scores.get(cat, 1)
            stats["crates_relevant"] += 1
            add({"name": r["name"], "ecosystem": "crates", "category": cat, "relevance": rel,
                 "description": (r.get("description") or "")[:400],
                 "url": f"https://crates.io/crates/{r['name']}",
                 "repo": r.get("repository"), "license": None,
                 "pop": recent, "pop_period": "downloads last 90 days (crates.io recent_downloads)",
                 "version": r.get("max_stable_version") or r.get("default_version")})
        print(f"crates {cat} {kind}={q} -> {len(rows)}", flush=True)
        time.sleep(0.6)

# ---------- safe download + unpack (never execute) ----------
def safe_unpack(archive_path, dest):
    os.makedirs(dest, exist_ok=True)
    total = 0; files = 0
    def check(name):
        if name.startswith("/") or name.startswith("\\"): raise ValueError(f"absolute path {name}")
        parts = name.replace("\\", "/").split("/")
        if ".." in parts: raise ValueError(f"path traversal {name}")
        return os.path.join(dest, *parts)
    if zipfile.is_zipfile(archive_path):
        with zipfile.ZipFile(archive_path) as z:
            for info in z.infolist():
                mode = (info.external_attr >> 16) & 0o170000
                if mode == 0o120000: continue  # symlink: skip
                target = check(info.filename)
                if info.is_dir(): os.makedirs(target, exist_ok=True); continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(info) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out)
                total += os.path.getsize(target); files += 1
    else:
        with tarfile.open(archive_path, "r:*") as t:
            for m in t.getmembers():
                if m.issym() or m.islnk() or m.isdev() or m.isfifo(): continue
                target = check(m.name)
                if m.isdir(): os.makedirs(target, exist_ok=True); continue
                if not m.isfile(): continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                src = t.extractfile(m)
                if src is None: continue
                with src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out)
                total += os.path.getsize(target); files += 1
    return total, files

def fetch_archive(url, path, cap=MAX_ARCHIVE):
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    h = hashlib.sha256(); n = 0
    with urllib.request.urlopen(req, timeout=90) as r, open(path, "wb") as out:
        while True:
            chunk = r.read(1 << 16)
            if not chunk: break
            n += len(chunk)
            if n > cap: raise ValueError(f"archive exceeds {cap} bytes cap")
            h.update(chunk); out.write(chunk)
    return n, h.hexdigest()

def dir_size(path):
    total = 0
    for dp, _, fns in os.walk(path):
        for fn in fns:
            try: total += os.path.getsize(os.path.join(dp, fn))
            except OSError: pass
    return total

COPYLEFT = re.compile(r"\b(A?GPL|LGPL|MPL|EPL|EUPL|CDDL|SSPL|BUSL|OSL|CPL)\b|general public|mozilla public|eclipse public", re.I)
def license_note(c):
    lic = c.get("license")
    if not lic or str(lic).lower() in ("unknown", "none", "unlicensed"):
        return "license unknown/unverified: study-only until verified"
    if COPYLEFT.search(str(lic)):
        return "copyleft/source-available license: study-only"
    return None

def download_candidate(c):
    """Returns (downloaded_path, size_bytes, blocker, version, sha256, archive_bytes)."""
    eco, name = c["ecosystem"], c["name"]
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip("@").replace("/", "-"))
    archive_url = None; version = c.get("version"); note = None
    if eco == "pypi":
        d = get_json(f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json")
        version = d["info"]["version"]
        if not c.get("license"):
            c["license"] = d["info"].get("license") or next(
                (cl.split("::")[-1].strip() for cl in d["info"].get("classifiers", []) if cl.startswith("License ::")), None)
        sdists = [u for u in d.get("urls", []) if u.get("packagetype") == "sdist"]
        wheels = [u for u in d.get("urls", []) if u.get("packagetype") == "bdist_wheel"]
        pick = None
        for u in sorted(sdists, key=lambda x: x.get("size") or 1 << 62):
            if (u.get("size") or 0) <= MAX_ARCHIVE: pick = u; break
        if pick is None and sdists:
            return None, 0, f"sdist too large ({min(u.get('size') or 0 for u in sdists)} bytes > 25MB cap)", version, None, 0
        if pick is None:
            for u in sorted(wheels, key=lambda x: x.get("size") or 1 << 62):
                if (u.get("size") or 0) <= MAX_ARCHIVE: pick = u; note = "wheel-only (no sdist): unpacked wheel quarantined"; break
        if pick is None:
            return None, 0, "no sdist/wheel within 25MB cap", version, None, 0
        archive_url = pick["url"]
    elif eco == "npm":
        d = get_json("https://registry.npmjs.org/" + urllib.parse.quote(name, safe="@"))
        version = (d.get("dist-tags") or {}).get("latest")
        vinfo = (d.get("versions") or {}).get(version) or {}
        if not c.get("license"):
            lic = vinfo.get("license") or d.get("license")
            c["license"] = lic.get("type") if isinstance(lic, dict) else lic
        dist = vinfo.get("dist") or {}
        archive_url = dist.get("tarball")
        if not archive_url: return None, 0, "no tarball in registry metadata", version, None, 0
        if (dist.get("unpackedSize") or 0) > 150 * 1024 * 1024:
            return None, 0, f"unpackedSize {dist.get('unpackedSize')} too large", version, None, 0
    else:  # crates
        d = get_json(f"https://crates.io/api/v1/crates/{urllib.parse.quote(name)}")
        crate = d["crate"]; version = crate.get("max_stable_version") or crate.get("default_version")
        vinfo = next((v for v in d.get("versions", []) if v.get("num") == version), (d.get("versions") or [{}])[0])
        version = vinfo.get("num", version)
        c["license"] = vinfo.get("license") or c.get("license")
        if (vinfo.get("crate_size") or 0) > MAX_ARCHIVE:
            return None, 0, f".crate too large ({vinfo.get('crate_size')} bytes > 25MB cap)", version, None, 0
        dl = vinfo.get("dl_path") or f"/api/v1/crates/{name}/{version}/download"
        archive_url = "https://crates.io" + dl if dl.startswith("/") else dl
    dest = os.path.join(QUAR, eco, f"{safe}-{version}" if version else safe)
    rel = os.path.relpath(dest, ROOT)
    if os.path.isdir(dest) and os.listdir(dest):
        return rel, dir_size(dest), note, version, None, 0
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = os.path.join(SCRATCH, safe + ".archive")
    try:
        n, sha = fetch_archive(archive_url, tmp)
        size, files = safe_unpack(tmp, dest)
        if files == 0: raise ValueError("archive contained no regular files")
        return rel, size, note, version, sha, n
    except Exception as e:
        shutil.rmtree(dest, ignore_errors=True)
        return None, 0, f"download/unpack failed: {e}", version, None, 0
    finally:
        try: os.remove(tmp)
        except OSError: pass

def main():
    scout_pypi(); scout_npm(); scout_crates()
    stats["unique_candidates"] = len(candidates)
    new, dups = [], Counter()
    for c in candidates.values():
        reason = is_dup(c)
        if reason: dups[(c["ecosystem"], reason)] += 1
        else: new.append(c)
    stats["dup_total"] = sum(dups.values()); stats["new_before_cap"] = len(new)
    # rank: popularity (log) + relevance; cap per ecosystem
    for c in new: c["score"] = math.log10(c["pop"] + 1) * 10 + c["relevance"] * 3
    manifest_c = []
    for eco in ("pypi", "npm", "crates"):
        lst = sorted([c for c in new if c["ecosystem"] == eco], key=lambda c: -c["score"])
        manifest_c += lst[:MANIFEST_CAP[eco]]
        stats[f"{eco}_new_before_cap"] = len(lst)
    # crates license/version fill for manifest entries (sequential, polite)
    for c in manifest_c:
        if c["ecosystem"] == "crates" and not c.get("license"):
            try:
                d = get_json(f"https://crates.io/api/v1/crates/{urllib.parse.quote(c['name'])}")
                ver = d["crate"].get("max_stable_version") or d["crate"].get("default_version")
                vinfo = next((v for v in d.get("versions", []) if v.get("num") == ver), (d.get("versions") or [{}])[0])
                c["license"] = vinfo.get("license"); c["version"] = vinfo.get("num", ver)
                c["crate_size"] = vinfo.get("crate_size")
            except Exception as e:
                c["license"] = None; c["license_error"] = str(e)
            time.sleep(0.35)
    # download batch: round-robin across categories per ecosystem for diversity
    downloaded = []
    for eco in ("pypi", "npm", "crates"):
        by_cat = defaultdict(list)
        for c in sorted([x for x in manifest_c if x["ecosystem"] == eco], key=lambda x: -x["score"]):
            by_cat[c["category"]].append(c)
        queue = []
        while any(by_cat.values()):
            for cat in CAT_ORDER:
                if by_cat[cat]: queue.append(by_cat[cat].pop(0))
        got = 0; attempts = 0
        for c in queue:
            if got >= DOWNLOAD_TARGET_PER_ECO or attempts >= DOWNLOAD_TARGET_PER_ECO * 2: break
            attempts += 1
            try:
                path, size, blocker, version, sha, abytes = download_candidate(c)
            except Exception as e:
                path, size, blocker, version, sha, abytes = None, 0, f"metadata fetch failed: {e}", c.get("version"), None, 0
            c["downloaded_path"] = path; c["size_bytes"] = size
            c["dl_version"] = version; c["sha256"] = sha; c["archive_bytes"] = abytes
            notes = [n for n in (blocker, license_note(c) if path else None) if n]
            c["blocker"] = "; ".join(notes) if notes else None
            if path:
                got += 1; downloaded.append(c)
                print(f"DL {eco} {c['name']} {version} {size}B lic={c.get('license')}", flush=True)
            else:
                print(f"SKIP {eco} {c['name']}: {blocker}", flush=True)
            if eco == "crates": time.sleep(0.35)
        stats[f"{eco}_downloaded"] = got
    for c in manifest_c:
        if "downloaded_path" not in c:
            c["downloaded_path"] = None; c["size_bytes"] = 0
            ln = license_note(c)
            c["blocker"] = "not in top download batch (rank/diversity cutoff; metadata scouted only)" + (f"; {ln}" if ln else "")
    manifest_c.sort(key=lambda c: (c["ecosystem"], -c["pop"]))
    manifest = [{
        "name": c["name"], "url": c["url"], "ecosystem": c["ecosystem"], "category": c["category"],
        "description": c["description"], "popularity": {"downloads": c["pop"], "period": c["pop_period"]},
        "license": c.get("license"), "downloaded_path": c["downloaded_path"],
        "size_bytes": c["size_bytes"], "blocker": c["blocker"],
    } for c in manifest_c]
    with open(MANIFEST, "w") as f: json.dump(manifest, f, indent=1)
    total_bytes = sum(c["size_bytes"] for c in downloaded)
    # ---- report ----
    per_eco = Counter(c["ecosystem"] for c in manifest_c)
    per_cat = Counter(c["category"] for c in manifest_c)
    dl_eco = Counter(c["ecosystem"] for c in downloaded)
    dl_cat = Counter(c["category"] for c in downloaded)
    copyleft_dl = [c for c in downloaded if license_note(c)]
    lines = []
    lines.append("# Discovery broadening — PyPI / npm / crates.io packages (2026-12-30)\n")
    lines.append("Registry READ-ONLY (parent registers). Downloaded source is quarantined under "
                 "`references/downloads/packages-discovery-20261230/<ecosystem>/`, unpacked with a "
                 "path-traversal/symlink-safe extractor, **not executed, imported, installed, or built**. "
                 "Copyleft/source-available and unknown-license items are flagged study-only in the manifest blocker.\n")
    lines.append("## Counts\n")
    lines.append(f"- Scouted raw hits: **{stats['pypi_raw']+stats['npm_raw']+stats['crates_raw']}** "
                 f"(PyPI top-by-downloads {stats['pypi_raw']}, npm search {stats['npm_raw']}, crates {stats['crates_raw']})")
    lines.append(f"- Unique relevant candidates (category-classified, thresholds met): **{stats['unique_candidates']}**")
    lines.append(f"- Duplicates vs registry (11,936 records + invoke_registry + activated/): **{stats['dup_total']}**")
    lines.append(f"- New before cap: **{stats['new_before_cap']}** "
                 f"(pypi {stats['pypi_new_before_cap']}, npm {stats['npm_new_before_cap']}, crates {stats['crates_new_before_cap']})")
    lines.append(f"- Manifest entries (capped per ecosystem {MANIFEST_CAP}): **{len(manifest)}** "
                 f"— by ecosystem {dict(per_eco)}, by category {dict(per_cat)}")
    lines.append(f"- Downloaded quarantined: **{len(downloaded)}** — by ecosystem {dict(dl_eco)}, by category {dict(dl_cat)}")
    lines.append(f"- Downloaded size (unpacked on disk): **{total_bytes} bytes = {total_bytes/1e9:.3f} GB** "
                 f"(archive bytes fetched: {sum(c.get('archive_bytes') or 0 for c in downloaded)})")
    lines.append(f"- Disk free at start: 69G (parent-supplied); archive cap 25MB/package, target {DOWNLOAD_TARGET_PER_ECO}/ecosystem, category round-robin for diversity.\n")
    lines.append("## Method / APIs (keyless)\n")
    lines.append("- PyPI: ecosyste.ms `registries/pypi.org/packages?sort=downloads` pages 1–25 (top 2,500 by last-month downloads), "
                 "classified by name/description/keywords. PyPI's own search page returned a bot challenge and was not bypassed; "
                 "download uses official `pypi.org/pypi/<name>/json` sdist (wheel only if no sdist, noted in blocker).")
    lines.append("- npm: `registry.npmjs.org/-/v1/search` keyword queries per category (size=100, popularity-weighted), "
                 "monthly downloads ≥5k, relevance-token or publisher-keyword match; tarball from registry metadata.")
    lines.append("- crates.io: `/api/v1/crates` keyword/category queries sorted by recent-downloads plus relevance `q` queries, "
                 "recent (90d) downloads ≥2k; license/version/crate_size from `/crates/<name>`, `.crate` from dl_path. Polite sequential pacing.")
    lines.append("- Dedupe: normalized exact name, unscoped name segment, GitHub owner/repo pair, and package URL vs `records` + "
                 "`invoke_registry` + `activated/` dir names. Scoped npm names dedupe on full scope/name + repo, not bare segment (avoids false dups like `sdk`).")
    lines.append("- Popularity periods differ by ecosystem and are labeled per-entry in the manifest; do not compare raw numbers across ecosystems.")
    lines.append("- Relevance is token-based; some devtools/data entries are foundational libraries (SDKs, HTTP, DB) rather than niche tools. "
                 "Parent should sanity-check category before registering.\n")
    lines.append("## Duplicate breakdown\n")
    for (eco, reason), n in sorted(dups.items()): lines.append(f"- {eco}: {reason} × {n}")
    lines.append("\n## Downloaded batch\n")
    lines.append("| ecosystem | name | version | category | popularity | license | unpacked MB | sha256 (archive) | path |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for c in sorted(downloaded, key=lambda x: (x["ecosystem"], -x["pop"])):
        lines.append(f"| {c['ecosystem']} | {c['name']} | {c.get('dl_version')} | {c['category']} | {c['pop']:,} | "
                     f"{c.get('license')} | {c['size_bytes']/1e6:.2f} | {(c.get('sha256') or 'pre-existing')[:16]} | `{c['downloaded_path']}` |")
    lines.append("\n## Study-only among downloaded (copyleft / source-available / unknown license)\n")
    if copyleft_dl:
        for c in copyleft_dl: lines.append(f"- {c['ecosystem']} {c['name']}: {c.get('license')} — {license_note(c)}")
    else: lines.append("- none")
    lines.append("\n## Blockers / not downloaded\n")
    bc = Counter()
    for c in manifest_c:
        if not c["downloaded_path"]:
            b = c["blocker"] or ""
            key = ("rank cutoff" if "rank/diversity cutoff" in b else
                   "too large" if "too large" in b or "exceeds" in b else
                   "no sdist/wheel/tarball" if "no sdist" in b or "no tarball" in b else "other failure")
            bc[(c["ecosystem"], key)] += 1
    for k, n in sorted(bc.items()): lines.append(f"- {k[0]}: {k[1]} × {n}")
    lines.append("\nManifest: `ultra/discovery-packages-manifest.json` "
                 "[{name,url,ecosystem,category,description,popularity,license,downloaded_path,size_bytes,blocker}]. "
                 "Script: `ultra/discovery-packages.py` (idempotent; existing quarantine dirs reused).")
    with open(REPORT, "w") as f: f.write("\n".join(lines) + "\n")
    print(json.dumps({"stats": dict(stats), "manifest": len(manifest), "downloaded": len(downloaded),
                      "total_bytes": total_bytes, "per_eco": dict(per_eco), "per_cat": dict(per_cat),
                      "dl_eco": dict(dl_eco), "dl_cat": dict(dl_cat)}, indent=1))

if __name__ == "__main__":
    main()
