#!/usr/bin/env python3
"""ULTRA Phase 2 keyless gateway clients (wired 2026-12-29).

Genuine public/no-auth routes only. Each client optionally upgrades itself
if Dà later supplies a free key via the named environment variable
(secure connector flow; never hard-code a key here).

Gateways:
  Firecrawl  keyless /v2/search, /v2/scrape, /v2/parse (per-IP daily cap;
             crawl/map/monitor/batch/agent still need a free key)
             env upgrade: FIRECRAWL_API_KEY (free 1,000 credits/mo)
  Tavily     keyless /search, /extract via X-Tavily-Access-Mode: keyless
             (crawl/map/research need a free key)
             env upgrade: TAVILY_API_KEY (free 1,000 credits/mo)
  CoinGecko  keyless public API ~5 calls/min shared IP, attribution req.
             env upgrade: COINGECKO_DEMO_API_KEY (free Demo 100/min, 10k/mo)
  Scite      public Papers + Tallies endpoints, no key.
             (search/collections/assistant/MCP need paid Basic/Pro)

Usage: gateway_keyless.py <firecrawl-search|tavily-search|coingecko-ping|scite-tally> [arg]
"""
import json, os, sys, urllib.request, urllib.error

UA = {"User-Agent": "pocket-to-infinity-ultra/1.0", "Content-Type": "application/json"}

def call(method, url, body=None, headers=None):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, method=method, headers=h,
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error_body": e.read().decode()[:500]}

def firecrawl_search(query, limit=5):
    h = {}
    if os.environ.get("FIRECRAWL_API_KEY"):
        h["Authorization"] = "Bearer " + os.environ["FIRECRAWL_API_KEY"]
    return call("POST", "https://api.firecrawl.dev/v2/search",
                {"query": query, "limit": limit}, h)

def firecrawl_scrape(url):
    h = {}
    if os.environ.get("FIRECRAWL_API_KEY"):
        h["Authorization"] = "Bearer " + os.environ["FIRECRAWL_API_KEY"]
    return call("POST", "https://api.firecrawl.dev/v2/scrape",
                {"url": url, "formats": ["markdown"]}, h)

def tavily_search(query, max_results=5):
    h = {"X-Tavily-Access-Mode": "keyless"}
    if os.environ.get("TAVILY_API_KEY"):
        h = {"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]}
    return call("POST", "https://api.tavily.com/search",
                {"query": query, "max_results": max_results}, h)

def tavily_extract(urls):
    h = {"X-Tavily-Access-Mode": "keyless"}
    if os.environ.get("TAVILY_API_KEY"):
        h = {"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]}
    return call("POST", "https://api.tavily.com/extract", {"urls": urls}, h)

def coingecko(path):
    """path e.g. 'ping', 'coins/markets?vs_currency=usd&per_page=5', 'search/trending'"""
    h = {}
    if os.environ.get("COINGECKO_DEMO_API_KEY"):
        h["x-cg-demo-api-key"] = os.environ["COINGECKO_DEMO_API_KEY"]
    return call("GET", "https://api.coingecko.com/api/v3/" + path.lstrip("/"), None, h)

def scite_tally(doi):
    return call("GET", "https://api.scite.ai/tallies/" + doi)

def scite_paper(doi):
    return call("GET", "https://api.scite.ai/papers/" + doi)

if __name__ == "__main__":
    cmd, arg = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    fn = {"firecrawl-search": lambda: firecrawl_search(arg or "ES futures", 1),
          "tavily-search": lambda: tavily_search(arg or "ES futures", 1),
          "coingecko-ping": lambda: coingecko("ping"),
          "scite-tally": lambda: scite_tally(arg or "10.1038/171737a0")}[cmd]
    status, payload = fn()
    print(json.dumps({"http_status": status,
                      "payload_preview": json.dumps(payload)[:600]}, indent=1))
