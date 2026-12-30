"""Offline UTC agenda tools. All intervals are half-open, including all-day dates.

Read a bounded VEVENT subset. Never fetch linked content, interpret markup,
process reminders, invoke calendar actions, consult host time or infer a zone.
"""
from datetime import datetime, date, timedelta
from hashlib import sha256
import re

from lab_core import artifact, canonical, MAX_INPUT, require, tool
from lab_files import _page, _esc

_DAY = timedelta(days=1)
_SECOND = timedelta(seconds=1)
_ICS = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Pocket//Example//EN\r\n"
        "BEGIN:VEVENT\r\nUID:1\r\nDTSTART:20260319T093000Z\r\nDTEND:20260319T103000Z\r\n"
        "SUMMARY:Studio review\r\nLOCATION:East wing\r\nEND:VEVENT\r\n"
        "BEGIN:VEVENT\r\nUID:2\r\nDTSTART:20260319T100000Z\r\nDURATION:PT1H30M\r\n"
        "SUMMARY:Fieldwork\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
_SAMPLE = [{"title": "Studio review", "start": "2026-03-19T09:30:00Z",
            "end": "2026-03-19T10:30:00Z", "location": "East wing"},
           {"title": "Fieldwork", "start": "2026-03-19T10:00:00Z", "end": "2026-03-19T11:30:00Z"}]


def _iso(t):
    return t.isoformat() + "Z"


def _instant(s):
    require(type(s) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", s),
            "Use a UTC event timestamp such as 2026-03-19T09:00:00Z")
    t = datetime.fromisoformat(s[:-1])
    require(2 <= t.year <= 9998, "Use years 0002–9998")
    return t


def _day(s):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s), "Use a YYYY-MM-DD date")
    return date.fromisoformat(s)


def _time_prop(params, raw):
    require(params.keys() <= {"VALUE", "TZID"}, "Unsupported date parameter")
    zone = params.get("TZID")
    kind = params.get("VALUE", "DATE-TIME")
    if kind == "DATE":
        require(zone is None and re.fullmatch("[0-9]{8}", raw), "Use VALUE=DATE with YYYYMMDD")
        return datetime(int(raw[:4]), int(raw[4:6]), int(raw[6:])), True
    require(kind == "DATE-TIME" and re.fullmatch(r"[0-9]{8}T[0-9]{6}Z?", raw)
            and (zone is None and raw.endswith("Z") or
                 zone in ("UTC", "ETC/UTC", "GMT") and not raw.endswith("Z")),
            "Export times in UTC ending in Z. Floating times and regional zones need conversion first.")
    return datetime(int(raw[:4]), int(raw[4:6]), int(raw[6:8]),
                    int(raw[9:11]), int(raw[11:13]), int(raw[13:15])), False


def _duration(raw, whole):
    m = re.fullmatch(r"\+?P(?:([0-9]{1,6})W|(?:([0-9]{1,6})D)?"
                     r"(?:T(?:([0-9]{1,6})H)?(?:([0-9]{1,6})M)?(?:([0-9]{1,6})S)?)?)", raw)
    require(m and not raw.endswith("T") and (not whole or "T" not in raw), "Invalid iCalendar duration")
    weeks, days, hours, minutes, seconds = [int(t or 0) for t in m.groups()]
    delta = timedelta(weeks=weeks, days=days, hours=hours, minutes=minutes, seconds=seconds)
    require(delta > timedelta(), "Expected a positive event duration")
    return delta


def _unescape(value):
    out = []
    it = iter(value)
    for c in it:
        if c == "\\":
            c = next(it, "")
            require(c in ("n", "N", "\\", ",", ";"), "Invalid iCalendar text escape")
            if c in "nN":
                c = "\n"
        out.append(c)
    return "".join(out)


def _properties(text):
    """Unfold before tokenization. A colon inside a quoted parameter is data."""
    require(not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|\r(?!\n)", text),
            "Use UTF-8 ICS with LF or CRLF line endings")
    lines = text.removeprefix("\ufeff").replace("\r\n", "\n").split("\n")
    require(len(lines) <= 4096, "Over 4096 calendar lines")
    records = []
    for line in lines:
        if line.startswith((" ", "\t")):
            require(records and records[-1][0], "Orphan continuation line")
            records[-1].append(line[1:])
        else:
            records.append([line])
    for parts in records:
        line = "".join(parts)
        if not line:
            continue
        fields, begin, quote = [], 0, False
        for i, c in enumerate(line):
            if c == '"':
                quote = not quote
            elif not quote and c in ";:":
                fields.append(line[begin:i])
                begin = i + 1
                if c == ":":
                    break
        else:
            require(False, "Expected a property name and colon")
        name = fields[0].upper()
        require(re.fullmatch("[A-Z0-9-]+", name), "Invalid property name")
        params = {}
        for field in fields[1:]:
            key, _, val = field.partition("=")
            key = key.upper()
            require(val and re.fullmatch("[A-Z0-9-]+", key) and key not in params,
                    "Invalid or repeated property parameter")
            if val.startswith('"') and val.endswith('"'):
                val = val[1:-1]
            params[key] = val.upper()
        yield name, params, line[begin:]


def _event(props):
    require("DTSTART" in props and not ("DTEND" in props and "DURATION" in props),
            "An event needs DTSTART and at most one of DTEND and DURATION")
    start, whole = _time_prop(*props["DTSTART"])
    if "DTEND" in props:
        end, end_whole = _time_prop(*props["DTEND"])
        require(whole == end_whole and end > start, "Inconsistent event end")
    elif "DURATION" in props:
        end = start + _duration(props["DURATION"][1], whole)
    else:
        # RFC 5545 §3.6.1 gives a date one day and a timestamp zero duration.
        end = start + _DAY if whole else start
    transparent = props.get("TRANSP", ({}, "OPAQUE"))[1].upper()
    require(transparent in ("OPAQUE", "TRANSPARENT"), "Unknown transparency")
    title = _unescape(props.get("SUMMARY", ({}, ""))[1])
    location = _unescape(props.get("LOCATION", ({}, ""))[1])
    return dict(title=title if title.strip() else "Untitled event", location=location,
                start=_iso(start), end=_iso(end), all_day=whole, busy=transparent == "OPAQUE" and end > start)


@tool("agenda.ics_read",
      "Read up to 128 iCalendar VEVENTs from ICS text. UTC and all-day dates only. "
      "Refuses recurring or floating times. Drops cancelled events, reminders, descriptions and attendee data.",
      {"text": _ICS}, {"count": 2, "timezone": "UTC", "cancelled": 0})
def ics_read(text: str) -> dict:
    stack, events, seen, header = [], [], set(), {}
    closed = False
    count = cancelled = 0
    props = {}
    for name, params, value in _properties(text):
        require(not closed, "Use a single calendar")
        if name in ("BEGIN", "END"):
            require(not params, "Invalid component boundary")
            kind = value.upper()
            if name == "BEGIN":
                parent = stack[-1] if stack else ""
                require(kind in {"": ["VCALENDAR"], "VCALENDAR": ["VEVENT", "VTIMEZONE"],
                                 "VEVENT": ["VALARM"], "VTIMEZONE": ["DAYLIGHT", "STANDARD"]}.get(parent, []),
                        "Use a calendar containing events only")
                stack.append(kind)
                if kind == "VEVENT":
                    count += 1
                    require(count <= 128, "Use at most 128 events")
                    props = {}
            else:
                require(stack and stack.pop() == kind, "Mismatched calendar component")
                if kind == "VCALENDAR":
                    closed = True
                if kind == "VEVENT":
                    uid = props.get("UID", ({}, None))[1]
                    if uid is not None:
                        require(uid and uid not in seen, "Export one version per event UID")
                        seen.add(uid)
                    status = props.get("STATUS", ({}, "CONFIRMED"))[1].upper()
                    require(status in ("CANCELLED", "TENTATIVE", "CONFIRMED"), "Unknown event status")
                    if status == "CANCELLED":
                        cancelled += 1
                    else:
                        events.append(_event(props))
            continue
        require(stack, "Missing calendar wrapper")
        if stack[-1] == "VCALENDAR" and name in ("VERSION", "METHOD", "CALSCALE"):
            require(name not in header and value.upper() == {"VERSION": "2.0", "METHOD": "PUBLISH",
                    "CALSCALE": "GREGORIAN"}[name], "Use an iCalendar 2.0 Gregorian export, without scheduling requests")
            header[name] = value
        if stack[-1] != "VEVENT":
            continue
        require(name not in ("RRULE", "RDATE", "RECURRENCE-ID", "EXDATE", "EXRULE"),
                "Expand repeating events to individual dates before importing")
        if name in ("SUMMARY", "LOCATION", "DTSTART", "DTEND", "STATUS", "TRANSP", "UID", "DURATION"):
            require(name not in props and "ENCODING" not in params, "Repeated or encoded event property")
            if name in ("SUMMARY", "LOCATION"):
                require(params.get("VALUE", "TEXT") == "TEXT" and params.get("CHARSET", "UTF-8") == "UTF-8",
                        "Use plain UTF-8 event text")
            props[name] = params, value
    require(closed and "VERSION" in header and count, "Expected an iCalendar 2.0 file with complete events")
    _parse(events)
    require(len(canonical({"events": events})) <= MAX_INPUT - 512, "Import fewer events for the next step")
    return dict(events=events, count=len(events), cancelled=cancelled, timezone="UTC",
                policy="End times are exclusive. All-day dates use UTC midnight. Tentative events block time unless transparent.")


def _parse(events):
    require(len(events) <= 128, "Use at most 128 events")
    intervals = []
    for i, event in enumerate(events, 1):
        require({"title", "start", "end"} <= event.keys() <= {"title", "start", "end", "location", "all_day", "busy"},
                "Provide title, start, end and optionally location, all_day and busy")
        title, location = event["title"], event.get("location", "")
        require(type(title) is str and title.strip() and type(location) is str
                and not re.search(r"[\x00-\x08\x0b-\x1f\x7f]", title + location),
                "Use a title and plain text location")
        a, b = _instant(event["start"]), _instant(event["end"])
        whole, busy = event.get("all_day", False), event.get("busy", True)
        require(type(whole) is bool and type(busy) is bool and a <= b and
                (not whole or a < b and a == _midnight(a.date()) and b == _midnight(b.date())),
                "Check event order, availability and all-day boundaries")
        intervals.append((a, b, i, busy and a < b))
    return intervals


def _midnight(day):
    return datetime.combine(day, datetime.min.time())


def _sweep(intervals):
    changes = {}
    for a, b, i, busy in intervals:
        if busy:
            changes.setdefault(a, []).append(i)
            changes.setdefault(b, []).append(-i)
    active, previous = set(), None
    for t in sorted(changes):
        if active:
            yield previous, t, sorted(active)
        for n in changes[t]:
            if n > 0:
                active.add(n)
            else:
                active.remove(-n)
        previous = t


def _union(intervals):
    blocks = []
    for a, b, i, busy in sorted(intervals):
        if not busy:
            continue
        if not blocks or blocks[-1][1] < a:
            blocks.append([a, b])
        else:
            blocks[-1][1] = max(b, blocks[-1][1])
    return blocks


@tool("agenda.conflicts", "Find overlapping busy events and exact conflict spans in UTC. "
      "Event numbers refer to one-based input positions. Endpoints can touch.",
      {"events": _SAMPLE}, {"overlap_seconds": 1800, "peak": 2, "conflicted": 2})
def conflicts(events: list[dict]) -> dict:
    spans, indices = [], set()
    peak = seconds = 0
    for a, b, ids in _sweep(_parse(events)):
        peak = max(peak, len(ids))
        if len(ids) > 1:
            spans.append({"start": _iso(a), "end": _iso(b), "events": ids})
            indices.update(ids)
            seconds += (b-a) // _SECOND
    return dict(conflicts=spans, peak=peak, overlap_seconds=seconds, conflicted=len(indices),
                titles=[{"event": i, "title": events[i-1]["title"]} for i in sorted(indices)])


@tool("agenda.resolve", "Suggest a non-overlapping UTC calendar maximizing total positive integer weights. "
      "Default gives each busy event weight 1. Ties favor more events. Transparent entries stay.",
      {"events": _SAMPLE, "weights": [1, 3]}, {"kept": [2], "skipped": [1], "score": 3})
def resolve(events: list[dict], weights: list[int] = []) -> dict:
    intervals = _parse(events)
    require(not weights or len(weights) == len(events) and all(1 <= n <= 1000000 for n in weights),
            "Supply one integer weight from 1 to 1000000 per event")
    fixed = {i for a, b, i, busy in intervals if not busy}
    tasks = sorted((b, a, i) for a, b, i, busy in intervals if busy)
    # Weighted interval scheduling. dp[j] covers precisely the first j tasks.
    dp = [(0, 0, ())]
    for j, (end, start, i) in enumerate(tasks):
        k = j
        while k and tasks[k-1][0] > start:
            k -= 1
        score, count, ids = dp[k]
        take = (score + (weights[i-1] if weights else 1), count + 1, ids + (i,))
        dp.append(take if take[:2] > dp[-1][:2] else dp[-1])
    selected = fixed.union(dp[-1][2])
    return {"kept": sorted(selected), "skipped": sorted(set(range(1, len(events)+1))-selected),
            "events": [events[i-1] for i in sorted(selected)], "score": dp[-1][0],
            "policy": "Busy events contribute to the score. Event numbers start at 1. No changes made."}


def _clock(s):
    require(re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", s), "Supply UTC hours as HH:MM")
    return timedelta(hours=int(s[:2]), minutes=int(s[3:]))


@tool("agenda.free_windows",
      "Find maximal free windows across up to 31 inclusive UTC dates including weekends. "
      "Default spans supplied events. Reserve buffer minutes on both sides of each busy event.",
      {"events": _SAMPLE, "minutes": 45}, {"count": 1, "free_seconds": 21600, "qualifying_seconds": 19800})
def free_windows(events: list[dict], first_day: str = "", last_day: str = "", opens: str = "09:00",
                 closes: str = "17:00", minutes: int = 30, buffer: int = 0) -> dict:
    intervals = _parse(events)
    require(intervals or first_day and last_day, "Supply an event or both inclusive dates")
    first = _day(first_day) if first_day else min(a.date() for a, b, i, busy in intervals)
    last = _day(last_day) if last_day else max(max(a, b-_SECOND).date() for a, b, i, busy in intervals)
    start = _clock(opens)
    finish = _clock(closes) if closes != "24:00" else _DAY
    require(0 <= (last-first).days < 31 and last.year <= 9998 and start < finish and
            0 <= buffer <= 1440 and 1 <= minutes <= 1440,
            "Use 1–31 consecutive days, ordered daily hours and a minimum length and buffer up to 1440 minutes")
    margin = timedelta(minutes=buffer)
    blocks = _union([(a-margin, b+margin, i, busy) for a, b, i, busy in intervals])
    windows, total, qualifying = [], 0, 0
    for offset in range((last-first).days+1):
        day = _midnight(first+_DAY*offset)
        cursor, stop = day+start, day+finish
        for a, b in [*blocks, (stop, stop)]:
            if cursor >= stop:
                break
            if a > cursor:
                end = min(a, stop)
                size = (end-cursor) // _SECOND
                total += size
                if size >= minutes * 60:
                    qualifying += size
                    windows.append(dict(start=_iso(cursor), end=_iso(end), seconds=size))
            cursor = max(cursor, b)
    return dict(windows=windows, count=len(windows), free_seconds=total, qualifying_seconds=qualifying,
                first_day=str(first), last_day=str(last), opens=opens, closes=closes, timezone="UTC",
                minutes=minutes, buffer=buffer)


@tool("agenda.workload", "Split busy time by UTC day, counting concurrent meetings once toward occupied time. "
      "Compare summed, occupied and double-booked seconds for up to 366 active days.",
      {"events": _SAMPLE}, {"scheduled_seconds": 9000, "busy_seconds": 7200, "overlap_seconds": 1800})
def workload(events: list[dict]) -> dict:
    rows = {}
    for a, b, ids in _sweep(_parse(events)):
        while a < b:
            day = a.date()
            edge = min(_midnight(day+_DAY), b)
            size = (edge-a) // _SECOND
            row = rows.setdefault(str(day), dict(day=str(day), busy_seconds=0, scheduled_seconds=0,
                                                 overlap_seconds=0, peak=0))
            require(len(rows) <= 366, "Use at most 366 busy dates")
            row["peak"] = max(row["peak"], len(ids))
            row["busy_seconds"] += size
            row["scheduled_seconds"] += size * len(ids)
            if len(ids) > 1:
                row["overlap_seconds"] += size
            a = edge
    totals = {k: sum(r[k] for r in rows.values())
              for k in ("busy_seconds", "scheduled_seconds", "overlap_seconds")}
    return dict(days=list(rows.values()), timezone="UTC", **totals)


@tool("agenda.table", "Turn UTC calendar events into chronological spreadsheet rows. "
      "Export with doc.xlsx_create or doc.delimited_file.",
      {"events": _SAMPLE}, {"count": 2, "headers": ["Title", "Start UTC", "End UTC", "Seconds", "Location",
                                                   "All day", "Blocks time"]})
def table(events: list[dict]) -> dict:
    rows = []
    for a, b, i, busy in sorted(_parse(events)):
        event = events[i-1]
        rows.append([event["title"], _iso(a), _iso(b), (b-a)//_SECOND, event.get("location", ""),
                     "Yes" if event.get("all_day") else "No", "Yes" if busy else "No"])
    return {"headers": ["Title", "Start UTC", "End UTC", "Seconds", "Location", "All day", "Blocks time"],
            "rows": rows, "count": len(rows)}


@tool("agenda.freebusy_ics", "Export merged busy periods only as iCalendar VFREEBUSY. "
      "Omits titles, venues, free events and source identifiers. The busy dates and times remain visible.",
      {"events": _SAMPLE}, {"periods": 1, "busy_seconds": 7200})
def freebusy_ics(events: list[dict], stamp: str = "2000-01-01T00:00:00Z") -> dict:
    blocks = _union(_parse(events))
    require(blocks, "A free/busy file needs at least one busy period")

    def ts(dt):
        return _iso(dt).replace("-", "").replace(":", "")

    lines = ["FREEBUSY:" + ts(a) + "/" + ts(b) for a, b in blocks]
    uid = sha256("\n".join(lines).encode()).hexdigest()[:32] + "@pocket.invalid"
    body = ["BEGIN:VCALENDAR", "PRODID:-//Pocket//Busy windows//EN", "VERSION:2.0", "BEGIN:VFREEBUSY",
            "UID:" + uid, "DTSTAMP:" + ts(_instant(stamp)), "DTSTART:" + ts(blocks[0][0]),
            "DTEND:" + ts(blocks[-1][1]), *lines, "END:VFREEBUSY", "END:VCALENDAR", ""]
    return artifact("busy.ics", "text/calendar", "\r\n".join(body), periods=len(blocks),
                    busy_seconds=sum((b-a)//_SECOND for a, b in blocks))


_STYLE = """
body{color:#102436;background:#fbfaf6;max-width:46rem}h1{font-size:clamp(2rem,6vw,3.2rem);
letter-spacing:-.04em;margin:.25em 0}header{font-variant-numeric:tabular-nums;color:#31576c}
h2{font-size:1.15rem;margin:2rem 0 .3rem}section{display:grid;grid-template-columns:30% 1fr;
gap:.75rem;padding:.8rem 0;border-top:1px solid #c7d4d8;break-inside:avoid}
small{color:#445867;display:block}time{font-variant-numeric:tabular-nums;line-height:1.4}
b,small{white-space:pre-line}em{color:#922c20;font-size:.88rem;display:block}
@media(max-width:30rem){section{display:block}time{display:block;color:#31576c}}
@media print{body{background:white}section{padding:.45rem 0}}
"""


@tool("agenda.print", "Generate a printable HTML agenda by UTC start date with time ranges, locations "
      "and double-booking flags. No scripts or linked resources.",
      {"events": _SAMPLE}, {"count": 2, "conflicted": 2, "busy_seconds": 7200})
def print_agenda(events: list[dict], title: str = "My agenda") -> dict:
    intervals = _parse(events)
    blocks = _union(intervals)
    occupied = sum((b-a)//_SECOND for a, b in blocks)
    clash = {i for a, b, ids in _sweep(intervals) if len(ids) > 1 for i in ids}
    body = [f"<header>UTC &nbsp; / &nbsp; {len(events)} events &nbsp; / &nbsp; "
            f"{occupied // 3600}h {occupied // 60 % 60}m {occupied % 60}s busy &nbsp; / &nbsp; "
            f"{len(clash)} events overlap</header>"]
    day = None
    for a, b, i, busy in sorted(intervals):
        event = events[i-1]
        if day != a.date():
            day = a.date()
            weekday = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[day.weekday()]
            body.append(f"<h2>{weekday} · {day}</h2>")
        if event.get("all_day"):
            label = "All day" + (f" through {(b-_DAY).date()}" if b-a > _DAY else "")
        else:
            resolution = "seconds" if a.second or b.second else "minutes"
            label = a.time().isoformat(resolution)
            if b != a:
                label += " – " + (f"{b.date()} " if a.date() != b.date() else "") + b.time().isoformat(resolution)
        body.append(f"<section><time>{label}</time><div><b>{_esc(event['title'])}</b>")
        if event.get("location"):
            body.append(f"<small>{_esc(event['location'])}</small>")
        if i in clash:
            body.append("<em>Overlaps another event</em>")
        if not busy:
            body.append("<small>Leaves time free</small>")
        body.append("</div></section>")
    return _page("agenda", title, "".join(body), _STYLE, count=len(events),
                 conflicted=len(clash), busy_seconds=occupied)
