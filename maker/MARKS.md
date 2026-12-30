# Engraved symbols, signs and controls

Three offline Maker tools share a library of 266 vector symbols. Select the operation in Maker, edit its sample and export a drawing. For the CLI, run from the repository root with Node 22 or newer. The `icon` enumeration in `describe` lists the available names.

```sh
node maker/cli.mjs describe mark.symbol
node maker/cli.mjs call mark.symbol <<'JSON'
{"icon":"arrow-up","size":14,"angle":90,"mirror":false}
JSON
node maker/cli.mjs call mark.plate <<'JSON'
{"icon":"cpu","size":24,"text":"Pocket Lab","face":"Simplex","capHeight":14,"width":150,"height":52,"margin":4,"hole":5}
JSON
node maker/cli.mjs pack > front-panel.zip <<'JSON'
{"steps":[{"id":"mark.panel","args":{"icons":["cpu","power","camera","mic","wifi","volume-2"],"size":9,"bore":6,"gap":2,"rows":2,"columns":3,"width":108,"height":56}}]}
JSON
node maker/tests/marks.mjs
```

## Reading the plan

Distances are millimeters, Y points up, and rectangular blanks start at the lower left. The first `outlines` entry of a sign or panel is its perimeter. The rest are 72-sided circles for mounting holes or bores. Cuts close implicitly. Engraving polylines stay open unless their endpoints coincide. The engine stores these in `folds` with `guide` set to `engrave`. Bind all three fields when passing geometry directly to `cad.svg`, `cad.dxf` or `cad.pdf`. The project ZIP exporter does this automatically. DXF uses CUT and ENGRAVE layers. The `strokeLength` total covers engraving travel with the pen down.

| Operation | Layout and checks |
|---|---|
| `mark.symbol` | Mirrors horizontally when requested, rotates by `angle` degrees counterclockwise (−360 to 360), then scales uniformly so the larger of the final width and height equals `size`. Its bounding box is centered on the origin. The arrow example points left. A single line can have zero width or height. There are no cuts. |
| `mark.plate` | Places two holes of diameter `hole` inset by `margin` from the top and sides, measured to the hole edge. A lower band fits a symbol on the left and a [letter.line](LETTER.md) inscription on the right. Edge, hole and label gaps are at least `margin`. The artwork shrinks uniformly when needed. Check `actualSize` and `actualCapHeight` before cutting. `centers` gives the holes and `iconStrokes` gives the number of leading symbol paths. |
| `mark.panel` | Each cell has a hole of diameter `bore` and a symbol above it. Supply exactly `rows × columns` icons, up to 64. Order runs left to right from the top row down. Each `stations` entry gives the bore and icon centers and the zero-based `firstStroke` index and `count` within the engraving paths. |

The example panel has 36 mm horizontal pitch and 28 mm vertical pitch. The first bore is at (18, 36.5) and its CPU symbol is centered at (18, 46). The last bore is at (90, 8.5). To change the hardware, allow a cell width of at least `max(size, bore) + 2 × gap` and height of at least `size + bore + 3 × gap`. The reserved square protects the icon even when the artwork is narrow. The panel refuses an undersized layout. It never reduces a requested bore diameter.

## Practical limits

- Blank dimensions, hole diameters and clearances accept 0.1–10,000 mm. Symbol size accepts 1–10,000 mm. Plate text uses 1–96 printable ASCII characters, including at least one visible character. Choose Simplex, Script, Gothic or Triplex. Cap height accepts 0.1–1,000 mm. Fitted artwork must still meet the minimums.
- A drawing accepts up to 512 paths per layer, 4,096 points per path and 16,000 points overall. Dense arrays may reach a drawing limit before reaching 64 cells. Split the job or choose simpler icons. PDF export has separate page and complexity limits.
- The drawing uses centerlines. Small round point marks become closed 16-segment rings of radius 0.32 source units before fitting. Curves and hole outlines use straight segments. Check real stock, tool diameter, kerf, legibility, control body clearance, and print scale independently. These tools generate geometry only.

## Sources and verification

The symbol geometry comes from [Feather v4.29.2](https://github.com/feathericons/feather/tree/1b002399e8758fb2bccea4d07312dc9e0f43dcb8). Keep the [MIT notice](symbol_data/LICENSE.txt) and [source records](symbol_data/source.json) with the data. The [lettering guide](LETTER.md) covers the bundled font credits. No network calls or installed typefaces are needed.

The test suite exercises all 266 symbols in rotated and mirrored drawings, signs and panels. It measures ink bounds, stroke lengths, hole radii, cell containment and ordering, rejects malformed and crowded layouts, and checks SVG, PDF and a DXF round trip for each example.
