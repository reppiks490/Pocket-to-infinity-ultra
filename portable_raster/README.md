# Pocket portable native raster tools

Five fixed W82 native operations recovered: local heatmap SVG+PNG, line/area/bar/scatter SVG+PNG, normalized point drawing SVG+PNG, exact decoded PNG pixel audit, and exact same-size PNG comparison. The first three use the reviewed pure static SVG generators and installed Inkscape. The last two accept only bounded PNG bytes encoded in JSON and use installed Pillow; they report exact RGBA values, not perceptual similarity. No arbitrary SVG, path, URL, provider, or command is accepted.

Python 3.10+ required, plus the reviewed installed Inkscape and Pillow for applicable routes. Nothing installed or bundled. Re-verify on a trusted host; this is a local endpoint, not automatic host activation.

- List: `python3 -I -B portable_raster/native_raster.py list`
- MCP: `python3 -I -B portable_raster/native_raster.py mcp`
- Call: `printf '%s' '{"title":"Counts","rows":["A"],"columns":["B"],"values":[[42]]}' | python3 -I -B portable_raster/native_raster.py call pocket_native_heatmap`
- Test: `python3 -I -B portable_raster/verify_raster.py`
- Integrity: `cd portable_raster && sha256sum -c SHA256SUMS`

Original source files pinned in SOURCE_PROVENANCE.json; design_artifacts.py is the reviewed derivative with only generic executor wiring removed. The verification runs actual Inkscape raster output, independent pixel reads, and a controlled exact RGBA witness including transparent pixels. Count separately from web chart routes and prior local tools until catalog equivalence is reconciled.
