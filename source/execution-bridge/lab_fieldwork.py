"""Local GPX field tools. Points use longitude first and metres for elevation.

Each segment is independent. Time differences, altitude changes and distances
never bridge a missing section. Horizontal distances use a mean-radius sphere.
Track summaries use raw samples and make no assumptions about sensor noise.
"""
from datetime import datetime
from decimal import Decimal
from html import escape
import json
import math
import re
import xml.etree.ElementTree as ET

from lab_core import MAX_INPUT, artifact, canonical, require, tool
from lab_mapping import _dist, _delta, _R


_TRACK = [[[-122.420, 37.771, 126, "2026-03-05T09:00:00Z"],
           [-122.419, 37.773, 163, "2026-03-05T09:04:00Z"],
           [-122.416, 37.774, 150, "2026-03-05T09:07:00Z"],
           [-122.417, 37.777, 218, "2026-03-05T09:13:00Z"],
           [-122.413, 37.778, 193, "2026-03-05T09:17:00Z"],
           [-122.411, 37.777, 145, "2026-03-05T09:20:00Z"]]]
_SAMPLE = {"segments": _TRACK}
_XML = """<?xml version="1.0" encoding="UTF-8"?>
<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" creator="Pocket">
<trk><name>Ridge walk</name><trkseg>
<trkpt lat="37.771" lon="-122.420"><ele>126</ele><time>2026-03-05T09:00:00Z</time></trkpt>
<trkpt lat="37.773" lon="-122.419"><ele>163</ele><time>2026-03-05T09:04:00Z</time></trkpt>
<trkpt lat="37.774" lon="-122.416"><ele>150</ele><time>2026-03-05T09:07:00Z</time></trkpt>
<trkpt lat="37.777" lon="-122.417"><ele>218</ele><time>2026-03-05T09:13:00Z</time></trkpt>
<trkpt lat="37.778" lon="-122.413"><ele>193</ele><time>2026-03-05T09:17:00Z</time></trkpt>
<trkpt lat="37.777" lon="-122.411"><ele>145</ele><time>2026-03-05T09:20:00Z</time></trkpt>
</trkseg></trk></gpx>"""
_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-5][0-9]:[0-5][0-9]"
                   r"(?:\.[0-9]{1,6})?(?:Z|[-+](?:(?:0[0-9]|1[0-3]):[0-5][0-9]|14:00))")


def _time(stamp):
    hint = "Use an ISO 8601 date and time with Z or a UTC offset and at most six fractional digits"
    require(type(stamp) is str and _TIME.fullmatch(stamp), hint)
    try:
        if "." in stamp:
            stamp = re.sub(r"\.([0-9]+)", lambda m: "."+m[1].ljust(6, "0"), stamp)
        return datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        require(False, hint)


def _valid(segments):
    require(type(segments) is list and 1 <= len(segments) <= 64, "Supply 1–64 GPX segments")
    count = 0
    for part in segments:
        require(type(part) is list and len(part) >= 2, "Each GPX segment needs at least two points")
        count += len(part)
        require(count <= 512, "Use at most 512 points in total")
        for p in part:
            require(type(p) is list and len(p) == 4,
                    "Use [longitude, latitude, metres or null, ISO time or null]")
            lon, lat, z, stamp = p
            require(type(lon) in (int, float) and -180 <= lon <= 180 and
                    type(lat) in (int, float) and -90 <= lat <= 90, "Invalid longitude or latitude")
            require(z is None or type(z) in (int, float) and -12000 <= z <= 100000,
                    "Use elevation in metres between -12000 and 100000 or null")
            if stamp is not None:
                _time(stamp)
    return count


def _parse(text):
    require(type(text) is str and len(text.encode()) <= MAX_INPUT, "Use UTF-8 GPX text up to 32 KiB")
    text = text.removeprefix("\ufeff")
    declaration = re.match(r"<\?xml\s+[^?]*\?>", text)
    if declaration:
        encoding = re.search(r"""encoding\s*=\s*['"]([^'"]+)['"]""", declaration.group(), re.I)
        require(not encoding or encoding[1].lower() in ("utf8", "utf-8"), "Use UTF-8 GPX text")
    body = text[declaration.end():] if declaration else text
    require("\0" not in body and "<?" not in body and not re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I),
            "XML declarations of entities, DTDs and processing instructions are unsupported")
    parser = ET.XMLPullParser(events=("start", "end", "start-ns"))
    depth = nodes = 0
    root = None
    try:
        for i in range(0, len(text), 1024):
            parser.feed(text[i:i+1024])
            for event, item in parser.read_events():
                if event == "start-ns":
                    require(len(item[1]) <= 256, "GPX namespace too long")
                elif event == "end":
                    depth -= 1
                else:
                    if root is None:
                        root = item
                    depth += 1
                    nodes += 1
                    require(depth <= 24 and nodes <= 2500 and len(item.tag) <= 384 and
                            len(item.attrib) <= 32 and not item.tag.startswith("{http://www.w3.org/2001/XInclude}"),
                            "GPX exceeds XML structural limits or uses external includes")
        parser.close()
    except (ET.ParseError, LookupError, ValueError):
        require(False, "Malformed GPX XML")
    require(root is not None and depth == 0 and root.tag in
            ("gpx", "{http://www.topografix.com/GPX/1/0}gpx", "{http://www.topografix.com/GPX/1/1}gpx"),
            "Use a GPX 1.0 or 1.1 document")
    return root, root.tag[:-3]


def _decimal(value):
    require(type(value) is str and len(value) <= 40 and
            re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", value.strip()),
            "Use decimal degrees for coordinates and decimal metres for elevations")
    return float(value)


@tool("track.gpx_read",
      "Read UTF-8 GPX track segments with [longitude, latitude, elevation metres or null, ISO time or null]. "
      "At most 512 samples, 2+ per segment. Ignores routes, waypoints, extensions and metadata.",
      {"text": _XML}, {"points": 6, "segments": _TRACK})
def gpx_read(text: str):
    root, ns = _parse(text)
    segments = []
    for track in root.findall(ns+"trk"):
        parts = track.findall(ns+"trkseg")
        require(parts, "A track has no track segments")
        for node in parts:
            part = []
            for pt in node.findall(ns+"trkpt"):
                fields = []
                for key in ("ele", "time"):
                    children = pt.findall(ns+key)
                    require(not children or len(children) == 1 and not len(children[0]) and children[0].text,
                            "Expected a single literal elevation or time")
                    value = children[0].text.strip() if children else None
                    fields.append(_decimal(value) if value is not None and key == "ele" else value)
                part.append([_decimal(pt.get("lon")), _decimal(pt.get("lat")), *fields])
            segments.append(part)
    require(segments, "Supply GPX track points under trk / trkseg, not a route or waypoint list")
    count = _valid(segments)
    require(len(canonical({"segments": segments})) <= MAX_INPUT, "Use fewer points for the next step")
    return dict(segments=segments, points=count, segment_count=len(segments),
                timed_points=sum(p[3] is not None for s in segments for p in s),
                elevated_points=sum(p[2] is not None for s in segments for p in s))


def _legs(part):
    for a, b in zip(part, part[1:]):
        duration = None if a[3] is None or b[3] is None else (_time(b[3])-_time(a[3])).total_seconds()
        rise = None if a[2] is None or b[2] is None else b[2]-a[2]
        yield _dist(a, b), rise, duration


def _speed(d, seconds):
    return d*3.6/seconds if seconds is not None and seconds > 0 else None


@tool("track.stats",
      "Measure horizontal great-circle distance, raw ascent, descent, elapsed seconds and mean speed "
      "within GPX segments. Incomplete elevations or non-increasing/missing times yield null metrics.",
      _SAMPLE, {"points": 6, "ascent_m": 105, "descent_m": 86, "elapsed_s": 1200})
def stats(segments: list):
    count = _valid(segments)
    lengths, rises, times = zip(*(leg for part in segments for leg in _legs(part)))
    distance = math.fsum(lengths)
    timed = all(t is not None and t > 0 for t in times)
    elevated = None not in rises
    elapsed = math.fsum(times) if timed else None
    return dict(points=count, segment_count=len(segments), distance_m=distance, elapsed_s=elapsed,
                average_kmh=_speed(distance, elapsed),
                ascent_m=math.fsum(max(0, h) for h in rises) if elevated else None,
                descent_m=math.fsum(max(0, -h) for h in rises) if elevated else None,
                missing_elevation_legs=rises.count(None), missing_time_legs=times.count(None),
                non_increasing_time_legs=sum(t is not None and t <= 0 for t in times),
                method="Spherical horizontal length, raw elevation changes and in-segment time. No gap bridging.")


@tool("track.quality",
      "Flag gaps, timestamp reversals, missing readings, stationary legs and travel over a speed threshold. "
      "Indices refer to the arrival point, starting at 1 in each segment. No readings are removed.",
      {**_SAMPLE, "gap_s": 300}, {"flagged_legs": 1, "flags": [{"segment": 1, "point": 4, "issues": ["gap"]}]})
def quality(segments: list, speed_limit_kmh: float = 40, gap_s: float = 300):
    _valid(segments)
    require(0 < speed_limit_kmh <= 10000 and 0 < gap_s <= 86400*365, "Use positive speed and gap thresholds")
    flags = []
    for j, part in enumerate(segments, 1):
        for i, (d, h, t) in enumerate(_legs(part), 2):
            issues = []
            if h is None:
                issues.append("missing_elevation")
            if d < 0.001:
                issues.append("stationary")
            if t is None:
                issues.append("missing_time")
            elif t <= 0:
                issues.append("clock_order")
            else:
                if t > gap_s:
                    issues.append("gap")
                if _speed(d, t) > speed_limit_kmh:
                    issues.append("speed")
            if issues:
                flags.append(dict(segment=j, point=i, issues=issues))
    return dict(flags=flags, flagged_legs=len(flags), speed_limit_kmh=speed_limit_kmh, gap_s=gap_s)


@tool("track.table",
      "Build a spreadsheet of GPX samples with cumulative horizontal distance, in-segment speed and grade. "
      "Gaps and unavailable readings remain blank.",
      _SAMPLE, {"points": 6})
def table(segments: list):
    n = _valid(segments)
    rows = []
    distance = 0
    for j, part in enumerate(segments, 1):
        rows.append([j, *part[0], round(distance, 3), None, None])
        for p, (d, h, t) in zip(part[1:], _legs(part)):
            distance += d
            grade = 100*h/d if h is not None and d >= 0.001 else None
            v = _speed(d, t)
            rows.append([j, *p, round(distance, 3), None if v is None else round(v, 3),
                         None if grade is None else round(grade, 3)])
    return dict(headers=["Segment", "Longitude", "Latitude", "Elevation m", "Time",
                         "Distance m", "Speed km/h", "Grade %"], rows=rows, points=n)


@tool("track.splits",
      "Compute distance splits within each GPX segment. Distribute raw vertical change and time uniformly "
      "over each leg, retaining stops and the last partial split. At most 500 splits.",
      {**_SAMPLE, "interval_m": 500}, {"split_count": 3})
def splits(segments: list, interval_m: float = 1000):
    _valid(segments)
    require(1 <= interval_m <= 1e7, "Use a split length between 1 and 10,000,000 metres")
    rows = []
    for j, part in enumerate(segments, 1):
        legs = list(_legs(part))
        length = math.fsum(x[0] for x in legs)
        n = max(1, math.ceil(length/interval_m))
        require(len(rows)+n <= 500, "Increase interval_m to fit 500 splits")
        buckets = [[0., 0., 0., 0.] for _ in range(n)]
        start = 0.
        for d, h, t in legs:
            end = start + d
            first = min(int(start/interval_m), n-1)
            last = min(int(end/interval_m), n-1)
            for i in range(first, last+1):
                portion = min(end, (i+1)*interval_m)-max(start, i*interval_m)
                if d and portion <= 0:
                    continue
                share = portion/d if d else 1
                item = buckets[i]
                item[0] += portion
                if h is None or item[1] is None:
                    item[1] = item[2] = None
                else:
                    item[1] += max(h, 0)*share
                    item[2] += max(-h, 0)*share
                if t is None or t <= 0 or item[3] is None:
                    item[3] = None
                else:
                    item[3] += share*t
            start = end
        for i, (d, up, down, seconds) in enumerate(buckets, 1):
            rows.append([j, i, d, up, down, seconds, _speed(d, seconds)])
    return dict(headers=["Segment", "Split", "Distance m", "Ascent m", "Descent m", "Seconds", "Speed km/h"],
                rows=rows, split_count=len(rows))


def _xyz(p):
    lam, phi = math.radians(p[0]), math.radians(p[1])
    r = _R*math.cos(phi)
    return r*math.cos(lam), r*math.sin(lam), _R*math.sin(phi)


def _chord_sq(a, b, p):
    x, y, z = (u-v for u, v in zip(b, a))
    dx, dy, dz = (u-v for u, v in zip(p, a))
    norm = x*x+y*y+z*z
    t = min(1, max(0, (x*dx+y*dy+z*dz)/norm)) if norm else 0
    return (dx-x*t)**2 + (dy-y*t)**2 + (dz-z*t)**2


@tool("track.simplify",
      "Thin each GPX segment using a 3D Earth-centred chord error tolerance in metres. "
      "Retains original endpoint and selected point readings. Elevation and time do not drive selection.",
      {"segments": [[[0, 0, 2, None], [.001, 0, 3, None], [.002, 0, 4, None]]]},
      {"points": 2, "removed": 1, "kept_indices": [[0, 2]]})
def simplify(segments: list, tolerance_m: float = 10):
    original = _valid(segments)
    require(0 <= tolerance_m <= 1e6, "Use a tolerance between 0 and 1,000,000 metres")
    kept, out = [], []
    bound = 0.
    for part in segments:
        xyz = list(map(_xyz, part))
        end = len(part)-1
        pending = [(0, end)]
        indices = [0, end]
        while pending:
            lo, hi = pending.pop()
            if hi-lo <= 1:
                continue
            worst, at = max((_chord_sq(xyz[lo], xyz[hi], xyz[i]), i) for i in range(lo+1, hi))
            if worst > tolerance_m**2:
                indices.append(at)
                pending.extend(((lo, at), (at, hi)))
            else:
                bound = max(bound, math.sqrt(worst))
        kept.append(sorted(indices))
        out.append([part[i] for i in kept[-1]])
    n = sum(map(len, out))
    return dict(segments=out, points=n, removed=original-n, kept_indices=kept, max_chord_error_m=bound)


@tool("track.gpx_write",
      "Write a GPX 1.1 track preserving segment breaks, elevation, timezone-qualified timestamps and missing readings.",
      _SAMPLE, {"points": 6, "segment_count": 1, "file": {"name": "field.gpx"}})
def gpx_write(segments: list):
    n = _valid(segments)

    def number(value):
        return format(Decimal(str(value)), "f")

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<gpx version="1.1" creator="Pocket" xmlns="http://www.topografix.com/GPX/1/1"><trk>']
    for part in segments:
        lines.append("<trkseg>")
        for lon, lat, z, stamp in part:
            # GPX 1.1 excludes +180 degrees. Its counterpart is -180.
            line = f'<trkpt lat="{number(lat)}" lon="{number(-180 if lon == 180 else lon)}">'
            if z is not None:
                line += f"<ele>{number(z)}</ele>"
            if stamp is not None:
                line += f"<time>{stamp}</time>"
            lines.append(line+"</trkpt>")
        lines.append("</trkseg>")
    lines.append("</trk></gpx>")
    return artifact("field.gpx", "application/gpx+xml", "\n".join(lines), points=n, segment_count=len(segments))


def _cut(part):
    """RFC 7946 crossing split in the unwrapped longitude/latitude plane."""
    pieces = [[part[0][:2]]]
    for a, b in zip(part, part[1:]):
        if abs(b[0]-a[0]) > 180:
            edge = 180 if a[0] > 0 else -180
            x = b[0]+2*edge
            if x == a[0]:
                # +180 and -180 represent the same meridian.
                pieces[-1].append([edge, b[1]])
                pieces.append([b[:2]])
                continue
            f = (edge-a[0])/(x-a[0])
            at = a[1]+f*(b[1]-a[1])
            if f > 0:
                pieces[-1].append([edge, at])
            pieces.append([[-edge, at]])
            if f == 1:
                continue
        pieces[-1].append(b[:2])
    return [line for line in pieces if len(line) >= 2]


@tool("track.geojson",
      "Export 2D WGS84 GPX lines as a GeoJSON feature per segment. Split antimeridian crossings. "
      "No timestamps or elevations are exported. Coordinates remain visible.",
      _SAMPLE, {"features": 1, "lines": 1, "file": {"name": "track.geojson"}})
def geojson(segments: list):
    _valid(segments)
    features = []
    count = 0
    for j, part in enumerate(segments, 1):
        parts = _cut(part)
        count += len(parts)
        shape = (dict(type="LineString", coordinates=parts[0]) if len(parts) == 1 else
                 dict(type="MultiLineString", coordinates=parts))
        features.append(dict(type="Feature", geometry=shape, properties=dict(segment=j)))
    body = json.dumps(dict(type="FeatureCollection", features=features), separators=(",", ":"))
    return artifact("track.geojson", "application/geo+json", body, features=len(features), lines=count)


def _frame(title, label, summary, body, note):
    require(type(title) is str and title.strip() and title.isprintable() and len(title) <= 32,
            "Use a printable title of up to 32 characters")
    name = escape(title)
    distance = summary["distance_m"]
    points, parts = summary["points"], summary["segment_count"]
    subtitle = f"{points} points   /   {parts} segment"+("s" if parts != 1 else "")
    metric = f"{distance:,.0f} m" if distance < 1000 else f"{distance/1000:,.2f} km"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="600" viewBox="0 0 920 600"
 font-family="system-ui,sans-serif" fill="#edfaf8" role="img">
<title>{name}</title><desc>{label}. {metric}. {subtitle}. {note}</desc>
<rect width="920" height="600" rx="24" fill="#08182d"/>
<text x="40" y="44" fill="#5de4cc" font-size="15" letter-spacing="3">POCKET   /   {label}</text>
<text x="40" y="92" font-size="{min(34, 600//len(title))}" font-weight="700">{name}</text>
<text x="878" y="62" text-anchor="end" font-size="30" font-weight="650">{metric}</text>
<text x="878" y="92" text-anchor="end" font-size="16" fill="#bbcede">{subtitle}</text>
<rect x="40" y="122" width="840" height="396" rx="14" fill="#112843"/>
{body}
<text x="40" y="566" font-size="17" fill="#bbcede">{note}</text>
</svg>'''


def _polyline(xys):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in xys)


@tool("track.map_svg",
      "Draw an editable north-up SVG route with segment breaks, a scale bar and start/end markers. "
      "Local equirectangular sketch for tracks spanning up to 10° away from the poles. No map tiles.",
      _SAMPLE, {"points": 6, "file": {"name": "trail-map.svg"}})
def map_svg(segments: list, title: str = "Trail map"):
    summary = stats(segments)
    lat = [p[1] for s in segments for p in s]
    lon0 = segments[0][0][0]
    lon = [_delta(p[0]-lon0) for s in segments for p in s]
    require(max(map(abs, lat)) <= 85 and max(lat)-min(lat) <= 10 and max(lon)-min(lon) <= 10,
            "Use a local route spanning up to ten degrees, within latitudes -85 to +85")
    x0, y0 = (max(lon)+min(lon))/2, (max(lat)+min(lat))/2
    dy = math.radians(1)*_R
    dx = dy*math.cos(math.radians(y0))
    scale = min(712/max(1, (max(lon)-min(lon))*dx), 292/max(1, (max(lat)-min(lat))*dy))
    step = 10**math.floor(math.log10(140/scale))
    bar = max(i*step for i in (1, 2, 5) if i*step*scale <= 140.00001)
    bar_label = f"{bar:g} m" if bar < 1000 else f"{bar/1000:g} km"
    body = ['<g stroke="#25405a" stroke-width="1">']
    body.extend(f'<path d="M{x},122v396"/>' for x in range(100, 880, 60))
    body.extend(f'<path d="M40,{y}h840"/>' for y in range(182, 518, 60))
    body.extend(['</g>', '<path d="M842 164l-10 22 10-5 10 5z" fill="#fff"/>',
                 '<text x="842" y="155" text-anchor="middle" font-size="16">N</text>',
                 f'<path d="M64,488v8h{bar*scale:.2f}v-8" stroke="#bbcede" stroke-width="2" fill="none"/>',
                 f'<text x="{80+bar*scale:.2f}" y="500" font-size="15">{bar_label}</text>'])
    for part in segments:
        pts = [(460+(_delta(p[0]-lon0)-x0)*dx*scale, 314-(p[1]-y0)*dy*scale) for p in part]
        body.append(f'<polyline points="{_polyline(pts)}" stroke="#5de4cc" stroke-width="5" '
                    'stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        for (x, y), color, r in [(pts[0], "#5de4cc", 10), (pts[-1], "#ffc36c", 7)]:
            body.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}" stroke="#08182d" stroke-width="3"/>')
    svg = _frame(title, "ROUTE", summary, "".join(body),
                 "Teal start   /   Amber end   /   Approximate scale at centre latitude")
    return artifact("trail-map.svg", "image/svg+xml", svg, points=summary["points"])


@tool("track.profile_svg",
      "Plot an editable SVG elevation profile against cumulative horizontal distance with gap breaks, "
      "ascent and descent. Requires elevation at each point.",
      _SAMPLE, {"points": 6, "ascent_m": 105, "file": {"name": "elevation.svg"}})
def profile_svg(segments: list, title: str = "Elevation profile"):
    summary = stats(segments)
    require(summary["ascent_m"] is not None, "Use a GPX with elevation for every track point")
    length = summary["distance_m"]
    require(length >= 0.001, "Use a track with positive horizontal length")
    z = [p[2] for s in segments for p in s]
    top, bottom = max(z), min(z)
    pad = max(1, (top-bottom)*0.08)
    high, low = top+pad, bottom-pad
    body = []
    for i in range(5):
        y = 160+i*76
        height = high-(high-low)*i/4
        body.append(f'<path d="M144,{y}h700" stroke="#36516b"/><text x="133" y="{y+5}" font-size="15" '
                    f'text-anchor="end">{height:,.1f} m</text>')
        label = f"{length*i/4000:,.2f} km" if length >= 1000 else f"{length*i/4:.1f} m"
        body.append(f'<text x="{144+i*175}" y="498" font-size="15" text-anchor="middle">{label}</text>')
    distance = 0.
    for part in segments:
        pts = []
        for i, p in enumerate(part):
            if i:
                distance += _dist(part[i-1], p)
            pts.append((144+700*distance/length, 160+304*(high-p[2])/(high-low)))
        body.append(f'<polygon fill="#5de4cc" opacity=".16" points="{pts[0][0]:.2f},464 {_polyline(pts)} {pts[-1][0]:.2f},464"/>')
        body.append(f'<polyline points="{_polyline(pts)}" stroke="#5de4cc" stroke-width="4" fill="none" stroke-linejoin="round"/>')
    note = (f'Ascent {summary["ascent_m"]:,.1f} m   /   Descent {summary["descent_m"]:,.1f} m   /   '
            f'High {top:,.1f} m   /   Low {bottom:,.1f} m')
    svg = _frame(title, "ELEVATION", summary, "".join(body), note)
    return artifact("elevation.svg", "image/svg+xml", svg, points=summary["points"], ascent_m=summary["ascent_m"])


@tool("track.trim_ends",
      "Remove recorded positions and connecting legs near the first and last positions of a trip. "
      "Drop timestamps and elevations. Retained geometry still reveals locations and may identify the trip.",
      {**_SAMPLE, "radius_m": 100}, {"points": 4, "removed": 2, "segment_count": 1})
def trim_ends(segments: list, radius_m: float = 200):
    """A chord test conservatively rejects any leg crossing either endpoint zone.

    If the minor great-circle arc passes within radius_m of a centre, the
    corresponding point on its chord is at most one sagitta farther away.
    Dropping that whole leg avoids joining across hidden points or regions.
    """
    n = _valid(segments)
    require(1 <= radius_m <= 100000, "Use an endpoint radius between 1 and 100000 metres")
    centres = [_xyz(segments[0][0]), _xyz(segments[-1][-1])]
    result = []
    for part in segments:
        current = []
        for a, b in zip(part, part[1:]):
            u, v = _xyz(a), _xyz(b)
            sagitta = 2*_R*math.sin(_dist(a, b)/(4*_R))**2
            if min(_chord_sq(u, v, c) for c in centres) <= (radius_m+sagitta+1e-6)**2:
                if current:
                    result.append(current)
                    current = []
                continue
            if not current:
                current.append([*a[:2], None, None])
            current.append([*b[:2], None, None])
        if current:
            result.append(current)
    require(result, "No continuous legs remain outside the endpoint zones")
    kept = _valid(result)
    return dict(segments=result, segment_count=len(result), points=kept, removed=n-kept, radius_m=radius_m,
                scope="Only the trip start and end zones are filtered. Retained coordinates disclose locations.")
