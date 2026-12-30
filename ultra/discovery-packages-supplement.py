#!/usr/bin/env python3
"""Supplement: category-balance the discovery manifest.
Main run's per-ecosystem popularity cap crowded out quant/mcp/agents.
Re-scouts npm+crates (same APIs), strict category-token filter, dedupes vs
registry AND existing manifest, adds top quant/mcp/agents, downloads a batch,
merges into ultra/discovery-packages-manifest.json, appends report section.
Also verifies a curated list of PyPI quant/mcp/agent package names via
ecosyste.ms per-package lookup (only API-verified entries are kept).
Quarantined unpack only; nothing executed/imported."""
import importlib.util, json, math, os, re, time, urllib.parse
from collections import Counter, defaultdict

spec = importlib.util.spec_from_file_location(
    "dp", os.path.expanduser("~/workspace/pocket-to-infinity/ultra/discovery-packages.py"))
dp = importlib.util.module_from_spec(spec); spec.loader.exec_module(dp)

STRICT = {
 "quant": re.compile(r"trading|backtest|financ|portfolio|\bstock|market data|futures|\boptions\b|broker|crypto.*(exchange|trading)|quantitative|algorithmic|technical analysis|order book", re.I),
 "mcp": re.compile(r"\bmcp\b|model context protocol", re.I),
 "agents": re.compile(r"\bagent|\bllm\b|langchain|crewai|autogen|chatbot|\brag\b|embedding|ai assistant", re.I),
}
ADD_CAP = {"quant": 60, "mcp": 40, "agents": 30}
DL_TARGET = {"quant": 12, "mcp": 8, "agents": 6}
PYPI_CURATED = {  # name -> category; verified via API below, dupes dropped
 "quantstats": "quant", "pyfolio-reloaded": "quant", "empyrical-reloaded": "quant",
 "zipline-reloaded": "quant", "bt": "quant", "ffn": "quant", "pandas-ta": "quant",
 "stockstats": "quant", "ta-lib": "quant", "finnhub-python": "quant",
 "polygon-api-client": "quant", "alpha-vantage": "quant", "tiingo": "quant",
 "fredapi": "quant", "nasdaqdatalink": "quant", "ib-async": "quant", "pybit": "quant",
 "binance-connector": "quant", "coinbase-advanced-py": "quant", "alpaca-trade-api": "quant",
 "quantlib": "quant", "riskfolio-lib": "quant", "skfolio": "quant", "pyportfolioopt": "quant",
 "fastmcp": "mcp", "langchain-mcp-adapters": "mcp", "mcp-server-fetch": "mcp",
 "mcp-server-git": "mcp", "mcp-server-time": "mcp", "mcp-server-sqlite": "mcp",
 "crewai": "agents", "agno": "agents", "autogen-agentchat": "agents", "camel-ai": "agents",
 "haystack-ai": "agents", "llama-index": "agents", "mem0ai": "agents", "letta": "agents",
}

def main():
    manifest = json.load(open(dp.MANIFEST))
    existing = {(x["ecosystem"], dp.norm(x["name"])) for x in manifest}
    # fix over-long license strings from main run (full license text -> short label)
    for x in manifest:
        if x["license"] and len(x["license"]) > 80:
            x["license"] = x["license"].split("\n")[0].strip()[:80]
    dp.scout_npm(); dp.scout_crates()
    # curated PyPI lookups
    verified = 0
    for name, cat in PYPI_CURATED.items():
        try:
            r = dp.get_json(f"https://packages.ecosyste.ms/api/v1/registries/pypi.org/packages/{urllib.parse.quote(name)}")
        except Exception as e:
            print("pypi curated lookup failed", name, e); continue
        if not r or dp.norm(r.get("name", "")) != dp.norm(name): continue
        verified += 1
        dp.add({"name": r["name"], "ecosystem": "pypi", "category": cat, "relevance": 3,
                "description": (r.get("description") or "")[:400],
                "url": r.get("registry_url") or f"https://pypi.org/project/{name}/",
                "repo": r.get("repository_url"), "license": r.get("licenses"),
                "pop": r.get("downloads") or 0,
                "pop_period": "downloads last month (ecosyste.ms)",
                "version": r.get("latest_release_number")})
    print(f"pypi curated verified {verified}/{len(PYPI_CURATED)}")
    stats = Counter(); added = []
    pool = []
    for c in dp.candidates.values():
        if c["category"] not in ADD_CAP: continue
        if (c["ecosystem"], dp.norm(c["name"])) in existing: stats["already_in_manifest"] += 1; continue
        if dp.is_dup(c): stats["dup_registry"] += 1; continue
        if not STRICT[c["category"]].search(f"{c['name']} {c['description']}"):
            stats["strict_filter_rejected"] += 1; continue
        c["score"] = math.log10(c["pop"] + 1) * 10 + c["relevance"] * 3
        pool.append(c)
    for cat, cap in ADD_CAP.items():
        lst = sorted([c for c in pool if c["category"] == cat], key=lambda c: -c["score"])[:cap]
        added += lst; stats[f"added_{cat}"] = len(lst)
    # crates license fill
    for c in added:
        if c["ecosystem"] == "crates" and not c.get("license"):
            try:
                d = dp.get_json(f"https://crates.io/api/v1/crates/{urllib.parse.quote(c['name'])}")
                ver = d["crate"].get("max_stable_version") or d["crate"].get("default_version")
                vinfo = next((v for v in d.get("versions", []) if v.get("num") == ver), (d.get("versions") or [{}])[0])
                c["license"] = vinfo.get("license"); c["version"] = vinfo.get("num", ver)
            except Exception as e:
                c["license"] = None
            time.sleep(0.35)
    # download batch per category, round-robin ecosystem
    downloaded = []
    for cat, target in DL_TARGET.items():
        by_eco = defaultdict(list)
        for c in sorted([x for x in added if x["category"] == cat], key=lambda x: -x["score"]):
            by_eco[c["ecosystem"]].append(c)
        queue = []
        while any(by_eco.values()):
            for eco in ("pypi", "npm", "crates"):
                if by_eco[eco]: queue.append(by_eco[eco].pop(0))
        got = attempts = 0
        for c in queue:
            if got >= target or attempts >= target * 2: break
            attempts += 1
            try:
                path, size, blocker, version, sha, abytes = dp.download_candidate(c)
            except Exception as e:
                path, size, blocker, version, sha, abytes = None, 0, f"metadata fetch failed: {e}", c.get("version"), None, 0
            c["downloaded_path"] = path; c["size_bytes"] = size
            c["dl_version"] = version; c["sha256"] = sha; c["archive_bytes"] = abytes
            notes = [n for n in (blocker, dp.license_note(c) if path else None) if n]
            c["blocker"] = "; ".join(notes) if notes else None
            if path:
                got += 1; downloaded.append(c)
                print(f"DL {c['ecosystem']} {c['name']} {version} {size}B lic={c.get('license')}", flush=True)
            else:
                print(f"SKIP {c['ecosystem']} {c['name']}: {blocker}", flush=True)
            if c["ecosystem"] == "crates": time.sleep(0.35)
        stats[f"downloaded_{cat}"] = got
    for c in added:
        if "downloaded_path" not in c:
            c["downloaded_path"] = None; c["size_bytes"] = 0
            ln = dp.license_note(c)
            c["blocker"] = "supplement: not in top download batch (rank cutoff; metadata scouted only)" + (f"; {ln}" if ln else "")
        if c.get("license") and len(str(c["license"])) > 80:
            c["license"] = str(c["license"]).split("\n")[0].strip()[:80]
    manifest += [{
        "name": c["name"], "url": c["url"], "ecosystem": c["ecosystem"], "category": c["category"],
        "description": c["description"], "popularity": {"downloads": c["pop"], "period": c["pop_period"]},
        "license": c.get("license"), "downloaded_path": c["downloaded_path"],
        "size_bytes": c["size_bytes"], "blocker": c["blocker"],
    } for c in added]
    manifest.sort(key=lambda x: (x["ecosystem"], -x["popularity"]["downloads"]))
    with open(dp.MANIFEST, "w") as f: json.dump(manifest, f, indent=1)
    dl_all = [x for x in manifest if x["downloaded_path"]]
    total = sum(x["size_bytes"] for x in dl_all)
    per_cat = Counter(x["category"] for x in manifest)
    per_eco = Counter(x["ecosystem"] for x in manifest)
    dl_cat = Counter(x["category"] for x in dl_all)
    with open(dp.REPORT, "a") as f:
        f.write("\n## Supplement — category balance (quant/mcp/agents)\n\n")
        f.write("Main-run popularity cap crowded out quant (3) / mcp (11). Supplement re-scouted npm+crates "
                "with a strict name+description category-token filter, deduped vs registry and the existing "
                f"manifest, plus {verified} API-verified curated PyPI quant/mcp/agent names via ecosyste.ms lookup "
                "(dupes dropped). Same quarantine/no-execution rules.\n\n")
        f.write(f"- Supplement pool stats: {dict(stats)}\n")
        f.write(f"- Added to manifest: **{len(added)}**; supplement downloaded: **{len(downloaded)}** "
                f"({sum(c['size_bytes'] for c in downloaded)/1e6:.1f} MB unpacked)\n")
        f.write(f"- **Final manifest: {len(manifest)} entries** — by ecosystem {dict(per_eco)}, by category {dict(per_cat)}\n")
        f.write(f"- **Final downloaded quarantined: {len(dl_all)}** — by category {dict(dl_cat)}; "
                f"unpacked total **{total} bytes = {total/1e9:.3f} GB**\n\n")
        f.write("| ecosystem | name | version | category | popularity | license | unpacked MB | path |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for c in sorted(downloaded, key=lambda x: (x["category"], -x["pop"])):
            f.write(f"| {c['ecosystem']} | {c['name']} | {c.get('dl_version')} | {c['category']} | {c['pop']:,} | "
                    f"{c.get('license')} | {c['size_bytes']/1e6:.2f} | `{c['downloaded_path']}` |\n")
    print(json.dumps({"stats": dict(stats), "added": len(added), "supp_downloaded": len(downloaded),
                      "manifest_total": len(manifest), "downloaded_total": len(dl_all),
                      "total_bytes": total, "per_cat": dict(per_cat), "per_eco": dict(per_eco),
                      "dl_cat": dict(dl_cat)}, indent=1))

if __name__ == "__main__":
    main()
