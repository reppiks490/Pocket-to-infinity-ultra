#!/usr/bin/env python3
"""Pocket discovery: Hugging Face models/datasets/spaces + HF Papers/arXiv (PwC successor).
READ-ONLY vs registry. Downloads small code-only quarantined clones (LFS skipped, nothing executed).
"""
import json, math, os, re, shutil, sqlite3, subprocess, sys, time, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

ROOT = "/home/hatch/workspace/pocket-to-infinity"
ULTRA = f"{ROOT}/ultra"
QUAR = f"{ROOT}/references/downloads"
MANIFEST = f"{ULTRA}/discovery-hf-pwc-manifest.json"
REPORT = f"{ULTRA}/discovery-hf-pwc-report.md"
SCOUT_CACHE = f"{ULTRA}/tmp/discovery-hf-pwc-scout.json"
UA = {"User-Agent": "pocket-to-infinity-discovery/1.0"}

def get_json(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def get_text(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def norm_url(u):
    if not u: return ""
    u = u.strip().lower().rstrip("/")
    u = re.sub(r"/tree/.*$", "", u)
    u = re.sub(r"\.git$", "", u)
    return u

def slug(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-")[:90]

# ---------- registry dedupe sets ----------
con = sqlite3.connect(f"file:{ROOT}/index/catalog.sqlite?mode=ro", uri=True)
reg_names, reg_urls, reg_github, reg_hf = set(), set(), set(), set()
for name, url in con.execute("select name,url from records"):
    if name: reg_names.add(name.strip().lower())
    if url:
        reg_urls.add(norm_url(url))
        m = re.search(r"github\.com/([^/]+/[^/#?]+)", url, re.I)
        if m: reg_github.add(m.group(1).lower().removesuffix(".git"))
        m = re.search(r"huggingface\.co/(?:datasets/|spaces/)?([^/]+/[^/#?]+)", url, re.I)
        if m and m.group(1).lower() not in ("mcp",): reg_hf.add(m.group(1).lower())
try:
    for name, in con.execute("select name from invoke_registry"):
        if name: reg_names.add(name.strip().lower())
except Exception: pass
con.close()
# also existing quarantine dirs
existing_dirs = set(os.listdir(QUAR)) if os.path.isdir(QUAR) else set()
print(f"registry names={len(reg_names)} urls={len(reg_urls)} github={len(reg_github)} hf={len(reg_hf)} quar_dirs={len(existing_dirs)}")

def is_dup(name, url):
    if name.strip().lower() in reg_names: return True
    if norm_url(url) in reg_urls: return True
    m = re.search(r"github\.com/([^/]+/[^/#?]+)", url or "", re.I)
    if m and m.group(1).lower().removesuffix(".git") in reg_github: return True
    m = re.search(r"huggingface\.co/(?:datasets/|spaces/)?([^/]+/[^/#?]+)", url or "", re.I)
    if m and m.group(1).lower() in reg_hf: return True
    return False

# ---------- scout ----------
candidates = {}   # key -> dict
scouted_raw = 0
source_counts = Counter()

def add(cand, source, rank):
    global scouted_raw
    scouted_raw += 1
    source_counts[source] += 1
    key = cand["kind_suggested"] + ":" + cand["name"].lower()
    if key in candidates:
        c = candidates[key]
        c["_rank_bonus"] += max(0, 101 - rank)
        c["_sources"].append(source)
        # keep max popularity fields
        for k, v in cand["popularity"].items():
            if isinstance(v, (int, float)):
                c["popularity"][k] = max(c["popularity"].get(k) or 0, v)
        if not c.get("description") and cand.get("description"):
            c["description"] = cand["description"]
    else:
        cand["_rank_bonus"] = max(0, 101 - rank)
        cand["_sources"] = [source]
        candidates[key] = cand

def lic_from_tags(tags):
    for t in tags or []:
        if t.startswith("license:"): return t.split(":", 1)[1]
    return None

PERMISSIVE = {"mit","apache-2.0","bsd-3-clause","bsd-2-clause","cc-by-4.0","cc0-1.0","mpl-2.0","isc","unlicense","openrail","bigscience-openrail-m","cc-by-sa-4.0"}

def hf_lists(kind_plural, kind_suggested, sorts):
    for sort in sorts:
        url = f"https://huggingface.co/api/{kind_plural}?sort={sort}&direction=-1&limit=100&full=true"
        try:
            items = get_json(url)
        except Exception as e:
            print("ERR", url, e); continue
        print(kind_plural, sort, len(items))
        for i, it in enumerate(items):
            if it.get("private") or it.get("disabled") or it.get("gated"):
                # still count scouted, but skip gated/private from candidates
                global_scout_inc(f"hf-{kind_plural}-{sort}-gated-skip")
                continue
            tags = it.get("tags") or []
            if "not-for-all-audiences" in tags:
                global_scout_inc(f"hf-{kind_plural}-{sort}-nsfw-skip"); continue
            _id = it["id"]
            card = it.get("cardData") or {}
            if kind_plural == "models":
                url2 = f"https://huggingface.co/{_id}"
                cat = it.get("pipeline_tag") or it.get("library_name") or "model"
                desc = (card.get("summary") or card.get("description") or
                        f"{cat} model via {it.get('library_name') or 'unknown library'}; tags: {', '.join(tags[:8])}")
            elif kind_plural == "datasets":
                url2 = f"https://huggingface.co/datasets/{_id}"
                tc = card.get("task_categories") or [t.split(":",1)[1] for t in tags if t.startswith("task_categories:")]
                cat = (tc[0] if tc else "dataset")
                desc = re.sub(r"\s+", " ", (it.get("description") or card.get("summary") or "")).strip()[:400]
                if not desc: desc = f"Dataset; task_categories={tc}; tags: {', '.join(tags[:8])}"
            else:  # spaces
                url2 = f"https://huggingface.co/spaces/{_id}"
                cat = it.get("sdk") or "space"
                if "mcp-server" in tags: cat = cat + "+mcp-server"
                desc = (card.get("short_description") or card.get("title") or
                        f"{it.get('sdk')} Space app; tags: {', '.join(tags[:8])}")
            add({
                "name": _id, "url": url2, "kind_suggested": kind_suggested,
                "category": str(cat), "description": str(desc)[:500],
                "popularity": {"downloads": it.get("downloads") or 0, "likes": it.get("likes") or 0,
                               "trendingScore": it.get("trendingScore") or 0},
                "license": lic_from_tags(tags) or card.get("license") or "unknown",
                "downloaded_path": None, "size_bytes": None, "blocker": None,
                "_tags": tags, "_library": it.get("library_name"), "_sdk": it.get("sdk"),
                "_created": it.get("createdAt"), "_lastModified": it.get("lastModified"),
            }, f"hf-{kind_plural}-{sort}", i + 1)
        time.sleep(0.3)

def global_scout_inc(src):
    global scouted_raw
    scouted_raw += 1; source_counts[src] += 1

hf_lists("models", "model", ["trendingScore", "downloads", "likes"])
hf_lists("datasets", "dataset", ["trendingScore", "downloads", "likes"])
hf_lists("spaces", "space", ["trendingScore", "likes"])

# HF daily papers (Papers With Code now redirects to HF Papers) - 3 pages
for p in range(3):
    try:
        items = get_json(f"https://huggingface.co/api/daily_papers?p={p}&limit=100")
    except Exception as e:
        print("ERR daily_papers", p, e); continue
    print("daily_papers p", p, len(items))
    for i, x in enumerate(items):
        paper = x.get("paper") or {}
        pid, title = paper.get("id"), paper.get("title") or x.get("title")
        if not pid or not title: continue
        gh = paper.get("githubRepo")
        url2 = gh or f"https://huggingface.co/papers/{pid}"
        name = title.strip()
        desc = re.sub(r"\s+", " ", (x.get("summary") or paper.get("ai_summary") or "")).strip()[:450]
        add({
            "name": name, "url": url2, "kind_suggested": "paper_implementation" if gh else "paper",
            "category": "arxiv:" + pid, "description": desc or title,
            "popularity": {"upvotes": paper.get("upvotes") or 0, "githubStars": paper.get("githubStars") or 0,
                           "downloads": 0, "likes": paper.get("upvotes") or 0},
            "license": "unknown (check repo/paper)", "downloaded_path": None, "size_bytes": None,
            "blocker": None if gh else "no linked code repo on HF Papers; paper only",
            "_tags": paper.get("ai_keywords") or [], "_library": None, "_sdk": None,
            "_arxiv": pid, "_github": gh, "_project": paper.get("projectPage"),
        }, f"hf-daily-papers-p{p}", i + 1)

# arXiv recent notable (cs.AI/LG/CL/CV/RO/SE), keep those w/ github link or strong title
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
for catq in ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.RO", "cs.SE"]:
    q = urllib.parse.urlencode({"search_query": f"cat:{catq}", "start": 0, "max_results": 50,
                                "sortBy": "submittedDate", "sortOrder": "descending"})
    try:
        xml = get_text("https://export.arxiv.org/api/query?" + q)
        feed = ET.fromstring(xml)
    except Exception as e:
        print("ERR arxiv", catq, e); continue
    entries = feed.findall("a:entry", NS)
    print("arxiv", catq, len(entries))
    for i, e in enumerate(entries):
        title = re.sub(r"\s+", " ", e.findtext("a:title", "", NS)).strip()
        summary = re.sub(r"\s+", " ", e.findtext("a:summary", "", NS)).strip()
        comment = e.findtext("arxiv:comment", "", NS) or ""
        aid_url = e.findtext("a:id", "", NS)
        aid = aid_url.rsplit("/", 1)[-1] if aid_url else ""
        m = re.search(r"github\.com/[\w.-]+/[\w.-]+", summary + " " + comment)
        gh = ("https://" + m.group(0).rstrip(".")) if m else None
        # only keep arxiv entries with code link (capability), count rest scouted
        if not gh:
            global_scout_inc(f"arxiv-{catq}-nocode-skip"); continue
        add({
            "name": title, "url": gh, "kind_suggested": "paper_implementation",
            "category": f"arxiv:{catq}:{aid}", "description": summary[:450],
            "popularity": {"upvotes": 0, "githubStars": 0, "downloads": 0, "likes": 0},
            "license": "unknown (check repo/paper)", "downloaded_path": None, "size_bytes": None,
            "blocker": None, "_tags": [catq], "_library": None, "_sdk": None,
            "_arxiv": aid, "_github": gh, "_project": None,
        }, f"arxiv-{catq}", i + 1)
    time.sleep(1.0)  # arXiv politeness

# ---------- dedupe + score ----------
all_cands = list(candidates.values())
new_cands, dup_count = [], 0
for c in all_cands:
    # paper dup check also by github url / arxiv id in registry urls
    if is_dup(c["name"], c["url"]) or (c.get("_github") and is_dup(c["name"], c["_github"])):
        dup_count += 1; continue
    new_cands.append(c)

def score(c):
    pop = c["popularity"]
    s = c["_rank_bonus"] * 0.6
    s += math.log10((pop.get("downloads") or 0) + 1) * 12
    s += math.log10((pop.get("likes") or 0) + 1) * 18
    s += math.log10((pop.get("upvotes") or 0) + 1) * 25
    s += math.log10((pop.get("githubStars") or 0) + 1) * 15
    s += min(40, (pop.get("trendingScore") or 0) / 25)
    if str(c["license"]).lower() in PERMISSIVE: s += 12
    elif c["license"] == "unknown": s -= 5
    tags = " ".join(c.get("_tags") or []).lower()
    if "mcp-server" in tags: s += 25          # directly invocable
    if c["kind_suggested"] == "space" and c.get("_sdk") in ("gradio", "streamlit", "docker"): s += 10
    if c["kind_suggested"] == "model":
        if c.get("_library") in ("transformers","diffusers","sentence-transformers","timm","onnx","safetensors"): s += 8
        if c.get("_library") in ("gguf",) or "gguf" in tags: s -= 18   # quant re-upload, little code
        if "custom_code" in tags or "trust_remote_code" in tags: s += 6
    if c["kind_suggested"] == "paper_implementation": s += 10
    if c["kind_suggested"] == "paper": s -= 15
    return round(s, 1)

for c in new_cands:
    c["_score"] = score(c)
new_cands.sort(key=lambda c: -c["_score"])
print(f"scouted_raw={scouted_raw} unique={len(all_cands)} dup_registry={dup_count} new={len(new_cands)}")
print(Counter(c["kind_suggested"] for c in new_cands))
for c in new_cands[:30]:
    print(c["_score"], c["kind_suggested"], c["name"][:70], c["category"], c["popularity"], c["license"])

os.makedirs(os.path.dirname(SCOUT_CACHE), exist_ok=True)
with open(SCOUT_CACHE, "w") as f:
    json.dump({"scouted_raw": scouted_raw, "unique": len(all_cands), "dup": dup_count,
               "source_counts": dict(source_counts), "new": new_cands}, f)
print("scout cache", SCOUT_CACHE)
