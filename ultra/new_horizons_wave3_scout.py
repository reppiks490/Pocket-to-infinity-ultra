#!/usr/bin/env python3
"""Wave3 scout: GitHub search_repositories via connector, dedupe vs registry+prior reports.
Read-only wrt registry. Writes /tmp/wave3-candidates.json"""
import json, math, re, sqlite3, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home()/"workspace/pocket-to-infinity"
ACCOUNT = "52796e9d0e2f4a70b3ce39227039c4f5"  # reppiks490

QUERIES = [
 ("agents","topic:ai-agents stars:>3000 fork:false pushed:>2025-06-01"),
 ("agents","topic:agent-framework stars:>1000 fork:false pushed:>2025-06-01"),
 ("agents","topic:coding-agent stars:>2000 fork:false pushed:>2025-06-01"),
 ("agents","topic:multi-agent stars:>1000 fork:false pushed:>2025-06-01"),
 ("agents","topic:agent-memory stars:>500 fork:false pushed:>2025-06-01"),
 ("quant","topic:quantitative-finance stars:>500 fork:false pushed:>2025-01-01"),
 ("quant","topic:algorithmic-trading stars:>1000 fork:false pushed:>2025-01-01"),
 ("quant","topic:backtesting stars:>500 fork:false pushed:>2025-01-01"),
 ("quant","topic:options-trading stars:>300 fork:false pushed:>2025-01-01"),
 ("quant","topic:market-microstructure stars:>100 fork:false"),
 ("data-infra","topic:data-engineering stars:>2000 fork:false pushed:>2025-06-01"),
 ("data-infra","topic:stream-processing stars:>1000 fork:false pushed:>2025-01-01"),
 ("data-infra","topic:vector-database stars:>1000 fork:false pushed:>2025-06-01"),
 ("data-infra","topic:olap stars:>500 fork:false pushed:>2025-01-01"),
 ("data-infra","topic:time-series-database stars:>500 fork:false pushed:>2025-01-01"),
 ("mcp","topic:mcp-server stars:>2000 fork:false pushed:>2025-06-01"),
 ("mcp","topic:model-context-protocol stars:>2000 fork:false pushed:>2025-06-01"),
 ("research","topic:llm-evaluation stars:>500 fork:false pushed:>2025-06-01"),
 ("research","topic:ai-research stars:>2000 fork:false pushed:>2025-06-01"),
 ("research","topic:reinforcement-learning stars:>3000 fork:false pushed:>2025-06-01"),
 ("devtools","topic:developer-tools stars:>8000 fork:false pushed:>2025-06-01"),
 ("devtools","topic:observability stars:>2000 fork:false pushed:>2025-06-01"),
 ("devtools","topic:terminal stars:>5000 fork:false pushed:>2025-06-01"),
 ("media","topic:text-to-speech stars:>2000 fork:false pushed:>2025-01-01"),
 ("media","topic:video-generation stars:>2000 fork:false pushed:>2025-01-01"),
 ("media","topic:image-generation stars:>3000 fork:false pushed:>2025-01-01"),
 ("security","topic:static-analysis stars:>1000 fork:false pushed:>2025-01-01"),
 ("security","topic:supply-chain-security stars:>300 fork:false pushed:>2025-01-01"),
 ("security","topic:sandbox stars:>1000 fork:false pushed:>2025-06-01"),
 ("robotics","topic:robotics stars:>2000 fork:false pushed:>2025-06-01"),
 ("robotics","topic:embodied-ai stars:>500 fork:false pushed:>2025-06-01"),
 ("science","topic:scientific-computing stars:>1000 fork:false pushed:>2025-01-01"),
 ("science","topic:bioinformatics stars:>1000 fork:false pushed:>2025-01-01"),
 ("science","topic:physics-simulation stars:>500 fork:false pushed:>2025-01-01"),
]

def gh_search(q):
    args = json.dumps({"query":q,"sort":"stars","order":"desc","perPage":30,"minimal_output":False})
    out = subprocess.run(["/opt/hatch/bin/github","call-read-tool","--account",ACCOUNT,
        "--name","search_repositories","--arguments-json",args],
        capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        print("ERR",q,out.stderr[:300],file=sys.stderr); return []
    d = json.loads(out.stdout)
    text = d["result"]["content"][0]["text"]
    return json.loads(text).get("items",[])

# --- dedupe sets ---
con = sqlite3.connect(f"file:{ROOT}/index/catalog.sqlite?mode=ro", uri=True)
reg_urls, reg_names = set(), set()
for name, url in con.execute("select name,url from records"):
    if url:
        m = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+)", url)
        if m: reg_urls.add(f"{m.group(1)}/{m.group(2)}".lower().removesuffix(".git"))
    if name: reg_names.add(name.strip().lower())
print(f"registry records urls={len(reg_urls)} names={len(reg_names)}", file=sys.stderr)

prior = set()
for pat in ["new-horizons-wave1.md","new-horizons-wave2.md","phase3-frontier-wave2.md",
            "phase3-frontier-wave3.md","phase3-frontier-wave4.md","phase3-frontier-top50.md"]:
    p = ROOT/"ultra"/pat
    if p.exists():
        for m in re.finditer(r"\b([\w.-]+)/([\w.-]+)\b", p.read_text(errors="ignore")):
            prior.add(f"{m.group(1)}/{m.group(2)}".lower())
# installed frontier dir names owner-repo (also numbered idx-name)
installed = set()
fdir = ROOT/"references/installed/frontier"
if fdir.exists():
    for d in fdir.iterdir():
        installed.add(d.name.lower())
print(f"prior-report slugs={len(prior)} installed-frontier={len(installed)}", file=sys.stderr)

PERMISSIVE = {"MIT","Apache-2.0","BSD-2-Clause","BSD-3-Clause","ISC","MPL-2.0","Unlicense","CC0-1.0","PostgreSQL","0BSD","Zlib","BSL-1.0"}
COPYLEFT = {"GPL-2.0","GPL-3.0","AGPL-3.0","LGPL-2.1","LGPL-3.0","EPL-2.0","EUPL-1.2"}
CAT_W = {"agents":14,"quant":15,"data-infra":12,"mcp":13,"research":12,"devtools":10,"media":9,"security":11,"robotics":10,"science":10}
now = datetime.now(timezone.utc)

cands, seen, raw, dup_reg, dup_prior = {}, set(), 0, 0, 0
for cat, q in QUERIES:
    items = gh_search(q)
    print(cat, len(items), q, file=sys.stderr)
    for it in items:
        raw += 1
        full = it["full_name"]; low = full.lower()
        if low in seen: continue
        seen.add(low)
        if it.get("archived"): continue
        if low in reg_urls or it["name"].lower() in reg_names and low in reg_urls:
            dup_reg += 1; continue
        # name-only registry match is weak (common names); require also owner-ish? count separately
        if low in prior:
            dup_prior += 1; continue
        owner, repo = full.split("/",1)
        if f"{owner}-{repo}".lower() in installed:
            dup_prior += 1; continue
        lic = (it.get("license") or {}).get("spdx_id") or "NOASSERTION"
        stars = it.get("stargazers_count",0); size_kb = it.get("size",0)
        pushed = it.get("pushed_at","")
        try:
            age_d = (now - datetime.fromisoformat(pushed.replace("Z","+00:00"))).days
        except Exception: age_d = 999
        desc = (it.get("description") or "").strip()
        score = CAT_W[cat]
        score += min(30, math.log10(max(stars,1))*6)          # stars/activity 0-30
        score += 15 if lic in PERMISSIVE else (6 if lic in COPYLEFT else 3)  # license
        score += 15 if age_d<90 else (10 if age_d<365 else 4)   # recency
        score += 10 if size_kb<200_000 else (6 if size_kb<800_000 else 2)  # fit/size
        score += 8 if len(desc)>60 else 3                       # documented benefit proxy
        if re.search(r"\bawesome\b.*\b(list|collection)\b", desc, re.I): score -= 8
        if lic=="NOASSERTION": score -= 4
        cands[low] = {
            "name": full, "repo_url": it["html_url"], "stars": stars,
            "license": lic, "category": cat, "score": round(min(score,99),1),
            "description": desc[:300], "size_kb_github": size_kb,
            "language": it.get("language"), "pushed_at": pushed,
            "topics": it.get("topics",[])[:8],
            "name_in_registry": it["name"].lower() in reg_names,
            "study_only": lic not in PERMISSIVE,
        }

ranked = sorted(cands.values(), key=lambda x:-x["score"])
out = {"raw_hits":raw,"unique_seen":len(seen),"dup_registry_url":dup_reg,
       "dup_prior_or_installed":dup_prior,"new_candidates":len(ranked),"candidates":ranked}
Path("/tmp/wave3-candidates.json").write_text(json.dumps(out,indent=1))
print(json.dumps({k:v for k,v in out.items() if k!="candidates"}))
for i,c in enumerate(ranked[:90],1):
    print(f"{i:3} {c['score']:5} {c['stars']:7} {c['license']:14} {c['category']:11} {c['size_kb_github']//1024:6}MB {c['name']} :: {c['description'][:90]}")
