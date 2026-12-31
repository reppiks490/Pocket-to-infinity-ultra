# Saffron S16 — opaque design-token contrast matrix

Check explicitly specified foreground/background pairs across a palette before selecting visual design tokens. Uses opaque 8-bit sRGB linearization, relative luminance weights 0.2126/0.7152/0.0722, and (lighter + 0.05)/(darker + 0.05). Thresholds are supplied by the caller; comparison uses the unrounded floating-point ratio; displayed ratios are rounded to nine decimal places.

```sh
python3 palette.py < example.json
python3 -m unittest -v test_palette.py
```

The example compares gray #777777 against white (4.478089454, below chosen 4.5), and white against black (21, meets chosen 4.5). Exit 0 means an evaluated report, even if any pair misses its target. Exit 2 means invalid or unsupported input. Max input 65,536 bytes, 128 colors, 256 pairs. Only opaque #RRGGBB accepted. No interpretation of CSS, transparency/compositing, gradients, text size, focus indicators, animation, actual rendering, mobile layout, or accessibility compliance. This complements rather than substitutes for UI tests; S17 can use the synthetic values in a measured rendering when available.

Python 3.12.16, seven actual subprocess tests of the CLI cover reference values, equal luminance, comparison before rounding, missing token, alpha refusal, invalid threshold and duplicate IDs. Their initial red run failed because the script did not exist; final tests passed. No whole-project test or native host invocation.
