"""Bounded table → SVG renderers. Each mapping names a column in supplied rows.

Categorical axes follow caller order. No file system, HTTP, script, interpolation
of user markup, automatic imputation, or source of observations other than rows.
"""
import math

from pocket_executor import Refused, Route, fields
from visualization_artifacts import (
    BG, COLORS, FG, GRID, MUTED, dimensions, document, esc, fmt, need, number,
    scale_domain, sequence, text,
)


# Label, minimum/maximum rows, required column mappings and description.
SPECS = {
    "viz.stacked_area": ("Stacked area", 2, 60, ("x", "series"),
                         "Stack 2–8 nonnegative series across ordered categories. Return column totals and an SVG."),
    "viz.donut": ("Share by category", 1, 300, ("label", "value"),
                  "Combine rows by category and render 1–8 shares, totals and percentages as a donut SVG."),
    "viz.violin": ("Distribution by group", 2, 500, ("group", "value"),
                   "Compare 1–8 groups using Gaussian kernel density, medians and sample counts. Requires two observations per group."),
    "viz.candlestick": ("Open, high, low and close", 1, 60, ("x", "open", "high", "low", "close"),
                        "Validate supplied OHLC ranges and render candlesticks in the supplied category order."),
    "viz.sankey": ("Flow by stage", 1, 48, ("source", "target", "value"),
                   "Render a conserved acyclic flow network with proportional bands and audited node totals."),
}


def _label(value, maximum=48):
    name = text(value, maximum)
    need(name.strip(), "Blank chart label")
    return name


def _column(value):
    name = _label(value)
    need(name not in ("__proto__", "prototype", "constructor"), "Reserved column name")
    return name


def _numeric(value):
    n = number(value, 1e8)
    need(n == 0 or abs(n) >= 1e-6, "Use units with magnitude at least 0.000001")
    return n


def _normalize(route, args):
    if route not in SPECS:
        raise Refused("Unknown table chart")
    default, minimum, maximum, mappings, _ = SPECS[route]
    source = fields(args, ("rows", *mappings), ("title", "width", "height", "unit"))
    width, height = dimensions(source)
    a = {"title": _label(source.get("title", default), 96), "width": width, "height": height}
    if "unit" in source:
        a["unit"] = _label(source["unit"], 20)
    columns = []
    categories = set()
    for field in mappings:
        if field == "series":
            a[field] = [_column(name) for name in sequence(source[field], 2, 8)]
            columns.extend(a[field])
        else:
            a[field] = _column(source[field])
            columns.append(a[field])
            if field in ("x", "label", "group", "source", "target"):
                categories.add(a[field])
    need(len(set(columns)) == len(columns), "Choose distinct mapped columns")
    rows, seen = [], set()
    for row in sequence(source["rows"], minimum, maximum):
        need(type(row) is dict and all(key in row for key in columns), "Each row needs all mapped columns")
        projected = {}
        for key in columns:
            value = row[key]
            if key in categories:
                if key == a.get("x") and type(value) in (int, float):
                    value = _numeric(value)
                    need(value.is_integer(), "Use text for noninteger category labels")
                    value = str(int(value))
                projected[key] = _label(value)
            else:
                projected[key] = _numeric(value)
        if "x" in a:
            category = projected[a["x"]]
            need(category not in seen, "Duplicate x category")
            seen.add(category)
        rows.append(projected)
    a["rows"] = rows
    return a


def _clip(value, limit):
    return value if len(value) <= limit else value[:limit-1] + "…"


def _short(n):
    # Avoid turning a small nonzero quantity into a displayed zero.
    if n and abs(n) < 0.01:
        return fmt(n * 1e6) + "e-6"
    return fmt(n)


def _caption(x, y, label, anchor="middle", size=12, color=FG):
    return (f'<text x="{fmt(x)}" y="{fmt(y)}" text-anchor="{anchor}" '
            f'font-size="{size}" fill="{color}">{esc(label)}</text>')


def _tip(label):
    return f"<title>{esc(label)}</title>"


def _output(a, kind, body, summary):
    width, height = a["width"], a["height"]
    title = _clip(a["title"], (width - 210) // 14)
    head = _caption(40, 41, title, "start", 22)
    if "unit" in a:
        head += _caption(width - 40, 40, a["unit"], "end", 12, MUTED)
        summary["unit"] = a["unit"]
    head += f'<path d="M40 59H{width-40}" stroke="{GRID}"/>'
    return document(kind.replace("_", "-") + ".svg", a["title"], width, height,
                    f'<g font-family="sans-serif">{head}{body}</g>', summary, kind)


def _axes(a, lo, hi):
    left, right, top, bottom = 100, a["width"] - 50, 90, a["height"] - 88
    need(hi - lo >= 0.000001, "Change units to increase the visible range")

    def y(value):
        return bottom - (value - lo) / (hi - lo) * (bottom - top)

    body = ""
    for i in range(5):
        yy = top + i * (bottom - top) / 4
        value = hi - i * (hi - lo) / 4
        body += f'<path d="M{left} {fmt(yy)}H{right}" stroke="{GRID}"/>'
        body += _caption(left-9, yy+4, _short(value), "end", 10, MUTED)
    return body, y, left, right, bottom


def _ticks(labels, pos, bottom, span):
    # Retain both endpoints and thin dense axes to a readable label count.
    stride = max(1, math.ceil((len(labels)-1) / max(1, span // 90)))
    body = ""
    for i, label in enumerate(labels):
        if i == len(labels)-1 or (i % stride == 0 and len(labels)-1-i >= stride):
            body += _caption(pos(i), bottom+23, _clip(label, 11), size=11, color=MUTED)
    return body


def _stacked_area(a):
    rows, series = a["rows"], a["series"]
    labels = [r[a["x"]] for r in rows]
    totals = [0.0] * len(rows)
    levels = [totals]
    for key in series:
        need(all(row[key] >= 0 for row in rows), "Stacked values must be nonnegative")
        totals = [v + row[key] for v, row in zip(totals, rows)]
        levels.append(totals)
    need(max(totals) > 0, "Stack needs a positive total")
    body, y, left, right, bottom = _axes(a, 0, max(totals))

    def x(i):
        return left + (right-left) * i / (len(rows)-1)

    def points(level):
        return [f"{fmt(x(i))},{fmt(y(value))}" for i, value in enumerate(level)]

    for i, key in enumerate(series):
        coords = points(levels[i+1]) + points(levels[i])[::-1]
        body += (f'<polygon points="{" ".join(coords)}" fill="{COLORS[i]}" fill-opacity="0.8" '
                 f'stroke="{BG}" stroke-width="1">{_tip(key)}</polygon>')
        lx = left + (i % 4) * ((right-left)/4)
        ly = bottom + 50 + i//4 * 19
        body += f'<circle cx="{fmt(lx)}" cy="{ly-4}" r="5" fill="{COLORS[i]}"/>'
        body += _caption(lx+12, ly, _clip(key, (right-left)//32-2), "start", 11)
    body += _ticks(labels, x, bottom, right-left)
    body += f'<polyline points="{" ".join(points(totals))}" fill="none" stroke="{FG}" stroke-width="2"/>'
    for i, val in enumerate(totals):
        desc = f"{labels[i]} · {_short(val)}"
        body += (f'<circle cx="{fmt(x(i))}" cy="{fmt(y(val))}" r="3" '
                 f'fill="{FG}">{_tip(desc)}</circle>')
    return _output(a, "stacked_area", body, {"totals": totals, "x_labels": labels, "series_order": series})


def _buckets(a, grouping):
    groups = {}
    for row in a["rows"]:
        groups.setdefault(row[a[grouping]], []).append(row[a["value"]])
    need(len(groups) <= 8, "Use at most eight groups")
    return groups


def _total(values):
    # Same left-to-right addition order on Python and JS.
    result = 0.0
    for v in values:
        result += v
    return result


def _donut(a):
    parts = []
    for name, values in _buckets(a, "label").items():
        need(min(values) >= 0, "Donut values must be nonnegative")
        parts.append({"label": name, "value": _total(values)})
    total = _total(item["value"] for item in parts)
    need(total > 0, "Donut needs a positive total")
    w, h = a["width"], a["height"]
    cx, cy = w * 0.26, (h+60)/2
    radius = min(w * 0.155, (h-110) * 0.36)
    ring = radius * 0.47
    legend = w * 0.51
    step = min(46, (h - 100)/len(parts))
    body = _caption(cx, cy-8, _short(total), size=17) + _caption(cx, cy+15, "Total", color=MUTED)
    start = 0.0
    for i, item in enumerate(parts):
        ratio = item["value"] / total
        percentage = math.floor(ratio * 100000 + 0.5)/1000
        item["percentage"] = percentage
        label = item["label"]
        pct = "<0.001%" if percentage == 0 and ratio else fmt(percentage)+"%"
        if ratio:
            # Use real circumference; some renderers ignore SVG pathLength on circles.
            circumference = 2 * math.pi * radius
            dash = fmt(ratio * circumference)
            need(dash != "0", "Category is too small to render")
            desc = f'{label} · {_short(item["value"])} · {pct}'
            body += (f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(radius)}" fill="none" '
                     f'stroke="{COLORS[i]}" stroke-width="{fmt(ring)}" '
                     f'stroke-dasharray="{dash} {fmt(circumference)}" stroke-dashoffset="{fmt(-start*circumference)}" '
                     f'transform="rotate(-90 {fmt(cx)} {fmt(cy)})">{_tip(desc)}</circle>')
        start += ratio
        yy = cy + (i-(len(parts)-1)/2) * step + 4
        body += f'<circle cx="{fmt(legend)}" cy="{fmt(yy-4)}" r="5" fill="{COLORS[i]}"/>'
        body += _caption(legend+14, yy, _clip(label, max(7, (w//2 - 228)//7)), "start")
        body += _caption(w-113, yy, _short(item["value"]), "end", 11, MUTED)
        body += _caption(w-32, yy, pct, "end", 12, COLORS[i])
    return _output(a, "donut", body, {"total": total, "slices": parts})


def _candlestick(a):
    labels, bars = [], []
    for row in a["rows"]:
        labels.append(row[a["x"]])
        op, high, low, close = [row[a[k]] for k in ("open", "high", "low", "close")]
        need(low <= min(op, close) and high >= max(op, close), "OHLC endpoints outside range")
        bars.append([op, high, low, close])
    minimum, maximum = min(r[2] for r in bars), max(r[1] for r in bars)
    body, y, left, right, bottom = _axes(a, *scale_domain((minimum, maximum)))
    slot = (right-left)/len(bars)
    bw = min(48, slot*0.58)

    def x(i):
        return left + (i+0.5)*slot

    for i, (op, high, low, close) in enumerate(bars):
        color = COLORS[6] if close > op else COLORS[7] if close < op else FG
        desc = labels[i] + " · OHLC " + " / ".join(map(_short, bars[i]))
        hh = max(1, abs(y(op)-y(close)))
        yy = (y(op)+y(close)-hh)/2
        body += (f'<g stroke="{color}">{_tip(desc)}<path d="M{fmt(x(i))} {fmt(y(high))}V{fmt(y(low))}"/>'
                 f'<rect x="{fmt(x(i)-bw/2)}" y="{fmt(yy)}" width="{fmt(bw)}" height="{fmt(hh)}" '
                 f'fill="{color}" fill-opacity="0.85"/></g>')
    body += _ticks(labels, x, bottom, right-left)
    for i, label in enumerate(("Close above open", "Close below open", "Unchanged")):
        body += _caption(left+i*165, bottom+58, label, "start", 12, (COLORS[6], COLORS[7], FG)[i])
    return _output(a, "candlestick", body, {"rows": len(bars), "first_ohlc": bars[0], "last_ohlc": bars[-1],
                                            "minimum": minimum, "maximum": maximum})


def _violin(a):
    groups = _buckets(a, "group")
    values = [x for group in groups.values() for x in group]
    body, y, left, right, bottom = _axes(a, *scale_domain(values))
    slot = (right-left)/len(groups)
    half = min(90, slot*0.38)
    specs = []
    for i, (label, group) in enumerate(groups.items()):
        data = sorted(group)
        n = len(data)
        need(n >= 2, "Each violin needs at least two observations")
        cx = left + (i+0.5)*slot
        median = (data[(n-1)//2] + data[n//2])/2
        mean = _total(data)/n
        variance = _total((v-mean)*(v-mean) for v in data)/(n-1)
        bandwidth = 0.0
        if data[0] != data[-1]:
            # Scott's normal reference bandwidth. Evaluate over the observed
            # support only and normalize each violin to its own peak width.
            bandwidth = math.sqrt(variance) * n**(-0.2)
            levels = [data[0]+(data[-1]-data[0])*j/40 for j in range(41)]
            density = []
            for level in levels:
                weight = 0.0
                for value in data:
                    z = (level-value)/bandwidth
                    weight += math.exp(-0.5*z*z)
                density.append(weight)
            peak = max(density)
            coords = []
            for sign in (1, -1):
                for j in (range(41) if sign == 1 else range(40, -1, -1)):
                    xx = cx + sign*half*density[j]/peak
                    coords.append(f"{fmt(xx)},{fmt(y(levels[j]))}")
            body += (f'<polygon points="{" ".join(coords)}" fill="{COLORS[i]}" fill-opacity="0.48" '
                     f'stroke="{COLORS[i]}">{_tip(label)}</polygon>')
        yy = y(median)
        body += f'<path d="M{fmt(cx-half/2)} {fmt(yy)}H{fmt(cx+half/2)}" stroke="{FG}" stroke-width="2"/>'
        body += f'<circle cx="{fmt(cx)}" cy="{fmt(yy)}" r="4" fill="{FG}" stroke="{BG}"/>'
        body += _caption(cx, bottom+23, _clip(label, int(slot/8)), size=11)
        body += _caption(cx, bottom+41, f"n={n}", size=10, color=MUTED)
        specs.append({"label": label, "count": n, "median": median,
                      "bandwidth": math.floor(bandwidth*1e9+0.5)/1e9})
    body += _caption(left, bottom+69, "White line = median · Width scaled per group · Constant groups shown as a line", "start", 11, MUTED)
    return _output(a, "violin", body, {"groups": specs, "kernel": "gaussian", "bandwidth_rule": "Scott",
                                       "support": "observed_range", "scale": "per_group_peak"})


def _sankey(a):
    nodes, links = {}, []
    for row in a["rows"]:
        s, t, v = (row[a[k]] for k in ("source", "target", "value"))
        need(s != t and v > 0, "Flows need positive values and distinct endpoints")
        for name in (s, t):
            nodes.setdefault(name, {"label": name, "inflow": 0.0, "outflow": 0.0})
        nodes[s]["outflow"] += v
        nodes[t]["inflow"] += v
        links.append((s, t, v))
    need(len(nodes) <= 24, "Use at most 24 nodes")
    # Assign depth by longest path. No progress means a directed cycle.
    layers, depth = [], {}
    while len(depth) < len(nodes):
        layer = [name for name in nodes if name not in depth
                 and all(s in depth for s, t, _ in links if t == name)]
        need(layer, "Sankey requires an acyclic flow graph")
        need(len(layer) <= 8 and len(layers) < 6, "Use at most six stages with eight nodes each")
        for name in layer:
            depth[name] = len(layers)
        layers.append(layer)
    source_total, terminal_total = 0.0, 0.0
    for node in nodes.values():
        inv, outv = node["inflow"], node["outflow"]
        if inv == 0:
            source_total += outv
        elif outv == 0:
            terminal_total += inv
        else:
            need(abs(inv-outv) <= 1e-9*max(inv, outv), "Intermediate inflow and outflow must balance")
    w, h = a["width"], a["height"]
    gap, area, left = 30, h-150, 42
    span = (w-2*left-14) / (len(layers)-1)
    amount = {k: max(n["inflow"], n["outflow"]) for k, n in nodes.items()}
    sizes = [_total(amount[k] for k in layer) for layer in layers]
    scale = min((area-gap*(len(layer)-1))/size for size, layer in zip(sizes, layers))
    positions, boxes = {}, ""
    for level, layer in enumerate(layers):
        x = left + level*span
        y = 90 + (area - sizes[level]*scale - gap*(len(layer)-1))/2
        for name in layer:
            color = COLORS[list(nodes).index(name) % 8]
            height = amount[name]*scale
            positions[name] = (x, y, color)
            boxes += (f'<rect x="{fmt(x)}" y="{fmt(y)}" width="14" height="{fmt(height)}" '
                      f'fill="{color}" rx="{fmt(min(3, height/2))}">{_tip(name)}</rect>')
            anchor = "end" if level == len(layers)-1 else "start"
            label = f"{name} · {_short(amount[name])}"
            boxes += _caption(x+14 if anchor == "end" else x, y-8,
                              _clip(label, int(span/7)-1), anchor, 11)
            y += height + gap
    body = ""
    used_in, used_out = dict.fromkeys(nodes, 0.0), dict.fromkeys(nodes, 0.0)
    for s, t, v in links:
        sx, sy, color = positions[s]
        tx, ty, _ = positions[t]
        sx += 14
        sy += (used_out[s]+v/2)*scale
        ty += (used_in[t]+v/2)*scale
        used_out[s] += v
        used_in[t] += v
        mid = fmt((tx+sx)/2)
        thickness = fmt(v*scale)
        need(thickness != "0", "Flow is too small to render relative to total")
        desc = f"{s} → {t} · {_short(v)}"
        body += (f'<path d="M{fmt(sx)} {fmt(sy)}C{mid} {fmt(sy)} {mid} {fmt(ty)} {fmt(tx)} {fmt(ty)}" '
                 f'fill="none" stroke="{color}" stroke-opacity="0.44" stroke-width="{thickness}">{_tip(desc)}</path>')
    footer = f"Input {_short(source_total)}  →  Output {_short(terminal_total)}   ·   {len(links)} flows"
    body += boxes + _caption(left, h-25, footer, "start", 12, MUTED)
    return _output(a, "sankey", body, {"source_total": source_total, "terminal_total": terminal_total,
                                      "nodes": list(nodes.values()), "links": len(links)})


_BUILD = {"viz.stacked_area": _stacked_area, "viz.donut": _donut, "viz.violin": _violin,
          "viz.candlestick": _candlestick, "viz.sankey": _sankey}


def _schema(route):
    _, minimum, maximum, mappings, _ = SPECS[route]

    def string(n):
        return {"type": "string", "minLength": 1, "maxLength": n}

    properties = {"rows": {"type": "array", "minItems": minimum, "maxItems": maximum,
                           "items": {"type": "object"}},
                  "title": string(96), "unit": string(20),
                  "width": {"type": "integer", "minimum": 640, "maximum": 1600},
                  "height": {"type": "integer", "minimum": 420, "maximum": 1000}}
    for key in mappings:
        properties[key] = ({"type": "array", "minItems": 2, "maxItems": 8, "items": string(48),
                            "uniqueItems": True} if key == "series" else string(48))
    return {"type": "object", "properties": properties, "required": ["rows", *mappings],
            "additionalProperties": False}


def _validate(route, args):
    normalized = _normalize(route, args)
    _BUILD[route](normalized)  # Validate graph conservation, OHLC and output budget before dispatch.
    return normalized


def routes():
    return {route: Route(spec[-1], "Pocket local table visualization", "local_compute",
                         lambda normalized, _http, route=route: _BUILD[route](normalized),
                         lambda args, route=route: _validate(route, args), input_schema=_schema(route))
            for route, spec in SPECS.items()}
