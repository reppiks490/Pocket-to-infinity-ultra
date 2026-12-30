# Deploy instructions for Dà (Muse has no chatgpt.site account access)
Finding: bundled app/Pocket-Galaxy.html is byte-identical to live /offline.html (sha256 d7c03657…) and already contains correct links (/pocket.zip, /offline.html, /api/galaxy, /.well-known/ai-catalog.json, /openapi.json) with zero broken /api/catalog or /downloads links. Live / also contains no broken links in static HTML. So the stale v2.3 panel text seen in browser exploration is NOT in this source — it likely lives in the hosted site's server/panel config or an older deployed build.
To fix:
1. Replace hosted /.well-known/ai-catalog.json with site-fix/ai-catalog.json.
2. Replace hosted /openapi.json with site-fix/openapi.json.
3. Set AI panel copyable instruction to site-fix/AI-PANEL-INSTRUCTION.txt; Download panel links per site-fix/DOWNLOAD-LINKS.md.
4. Fix or remove POST /api/invoke (timed out at 20s twice in verification; GET endpoints all fast).
5. If panel still shows v2.3 /api/catalog/* text, redeploy site from app/Pocket-Galaxy.html (copy in site-fix/) — that source is already correct.
