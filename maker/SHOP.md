# Maker workshop guide

Use the **Shop** group to turn dimensions into cut lists, paper nets, hole patterns and stock estimates. **Projects** includes a complete bookcase layout and a bored gear. All calculations run locally. Every tool has a working example and a closed input schema. From the repository root, inspect one with `node maker/cli.mjs describe shop.guillotine`.

Unless a field specifies otherwise, drawings use millimeters, areas use square millimeters and angles use degrees. The positive Y axis points up in the underlying design. An `outlines` array holds closed loops. A `folds` array holds open marks, which may be centerlines or guides. Circles and curved edges are approximated with straight segments. Dimensions refer to the nominal design. Kerf changes the stock plan only where a tool explicitly accepts it.

## From seven panels to a purchase estimate

Enter a 760 × 1200 × 280 mm bookcase with three shelves. Select 18 mm material, 1220 × 2440 mm sheets, 10 mm margins and 3.2 mm kerf.

```sh
node maker/cli.mjs call project.bookcase <<'JSON'
{
  "width":760, "height":1200, "depth":280, "thickness":18, "shelves":3,
  "sheetWidth":1220, "sheetHeight":2440, "margin":10, "kerf":3.2,
  "rotate":true, "price":48
}
JSON
```

The result contains two 280 × 1200 mm sides and five 280 × 724 mm decks, including the top and bottom. Equal openings are 277.5 mm high. Net material is 1,685,600 mm². All seven pieces fit one sheet. The estimate is 48 in the currency used for `price`. Enter a price per sheet with at most two decimal places. Price covers sheets only. The model assumes inset decks with square ends, full-height sides and an open back. It makes no allowance for joints, a plinth, fasteners or reinforcement.

For a sequence of straight through-cuts use the following two steps. They also work under **Project steps · JSON** in the browser. The reference `0.parts` passes the first result's parts list directly to the second operation.

```sh
node maker/cli.mjs chain <<'JSON'
{
  "steps":[
    {"id":"shop.bookcase","args":{"width":760,"height":1200,"depth":280,"thickness":18,"shelves":3}},
    {"id":"shop.guillotine","args":{"sheetWidth":1220,"sheetHeight":2440,"margin":10,"kerf":3.2,"rotate":true},"bind":{"parts":"0.parts"}}
  ]
}
JSON
```

This plan uses ten cuts. The program accounts for 26,629.12 mm² of kerf, plus 1,191,770.88 mm² left in remnants after the margins have been trimmed. To save a complete bundle, run `node maker/cli.mjs pack < plan.json > bookcase.zip` using the JSON above and a new output filename. Large drawings can exceed the 32-page PDF limit. Check the receipt's `skipped` array for omitted formats. When printing a full-size template, select 100% scale and measure the 50 mm line.

## Stock and cutting

| Tool | Working assumptions and outputs |
| --- | --- |
| `shop.bookcase` | Accepts 0–92 interior shelves. The top and bottom count as decks. Width must accommodate two sides. Height must leave space between decks. |
| `shop.nest` | Tries six rectangular layouts, allowing 90° rotation when requested. The preference is fewer sheets, then a lower occupied height on the last sheet. Set `rotate` to false when each part must follow the stock grain. |
| `shop.guillotine` | Tries 16 slicing layouts. Each cut spans its current parent rectangle. Chooses fewer sheets, then shorter total cut length. A nonzero remainder needs space for a full kerf. |
| `shop.bars` | Trims both ends of each bar and charges one kerf between adjacent pieces. Returns start offsets and leftover lengths. A bounded search checks whether fewer bars suffice. A false `proven` means the reported count is feasible and `lowerBound` may be smaller. |
| `shop.bands` | Computes core dimensions and tape length for selected finished edges. Fit the horizontal strips first so vertical strips cover their ends. Trim applies at both ends of every strip. Use `parts` for the resulting core sizes. |
| `shop.finish` | Calculates coated face and optional edge areas in m². Specify coverage in m² per liter, number of coats, waste percentage and can volume. For the bookcase above, two faces and all edges, two coats, 11 m²/L and 12% waste require about 0.745 L. |
| `shop.roll` | Uses annular cross-sectional area divided by sheet thickness. Assumes uniform winding and ignores air gaps. Mass in kg excludes the core. Enter grammage in g/m². |
| `shop.stack` | Returns nominal gap and worst-case limits after subtracting repeated components from an opening. `within` means the whole interval fits, `outside` means no overlap, and `overlap` means only part fits. The separate root-sum-square comparison assumes independent errors. |

Sheet planners use `parts` with unique names, width, height and quantity. The bar planner uses `pieces` with unique names, length and quantity. Both allow up to 96 physical pieces per call. The through-cut and bar planners use integer micrometers internally. Provide millimeters with at most three decimal places. Both sheet algorithms are heuristics.

In a placement, `sheet` and `copy` start at 1. Coordinates are local to the sheet, measured from its lower left corner before trimming. Drawing outlines stack sheets vertically by adding `(sheet − 1) × sheetPitch` to Y. Gross utilization includes the discarded margin. For an exact cut sequence, start with the trimmed rectangles listed by `roots`. Follow `cuts` in array order. Measure `offset` along `axis` from the lower coordinate of `source`. The near side becomes `keep`. The kerf follows it, and the far side becomes `rest`. Zero means no offcut remains. Final IDs identify placed panels and remnants.

## Templates, folds and surface development

| Tool | How to use the drawing |
| --- | --- |
| `shop.bend` | Supply virtual outside leg lengths, inside radius and measured K factor. The angle is the change from flat. Allowance equals the angle in radians times the neutral-axis radius. The guide marks the bend center. |
| `shop.carton` | Four side panels, meeting end flaps, dust flaps and a tapered side seam. The tab must be narrower than the panel width and height. |
| `shop.tray` | Fold four walls around the base. Two tabs must fit along the depth. Tab width must be smaller than wall height. |
| `shop.envelope` | Overlap is the distance each flap extends past the center. Keep it below half the shorter pocket dimension. |
| `shop.cone` | An annular sector for a conical side wall. Set the top radius to zero for a pointed cone. Base radius must exceed the top by at least 0.01 mm. Area uses true arcs. |
| `shop.miter` | Wrap a sinusoidal edge around a cylinder. Angle is measured from square. Length follows the axis and must keep the shortest edge positive. The seam is at the longest point. |
| `shop.gores` | Produces one approximate flexible panel for a sphere. Use `copies` for the number to repeat. The guide follows a meridian. |
| `shop.transition` | Unfold aligned regular polygon ends. Enter side lengths, vertical height and 3–96 sides. The larger base faces the longer edges. |
| `shop.unfold` | Supply 3–128 alternating vertices along two boundaries in 3D. Each successive triple defines a triangle. Shared edges become folds. Split the strip at a seam if the flat outline intersects itself. |

Cartons, trays and envelopes assume thin stock. Add material and seam allowances where needed. A cone or polygon transition describes the side surface only.

## Frames, panels and fitting

| Tool | How to interpret dimensions |
| --- | --- |
| `shop.frame` | Enter the clear opening and rail width. Returns four 45° rails and their outside long-point lengths for the bar planner. |
| `shop.moulding` | Draw a regular ring of 3–96 rails. Apothem is the center-to-inner-flat distance. Miter is measured from square. The long-point stock estimate rounds up to 0.001 mm for the bar planner. The drawing retains the calculated geometry. |
| `shop.arch` | Equal annular segments. Joint width is measured along the inner arc. Half a joint remains at each end. |
| `shop.tiles` | Center full tiles between equal border cuts. The joint area covers internal gaps. Reserve perimeter expansion gaps separately. |
| `shop.box_joint` | Produces two complementary finger edges. The finger count specifies projections on the first board. Use a test piece to determine clearance. |
| `shop.dividers` | Use the drawer's interior dimensions and 2–32 rows and columns. Flip one set of half-depth slotted strips when assembling. |
| `shop.coupon` | Slots step through widths on both sides of the nominal thickness. The nominal slot number starts at 1 from the left. |
| `shop.bolts` | Specify diameters for the plate, center bore, bolt circle and holes. Phase increases counterclockwise. `web` is the nearest gap between neighboring hole rims. |
| `shop.pegboard` | Fits a centered grid, with an optional half-pitch shift on alternate rows. Edge clearance is measured from the hole rim. Open fraction uses the true circle area. |
| `shop.honeycomb` | Fits only complete hexagons. Width and reserved web are measured across the flats. |
| `shop.hinge` | Left or right edge cup centers. End offset is measured to the center. Setback is measured to the rim. Hardware determines depth. |
| `shop.fretboard` | Equal divisions per octave, scale length and nut and bridge widths define a tapered board. The marks are fret locations. Limit the design to five octaves and 128 frets. |
| `shop.stitch` | Supply a closed seam centerline without a repeated endpoint. Offset is a fraction of one pitch. The tool draws the punch holes only. |

Pegboard, honeycomb, tile and stitch layouts have a 500-item drawing cap. The stitch layout requires at least three holes. The exported drawing contains only the geometry the tool generated. Check scale and fit before transferring a pattern to material.

## A second project using solid geometry

```sh
node maker/cli.mjs call project.gear <<'JSON'
{"teeth":20,"module":2,"pressureAngle":20,"bore":12,"height":9,"density":1.24}
JSON
```

The example has a 40 mm pitch diameter, a 12 mm nominal bore and a modeled mass of about 12.398 g. Density is in g/cm³ and assumes solid fill. The mesh uses a polygonal bore. The tool checks indexed closure and compares mesh volume with cross-sectional area times height. Shape assumptions and tooth limits are described in [SKETCH.md](SKETCH.md). See [SOLID.md](SOLID.md) for the mesh diagnostics. These are concept dimensions. Check clearances and the mating part independently.

Run `node maker/tests/shop.mjs` for the workshop controls and `node maker/tests/projects.mjs` for project-level checks. Both use synthetic inputs, built-in Node modules and the local Maker sources.
