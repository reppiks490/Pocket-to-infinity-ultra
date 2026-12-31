# Saffron S14 — bounded RGBA pixel-grid audit

Inspect a tiny explicit row-major RGBA asset (JSON array of #RRGGBBAA pixels) without an image decoder or image modification. Reports exact palette and counts, alpha classes, visible and fully opaque bounding rectangles, aspect ratio and SHA-256 of ordered raw RGBA bytes. Fully transparent RGB values remain distinct and included in byte digest; no false equivalence from visually similar transparency. This is a metadata companion, not PNG decoding, image rendering, resize, cropping or visibility against a composited background. Bounding rectangles are half-open [left,top,right,bottom]; null if no matching pixels. The example is an original synthetic 3x2 RGBA bitmap grid.

```sh
python3 rgba_audit.py < example.json
python3 -m unittest -v test_rgba.py
```

Max 32×32 pixels, 65,536 input bytes, exact dimensions, four 8-bit channels per pixel. No external media/assets, packages or network. Python 3.12.16 eight actual CLI tests after missing-script red cover partial/opaque alpha, transparent RGB identity, canonical case, bounds, dimensions, counts, color refusal and raw order hash. No rendered accessibility or native Pocket use.
