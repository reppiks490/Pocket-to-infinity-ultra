"""Bounded, deterministic data visualization artifacts from caller supplied values.

These routes emit self-contained SVG files. They never read local files, fetch
data, execute markup, or use an external renderer.
"""
from __future__ import annotations

import base64
from fractions import Fraction
import html
import math
import statistics

from .contracts import Refused, Route, fields


DESCRIPTIONS = {
    "viz.bar_chart": "Create a labeled categorical bar chart from paired supplied labels and values, with a zero baseline and signed values.",
    "viz.line_chart": "Plot up to eight labeled x/y series on shared numeric axes, sorted by x and rendered as an SVG artifact.",
    "viz.scatter_plot": "Plot supplied numeric x/y observations on scaled axes as a standalone SVG scatter artifact.",
    "viz.histogram": "Bin supplied numeric observations with a closed final edge and return counts and exact bin edges with an SVG artifact.",
    "viz.box_plot": "Compare bounded numeric groups with inclusive quartiles, Tukey whiskers, outliers, and an SVG artifact.",
    "viz.heatmap": "Render a rectangular numeric matrix as a labeled SVG heatmap with a shared color scale and cell range summary.",
}

COLORS = ("#4cc9f0", "#f72585", "#b8e986", "#ffd166", "#a78bfa", "#ff8c42", "#2dd4bf", "#f87171")
BG = "#10172a"
GRID = "#35415d"
FG = "#eef2ff"
MUTED = "#aab7ce"


def need(condition, message="Invalid bounded visualization input"):
    if not condition:
        raise Refused(message)


def text(value, maximum=96):
    need(type(value) is str and 1 <= len(value) <= maximum, "Invalid label or title")
    need(all(not (ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or 0xd800 <= ord(c) <= 0xdfff)
             and ord(c) & 0xffff not in (0xfffe, 0xffff) for c in value), "Invalid control character")
    return value


def number(value, maximum=1e12):
    need(type(value) in (int, float) and math.isfinite(value) and abs(value) <= maximum,
         "Expected finite bounded numbers")
    return float(value)


def integer(value, low, high):
    valid = type(value) is int or (type(value) is float and math.isfinite(value) and value.is_integer())
    need(valid, "Invalid bounded chart dimension")
    need(low <= value <= high, "Invalid bounded chart dimension")
    return int(value)


def sequence(value, low, high):
    need(type(value) is list and low <= len(value) <= high, "Invalid bounded series length")
    return value


def label_list(value, low, high):
    return [text(item, 48) for item in sequence(value, low, high)]


def dimensions(a):
    return integer(a.get("width", 960), 640, 1600), integer(a.get("height", 600), 420, 1000)


def title_for(a, default):
    return text(a.get("title", default), 96)


def point(value):
    need(type(value) is list and len(value) == 2, "Each point must contain exactly x and y")
    return [number(value[0]), number(value[1])]


def normalize(route, args):
    if route == "viz.bar_chart":
        a = fields(args, ("labels", "values"), ("title", "width", "height"))
        labels = label_list(a["labels"], 1, 60)
        values = [number(v) for v in sequence(a["values"], 1, 60)]
        need(len(labels) == len(values), "Labels and values must have equal length")
        width, height = dimensions(a)
        return {"labels": labels, "values": values, "title": title_for(a, "Bar chart"), "width": width, "height": height}
    if route == "viz.line_chart":
        a = fields(args, ("series",), ("title", "width", "height"))
        groups = sequence(a["series"], 1, 8)
        out = []
        total = 0
        for group in groups:
            need(type(group) is dict and set(group) == {"label", "points"}, "Invalid line series")
            points = [point(p) for p in sequence(group["points"], 2, 100)]
            total += len(points)
            out.append({"label": text(group["label"], 48), "points": sorted(points, key=lambda p: p[0])})
        need(total <= 600, "Too many line points")
        width, height = dimensions(a)
        return {"series": out, "title": title_for(a, "Line chart"), "width": width, "height": height}
    if route == "viz.scatter_plot":
        a = fields(args, ("points",), ("title", "width", "height"))
        points = [point(p) for p in sequence(a["points"], 1, 500)]
        width, height = dimensions(a)
        return {"points": points, "title": title_for(a, "Scatter plot"), "width": width, "height": height}
    if route == "viz.histogram":
        a = fields(args, ("values", "bins"), ("title", "width", "height"))
        values = [number(v) for v in sequence(a["values"], 1, 1500)]
        bins = integer(a["bins"], 1, 60)
        width, height = dimensions(a)
        return {"values": values, "bins": bins, "title": title_for(a, "Histogram"), "width": width, "height": height}
    if route == "viz.box_plot":
        a = fields(args, ("groups",), ("title", "width", "height"))
        groups = sequence(a["groups"], 1, 10)
        out = []
        total = 0
        for group in groups:
            need(type(group) is dict and set(group) == {"label", "values"}, "Invalid box plot group")
            values = [number(v) for v in sequence(group["values"], 1, 250)]
            total += len(values)
            out.append({"label": text(group["label"], 48), "values": sorted(values)})
        need(total <= 1000, "Too many box plot observations")
        width, height = dimensions(a)
        return {"groups": out, "title": title_for(a, "Box plot"), "width": width, "height": height}
    if route == "viz.heatmap":
        a = fields(args, ("matrix",), ("x_labels", "y_labels", "title", "width", "height"))
        rows = sequence(a["matrix"], 1, 30)
        matrix = [list(map(number, sequence(row, 1, 30))) for row in rows]
        columns = len(matrix[0])
        need(all(len(row) == columns for row in matrix), "Heatmap rows must be rectangular")
        x_labels = label_list(a["x_labels"], columns, columns) if "x_labels" in a else [str(i + 1) for i in range(columns)]
        y_labels = label_list(a["y_labels"], len(matrix), len(matrix)) if "y_labels" in a else [str(i + 1) for i in range(len(matrix))]
        width, height = dimensions(a)
        return {"matrix": matrix, "x_labels": x_labels, "y_labels": y_labels,
                "title": title_for(a, "Heatmap"), "width": width, "height": height}
    raise Refused("Unknown visualization route")


def fmt(value):
    """Round SVG coordinates only. Displayed measurements need their own scale."""
    value = math.floor(float(value) * 1000 + 0.5) / 1000
    if value == 0:
        value = 0.0
    return f"{value:.3f}".rstrip("0").rstrip(".")


def value_label(value, precision=12):
    """Compact significant digits, including values far below a pixel."""
    if value == 0:
        return "0"
    mantissa, _, exponent = format(value, f".{precision}g").partition("e")
    return mantissa + ("e" + str(int(exponent)) if exponent else "")


def distinct_labels(values):
    """Use shared precision that keeps distinct measurements distinguishable."""
    count = len(set(values))
    for precision in range(6, 18):
        labels = [value_label(v, precision) for v in values]
        if len(set(labels)) == count:
            return labels
    raise Refused("Choose units that allow the plotted labels to be distinguished.")


def ticks(start, end):
    # Adjacent representable floats may leave room for fewer than five ticks.
    values = list(dict.fromkeys([start] + [start + i * (end - start) / 4 for i in range(1, 4)] + [end]))
    return zip(values, distinct_labels(values))


def esc(value):
    return html.escape(str(value), quote=True)


def document(name, title, width, height, body, summary, kind):
    t = esc(title)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" role="img" aria-label="{t}">'
           f'<title>{t}</title><rect width="100%" height="100%" fill="{BG}"/>{body}</svg>')
    raw = svg.encode("utf-8")
    need(len(raw) <= 250_000, "Rendered SVG exceeds the output bound")
    return {"kind": kind, "title": title, "file": {"name": name, "mime": "image/svg+xml",
            "base64": base64.b64encode(raw).decode("ascii")}, "bytes": len(raw),
            "summary": summary, "scope": "SUPPLIED_DATA_STATIC_SVG_ONLY"}


def header(title, width):
    return (f'<text x="74" y="38" fill="{FG}" font-family="sans-serif" font-size="23">{esc(title)}</text>'
            f'<line x1="74" x2="{width - 30}" y1="58" y2="58" stroke="{GRID}"/>')


def scale_domain(values, include_zero=False):
    low, high = min(values), max(values)
    if include_zero:
        low, high = min(0.0, low), max(0.0, high)
    if low == high:
        pad = max(abs(low) * 0.08, 1.0)
    else:
        pad = (high - low) * 0.06
    return low - pad, high + pad


def grid(width, height, low, high, y):
    left, right, top, bottom = 74, width - 30, 82, height - 72
    body = ""
    for value, label in ticks(high, low):
        yy = y(value)
        size = min(10, 97 // len(label))
        body += (f'<line x1="{left}" x2="{right}" y1="{fmt(yy)}" y2="{fmt(yy)}" stroke="{GRID}"/>'
                 f'<text x="{left - 8}" y="{fmt(yy + 4)}" text-anchor="end" fill="{MUTED}" '
                 f'font-family="sans-serif" font-size="{size}">{esc(label)}</text>')
    body += f'<line x1="{left}" x2="{right}" y1="{fmt(bottom)}" y2="{fmt(bottom)}" stroke="{MUTED}"/>'
    return body, left, right, top, bottom


def x_axis(width, height, low, high, x):
    bottom = height - 72
    body = ""
    for value, label in ticks(low, high):
        xx = x(value)
        anchor = "end" if value == high else "middle"
        body += (f'<line x1="{fmt(xx)}" x2="{fmt(xx)}" y1="{fmt(bottom)}" y2="{fmt(bottom+5)}" stroke="{MUTED}"/>'
                 f'<text x="{fmt(xx)}" y="{fmt(bottom+19)}" text-anchor="{anchor}" fill="{MUTED}" '
                 f'font-family="sans-serif" font-size="10">{esc(label)}</text>')
    return body


def bar_chart(a):
    values, labels = a["values"], a["labels"]
    width, height = a["width"], a["height"]
    low, high = scale_domain(values, include_zero=True)
    y = lambda v: height - 72 - (v - low) * (height - 154) / (high - low)
    body = header(a["title"], width)
    axes, left, right, top, bottom = grid(width, height, low, high, y)
    body += axes
    zero = y(0.0)
    body += f'<line x1="{left}" x2="{right}" y1="{fmt(zero)}" y2="{fmt(zero)}" stroke="{FG}" stroke-width="1.5"/>'
    slot = (right - left) / len(values)
    bw = max(1.0, slot * 0.68)
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + (i + 0.5) * slot
        yy = y(value)
        body += f'<rect x="{fmt(x-bw/2)}" y="{fmt(min(yy,zero))}" width="{fmt(bw)}" height="{fmt(abs(zero-yy))}" fill="{COLORS[0]}"/>'
        body += (f'<text x="{fmt(x)}" y="{height-34}" transform="rotate(-30 {fmt(x)} {height-34})" '
                 f'text-anchor="end" fill="{MUTED}" font-family="sans-serif" font-size="10">{esc(label)}</text>')
    summary = {"count": len(values), "minimum": min(values), "maximum": max(values), "zero_baseline": True}
    return document("bar-chart.svg", a["title"], width, height, body, summary, "bar_chart")


def line_chart(a):
    points = [p for group in a["series"] for p in group["points"]]
    xl, xh = scale_domain([p[0] for p in points])
    yl, yh = scale_domain([p[1] for p in points])
    width, height = a["width"], a["height"]
    left, right, top, bottom = 74, width - 30, 82, height - 72
    x = lambda v: left + (v-xl)*(right-left)/(xh-xl)
    y = lambda v: bottom - (v-yl)*(bottom-top)/(yh-yl)
    body = header(a["title"], width)
    axes, _, _, _, _ = grid(width, height, yl, yh, y)
    body += axes + x_axis(width, height, xl, xh, x)
    for i, group in enumerate(a["series"]):
        color = COLORS[i]
        coords = [(x(px), y(py)) for px, py in group["points"]]
        body += f'<polyline points="{" ".join(f"{fmt(px)},{fmt(py)}" for px,py in coords)}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>'
        body += "".join(f'<circle cx="{fmt(px)}" cy="{fmt(py)}" r="3" fill="{color}"/>' for px, py in coords)
        lx = 90 + (i % 4) * ((width - 140) / 4)
        ly = height - 30 + (i // 4) * 14
        body += f'<line x1="{fmt(lx)}" x2="{fmt(lx+16)}" y1="{fmt(ly-4)}" y2="{fmt(ly-4)}" stroke="{color}" stroke-width="3"/><text x="{fmt(lx+21)}" y="{fmt(ly)}" fill="{MUTED}" font-family="sans-serif" font-size="11">{esc(group["label"])}</text>'
    summary = {"series_count": len(a["series"]), "point_count": len(points), "x_range": [min(p[0] for p in points), max(p[0] for p in points)]}
    return document("line-chart.svg", a["title"], width, height, body, summary, "line_chart")


def scatter_plot(a):
    points = a["points"]
    xl, xh = scale_domain([p[0] for p in points])
    yl, yh = scale_domain([p[1] for p in points])
    width, height = a["width"], a["height"]
    left, right, top, bottom = 74, width - 30, 82, height - 72
    x = lambda v: left + (v-xl)*(right-left)/(xh-xl)
    y = lambda v: bottom - (v-yl)*(bottom-top)/(yh-yl)
    axes, _, _, _, _ = grid(width, height, yl, yh, y)
    body = header(a["title"], width) + axes + x_axis(width, height, xl, xh, x)
    body += "".join(f'<circle cx="{fmt(x(px))}" cy="{fmt(y(py))}" r="4" fill="{COLORS[0]}" fill-opacity="0.88"/>' for px, py in points)
    summary = {"point_count": len(points), "x_range": [min(p[0] for p in points), max(p[0] for p in points)],
               "y_range": [min(p[1] for p in points), max(p[1] for p in points)]}
    return document("scatter-plot.svg", a["title"], width, height, body, summary, "scatter_plot")


def histogram(a):
    values, bins = a["values"], a["bins"]
    # Decimal input boundaries must stay in the bin that starts there.
    # Rational arithmetic also handles repeating edges without an epsilon.
    observations = [Fraction(str(v)) for v in values]
    lo, hi = min(observations), max(observations)
    if lo == hi:
        pad = max(abs(lo) / 20, Fraction(1, 2))
        lo, hi = lo - pad, hi + pad
    step = (hi - lo) / bins
    exact = [lo + step * i for i in range(bins + 1)]
    edges = [float(edge) for edge in exact]
    need(len(set(edges)) == len(edges), "Use fewer bins to keep numeric boundaries distinct.")
    counts = [0] * bins
    for value in observations:
        index = min(bins - 1, (value - lo) // step)
        counts[index] += 1
    width, height = a["width"], a["height"]
    top, bottom, left, right = 82, height - 72, 74, width - 30
    ymax = max(counts) or 1
    body = header(a["title"], width)
    for i in range(5):
        count = ymax - i * ymax / 4
        yy = top + i * (bottom - top) / 4
        body += f'<line x1="{left}" x2="{right}" y1="{fmt(yy)}" y2="{fmt(yy)}" stroke="{GRID}"/><text x="{left-8}" y="{fmt(yy+4)}" text-anchor="end" fill="{MUTED}" font-size="10">{esc(fmt(count))}</text>'
    slot = (right - left) / bins
    for i, count in enumerate(counts):
        bar_height = count / ymax * (bottom - top)
        body += f'<rect x="{fmt(left+i*slot+0.5)}" y="{fmt(bottom-bar_height)}" width="{fmt(max(1,slot-1))}" height="{fmt(bar_height)}" fill="{COLORS[0]}"/>'
    labels = distinct_labels(edges)
    stride = max(1, math.ceil((8 + 6 * max(map(len, labels))) / slot))
    for i, label in enumerate(labels):
        if i == bins or (i % stride == 0 and bins - i >= stride):
            anchor = "end" if i == bins else "middle"
            body += f'<text x="{fmt(left+i*slot)}" y="{height-42}" text-anchor="{anchor}" fill="{MUTED}" font-size="9">{esc(label)}</text>'
    summary = {"sample_count": len(values), "bins": bins, "counts": counts, "bin_edges": edges,
               "exact_bin_edges": [str(edge) for edge in exact],
               "minimum": min(values), "maximum": max(values), "last_bin_includes_upper_edge": True}
    return document("histogram.svg", a["title"], width, height, body, summary, "histogram")


def quartiles(values):
    if len(values) == 1:
        return values[0], values[0], values[0]
    q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return q1, statistics.median(values), q3


def box_plot(a):
    specs = []
    all_values = []
    for group in a["groups"]:
        vals = group["values"]
        q1, median, q3 = quartiles(vals)
        iqr = q3 - q1
        low_fence, high_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        within = [v for v in vals if low_fence <= v <= high_fence]
        outliers = [v for v in vals if v < low_fence or v > high_fence]
        item = {"label": group["label"], "count": len(vals), "q1": q1, "median": median, "q3": q3,
                "low_whisker": min(within), "high_whisker": max(within), "outliers": outliers}
        specs.append(item)
        all_values.extend(vals)
    lo, hi = scale_domain(all_values)
    width, height = a["width"], a["height"]
    top, bottom, left, right = 82, height - 72, 74, width - 30
    y = lambda v: bottom - (v-lo)*(bottom-top)/(hi-lo)
    axes, _, _, _, _ = grid(width, height, lo, hi, y)
    body = header(a["title"], width) + axes
    slot = (right - left) / len(specs)
    for i, box in enumerate(specs):
        cx = left + (i + 0.5) * slot
        bw = min(64, slot * 0.5)
        body += f'<line x1="{fmt(cx)}" x2="{fmt(cx)}" y1="{fmt(y(box["high_whisker"]))}" y2="{fmt(y(box["q3"]))}" stroke="{COLORS[0]}"/><line x1="{fmt(cx)}" x2="{fmt(cx)}" y1="{fmt(y(box["q1"]))}" y2="{fmt(y(box["low_whisker"]))}" stroke="{COLORS[0]}"/>'
        body += f'<line x1="{fmt(cx-bw/4)}" x2="{fmt(cx+bw/4)}" y1="{fmt(y(box["high_whisker"]))}" y2="{fmt(y(box["high_whisker"]))}" stroke="{COLORS[0]}"/><line x1="{fmt(cx-bw/4)}" x2="{fmt(cx+bw/4)}" y1="{fmt(y(box["low_whisker"]))}" y2="{fmt(y(box["low_whisker"]))}" stroke="{COLORS[0]}"/>'
        q3y, q1y = y(box["q3"]), y(box["q1"])
        body += f'<rect x="{fmt(cx-bw/2)}" y="{fmt(q3y)}" width="{fmt(bw)}" height="{fmt(max(1,q1y-q3y))}" fill="{COLORS[0]}" fill-opacity="0.32" stroke="{COLORS[0]}"/>'
        body += f'<line x1="{fmt(cx-bw/2)}" x2="{fmt(cx+bw/2)}" y1="{fmt(y(box["median"]))}" y2="{fmt(y(box["median"]))}" stroke="{FG}" stroke-width="2"/>'
        for outlier in box["outliers"]:
            body += f'<circle cx="{fmt(cx)}" cy="{fmt(y(outlier))}" r="3" fill="{COLORS[1]}"/>'
        body += f'<text x="{fmt(cx)}" y="{height-37}" text-anchor="middle" fill="{MUTED}" font-size="11">{esc(box["label"])}</text>'
    return document("box-plot.svg", a["title"], width, height, body,
                    {"groups": specs, "quartile_method": "inclusive_linear", "whisker_rule": "Tukey_1.5_IQR"}, "box_plot")


def heatmap(a):
    matrix = a["matrix"]
    values = [v for row in matrix for v in row]
    lo, hi = min(values), max(values)
    width, height = a["width"], a["height"]
    left, top, right, bottom = 100, 92, width - 32, height - 76
    rows, columns = len(matrix), len(matrix[0])
    labels = dict(zip(values, distinct_labels(values)))
    cell_w, cell_h = (right - left) / columns, (bottom - top) / rows
    body = header(a["title"], width)
    for j, label in enumerate(a["x_labels"]):
        body += f'<text x="{fmt(left+(j+0.5)*cell_w)}" y="{top-12}" text-anchor="middle" fill="{MUTED}" font-size="10">{esc(label)}</text>'
    for i, (label, row) in enumerate(zip(a["y_labels"], matrix)):
        yy = top + i * cell_h
        body += f'<text x="{left-8}" y="{fmt(yy+cell_h/2+4)}" text-anchor="end" fill="{MUTED}" font-size="10">{esc(label)}</text>'
        for j, value in enumerate(row):
            ratio = 0.5 if hi == lo else (value - lo) / (hi - lo)
            red = math.floor(45 + 210 * ratio + 0.5)
            blue = math.floor(220 - 155 * ratio + 0.5)
            green = math.floor(110 - 45 * abs(ratio - 0.5) + 0.5)
            color = f"#{red:02x}{green:02x}{blue:02x}"
            xx = left + j * cell_w
            body += f'<rect x="{fmt(xx)}" y="{fmt(yy)}" width="{fmt(cell_w)}" height="{fmt(cell_h)}" fill="{color}" stroke="{BG}" stroke-width="1"/>'
            if rows * columns <= 400 and 6 * len(labels[value]) + 4 <= cell_w and cell_h >= 12:
                body += f'<text x="{fmt(xx+cell_w/2)}" y="{fmt(yy+cell_h/2+4)}" text-anchor="middle" fill="#10172a" font-size="10">{esc(labels[value])}</text>'
    body += f'<text x="{left}" y="{height-34}" fill="{MUTED}" font-size="10">{esc(labels[lo])}</text><text x="{right}" y="{height-34}" text-anchor="end" fill="{MUTED}" font-size="10">{esc(labels[hi])}</text>'
    summary = {"rows": rows, "columns": columns, "minimum": min(values), "maximum": max(values)}
    return document("heatmap.svg", a["title"], width, height, body, summary, "heatmap")


BUILDERS = {"viz.bar_chart": bar_chart, "viz.line_chart": line_chart, "viz.scatter_plot": scatter_plot,
            "viz.histogram": histogram, "viz.box_plot": box_plot, "viz.heatmap": heatmap}


def compute(route, args):
    a = normalize(route, args)
    result = BUILDERS[route](a)
    return result


def routes():
    def validate(name, args):
        normalized = normalize(name, args)
        return normalized

    schemas = {name: schema(name) for name in DESCRIPTIONS}
    return {name: Route(description, "Pocket verified master · deterministic local SVG", "local_compute",
                        lambda a, _http, route=name: compute(route, a),
                        lambda a, route=name: validate(route, a), input_schema=schemas[name])
            for name, description in DESCRIPTIONS.items()}


def schema(route):
    N = {"type": "number", "minimum": -1_000_000_000_000, "maximum": 1_000_000_000_000}
    I = lambda low, high: {"type": "integer", "minimum": low, "maximum": high}
    S = lambda low, high: {"type": "string", "minLength": low, "maxLength": high}
    A = lambda item, low, high: {"type": "array", "items": item, "minItems": low, "maxItems": high}
    O = lambda props, required=None: {"type": "object", "properties": props,
                                      "required": list(props) if required is None else required,
                                      "additionalProperties": False}
    point_schema = A(N, 2, 2)
    dims = {"width": I(640, 1600), "height": I(420, 1000), "title": S(1, 96)}
    if route == "viz.bar_chart":
        return O({"labels": A(S(1, 48), 1, 60), "values": A(N, 1, 60), **dims}, ["labels", "values"])
    if route == "viz.line_chart":
        return O({"series": A(O({"label": S(1, 48), "points": A(point_schema, 2, 100)}), 1, 8), **dims}, ["series"])
    if route == "viz.scatter_plot":
        return O({"points": A(point_schema, 1, 500), **dims}, ["points"])
    if route == "viz.histogram":
        return O({"values": A(N, 1, 1500), "bins": I(1, 60), **dims}, ["values", "bins"])
    if route == "viz.box_plot":
        return O({"groups": A(O({"label": S(1, 48), "values": A(N, 1, 250)}), 1, 10), **dims}, ["groups"])
    rows = A(A(N, 1, 30), 1, 30)
    return O({"matrix": rows, "x_labels": A(S(1, 48), 1, 30), "y_labels": A(S(1, 48), 1, 30), **dims}, ["matrix"])
