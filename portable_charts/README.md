# Pocket portable chart tools

Eight real first-party Pocket W82 chart capabilities recovered from the previously verified source archive: forest, regression, slope, waterfall, Pareto, calendar heatmap, radar and parallel coordinates. No hosted service, paid account, package installation, file selection, or external command is needed. Node 22+ recommended. This is a separate local stdio MCP endpoint; it does not claim automatic host activation or web deployment.

- Discovery: `node portable_charts/native_charts.mjs list`
- MCP: `node portable_charts/native_charts.mjs mcp`
- CLI: `printf '%s' '{"title":"Example","start":10,"items":[{"label":"Gain","value":5}]}' | node portable_charts/native_charts.mjs call pocket_native_plot_waterfall`
- Verify: `python3 -I -B portable_charts/verify_charts.py` (optional Inkscape rendering when already installed)
- Integrity: `cd portable_charts && sha256sum -c SHA256SUMS`

Outputs contain a self-contained SVG as base64, byte size, SHA-256, and chart-specific numerical results. Treat the data as literal input only. Inputs and output are bounded; no dynamic script loading or provider access. Source provenance distinguishes exact W82 derived source from earlier upstream hashes. Counts are separate from the original ULTRA offline inventory and W82 web routes; do not sum them until catalog equivalence is reconciled.
