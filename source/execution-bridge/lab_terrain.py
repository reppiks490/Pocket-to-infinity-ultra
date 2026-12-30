"""Offline relief analysis on north-up, equally spaced elevation samples in metres.

Grid indices are [row, column] from the northwest corner. Contour positions are
[east, south] in metres from that corner. These are local models of the supplied
samples. They do not include curvature, uncertainty or off-grid terrain.
"""
from collections import defaultdict
from fractions import Fraction
from heapq import heappop, heappush
import math
import struct
import zlib

from lab_core import artifact, require, tool


_HILL = [[0, 0, 0], [0, 4, 0], [0, 0, 0]]
_RIDGE = [[1, 3, 6, 7, 4, 3, 1, 0],
          [3, 6, 10, 9, 8, 6, 3, 1],
          [4, 8, 13, 11, 7, 8, 6, 3],
          [3, 6, 9, 8, 6, 10, 9, 5],
          [2, 3, 4, 5, 6, 7, 6, 4],
          [0, 1, 1, 2, 4, 4, 3, 2]]
_XY = "[east_m, south_m] from northwest sample"


def _number(x, low=-1e7, high=1e7):
    return type(x) in (float, int) and low <= x <= high


def _grid(grid, cell_m, limit=4096):
    require(_number(cell_m, 1e-5), "Set square sample spacing in metres between 0.00001 and 10000000")
    require(type(grid) is list and 2 <= len(grid) <= 128 and type(grid[0]) is list,
            "Provide at least two rows of elevations in metres")
    h, w = len(grid), len(grid[0])
    require(2 <= w <= 128 and h * w <= limit and all(
        type(row) is list and len(row) == w and all(_number(z) for z in row) for row in grid),
        f"Use a rectangular grid of at most {limit} finite elevations within ±10 million metres")
    return h, w


def _lines(grid, level, cell_m, remaining):
    """March square cells and walk the resulting graph, including open edges.

    All crossings use the same left-to-right or top-to-bottom interpolation on
    either side of a grid edge. Coincident level vertices and tangencies share
    one node. Stop at forks rather than imposing a turn at a branching vertex.
    """
    adj = defaultdict(set)
    threshold = Fraction(level)
    saddles = 0
    edges = 0
    for y, (up, down) in enumerate(zip(grid, grid[1:])):
        for x in range(len(up) - 1):
            a, b, c, d = up[x] - level, up[x+1] - level, down[x] - level, down[x+1] - level
            cuts = []
            if (a < 0) != (b < 0):
                cuts.append((x + a / (a-b), y))
            if (b < 0) != (d < 0):
                cuts.append((x+1, y + b / (b-d)))
            if (c < 0) != (d < 0):
                cuts.append((x + c / (c-d), y+1))
            if (a < 0) != (c < 0):
                cuts.append((x, y + a / (a-c)))
            if not cuts:
                continue
            if len(cuts) == 2:
                pairs = [(0, 1)]
            else:
                saddles += 1
                # Sign of the bilinear asymptotic decider. At an exact saddle
                # the level set factors into two straight crossing lines.
                # Exact products of the supplied samples avoid breaking a
                # genuine crossing through roundoff, overflow or underflow.
                q = ((Fraction(up[x])-threshold) * (Fraction(down[x+1])-threshold)
                     - (Fraction(up[x+1])-threshold) * (Fraction(down[x])-threshold))
                if q == 0:
                    pairs = [(0, 2), (1, 3)]
                else:
                    pairs = [(0, 1), (2, 3)] if q > 0 else [(0, 3), (1, 2)]
            for i, j in pairs:
                p, r = cuts[i], cuts[j]
                if p != r and r not in adj[p]:
                    adj[p].add(r)
                    adj[r].add(p)
                    edges += 1
                    require(edges <= remaining, "Too many contour segments. Reduce the grid or number of levels.")

    paths = []
    ends = {key for key in adj if len(adj[key]) != 2}
    for p in sorted(ends) + sorted(set(adj) - ends):
        while adj[p]:
            line = [p]
            u = p
            while adj[u]:
                v = min(adj[u])
                adj[u].remove(v)
                adj[v].remove(u)
                line.append(v)
                if v in ends or v == p:
                    break
                u = v
            paths.append([[x * cell_m, y * cell_m] for x, y in line])
    length = math.fsum(math.dist(a, b) for line in paths for a, b in zip(line, line[1:]))
    return dict(level_m=level, paths=paths, segments=edges, length_m=length,
                closed=sum(p[0] == p[-1] for p in paths), saddle_cells=saddles)


def _layers(grid, levels_m, cell_m, limit):
    require(1 <= len(levels_m) <= 24 and all(_number(z) for z in levels_m)
            and len(set(levels_m)) == len(levels_m), "Set 1–24 distinct finite contour elevations")
    layers = []
    for z in sorted(levels_m):
        layer = _lines(grid, z, cell_m, limit)
        limit -= layer["segments"]
        layers.append(layer)
    return layers


@tool("terrain.contours", "Interpolate and stitch elevation isolines, including open paths, loops and bilinear saddle crossings",
      dict(grid=_HILL, levels_m=[2], cell_m=10),
      {"segments": 4, "layers": [{"closed": 1, "length_m": 28.28427124746, "level_m": 2}]})
def contours(grid: list[list[float]], levels_m: list[float], cell_m: float = 1):
    _grid(grid, cell_m)
    layers = _layers(grid, levels_m, cell_m, 2200)
    return dict(layers=layers, segments=sum(row["segments"] for row in layers), coordinates=_XY,
                convention="Equality is high. Coincident segments are counted once. Exact saddles cross.")


@tool("terrain.contour_svg", "Draw a north-up vector contour map with a distance scale and color-keyed elevation legend",
      dict(grid=_RIDGE, levels_m=[2, 4, 6, 8, 10, 12], cell_m=20),
      {"levels": 6, "extent_m": [140, 100], "file": {"mime": "image/svg+xml"}})
def contour_svg(grid: list[list[float]], levels_m: list[float], cell_m: float = 1):
    h, w = _grid(grid, cell_m)
    require(len(levels_m) <= 12, "Use up to twelve contour levels for the legend")
    layers = _layers(grid, levels_m, cell_m, 3500)
    width, height = (w-1)*cell_m, (h-1)*cell_m
    scale = min(640 / width, 440 / height)
    x0, y0 = 350 - width*scale/2, 255 - height*scale/2
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 550" width="880" height="550">',
        '<title>Elevation contours in metres. North is up.</title>',
        '<rect width="880" height="550" fill="#f5f3ec"/>',
        '<g font-family="sans-serif" font-size="15" fill="#172f3a">',
        f'<rect x="{x0}" y="{y0}" width="{width*scale}" height="{height*scale}" fill="#fffef9" stroke="#a4b4ac"/>',
        '<text x="709" y="57" font-size="19" font-weight="bold">Elevation</text>',
        '<text x="709" y="80" fill="#50645e">metres</text>',
        '<path fill="#172f3a" d="M809 498l12 -37 12 37 -12 -8Z"/><text x="815" y="452">N</text>'
    ]
    for i, row in enumerate(layers):
        t = i / max(1, len(layers)-1)
        ink = f"rgb({round(11+178*t)},{round(112-53*t)},{round(130-99*t)})"
        y = 112 + 26*i
        svg.append(f'<path d="M710 {y}h30" stroke="{ink}" stroke-width="3"/>'
                   f'<text x="751" y="{y+5}">{row["level_m"]:.6g}</text>')
        if row["paths"]:
            path = "".join("M" + " ".join(f"{x0+x*scale:.3f},{y0+r*scale:.3f}" for x, r in line)
                           for line in row["paths"])
            svg.append(f'<path d="{path}" stroke="{ink}" stroke-linejoin="round" stroke-width="2" fill="none"/>')
    # Choose the largest 1, 2 or 5 times a decade fitting in 140 display pixels.
    bar = 140 / scale
    power = 10 ** math.floor(math.log10(bar))
    metres = max(k*power for k in (.5, 1, 2, 5) if k*power <= bar)
    svg.append(f'<path d="M35 506v7h{metres*scale}v-7" fill="none" stroke="#172f3a" stroke-width="2"/>'
               f'<text x="{47+metres*scale}" y="517">{metres:g} m</text></g></svg>')
    return artifact("contours.svg", "image/svg+xml", "".join(svg), levels=len(layers),
                    extent_m=[width, height], segments=sum(row["segments"] for row in layers))


def _gradient(grid, cell_m):
    """Partial derivatives east and south, centred inside and one-sided on the boundary."""
    h, w = len(grid), len(grid[0])
    east, south = [], []
    for i, row in enumerate(grid):
        u, d = max(i-1, 0), min(i+1, h-1)
        dx = []
        for j in range(w):
            a, b = max(j-1, 0), min(j+1, w-1)
            dx.append((row[b] - row[a]) / ((b-a) * cell_m))
        east.append(dx)
        south.append([(z-y) / ((d-u)*cell_m) for y, z in zip(grid[u], grid[d])])
    return east, south


@tool("terrain.slope_aspect", "Compute slope and compass bearing of steepest descent in degrees on a north-up elevation grid",
      dict(grid=[[0, 1], [0, 1]]), {"slope_deg": [[45, 45], [45, 45]], "aspect_deg": [[270, 270], [270, 270]]})
def slope_aspect(grid: list[list[float]], cell_m: float = 1):
    _grid(grid, cell_m, 2500)
    dx, dy = _gradient(grid, cell_m)
    slope, aspect = [], []
    for east, south in zip(dx, dy):
        slope.append([math.degrees(math.atan(math.hypot(x, y))) for x, y in zip(east, south)])
        aspect.append([math.degrees(math.atan2(-x, y)) % 360 if x or y else None for x, y in zip(east, south)])
    return dict(slope_deg=slope, aspect_deg=aspect, max_slope_deg=max(map(max, slope)),
                convention="Clockwise from north. Flat samples have null aspect. One-sided boundary differences.")


def _sample(grid, row, col):
    i, j = min(int(row), len(grid)-2), min(int(col), len(grid[0])-2)
    y, x = row-i, col-j
    a, b = grid[i], grid[i+1]
    return (1-y)*((1-x)*a[j] + x*a[j+1]) + y*((1-x)*b[j] + x*b[j+1])


def _chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name+data))


@tool("terrain.hillshade_png", "Render a sunlit relief PNG using interpolated surface gradients and optional elevation tint",
      dict(grid=_RIDGE, cell_m=7, scale=24, tint=True),
      {"width": 169, "height": 121, "file": {"mime": "image/png"}, "range_m": [0, 13]})
def hillshade_png(grid: list[list[float]], cell_m: float = 1, azimuth_deg: float = 315,
                  altitude_deg: float = 45, scale: int = 1, tint: bool = False):
    h, w = _grid(grid, cell_m)
    require(_number(azimuth_deg, 0, 360) and _number(altitude_deg, 0, 90),
            "Set compass azimuth to 0–360 and sun altitude to 0–90 degrees")
    require(type(scale) is int and 1 <= scale <= 64 and type(tint) is bool)
    width, height = (w-1)*scale+1, (h-1)*scale+1
    require(max(width, height) <= 1024 and width*height <= (28000 if tint else 84000),
            "Reduce scale. Use at most 28000 color or 84000 grayscale pixels and 1024 per side.")
    a, b = math.radians(azimuth_deg), math.radians(altitude_deg)
    sx, sy, sz = math.sin(a)*math.cos(b), -math.cos(a)*math.cos(b), math.sin(b)
    lo, hi = min(map(min, grid)), max(map(max, grid))
    dx, dy = _gradient(grid, cell_m)
    ramp = [(39, 97, 102), (103, 152, 113), (214, 200, 139), (178, 132, 89), (252, 244, 229)]
    data = bytearray()
    for r in range(height):
        data.append(0)  # PNG filter type None
        for c in range(width):
            i, j = r/scale, c/scale
            x, y = _sample(dx, i, j), _sample(dy, i, j)
            light = min(1, max(0, (sz - sx*x - sy*y) / math.hypot(1, x, y)))
            if not tint:
                data.append(round(255*light))
            else:
                u = 4 * min(1, max(0, (_sample(grid, i, j)-lo)/(hi-lo))) if hi > lo else 2
                k = min(3, int(u))
                data.extend(round((a + (u-k)*(b-a)) * (.3 + .7*light)) for a, b in zip(ramp[k], ramp[k+1]))
    header = struct.pack(">2I5B", width, height, 8, 2 if tint else 0, 0, 0, 0)
    raw = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header)
           + _chunk(b"IDAT", zlib.compress(data, 9)) + _chunk(b"IEND", b""))
    return artifact("hillshade.png", "image/png", raw, width=width, height=height,
                    range_m=[lo, hi], pixel_spacing_m=cell_m/scale,
                    model="Lambertian local shading without cast shadows. Color uses 30% ambient illumination.")


def _triangles(h, w):
    """Top faces point up in east/north coordinates, with NW–SE diagonals."""
    for i in range(h-1):
        for j in range(w-1):
            a = i*w+j
            yield a, a+w, a+w+1
            yield a, a+w+1, a+1


@tool("terrain.relief_obj", "Build a closed, upward-facing OBJ relief model with a flat base and optional vertical exaggeration",
      dict(grid=[[0, 1], [0, 1]], cell_m=2, base_m=1),
      {"vertices": 8, "triangles": 12, "volume_m3": 6, "file": {"mime": "model/obj"}})
def relief_obj(grid: list[list[float]], cell_m: float = 1, base_m: float = 1, exaggeration: float = 1):
    h, w = _grid(grid, cell_m, 720)
    require(_number(base_m, 1e-5) and _number(exaggeration, 1e-4, 1000),
            "Provide positive base thickness and vertical scale up to 1000")
    zmin = min(map(min, grid))
    heights = [(z-zmin)*exaggeration+base_m for row in grid for z in row]
    n = h*w
    lines = ["# metres, X east Y north Z up", "o relief"]
    for k, z in enumerate(heights + [0]*n):
        i, j = divmod(k % n, w)
        lines.append(f"v {j*cell_m} {(h-i-1)*cell_m} {z}")
    top = list(_triangles(h, w))
    faces = top + [(c+n, b+n, a+n) for a, b, c in top]
    rim = (list(range(0, n-w, w)) + list(range(n-w, n-1))
           + list(range(n-1, w-1, -w)) + list(range(w-1, 0, -1)))
    for a, b in zip(rim, rim[1:]+rim[:1]):
        faces.extend([(b, a, a+n), (b, a+n, b+n)])
    lines.extend(f"f {a+1} {b+1} {c+1}" for a, b, c in faces)
    volume = math.fsum(heights[k] for tri in top for k in tri) * cell_m**2 / 6
    return artifact("relief.obj", "model/obj", "\n".join(lines)+"\n", vertices=2*n, triangles=len(faces),
                    volume_m3=volume, extent_m=[(w-1)*cell_m, (h-1)*cell_m, max(heights)],
                    source_min_m=zmin, origin="Southwest base, x east, y north, z up")


@tool("terrain.cut_fill", "Integrate separate cut and fill volumes above and below a horizontal datum across a triangulated elevation grid",
      dict(grid=[[-1, 1], [-1, 1]], datum_m=0, cell_m=2),
      {"cut_m3": 1, "fill_m3": 1, "net_cut_m3": 0, "area_m2": 4})
def cut_fill(grid: list[list[float]], datum_m: float, cell_m: float = 1):
    h, w = _grid(grid, cell_m)
    require(_number(datum_m), "Use a finite datum in metres")
    offsets = [z-datum_m for row in grid for z in row]
    cuts, fills = [], []
    for tri in _triangles(h, w):
        a, b, c = sorted(offsets[k] for k in tri)
        net = math.fsum((a, b, c))/3
        # A lone vertex on one side of the plane cuts out a smaller triangle.
        # Integrate its linear height by multiplying the two edge fractions
        # by one third of the lone height, then recover the opposite volume.
        if a >= 0:
            cut, fill = net, 0
        elif c <= 0:
            cut, fill = 0, -net
        elif b <= 0:
            cut = c/3 * (c/(c-a)) * (c/(c-b))
            fill = cut-net
        else:
            fill = -a/3 * (-a/(b-a)) * (-a/(c-a))
            cut = fill+net
        cuts.append(cut)
        fills.append(fill)
    cut, fill = (math.fsum(v)*cell_m**2/2 for v in (cuts, fills))
    return dict(cut_m3=cut, fill_m3=fill, net_cut_m3=cut-fill, area_m2=(w-1)*(h-1)*cell_m**2,
                model="Linear triangular facets split northwest to southeast. No compaction allowance.")


# Clockwise from east. The index gives the bit position of the D8 direction.
_D8 = ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))


def _neighbors(i, j, h, w, diagonals=True):
    for k, (dy, dx) in enumerate(_D8):
        if (diagonals or k % 2 == 0) and 0 <= i+dy < h and 0 <= j+dx < w:
            yield k, i+dy, j+dx


@tool("terrain.flow", "Trace steepest downhill D8 flow paths, contributing cell counts and outlet catchments on an elevation raster",
      dict(grid=[[4, 3], [2, 0]]),
      {"direction": [[2, 4], [1, 0]], "accumulation": [[1, 1], [1, 4]], "outlets": [[1, 1, 4]]})
def flow(grid: list[list[float]]):
    h, w = _grid(grid, 1, 2500)
    direction = [[0]*w for _ in grid]
    accumulation = [[1]*w for _ in grid]
    basin = [[0]*w for _ in grid]
    order = sorted((z, i, j) for i, row in enumerate(grid) for j, z in enumerate(row))
    outlets = []
    # Each strict descent ends at a lower, already classified sample.
    for z, i, j in order:
        best = 0
        for k, r, c in _neighbors(i, j, h, w):
            grade = (z-grid[r][c]) / (math.sqrt(2) if k % 2 else 1)
            if grade > best:
                best = grade
                direction[i][j] = 1 << k
                basin[i][j] = basin[r][c]
        if not best:
            basin[i][j] = len(outlets)
            outlets.append((i, j))
    for _, i, j in reversed(order):
        if direction[i][j]:
            dy, dx = _D8[direction[i][j].bit_length()-1]
            accumulation[i+dy][j+dx] += accumulation[i][j]
    return dict(direction=direction, accumulation=accumulation, basin=basin,
                outlets=[[i, j, accumulation[i][j]] for i, j in outlets],
                convention="Bits E=1 clockwise to NE=128, first wins ties. No lower neighbor gives 0. "
                           "Counts include self. Basin indexes [row, column, count] in outlets.")


@tool("terrain.fill_basins", "Find spill elevations, ponding depths and total depression storage by flooding inward from the raster perimeter",
      dict(grid=[[5, 5, 5], [5, 0, 3], [5, 5, 5]], cell_m=2),
      {"storage_m3": 12, "max_depth_m": 3, "filled_cells": 1})
def fill_basins(grid: list[list[float]], cell_m: float = 1, diagonals: bool = True):
    h, w = _grid(grid, cell_m, 2500)
    require(type(diagonals) is bool)
    water = [[None]*w for _ in grid]
    queue = []
    for i, row in enumerate(grid):
        for j, z in enumerate(row):
            if i in (0, h-1) or j in (0, w-1):
                water[i][j] = z
                heappush(queue, (z, i, j))
    while queue:
        level, i, j = heappop(queue)
        for _, r, c in _neighbors(i, j, h, w, diagonals):
            if water[r][c] is None:
                water[r][c] = max(level, grid[r][c])
                heappush(queue, (water[r][c], r, c))
    depth = [[a-b for a, b in zip(s, t)] for s, t in zip(water, grid)]
    return dict(filled_grid=water, depth_m=depth, storage_m3=math.fsum(map(math.fsum, depth))*cell_m**2,
                max_depth_m=max(map(max, depth)), filled_cells=sum(d > 0 for row in depth for d in row),
                model="Full square cells, free perimeter drainage, static capacity without infiltration or runoff timing.")


def _clearance(grid, start, end, eye, target):
    i, j = start
    dy, dx = end[0]-i, end[1]-j
    a, b = grid[i][j], grid[end[0]][end[1]]
    # Relative elevations avoid subtracting two large absolute sightline heights.
    def gap(t):
        return (1-t)*eye + t*(target + b-a) - (_sample(grid, i+t*dy, j+t*dx)-a)
    cuts = {0., 1.}
    for span in (abs(dx), abs(dy)):
        cuts.update(k/span for k in range(1, span))
    low, start_t, u = min(eye, target), 0, eye
    for t in sorted(cuts)[1:]:
        v = gap(t) if t < 1 else target
        mid = gap((start_t+t)/2)
        low = min(low, v)
        # Each cell contains a bilinear patch, so a straight horizontal trace
        # has a quadratic clearance. Check any interior minimum analytically.
        aa = 2*(u+v-2*mid)
        bb = v-u-aa
        if aa > 0 and -2*aa < bb < 0:
            low = min(low, u-bb*bb/(4*aa))
        start_t, u = t, v
    return low


@tool("terrain.viewshed", "Test sightlines from an observer [row,column] to all grid samples over continuous bilinear terrain",
      dict(grid=[[0, 4, 0], [0, 4, 0]], observer=[0, 0], eye_m=1),
      {"visible": [[True, True, False], [True, True, False]], "visible_count": 4})
def viewshed(grid: list[list[float]], observer: list[int], eye_m: float = 1.7, target_m: float = 0):
    h, w = _grid(grid, 1, 1600)
    require(len(observer) == 2 and all(type(v) is int for v in observer)
            and 0 <= observer[0] < h and 0 <= observer[1] < w, "Choose an observer [row,column] inside the grid")
    require(_number(eye_m, 0) and _number(target_m, 0), "Heights above the surface must be nonnegative")
    gaps = [[_clearance(grid, observer, (i, j), eye_m, target_m) for j in range(w)] for i in range(h)]
    visible = [[z >= -1e-7 for z in row] for row in gaps]
    return dict(visible=visible, visible_count=sum(map(sum, visible)), min_clearance_m=gaps,
                model="Flat earth. Touching is visible within 1e-7 m. No refraction or vegetation.")
