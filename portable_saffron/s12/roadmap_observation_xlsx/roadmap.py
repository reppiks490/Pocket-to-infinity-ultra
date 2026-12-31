"""Offline resource-constrained project planning and editable diagram exports."""

from collections import Counter
from datetime import date
import re
import unicodedata
from xml.etree import ElementTree as ET


def _iso(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("date must be YYYY-MM-DD")
    day = date.fromisoformat(value)
    if value != day.isoformat():
        raise ValueError("date must be YYYY-MM-DD")
    return day


def _calendar(start, holidays, length):
    """Return exactly length working dates. No overflow on the final date."""
    day = _iso(start).toordinal()
    out = []
    while len(out) < length:
        if day > date.max.toordinal():
            raise ValueError("project exceeds year 9999")
        d = date.fromordinal(day)
        if d.weekday() < 5 and d.isoformat() not in holidays:
            out.append(d.isoformat())
        day += 1
    return out


def _owner(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def _validate(plan):
    if not isinstance(plan, dict) or plan.keys() != {"start", "holidays", "tasks"}:
        raise ValueError("plan requires exactly start, holidays and tasks")
    _iso(plan["start"])
    holidays = plan["holidays"]
    if not isinstance(holidays, list) or len(holidays) > 60:
        raise ValueError("holidays must be a list of at most 60 dates")
    if len({_iso(d) for d in holidays}) != len(holidays):
        raise ValueError("duplicate holiday")
    tasks = plan["tasks"]
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 40:
        raise ValueError("supply 1 to 40 tasks")
    jobs = {}
    for task in tasks:
        if not isinstance(task, dict) or task.keys() != {"id", "title", "owner", "days", "depends"}:
            raise ValueError("task requires exactly id, title, owner, days and depends")
        key = task["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,24}", key):
            raise ValueError("task id must be 1 to 24 ASCII letters, digits, hyphens or underscores")
        if key in jobs:
            raise ValueError("duplicate task id")
        for name, limit in (("title", 80), ("owner", 40)):
            label = task[name]
            if (not isinstance(label, str) or len(label) > limit
                    or not label.strip() or not label.isprintable()):
                raise ValueError(f"{name} requires 1 to {limit} printable characters")
        if type(task["days"]) is not int or not 1 <= task["days"] <= 30:
            raise ValueError("days must be an integer from 1 to 30")
        deps = task["depends"]
        if (not isinstance(deps, list) or len(deps) >= len(tasks)
                or any(not isinstance(d, str) or len(d) > 24 for d in deps)):
            raise ValueError("depends must be a list of other task ids")
        if len(set(deps)) != len(deps) or key in deps:
            raise ValueError("duplicate or self dependency")
        jobs[key] = {**task, "depends": deps.copy()}
    return jobs


def _rank(jobs):
    """Remaining work on the longest path through each task, ignoring owners."""
    successors = {k: [] for k in jobs}
    for key, task in jobs.items():
        for parent in task["depends"]:
            if parent not in jobs:
                raise ValueError("unknown dependency")
            successors[parent].append(key)
    rank = {}
    while len(rank) < len(jobs):
        ready = [key for key in jobs if key not in rank and
                 all(child in rank for child in successors[key])]
        if not ready:
            raise ValueError("cycle in dependencies")
        for key in ready:
            remaining = max((rank[c] for c in successors[key]), default=0)
            rank[key] = jobs[key]["days"] + remaining
    return rank


def schedule(plan):
    """Non-preemptive list scheduler, one job per owner, Monday to Friday.

    Earliest dispatch takes priority, then longest remaining path, then ID.
    A feasible heuristic, with a lower bound to help judge excess duration.
    Dates in the result are inclusive. Internal slots are half-open.
    """
    jobs = _validate(plan)
    rank = _rank(jobs)
    owners = {key: _owner(t["owner"]) for key, t in jobs.items()}
    load = Counter()
    for key, task in jobs.items():
        load[owners[key]] += task["days"]
    bound = max(max(load.values()), max(rank.values()))

    available = {}
    ends = {}
    dispatched = []
    while len(ends) < len(jobs):
        options = []
        for key, task in jobs.items():
            if key in ends or any(p not in ends for p in task["depends"]):
                continue
            ready = max((ends[p] for p in task["depends"]), default=0)
            first = max(ready, available.get(owners[key], 0))
            options.append((first, -rank[key], key, ready))
        first, _, key, ready = min(options)
        ends[key] = available[owners[key]] = first + jobs[key]["days"]
        dispatched.append((first, key, first - ready))

    holidays = sorted(plan["holidays"])
    dates = _calendar(plan["start"], set(holidays), max(ends.values()))
    tasks = [
        dict(jobs[key], start=dates[first], finish=dates[ends[key] - 1], wait_days=wait)
        for first, key, wait in sorted(dispatched)
    ]
    return dict(start=dates[0], finish=dates[-1], holidays=holidays,
                workdays=len(dates), lower_bound_days=bound, tasks=tasks)


def _verified(result):
    """Check dates against a fresh dispatch before labeling an artifact."""
    keys = ("id", "days", "depends", "owner", "title")
    try:
        if not isinstance(result["tasks"], list) or len(result["tasks"]) > 40:
            raise ValueError("invalid task list")
        tasks = [{key: t[key] for key in keys} for t in result["tasks"]]
        checked = schedule(dict(start=result["start"], holidays=result["holidays"], tasks=tasks))
    except (TypeError, KeyError, IndexError) as exc:
        raise ValueError("expected a complete schedule") from exc
    if checked != result:
        raise ValueError("schedule is inconsistent, recompute from the plan")
    return checked


def _colors(tasks):
    palette = ("#006C68", "#5646A6", "#245DA3", "#AA423C", "#7A5210", "#7D396D")
    people = sorted({_owner(t["owner"]) for t in tasks})
    return {p: palette[i % len(palette)] for i, p in enumerate(people)}


def _lines(label, width=40):
    """Wrap long labels, including scripts where one glyph occupies two cells."""
    text = label.strip()
    while text:
        used = 0
        for i, char in enumerate(text):
            used += 2 if unicodedata.east_asian_width(char) in ("F", "W") else 1
            if used > width:
                space = text.rfind(" ", 0, i + 1)
                end = space if space > i // 2 else i
                yield text[:end].rstrip()
                text = text[end:].lstrip()
                break
        else:
            yield text
            return


def drawio(result):
    """A diagrams.net document with editable dependency links and plain text."""
    tasks = _verified(result)["tasks"]
    colors = _colors(tasks)
    layers = {}
    counts = Counter()
    for task in tasks:  # scheduled order is topological
        layer = 1 + max((layers[p] for p in task["depends"]), default=-1)
        layers[task["id"]] = layer
        counts[layer] += 1
    # Long links pass above intermediate columns, on one track per source.
    tracks = sorted({p for t in tasks for p in t["depends"] if layers[t["id"]] > layers[p] + 1})
    top = 40 + 14 * len(tracks)
    width, height = 400, 184
    dx, dy = width + 100, height + 42
    rows = max(counts.values())
    positions = {}
    used = Counter()
    for key, layer in layers.items():
        y = top + dy * (rows - counts[layer]) // 2 + dy * used[layer]
        positions[key] = (40 + dx * layer, y)
        used[layer] += 1

    file = ET.Element("mxfile", host="app.diagrams.net", compressed="false")
    diagram = ET.SubElement(file, "diagram", id="plan", name="Dependencies")
    model = ET.SubElement(diagram, "mxGraphModel", grid="1", page="1",
                          pageWidth=str(len(counts) * dx), pageHeight=str(top + rows * dy))
    graph = ET.SubElement(model, "root")
    ET.SubElement(graph, "mxCell", id="0")
    ET.SubElement(graph, "mxCell", id="1", parent="0")
    for task in tasks:
        key = task["id"]
        x, y = positions[key]
        color = colors[_owner(task["owner"])]
        label = "\n".join([f"{key}   ·   {task['days']}d", *_lines(task["title"]),
                           *_lines(task["owner"]), f"{task['start']} → {task['finish']}"])
        node = ET.SubElement(
            graph, "mxCell", id="task-" + key, parent="1", vertex="1", value=label,
            style=("rounded=1;html=0;whiteSpace=wrap;fontSize=13;fontColor=#FFFFFF;"
                   f"fontFamily=Courier New;fillColor={color};strokeColor={color};"),
        )
        ET.SubElement(node, "mxGeometry", x=str(x), y=str(y), width=str(width),
                      height=str(height), **{"as": "geometry"})

    serial = 0
    for task in tasks:
        target = task["id"]
        for source in task["depends"]:
            serial += 1
            long = layers[target] > layers[source] + 1
            routing = "noEdgeStyle=1;" if long else "edgeStyle=orthogonalEdgeStyle;"
            edge = ET.SubElement(
                graph, "mxCell", id=f"edge-{serial}", edge="1", parent="1",
                source="task-" + source, target="task-" + target,
                style=(routing + "rounded=1;html=0;endArrow=block;strokeColor=#54657D;"
                       "exitX=1;exitY=0.5;entryX=0;entryY=0.5;"),
            )
            geometry = ET.SubElement(edge, "mxGeometry", relative="1", **{"as": "geometry"})
            if long:
                points = ET.SubElement(geometry, "Array", **{"as": "points"})
                sx, sy = positions[source]
                tx, ty = positions[target]
                left, right = sx + width + 28, tx - 28
                track = 24 + 14 * tracks.index(source)
                for x, y in [(left, sy + height // 2), (left, track),
                             (right, track), (right, ty + height // 2)]:
                    ET.SubElement(points, "mxPoint", x=str(x), y=str(y))
    return ET.tostring(file, encoding="utf-8", xml_declaration=True)


def gantt(result):
    """Editable SVG. Each working day has equal width, including the last."""
    plan = _verified(result)
    tasks, days = plan["tasks"], plan["workdays"]
    dates = _calendar(plan["start"], set(plan["holidays"]), days)
    slots = {day: i for i, day in enumerate(dates)}
    colors = _colors(tasks)
    # Some SVG readers substitute proportional fonts, reserve a full em per glyph.
    titles = [list(_lines(t["title"], 28)) for t in tasks]
    people = [list(_lines(t["owner"], 28)) for t in tasks]
    heights = [41 + 17 * (len(a) + len(b)) for a, b in zip(titles, people)]
    left, top = 404, 122
    unit = max(3, (760 + days - 1) // days)
    right = left + days * unit
    w, h = right + 246, top + sum(heights) + 30
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(w), height=str(h),
                     viewBox=f"0 0 {w} {h}", role="img", **{"font-family": "monospace"})
    ET.SubElement(svg, "title").text = f"Work plan {plan['start']} to {plan['finish']}"
    ET.SubElement(svg, "desc").text = (
        "One bar per task. Workdays exclude weekends and listed holidays. "
        "Dates include the last day. Bars are colored by owner, reusing colors after six."
    )

    def text(parent, x, y, value, size=13, color="#223954", bold=False):
        attrs = {"font-size": str(size), "font-weight": "bold" if bold else "normal"}
        ET.SubElement(parent, "text", x=str(x), y=str(y), fill=color, **attrs).text = value

    ET.SubElement(svg, "rect", width=str(w), height=str(h), fill="#FFFFFF")
    text(svg, 24, 38, "PROJECT SCHEDULE", 23, bold=True)
    text(svg, 24, 66, f"{days} workdays  /  lower bound {plan['lower_bound_days']} days")
    text(svg, left, 38, f"{plan['start']}  →  {plan['finish']}", 21, bold=True)
    text(svg, left, 66, "Monday–Friday  ·  holidays omitted  ·  inclusive dates")
    text(svg, 24, 105, "TASK  /  OWNER", bold=True)
    text(svg, right + 20, 105, "START → FINISH", bold=True)
    step = max(1, (95 + unit - 1) // unit)
    for i in range(0, days, step):
        x = left + i * unit
        if x + 80 <= right:
            text(svg, x, 105, dates[i], 12)
        ET.SubElement(svg, "line", x1=str(x), x2=str(x), y1=str(top), y2=str(h - 30),
                      stroke="#E1E8F0")
    y = top
    for task, title, person, row_height in zip(tasks, titles, people, heights):
        key = task["id"]
        color = colors[_owner(task["owner"])]
        group = ET.SubElement(svg, "g", id="task-" + key)
        ET.SubElement(group, "title").text = f"{key} · {task['title']} · {task['owner']}"
        ET.SubElement(group, "line", x1="24", y1=str(y), x2=str(w-24), y2=str(y),
                      stroke="#CFDCE6")
        text(group, 24, y + 21, key, 13, color, True)
        for i, line in enumerate(title + person):
            text(group, 24, y + 39 + 17*i, line, 13, "#223954" if i < len(title) else color)
        middle = y + row_height // 2
        ET.SubElement(group, "rect", id="bar-" + key, x=str(left + slots[task["start"]] * unit),
                      y=str(middle - 10), width=str(task["days"] * unit), height="20",
                      rx="3", fill=color)
        text(group, right + 20, middle - 2, f"{task['start']} → {task['finish']}")
        text(group, right + 20, middle + 17,
             f"{task['days']}d work  ·  {task['wait_days']}d owner wait", 12, color)
        y += row_height
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)
