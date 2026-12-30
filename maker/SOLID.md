# Solid modeling and inspection

Maker includes 27 local operations for indexed triangle meshes. All geometry is first-party JavaScript. No geometry package, service, machine driver or installer is needed. The same modules run in the offline workbench and the Node CLI.

A mesh is an object with `vertices` and `faces`. Each vertex holds three coordinates in millimeters. Each triangle holds three zero-based indices with counterclockwise winding seen from outside. Positive Z points up. Angles are degrees. Area and volume use mm² and mm³. Mesh outputs can feed any mesh input without conversion.

## Probe a spacer

This plan makes a 32-sided hollow cylinder 8 mm high, with inner radius 2 mm and outer radius 8 mm. The second step measures the material along a horizontal ray.

```json
{
  "steps": [
    {
      "id": "solid.revolve",
      "args": {
        "profile": [[2, 0], [8, 0], [8, 8], [2, 8]],
        "segments": 32
      }
    },
    {
      "id": "solid.thickness",
      "bind": {"mesh": "0"},
      "args": {"origin": [-20, 0, 4], "direction": [1, 0, 0]}
    }
  ]
}
```

The probe crosses two 6 mm walls separated by a 4 mm gap. The circular approximation is inscribed in the nominal radii. A probe rotated halfway between two vertices will measure a slightly smaller diameter. Use more segments when the difference matters.

To estimate mass, bind the same result to `solid.mass` with `density` in g/cm³. The calculation assumes completely filled, uniform material. It integrates signed tetrahedral moments of the mesh and returns the centroid and the centroidal inertia tensor in g·mm², resolved along global axes. An infill percentage, a real batch density or a production tolerance must be evaluated independently.

## Choosing an operation

| Tool | Use and assumptions |
| --- | --- |
| `solid.extrude` | Extrude a simple XY contour upward. Ear clipping accepts concavities, collinear edge points and an optional closing point. Holes require another construction. |
| `solid.revolve` | Sweep a closed radius and Z contour about the Z axis. A hollow part has strictly positive radii. For a solid center, close with a single edge on the axis. |
| `solid.loft` | Bridge two contours with equal point counts. Point zero marks the seam. Correspondence follows counterclockwise winding in both planes. |
| `solid.sweep` | Transport a circular section along an open centerline. Vertex rings are joined by straight facets. Use gradual bends. |
| `solid.icosphere` | Generate a triangulated sphere by refining and radially projecting a regular icosahedron. Depth zero has 20 faces. Each step quadruples this count. |
| `solid.relief` | Raise a height grid above a flat base and close the perimeter. Grid entries are nonnegative. Each row advances along positive Y. |
| `solid.hull` | Construct an incremental convex envelope of up to 512 noncoplanar points. Vertices within a scale-dependent tolerance of a plane can be treated as coplanar. |
| `solid.isosurface` | Extract the boundary of grid values above a threshold with marching tetrahedra. Supply the rectangular grid in Z, Y, X order. Use a threshold between sample values. Border intersections leave an open surface. |
| `solid.transform` | Scale, rotate in X, Y, Z order about the origin and translate. An odd number of negative scales triggers a winding correction. |
| `solid.weld` | Snap to the nearest grid coordinate and merge matching cells. This changes dimensions. Nearby points on opposite sides of a rounding boundary can remain separate. Duplicate triangles and collapsed faces are removed. |
| `solid.orient` | Propagate winding along edges of orientable surfaces. Each closed component is flipped to positive volume independently. Avoid nested cavity shells. |
| `solid.component` | Extract all triangles connected by edges to a selected triangle and compact the vertex list. |
| `solid.subdivide` | Refine triangles with shared edge midpoints, preserving the faceted shape. |
| `solid.smooth` | Move interior vertices toward their neighbors with pinned boundaries. Expect shrinkage. Inspect the result again. |
| `solid.trim` | Keep the half above a Z plane, including the plane. The open cut receives no cap. |
| `solid.audit` | Measure bounds and detect invalid topology. The closed flag requires no boundary edges, disconnected vertex fans, duplicate faces, collapsed faces, winding conflicts or overused edges. Components and unused vertices are reported separately. Bounds include all vertices. |
| `solid.mass` | Integrate signed volume, mass, center and tensor on one closed outward shell. |
| `solid.section` | Extract indexed intersection segments at a plane. Fully coplanar triangles are ignored. Adjacent noncoplanar triangles can contribute an edge on the plane. Segment order has no traversal meaning. |
| `solid.normals` | Compute unit triangle normals and area-weighted vertex normals. An undefined vertex direction yields the zero vector. |
| `solid.creases` | Identify mesh boundaries, singular edges and creases with an angle between incident normals above or equal to a chosen threshold. |
| `solid.project` | Build an orthographic wireframe from a view and an up vector. Depth increases toward the viewer. Includes hidden edges. |
| `solid.nearest` | Find the nearest surface point by checking each triangle interior and clamped edge projections. |
| `solid.raycast` | Locate the first forward hit from either side. Parallel triangles are skipped. |
| `solid.overhang` | Identify downward-facing triangles whose overhang exceeds the allowed angle from vertical. Excludes faces flat on the bed. Projected areas are summed, including any overlap. |
| `solid.edge_path` | Compute a shortest path constrained to mesh edges with Dijkstra’s algorithm. A path across triangle interiors could be shorter. |
| `solid.interference` | Compare closed parts for surface contact, containment and material overlap. Witness face indices refer to the left then right mesh. |
| `solid.thickness` | Report all forward material and air intervals along an exterior ray. Distances are measured in mm from the origin. Grazing or coplanar probes can be refused. Offset the probe and inspect adjacent samples. |

## Interpretation and limits

A closed flag establishes indexed topology. Check separately for physical clearance and self-intersection. A signed volume from an open or inconsistently wound mesh is unsuitable for metrology. The mass, interference, thickness and overhang tools require a single embedded outward shell per input. Loft and bent sweep construction checks for crossings of nonadjacent triangles. Triangles sharing an index are excluded from that crossing test.

Interference checks first look for triangle contact using separating axes. With disjoint surfaces the signed solid angle distinguishes interior material from open space, including a through bore. With contact, convex parts within the comparison budget are classified using supporting planes and edge cross products. A sample strictly inside the opposite part also witnesses overlap. Ambiguous contact can return `indeterminate`. Treat that as requiring more inspection. Containment in solid material counts as interference even if the two surfaces never meet. The reported tolerance is a floating-point comparison threshold. It does not represent manufacturing clearance or minimum fit.

Each mesh supports 12,000 vertices and 24,000 faces. Contours support 3–512 points, plus a repeated first point if desired. Two-part interference supports at most four million triangle pairs and 100,000 close pair checks. Other checks have work limits to keep pathological inputs bounded. Reduce tessellation or scale poorly conditioned geometry if an operation refuses. The shared gateway and offline workbench have separate transport limits.

## Reproduction

From the `maker` directory, run `node tests/solid.mjs` with a clean environment. The suite checks each published example and an independent set of deterministic cases. These include analytic prism, frustum, tube, grid and sphere controls, an independent oriented-edge and Euler test, physical moments under reflection and translation, a Floyd–Warshall path comparison, face and vertex contact cases, through-bore fit, a displaced pin, and a crossing centerline. Every route has a malformed-input case. No personal files, provider data or third-party runtime libraries are involved.
