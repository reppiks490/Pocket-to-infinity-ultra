# Offline lettering

Five commands lay out vector lettering and engraving guides. They use millimeters and work with the same JSON inputs in the Maker page, CLI and local MCP server. Their complete examples and constraints are in `letter.mjs`. Run from the repository root with Node 22 or newer.

```sh
node maker/cli.mjs describe letter.tag
node maker/cli.mjs call letter.tag <<'JSON'
{"text":"Pocket 42","face":"Simplex","capHeight":6,"width":64,"height":20,"hole":4,"margin":3}
JSON
node maker/tests/letter.mjs
```

## Choose a layout

| ID | Purpose | Inputs and interpretation |
|---|---|---|
| `letter.line` | Draw text on a straight baseline | `align` sets the left, center or right anchor at x = 0 using total character advances, including spaces. `tracking` adds extra space between characters. The baseline is y = 0. |
| `letter.arc` | Bend a line of text around a circle | `radius` measures the baseline from the origin. `angle` centers the string clockwise from twelve o’clock. Each point maps to a radius offset by its vertical coordinate. Long lines are subdivided into chords covering at most three degrees each. A full turn or a descender through the center is refused. |
| `letter.tag` | Design a hanging tag with a drilled hole | The rectangular blank has `width` × `height`. The hole is at the left, centered vertically. `hole` is its diameter. `margin` gives the edge and text clearances. The actual ink bounds are centered in the remaining rectangle, shrinking uniformly if needed. |
| `letter.serial` | Number a set of rectangular labels | `start` is the first nonnegative integer. Each number is padded to `digits`, then prefixed with `prefix`. Up to 48 labels fill rows from upper left with `columns` per row and a `gap` in between. The most constrained label determines the common scale. Overflow beyond the selected digits is refused. |
| `letter.dial` | Draw a circular scale with a center bore | `angle` is the first major tick clockwise from twelve. `sweep` spans `divisions` equal intervals. Major ticks occur every `majorEvery` intervals, including both ends. Their values begin at `start` and rise by `step`. Labels stay upright. Conservative enclosing circles screen for overlap with neighbors and the bore. `bore` is a diameter. |

Every result contains `outlines` for closed cuts and `folds` for open engraving strokes. Maker marks these guides as continuous engraving strokes when it exports a lettering design. In a manual chain, bind both fields to the downstream CAD command and set `guide` to `engrave`. DXF stores them on the ENGRAVE layer. `strokeLength` sums polyline distances in those strokes and includes dial marks. It excludes the cut perimeter and travel with the pen raised. Positions use positive Y upward. Rectangular plate coordinates start at the lower left.

Select `Simplex`, `Script`, `Triplex` or `Gothic`. Each face includes all 95 printable ASCII characters. Use visible text. Spaces contribute advance. The font’s reference cap height is 21 design units. Actual glyphs may overshoot, descend below the baseline or extend past their advance, especially in Script. The stroke forms in Triplex and Gothic can include many adjacent marks. Layouts have a common limit of 512 strokes and 16,000 total vertices. The calculated gaps apply to stroke centerlines. Allow for the physical line width and material response separately. Circles use 72 segments. These designs produce geometry only.

## Bundled data and credits

The four JHF files were obtained as data from [kamalmostafa/hershey-fonts at commit 1356bf2f83d380fcef68c887e88675eb9d445d86](https://github.com/kamalmostafa/hershey-fonts/tree/1356bf2f83d380fcef68c887e88675eb9d445d86/hershey-fonts) via GitHub. Only the independently licensed glyph data is embedded. Pocket’s decoder and layout code require no upstream software. The following table connects each face to its original file.

| Face | File | Original bytes |
|---|---|---:|
| Simplex | `rowmans.jhf` | 3,470 |
| Script | `scripts.jhf` | 5,528 |
| Triplex | `rowmant.jhf` | 9,116 |
| Gothic | `gothiceng.jhf` | 10,076 |

The complete files are stored as escaped strings in `letter.mjs`. Printable glyphs occupy the first 95 positions in each file. Position 96 is preserved in the data and unavailable as input. The [source receipt](letter_data/source.json) records original bytes, blob IDs, SHA-256 sums and pinned links. The hash for upstream COPYING identifies the complete upstream file. The local [license notice](letter_data/LICENSE.txt) is the excerpt covering JHF data with indentation normalized. The same notice travels with the module and bundled worker. Keep it with the data in redistributions and avoid conversion to NTIS format.
