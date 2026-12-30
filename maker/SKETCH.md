# Pocket Maker sketch guide

Sketch tools take millimetres and angles in degrees, measured counterclockwise
from the positive x axis. All 34 operations run in local JavaScript. Run these
commands from `maker/` using Node 22 or newer.

## Weigh a plate before making it

A rounded 80 × 44 mm panel with a 4 mm thickness and density 1.24 g/cm³ has
a calculated mass of about 17.18 g using eight segments per corner. A
denser tessellation gives a closer approximation to the curved corners.
The computation assumes a uniform solid with no holes or infill.

```sh
node cli.mjs chain <<'EOF'
{"steps":[
  {"id":"sketch.rounded","args":{"width":80,"height":44,"radius":8,"steps":8}},
  {"id":"solid.extrude","args":{"height":4},"bind":{"profile":"0.profile"}},
  {"id":"solid.mass","args":{"density":1.24},"bind":{"mesh":"1"}}
]}
EOF
```

This passes the generated outline to the extruder and the resulting indexed
mesh to the mass calculation. The returned centroid is at the centre of
the panel, 2 mm above the drawing plane. To package the model, end the
plan after the extrusion and use `node cli.mjs pack` with output redirected
to a new ZIP file.

## Design a mechanism

```sh
node cli.mjs describe sketch.gear_pair
node cli.mjs call sketch.belt <<'EOF'
{"radiusA":12,"radiusB":30,"spacing":100,"steps":48}
EOF
```

The second example needs 335.196 mm of pitch length by the analytic
open-belt equation. The pitch circles have 159.260° and 200.740° of wrap.
The sampled outline approximates this centreline. Allow separately for
belt thickness, stretch and adjustment.

| Operation | How to use the result |
|---|---|
| `sketch.gear` | Set module in mm per tooth and pressure angle in degrees. The flank follows the involute from the base circle or root radius, whichever is larger. The root transition is radial and both lands are chords. |
| `sketch.gear_pair` | Phase two outlines from a driver angle. Centre distance is module times half the sum of tooth counts. Speed ratio is driven angular speed divided by driver speed, so its sign is negative. |
| `sketch.rack` | Match the pinion's module and pressure angle. The teeth have pitch π times module and stand 2.25 modules above the backing strip. |
| `sketch.cam` | Choose rise, high dwell and fall angles for a radial point follower. The unused angle becomes low dwell. The lift follows a cycloidal displacement law. |
| `sketch.belt` | Supply pitch radii and centre spacing. The pulley centres are on the x axis and the belt is uncrossed. |
| `sketch.linkage` | Trace a four-bar coupler with the crank at the origin and rocker pivot on positive x. The pen offset is relative to the crank pin, along and left of the moving link. The branch selects the rocker joint on either side of the crank-pin to rocker-pivot line. |
| `sketch.intersections` | Solve a two-distance joint constraint on circles centred at a and b. The first solution lies to the left when travelling from a to b. |
| `sketch.tangents` | Find the two circle contact points visible from an exterior point and their shared straight-line distance from that point. |

Gear outlines are geometric concepts. The pair rejects tooth counts
below the nominal full-depth unshifted undercut threshold
`ceil(2 / sin(pressureAngle)²)`. The single gear allows smaller counts
for sketching. The contact ratio is theoretical. Root fillets, manufacturing
tolerance, tooth clearance adjustments, wear, loads and interference need
separate assessment. A four-bar trace requires strict intersection of
the two joint circles over the entire crank revolution, including between
samples. This is checked analytically at both distance extrema.

## Choose the right shape

| Operation | Geometry |
|---|---|
| `sketch.rounded` | Centred rectangular panel with radius less than half the shorter side. |
| `sketch.slot` | Horizontal capsule from overall length and diameter. |
| `sketch.keyhole` | Circular head at the origin and smaller neck cap above it. Length is the distance between centres. |
| `sketch.ellipse` | Horizontal and vertical semi-axes. Use a step count divisible by four to include all four extremes. |
| `sketch.polygon` | Regular polygon from the number of sides and circumradius. |
| `sketch.star` | Alternating outer and inner radial vertices. |
| `sketch.rosette` | Lobes described by a cosine variation in radius. Six or more samples per lobe are required. |
| `sketch.arc` | Three non-collinear points specify a circular arc including the middle point. |
| `sketch.spiral` | Archimedean spiral with constant radial increase per revolution. |
| `sketch.spline` | A clamped B-spline with a uniform knot sequence. Degree 2 through 5. The curve meets the first and last control points. |
| `sketch.interpolate` | A natural cubic spline through every listed point, using chord-length spacing. Sharp turns can overshoot. |
| `sketch.biarc` | Join two directed endpoints using a tangent pair of arcs. The two tangent control distances are equal. Near-straight sections become lines. |

Closed shapes return a `profile` with no repeated endpoint. Most open
paths return a `curve`. The four-bar trace repeats its starting point to
show a complete cycle. Convert a path to a closed profile only after
checking that its endpoints, closure and self-intersections are suitable.
`solid.extrude` accepts simple profiles up to 512 points. Reduce the step
count if a design exceeds that limit. A sketch can contain up to 4,096
points subject to the individual tool's bounds.

## Cut, position and measure

| Operation | Geometry and limits |
|---|---|
| `sketch.hull` | Find the convex boundary of an unordered point cloud, discarding duplicate and redundant collinear points. |
| `sketch.transform` | Scale about the origin, rotate, then translate. A single negative scale mirrors the shape. |
| `sketch.offset` | Move each straight edge out by the given signed distance with miter joins. Inward movement stops before any side disappears. |
| `sketch.fillet` | Round every corner with a tangent circular arc. Adjacent tangent trims must leave a straight segment. |
| `sketch.chamfer` | Cut each corner by a fixed distance along both adjacent edges. |
| `sketch.clip` | Intersect two convex profiles. A line or point of contact alone is refused. |
| `sketch.voronoi` | Intersect a convex window with one bisector half-plane per neighbour. The result belongs to the selected site. |
| `sketch.minkowski` | Take the convex hull of all pairwise sums of a point set and tool footprint. Concavities are filled. |
| `sketch.register` | Match paired landmarks with a translation, rotation and uniform scale in least squares. Report the RMS mismatch in target units. Reflection is excluded. |
| `sketch.measure` | Integrate a simple polygon for area, perimeter, centroid and centroidal second moments in mm⁴. The product moment uses the positive integral of xy. |
| `sketch.box` | Enclose a point cloud with a minimum-area rectangle chosen over the hull's edge directions. Ties may give different optimal angles. |
| `sketch.locate` | Classify a point, then find its nearest boundary point and distance. The edge index starts at zero. |
| `sketch.circle_fit` | Estimate a circle from measured points by algebraic least squares. Radial residuals are positive outside the fitted circle. |

Offsets, fillets, chamfers and clipping require strictly convex input.
Voronoi windows have the same constraint. Use simple polygons without
holes for measurements. Extremely short edges, self-contact and poorly
resolved corners can be rejected by the numerical tolerance. Calculations
use finite double precision, with a minimum distance tolerance of 10⁻⁹ mm
for polygon checks, increased for larger coordinates or extents.

## Reproduce the checks

```sh
node tests/sketch.mjs
node tests/sketch.mjs --reference
```

The default suite checks examples and refusals, then extrudes all 23
closed example outlines. It requires a closed surface and checks that
volume equals area times height and that surface area equals twice the
profile area plus perimeter times height.

The optional reference run uses a fixed Python program, NumPy and SciPy
already on the host. It generates 108 deterministic cases covering convex
hulls, minimum rectangles, circle fits, landmark registration, B-splines,
natural cubic interpolation, catenaries, Voronoi cells and convex clipping.
Comparisons use absolute and relative tolerances of 10⁻⁸. No reference
package is needed by the browser, CLI or MCP operations. This module
contains original project source and uses the repository's licensing terms.
