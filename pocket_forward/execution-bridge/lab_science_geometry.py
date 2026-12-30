"""Coordinate geometry and surveying. Geographic inputs are [latitude, longitude] in degrees."""

from math import (acos, asin, atan2, cos, degrees, dist, fsum, hypot, log, pi,
                  radians, sin, sinh, sqrt, tan)
from lab_core import require, tool

_EARTH = 6371.0088


def _clamp(x):
    return max(-1, min(x, 1))


def _coord(point):
    require(len(point) == 2 and abs(point[0]) <= 90 and abs(point[1]) <= 180,
            "Use [latitude, longitude] in degrees")
    return radians(point[0]), radians(point[1])


def _points(points, n=1, dim=2):
    require(len(points) >= n and all(len(p) == dim for p in points),
            f"Supply at least {n} points with {dim} coordinates each")


def _delta(a, b):
    return [x-y for x, y in zip(a, b)]


def _dot(a, b):
    return fsum(x*y for x, y in zip(a, b))


def _move(origin, v, t):
    return [x+t*y for x, y in zip(origin, v)]


def _unit(v):
    size = hypot(*v)
    require(size > 0, "Direction must be nonzero")
    return [x/size for x in v]


def _cross(u, v):
    a, b, c = u
    x, y, z = v
    return [b*z-c*y, c*x-a*z, a*y-b*x]


def _det(a, b):
    return a[0]*b[1]-a[1]*b[0]


def _bearing(a, b):
    p, l = _coord(a)
    q, m = _coord(b)
    x = sin(m-l)*cos(q)
    y = cos(p)*sin(q)-sin(p)*cos(q)*cos(m-l)
    arc = atan2(hypot(x, y), sin(p)*sin(q)+cos(p)*cos(q)*cos(m-l))
    return arc, atan2(x, y)


@tool("geo.destination", "Follow a spherical great-circle course from [lat, lon] with initial bearing degrees and distance km.",
      {"start": [0, 170], "bearing_deg": 90, "km": 2223.901604670658}, {"location": [0, -170]})
def destination(start: list[float], bearing_deg: float, km: float):
    p, l = _coord(start)
    require(abs(start[0]) < 90 and 0 <= km <= 50000, "Avoid a polar origin and use 0 to 50000 km")
    arc, angle = km/_EARTH, radians(bearing_deg % 360)
    q = asin(_clamp(sin(p)*cos(arc)+cos(p)*sin(arc)*cos(angle)))
    m = l+atan2(sin(angle)*sin(arc)*cos(p), cos(arc)-sin(p)*sin(q))
    return dict(location=[degrees(q), (degrees(m)+180) % 360-180])


@tool("geo.cross_track", "Measure signed rightward deviation and distance along an oriented great circle in km.",
      {"start": [0, 0], "end": [0, 5], "point": [1, 2]},
      {"cross_km": -111.1950802335329, "along_km": 222.3901604670658})
def cross_track(start: list[float], end: list[float], point: list[float]):
    span, azimuth = _bearing(start, end)
    arc, angle = _bearing(start, point)
    require(1e-12 < span < pi-1e-12, "Endpoints must be distinct and non-antipodal")
    cross = asin(_clamp(sin(arc)*sin(angle-azimuth)))
    require(abs(cos(cross)) > 1e-10, "No unique foot on the great circle")
    along = atan2(sin(arc)*cos(angle-azimuth), cos(arc))
    return dict(cross_km=cross*_EARTH, along_km=along*_EARTH, within_leg=0 <= along <= span)


@tool("geo.rhumb_line", "Constant compass course, nautical miles and distance on the shorter spherical rhumb line.",
      {"start": [0, 179], "end": [0, -179]}, {"course_deg": 90, "km": 222.3901604670658})
def rhumb_line(start: list[float], end: list[float]):
    p, l = _coord(start)
    q, m = _coord(end)
    require(max(abs(start[0]), abs(end[0])) < 90, "Rhumb lines exclude polar endpoints")
    dl = (m-l+pi) % (2*pi)-pi
    psi = log(tan(pi/4+q/2)/tan(pi/4+p/2))
    scale = (q-p)/psi if abs(psi) > 1e-10 else cos(p)
    km = _EARTH*hypot(q-p, scale*dl)
    return dict(km=km, nautical_miles=km/1.852, course_deg=degrees(atan2(dl, psi)) % 360 if km else None)


@tool("geo.ecef", "WGS84 geodetic latitude, longitude and ellipsoidal height to Earth-centered Cartesian meters.",
      {"point": [0, 90], "height_m": 10}, {"y_m": 6378147, "z_m": 0})
def ecef(point: list[float], height_m: float = 0):
    p, l = _coord(point)
    f = 1/298.257223563
    e2 = f*(2-f)
    n = 6378137/sqrt(1-e2*sin(p)**2)
    horizontal = (n+height_m)*cos(p)
    return dict(x_m=horizontal*cos(l), y_m=horizontal*sin(l), z_m=(n*(1-e2)+height_m)*sin(p))


@tool("geo.tile_bounds", "Invert a slippy map XYZ tile into Web Mercator geographic bounds in degrees.",
      {"x": 0, "y": 0, "zoom": 1}, {"west": -180, "east": 0, "south": 0, "north": 85.0511287798066})
def tile_bounds(x: int, y: int, zoom: int):
    require(0 <= zoom <= 30, "Use zoom level 0 to 30")
    n = 1 << zoom
    require(0 <= x < n and 0 <= y < n, "Tile index outside zoom level")
    def lat(k):
        return degrees(atan2(sinh(pi*(1-2*k/n)), 1))
    return dict(west=x*360/n-180, east=(x+1)*360/n-180, north=lat(y), south=lat(y+1))


@tool("geo.spherical_center", "Find the geographic vector mean of [latitude, longitude] points across the dateline.",
      {"points": [[0, 170], [0, -170]]}, {"latitude": 0, "longitude": 180})
def spherical_center(points: list[list[float]]):
    _points(points)
    xyz = [(cos(p)*cos(l), cos(p)*sin(l), sin(p)) for p, l in map(_coord, points)]
    x, y, z = map(fsum, zip(*xyz))
    require(hypot(x, y, z) > 1e-12*len(points), "No unique center for balanced directions")
    return dict(latitude=degrees(atan2(z, hypot(x, y))), longitude=degrees(atan2(y, x)) if hypot(x, y) > 1e-14 else 0)


@tool("geo.traverse_adjust", "Bowditch closure adjustment for a closed survey traverse of [east, north] displacements.",
      {"legs": [[3, 0], [0, 4], [-3, 0], [0, -3]]}, {"misclosure": [0, 1], "relative_error": 1/13})
def traverse_adjust(legs: list[list[float]]):
    _points(legs, 3)
    error = list(map(fsum, zip(*legs)))
    lengths = [hypot(*p) for p in legs]
    require(min(lengths) > 0, "Survey legs cannot be zero")
    total = fsum(lengths)
    corrected = [_move(p, error, -d/total) for p, d in zip(legs, lengths)]
    return dict(misclosure=error, relative_error=hypot(*error)/total, adjusted=corrected)


@tool("geo.elevation_profile", "Compute ascent, descent and segment grades from [cumulative meters, elevation meters].",
      {"samples": [[0, 100], [200, 120], [300, 115]]},
      {"ascent_m": 20, "descent_m": 5, "grades_pct": [10, -5]})
def elevation_profile(samples: list[list[float]]):
    _points(samples, 2)
    legs = [_delta(b, a) for a, b in zip(samples, samples[1:])]
    require(all(dx > 0 for dx, dy in legs), "Distances must increase")
    return dict(ascent_m=fsum(max(0, dy) for dx, dy in legs), descent_m=fsum(max(0, -dy) for dx, dy in legs),
                grades_pct=[100*dy/dx for dx, dy in legs], length_m=fsum(hypot(*v) for v in legs))


@tool("geometry.circle_overlap", "Intersect two disks and find common area and circle crossing points in 2D.",
      {"a": [0, 0], "r": 5, "b": [6, 0], "s": 5},
      {"points": [[3, 4], [3, -4]], "area": 22.36476090008061})
def circle_overlap(a: list[float], r: float, b: list[float], s: float):
    _points([a, b])
    require(min(r, s) > 0, "Radii must be positive")
    d = dist(a, b)
    if d == 0 or d < abs(r-s):
        return dict(area=pi*min(r, s)**2, points=[], coincident=d == 0 and r == s)
    if d > r+s:
        return dict(area=0, points=[], coincident=False)
    u = _unit(_delta(b, a))
    x = (d*d+(r-s)*(r+s))/(2*d)
    h = sqrt(max(0, (r+s-d)*(r+s+d)*(d+r-s)*(d+s-r)))/(2*d)
    center = _move(a, u, x)
    v = [-u[1], u[0]]
    area = r*r*atan2(h, x)+s*s*atan2(h, d-x)-d*h
    points = [_move(center, v, h), _move(center, v, -h)] if h else [center]
    return dict(area=max(0, area), points=points, coincident=False)


@tool("geometry.circle_tangents", "Construct the two tangency points from an exterior point to a circle.",
      {"center": [0, 0], "radius": 3, "point": [5, 0]},
      {"length": 4, "points": [[1.8, 2.4], [1.8, -2.4]]})
def circle_tangents(center: list[float], radius: float, point: list[float]):
    _points([center, point])
    d = dist(center, point)
    require(d > radius > 0, "Point must lie outside a circle with positive radius")
    u = _unit(_delta(point, center))
    contact = _move(center, u, radius**2/d)
    length = sqrt((d-radius)*(d+radius))
    return dict(length=length, points=[_move(contact, [-u[1], u[0]], s*radius*length/d) for s in (1, -1)])


@tool("geometry.corner_fillet", "Fit a tangent circular fillet between two adjacent 2D line segments.",
      {"a": [3, 0], "corner": [0, 0], "b": [0, 4], "radius": 2},
      {"center": [2, 2], "arc_length": 3.141592653589793})
def corner_fillet(a: list[float], corner: list[float], b: list[float], radius: float):
    _points([a, corner, b])
    u, v = [_unit(_delta(p, corner)) for p in (a, b)]
    angle = acos(_clamp(_dot(u, v)))
    require(radius > 0 and 1e-9 < angle < pi-1e-9, "Use a nonzero corner and positive radius")
    inset = radius/tan(angle/2)
    require(inset <= min(dist(a, corner), dist(b, corner))*(1+1e-12), "Fillet exceeds available segments")
    center = _move(corner, _unit(_move(u, v, 1)), radius/sin(angle/2))
    return dict(center=center, contacts=[_move(corner, d, inset) for d in (u, v)], arc_length=radius*(pi-angle))


@tool("geometry.arc_from_chord", "Solve a circular arc from chord width and sagitta height including major arcs.",
      {"chord": 10, "height": 5}, {"radius": 5, "sweep_deg": 180, "segment_area": 39.269908169872416})
def arc_from_chord(chord: float, height: float):
    require(min(chord, height) > 0, "Use positive chord and height")
    radius = chord**2/(8*height)+height/2
    angle = 4*atan2(2*height, chord)
    factor = angle-sin(angle) if angle > 1e-3 else angle**3/6*(1-angle**2/20)
    return dict(radius=radius, sweep_deg=degrees(angle), arc_length=angle*radius, segment_area=radius**2*factor/2)


@tool("geometry.closest_pair", "Find the nearest distinct pair of 2D samples with original zero-based indices.",
      {"points": [[-1, 3], [5, 0], [5, 1]]}, {"distance": 1, "indices": [1, 2]})
def closest_pair(points: list[list[float]]):
    _points(points, 2)
    d, i, j = min((dist(a, points[j]), i, j) for i, a in enumerate(points) for j in range(i+1, len(points)))
    return dict(distance=d, indices=[i, j])


@tool("geometry.hausdorff", "Compare two finite 2D point sets with directed and symmetric Hausdorff distance.",
      {"a": [[0, 0], [4, 0]], "b": [[1, 0]]}, {"forward": 3, "reverse": 1, "distance": 3})
def hausdorff(a: list[list[float]], b: list[list[float]]):
    _points(a)
    _points(b)
    def directed(u, v):
        return max(min(dist(p, q) for q in v) for p in u)
    forward, reverse = directed(a, b), directed(b, a)
    return dict(forward=forward, reverse=reverse, distance=max(forward, reverse))


@tool("geometry.simplify_path", "Douglas-Peucker simplification of a planar polyline by maximum deviation.",
      {"points": [[0, 0], [1, 0.1], [2, 0], [2, 2]], "tolerance": 0.2}, {"indices": [0, 2, 3]})
def simplify_path(points: list[list[float]], tolerance: float):
    _points(points, 2)
    require(tolerance >= 0, "Tolerance must be nonnegative")
    keep = {0, len(points)-1}
    todo = [(0, len(points)-1)]
    while todo:
        i, j = todo.pop()
        if j-i < 2:
            continue
        a, b = points[i], points[j]
        v = _delta(b, a)
        square = _dot(v, v)
        best = tolerance
        split = None
        for k in range(i+1, j):
            t = min(1, max(0, _dot(_delta(points[k], a), v)/square)) if square else 0
            d = dist(points[k], _move(a, v, t))
            if d > best:
                split, best = k, d
        if split is not None:
            keep.add(split)
            todo.extend([(i, split), (split, j)])
    return dict(indices=sorted(keep), points=[points[i] for i in sorted(keep)])


@tool("geometry.clip_segment", "Liang-Barsky segment clipping against a 2D rectangular viewport.",
      {"a": [-2, 1], "b": [4, 1], "lower": [0, 0], "upper": [3, 2]}, {"segment": [[0, 1], [3, 1]]})
def clip_segment(a: list[float], b: list[float], lower: list[float], upper: list[float]):
    _points([a, b, lower, upper])
    require(all(i < j for i, j in zip(lower, upper)), "Inverted or empty viewport")
    v = _delta(b, a)
    start, end = 0, 1
    for x, d, lo, hi in zip(a, v, lower, upper):
        if not d:
            if not lo <= x <= hi:
                return dict(segment=[])
        else:
            s, t = sorted(((lo-x)/d, (hi-x)/d))
            start, end = max(start, s), min(end, t)
    return dict(segment=[_move(a, v, start), _move(a, v, end)] if start <= end else [])


def _convex(points):
    _points(points, 3)
    require(len(points) <= 128 and len(set(map(tuple, points))) == len(points), "Use 3 to 128 unique vertices")
    a, b, c = points[:3]
    sign = _det(_delta(b, a), _delta(c, a))
    require(sign != 0, "Adjacent sides must be noncollinear")
    ordered = points if sign > 0 else points[::-1]
    for a, b in zip(ordered, ordered[1:]+ordered[:1]):
        v = _delta(b, a)
        require(all(_det(v, _delta(p, a)) > 0 for p in points if p != a and p != b),
                "Use a strictly convex polygon in boundary order")
    return ordered


@tool("geometry.convex_intersection", "Clip two strictly convex polygons in boundary order and compute overlap area.",
      {"a": [[0, 0], [2, 0], [2, 2], [0, 2]], "b": [[1, 1], [3, 1], [3, 3], [1, 3]]}, {"area": 1})
def convex_intersection(a: list[list[float]], b: list[list[float]]):
    polygon, clip = _convex(a), _convex(b)
    for u, v in zip(clip, clip[1:]+clip[:1]):
        side = _delta(v, u)
        result = []
        for p, q in zip(polygon, polygon[1:]+polygon[:1]):
            s, t = [_det(side, _delta(w, u)) for w in (p, q)]
            if s >= 0:
                result.append(p)
            if s*t < 0:
                result.append(_move(p, _delta(q, p), s/(s-t)))
        polygon = result
    area = fsum(_det(_delta(p, polygon[0]), _delta(q, polygon[0]))
                for p, q in zip(polygon[1:], polygon[2:]))/2
    return dict(area=abs(area), vertices=polygon)


@tool("geometry.minimum_rectangle", "Find the minimum area oriented bounding rectangle for a strictly convex boundary.",
      {"vertices": [[0, 1], [1, 0], [2, 1], [1, 2]]}, {"area": 2, "width": 1.4142135623730951})
def minimum_rectangle(vertices: list[list[float]]):
    pts = _convex(vertices)
    best = None
    for p, q in zip(pts, pts[1:]+pts[:1]):
        u = _unit(_delta(q, p))
        v = [-u[1], u[0]]
        xs, ys = zip(*[(_dot(t, u), _dot(t, v)) for t in pts])
        a, b, c, d = min(xs), max(xs), min(ys), max(ys)
        area = (b-a)*(d-c)
        if best is None or area < best["area"]:
            corners = [[x*u[0]+y*v[0], x*u[1]+y*v[1]] for x, y in [(a, c), (b, c), (b, d), (a, d)]]
            best = dict(area=area, width=b-a, height=d-c, corners=corners)
    return best


@tool("geometry.similarity_fit", "Fit a least-squares planar rotation, uniform scale and translation to paired landmarks.",
      {"source": [[0, 0], [1, 0], [0, 1]], "target": [[1, 1], [1, 3], [-1, 1]]},
      {"scale": 2, "angle_deg": 90, "translation": [1, 1], "rms": 0})
def similarity_fit(source: list[list[float]], target: list[list[float]]):
    _points(source, 2)
    _points(target, 2)
    n = len(source)
    require(n == len(target), "Supply matched landmarks")
    a, b = [[fsum(c)/n for c in zip(*group)] for group in (source, target)]
    pairs = [(_delta(x, a), _delta(y, b)) for x, y in zip(source, target)]
    size = fsum(_dot(x, x) for x, y in pairs)
    require(size > 0, "Source points must vary")
    c = fsum(_dot(x, y) for x, y in pairs)/size
    s = fsum(_det(x, y) for x, y in pairs)/size
    require(hypot(c, s) > 0, "No unique rotation")
    def rotate(p):
        x, y = p
        return [c*x-s*y, s*x+c*y]
    rms = sqrt(fsum(dist(rotate(x), y)**2 for x, y in pairs)/n)
    return dict(scale=hypot(c, s), angle_deg=degrees(atan2(s, c)), translation=_delta(b, rotate(a)), rms=rms)


@tool("geometry.ray_triangle", "Intersect a forward 3D ray with a triangular face and report hit distance.",
      {"origin": [1, 1, 4], "direction": [0, 0, -2], "face": [[0, 0, 0], [4, 0, 0], [0, 4, 0]]},
      {"distance": 4, "point": [1, 1, 0]})
def ray_triangle(origin: list[float], direction: list[float], face: list[list[float]]):
    require(len(face) == 3, "Face must have three vertices")
    _points(face+[origin, direction], dim=3)
    a, b, c = face
    u, v, w = [_delta(p, a) for p in (b, c, origin)]
    unit = _unit(direction)
    normal = _cross(u, v)
    require(hypot(*normal) > 0, "Degenerate triangle")
    det = _dot(u, _cross(unit, v))
    if abs(det) <= 1e-13*hypot(*normal):
        return dict(hit=False, parallel=True)
    s, t = _dot(w, _cross(unit, v))/det, _dot(unit, _cross(w, u))/det
    d = _dot(v, _cross(w, u))/det
    if min(s, t, d) < 0 or s+t > 1:
        return dict(hit=False, parallel=False)
    return dict(hit=True, distance=d, point=_move(origin, unit, d))


@tool("geometry.line_clearance", "Find the closest points on two infinite 3D lines given origins and directions.",
      {"a": [0, 0, 0], "u": [1, 0, 0], "b": [2, 4, 3], "v": [0, 1, 0]},
      {"distance": 3, "first": [2, 0, 0], "second": [2, 0, 3]})
def line_clearance(a: list[float], u: list[float], b: list[float], v: list[float]):
    _points([a, u, b, v], dim=3)
    u, v, w = _unit(u), _unit(v), _delta(b, a)
    n = _cross(u, v)
    det = _dot(n, n)
    if det < 1e-24:
        first, second = a, _move(b, v, -_dot(w, v))
    else:
        first = _move(a, u, _dot(_cross(w, v), n)/det)
        second = _move(b, v, _dot(_cross(w, u), n)/det)
    return dict(distance=dist(first, second), first=first, second=second, parallel=det < 1e-24)


@tool("geometry.plane_intersection", "Find the 3D line where two planes [a,b,c,d] with ax+by+cz=d meet.",
      {"first": [1, 0, 0, 2], "second": [0, 1, 0, 3]},
      {"origin": [2, 3, 0], "direction": [0, 0, 1]})
def plane_intersection(first: list[float], second: list[float]):
    _points([first, second], dim=4)
    a, b = first[:3], second[:3]
    v = _cross(a, b)
    size = _dot(v, v)
    require(size > 1e-24*_dot(a, a)*_dot(b, b), "Planes must be nonparallel")
    point = [(first[3]*x+second[3]*y)/size for x, y in zip(_cross(b, v), _cross(v, a))]
    return dict(origin=point, direction=_unit(v))


@tool("geometry.camera_projection", "Pinhole perspective of positive-depth camera coordinates into pixel locations.",
      {"points": [[1, -1, 2], [0, 0, 4]], "focal_px": 400, "principal": [320, 240]},
      {"pixels": [[520, 40], [320, 240]]})
def camera_projection(points: list[list[float]], focal_px: float, principal: list[float]):
    _points(points, dim=3)
    _points([principal])
    require(focal_px > 0 and all(z > 0 for x, y, z in points), "Focal length and depths must be positive")
    return dict(pixels=[_move(principal, [x, y], focal_px/z) for x, y, z in points])


@tool("geometry.cylinder_fill", "Volume and free surface width of a partially filled horizontal cylindrical tank.",
      {"radius": 2, "length": 3, "depth": 2}, {"volume": 18.84955592153876, "fraction": 0.5, "width": 4})
def cylinder_fill(radius: float, length: float, depth: float):
    require(radius > 0 and length > 0 and 0 <= depth <= 2*radius, "Check radius, length and fill depth")
    chord = 2*sqrt(depth*(2*radius-depth))
    fraction = arc_from_chord(chord, depth)["segment_area"]/(pi*radius**2) if chord else float(depth > 0)
    return dict(volume=pi*radius**2*length*fraction, fraction=fraction, width=chord)
