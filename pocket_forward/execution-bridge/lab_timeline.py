"""Local workday scheduling, owner capacity analysis and portable project files.

Tasks use inclusive business dates, one owner and finish-to-start dependencies.
Durations are whole days. No clock, file path, external calendar or remote asset.
"""
import base64
import csv
from datetime import date, timedelta
import hashlib
from html import escape
import io
import re

from lab_core import artifact, canonical, MAX_INPUT, Refused, require, tool
from lab_files_time import _calendar, _escape

_KEYS = ("id", "task", "days", "depends", "owner")
_FIELDS = {*_KEYS, "start", "finish", "work", "float_days", "critical"}
_DAY = timedelta(days=1)
_SAMPLE = """id,task,days,depends,owner
A,Select field sites,1,,Rae
B,Survey the coastline,3,A,Noa
C,Record shore birds,2,A,Noa
D,Review measurements,1,B|C,Ira
E,Publish the atlas,1,D,Rae
"""
_START = "2026-04-06"


def _day(s):
    require(type(s) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s), "Use YYYY-MM-DD")
    d = date.fromisoformat(s)
    require(2 <= d.year <= 9998, "Date outside the scheduling range")
    return d


def _valid(s, limit):
    return type(s) is str and 0 < len(s) <= limit and s == s.strip() and s.isprintable()


def _graph(tasks):
    """Stable topological order. Reject dangling links instead of dropping them."""
    require(1 <= len(tasks) <= 60, "Use 1–60 tasks")
    lookup = {}
    for item in tasks:
        require(item.keys() == set(_KEYS), "Each task needs id, task, days, depends and owner")
        key = item["id"]
        require(type(key) is str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,23}", key)
                and key not in lookup, "Use unique short task IDs")
        require(_valid(item["task"], 120) and _valid(item["owner"], 48), "Use short task and owner names")
        require(type(item["days"]) is int and 1 <= item["days"] <= 365, "Days must be integers from 1 to 365")
        deps = item["depends"]
        require(type(deps) is list and len(deps) <= 16 and all(type(k) is str for k in deps)
                and len(set(deps)) == len(deps), "Use up to 16 different predecessor IDs")
        lookup[key] = item
    require(sum(t["days"] for t in tasks) <= 600, "Split the project into groups of up to 600 person-days")
    children = {key: [] for key in lookup}
    for key, item in lookup.items():
        for p in item["depends"]:
            require(p in lookup and p != key, "Check missing and self-referencing predecessors")
            children[p].append(key)
    order, placed = [], set()
    while len(order) < len(tasks):
        ready = next((k for k, t in lookup.items() if k not in placed and placed.issuperset(t["depends"])), None)
        require(ready is not None, "Dependencies form a cycle")
        order.append(ready)
        placed.add(ready)
    return lookup, order, children


@tool("timeline.read", "Read project CSV with columns id,task,days,depends,owner. Use | between predecessor IDs. "
      "Check unique IDs, dependency cycles and missing tasks. Up to 60 tasks and 600 person-days.",
      {"text": _SAMPLE}, {"count": 5, "person_days": 8, "links": 5})
def read(text: str):
    data = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    try:
        headers = [x.strip().lower() for x in next(data, [])]
        require(len(headers) == 5 and set(headers) == set(_KEYS), "Expected id,task,days,depends,owner")
        tasks = []
        for values in data:
            if not values:
                continue
            require(len(values) == 5 and len(tasks) < 60, "Use at most 60 rows of five CSV fields")
            t = dict(zip(headers, (v.strip() for v in values)))
            require(re.fullmatch("[0-9]{1,3}", t["days"]), "Use integer durations")
            t["days"] = int(t["days"])
            names = t["depends"]
            t["depends"] = re.split(r"\s*[,;|]\s*|\s+", names) if names else []
            tasks.append(t)
    except csv.Error:
        raise Refused("Check quoting in the task list") from None
    _, order, _ = _graph(tasks)
    require(len(canonical(tasks)) <= MAX_INPUT - 512, "Use shorter task names or fewer links")
    return dict(tasks=tasks, count=len(tasks), order=order, person_days=sum(t["days"] for t in tasks),
                links=sum(len(t["depends"]) for t in tasks))


_TASKS = read(_SAMPLE)["tasks"]


def _timing(tasks):
    lookup, order, children = _graph(tasks)
    early, late = {}, {}
    for k in order:
        early[k] = max((early[p] + lookup[p]["days"] for p in lookup[k]["depends"]), default=0)
    length = max(early[k] + lookup[k]["days"] for k in order)
    for k in reversed(order):
        late[k] = min((late[c] for c in children[k]), default=length) - lookup[k]["days"]
    return lookup, order, early, late, length


def _dates(anchor, length, holidays, reverse):
    require(len(holidays) <= 128, "At most 128 holidays")
    excluded = {_day(s) for s in holidays}
    d = _day(anchor)
    dates = []
    while len(dates) < length:
        require(2 <= d.year <= 9998, "Schedule goes beyond the supported date range")
        if d.weekday() < 5 and d not in excluded:
            dates.append(str(d))
        d += -_DAY if reverse else _DAY
    return dates[::-1] if reverse else dates


def _plan(tasks, anchor, holidays, reverse=False):
    lookup, order, early, late, length = _timing(tasks)
    dates = _dates(anchor, length, holidays, reverse)
    result = []
    for key in order:
        offset = late[key] if reverse else early[key]
        work = dates[offset:offset + lookup[key]["days"]]
        slack = late[key] - early[key]
        result.append(dict(lookup[key], start=work[0], finish=work[-1], work=work,
                           float_days=slack, critical=slack == 0))
    require(len(canonical(result)) <= MAX_INPUT - 512, "Shorten names or split the schedule before exporting")
    return dict(scheduled=result, start=dates[0], finish=dates[-1], working_days=length,
                critical=[t["id"] for t in result if t["critical"]], count=len(result),
                person_days=sum(t["days"] for t in result), placement="latest" if reverse else "earliest")


@tool("timeline.schedule", "Schedule dependent tasks from a YYYY-MM-DD start. Return inclusive dates, critical tasks "
      "and total float in working days. Saturdays, Sundays and optional holiday dates are excluded. Owners can overlap.",
      {"tasks": _TASKS, "start": _START},
      {"finish": "2026-04-13", "working_days": 6, "critical": ["A", "B", "D", "E"]})
def schedule(tasks: list[dict], start: str, holidays: list[str] = []):
    return _plan(tasks, start, holidays)


_SCHEDULED = schedule(_TASKS, _START)["scheduled"]


@tool("timeline.backward", "Work backward from an inclusive YYYY-MM-DD deadline to find latest feasible dates "
      "and minimum lead time. Skip weekends and optional holiday dates. Owners can overlap.",
      {"tasks": _TASKS, "finish": "2026-04-12"}, {"start": "2026-04-03", "finish": "2026-04-10"})
def backward(tasks: list[dict], finish: str, holidays: list[str] = []):
    return _plan(tasks, finish, holidays, True)


@tool("timeline.level", "Prevent owner double-booking. Place eligible tasks by earliest feasible start, "
      "then least slack and input order. Return added owner constraints and revised finish. Greedy, not optimal.",
      {"tasks": _TASKS, "start": _START}, {"finish": "2026-04-15", "extra_days": 2, "added_links": [["B", "C"]]})
def level(tasks: list[dict], start: str, holidays: list[str] = []):
    lookup, _, early, late, length = _timing(tasks)
    ready, last, result, links, ancestors = {}, {}, [], [], {}
    while len(result) < len(tasks):
        choices = []
        for k, task in lookup.items():
            parents = task["depends"]
            if k in ready or not ready.keys() >= set(parents):
                continue
            prior = last.get(task["owner"])
            at = max([ready.get(prior, 0)] + [ready[p] for p in parents])
            choices.append((at, late[k] - early[k], k, prior))
        at, _, key, prior = min(choices, key=lambda row: row[:2])
        task = lookup[key]
        deps = list(task["depends"])
        required = set(deps).union(*(ancestors[p] for p in deps))
        if prior and prior not in required:
            deps.append(prior)
            links.append([prior, key])
            required.update(ancestors[prior] | {prior})
        ancestors[key] = required
        result.append(dict(task, depends=deps))
        last[task["owner"]] = key
        ready[key] = at + task["days"]
    planned = _plan(result, start, holidays)
    planned.update(extra_days=planned["working_days"]-length, added_links=links)
    return planned


@tool("timeline.slip", "Simulate extra working days for one task and identify each affected successor, "
      "absorbed delay and changed project finish. Dependencies only, without owner leveling.",
      {"tasks": _TASKS, "start": _START, "id": "C", "extra_days": 3},
      {"finish": "2026-04-15", "absorbed": 1, "delayed_by": 2})
def slip(tasks: list[dict], start: str, id: str, extra_days: int, holidays: list[str] = []):
    before = _plan(tasks, start, holidays)
    require(1 <= extra_days <= 365 and any(t["id"] == id for t in tasks), "Use an existing ID and positive delay")
    after = _plan([dict(t, days=t["days"] + extra_days) if t["id"] == id else t for t in tasks], start, holidays)
    delay = after["working_days"] - before["working_days"]
    changes = [dict(id=a["id"], previous=a["finish"], finish=b["finish"])
               for a, b in zip(before["scheduled"], after["scheduled"]) if a["finish"] != b["finish"]]
    return dict(previous_finish=before["finish"], finish=after["finish"], delayed_by=delay,
                absorbed=extra_days-delay, changes=changes, critical=after["critical"])


@tool("timeline.readiness", "Find the next unblocked tasks from completed IDs. Reject inconsistent progress "
      "and report predecessor blockers and remaining person-days.",
      {"tasks": _TASKS, "done": ["A"]}, {"ready": ["B", "C"], "remaining_days": 7})
def readiness(tasks: list[dict], done: list[str]):
    lookup, order, _ = _graph(tasks)
    finished = set(done)
    require(len(finished) == len(done) and finished <= lookup.keys(), "Supply unique completed IDs in this project")
    ready, blocked = [], []
    for k in order:
        pending = [p for p in lookup[k]["depends"] if p not in finished]
        if k in finished:
            require(not pending, "A completed task has an unfinished predecessor")
        elif pending:
            blocked.append(dict(id=k, waiting_for=pending))
        else:
            ready.append(k)
    return dict(ready=ready, blocked=blocked, remaining_days=sum(t["days"] for k,t in lookup.items() if k not in finished),
                completed=len(done), total=len(tasks))


def _inspect(scheduled):
    """Rebuild both valid placements against the embedded business dates."""
    require(1 <= len(scheduled) <= 60 and all(t.keys() == _FIELDS for t in scheduled),
            "Supply the scheduled list from timeline.schedule, level or backward")
    tasks = [{k:t[k] for k in _KEYS} for t in scheduled]
    lookup, order, early, late, length = _timing(tasks)
    dates = set()
    for item in scheduled:
        work = item["work"]
        require(type(work) is list and len(work) == item["days"] and
                all(_day(s).weekday() < 5 for s in work), "Check business dates")
        dates.update(work)
    days = sorted(dates)
    require(len(days) == length and (_day(days[-1])-_day(days[0])).days <= length*2+200,
            "Working-day count differs from the dependency graph")
    earliest, latest = True, True
    for t in scheduled:
        k, work = t["id"], t["work"]
        require(type(t["critical"]) is bool and type(t["float_days"]) is int and
                t["float_days"] == late[k] - early[k] and t["critical"] == (t["float_days"] == 0)
                and t["start"] == work[0] and t["finish"] == work[-1], "Inconsistent dates or float")
        earliest &= work == days[early[k]:early[k]+t["days"]]
        latest &= work == days[late[k]:late[k]+t["days"]]
    require(earliest or latest, "Dependency dates are inconsistent")
    return days


def _loads(scheduled):
    groups = {}
    for item in scheduled:
        slots = groups.setdefault(item["owner"], {})
        for d in item["work"]:
            slots.setdefault(d, []).append(item["id"])
    conflicts, owners = [], []
    for owner, slots in sorted(groups.items()):
        busy = sum(len(ids) for ids in slots.values())
        owners.append(dict(owner=owner, person_days=busy, occupied_days=len(slots), overload_days=busy-len(slots),
                           peak=max(map(len,slots.values()))))
        conflicts.extend(dict(owner=owner, day=d, tasks=ids) for d,ids in sorted(slots.items()) if len(ids)>1)
    return dict(owners=owners, conflicts=conflicts, conflict_days=len(conflicts),
                overload_days=sum(r["overload_days"] for r in owners))


@tool("timeline.workload", "Audit full-day owner capacity across scheduled working dates. List overlapping tasks "
      "per owner and date, peak simultaneous assignments and excess person-days.",
      {"scheduled": _SCHEDULED}, {"conflict_days": 2, "overload_days": 2})
def workload(scheduled: list[dict]):
    _inspect(scheduled)
    return _loads(scheduled)


@tool("timeline.table", "Prepare a project schedule for Excel with dates, owner, predecessors, float, critical "
      "status and conflict days per task. Pass headers and rows to doc.xlsx_create.",
      {"scheduled": _SCHEDULED}, {"count":5, "critical_count":4})
def table(scheduled: list[dict]):
    _inspect(scheduled)
    counts = {t["id"]: 0 for t in scheduled}
    for c in _loads(scheduled)["conflicts"]:
        for k in c["tasks"]:
            counts[k] += 1
    rows = [[t["id"], t["task"], t["owner"], t["start"], t["finish"], t["days"], t["float_days"],
             "Yes" if t["critical"] else "No", counts[t["id"]], " | ".join(t["depends"])] for t in scheduled]
    return dict(headers=["ID","Task","Owner","Start","Finish","Workdays","Total float","Critical",
                         "Conflicting days","Predecessors"], rows=rows, count=len(rows),
                critical_count=sum(t["critical"] for t in scheduled))


@tool("timeline.calendar", "Write an all-day ICS project calendar. Split each task at weekends and holidays, "
      "with exclusive event ends and a fixed default UTC generation stamp. Up to 128 event blocks.",
      {"scheduled": _SCHEDULED}, {"events":5, "workdays":8})
def calendar(scheduled: list[dict], stamp: str = "2000-01-01T00:00:00Z"):
    _inspect(scheduled)
    events = []
    for task in scheduled:
        runs = []
        for s in task["work"]:
            d = _day(s)
            if not runs or d != runs[-1][1]:
                runs.append([d,d])
            runs[-1][1] = d+_DAY
        for a,b in runs:
            events.append(["SUMMARY:"+_escape(task["id"]+" · "+task["task"]+" · "+task["owner"]),
                           "DTSTART;VALUE=DATE:"+str(a).replace("-",""),
                           "DTEND;VALUE=DATE:"+str(b).replace("-","")])
    require(len(events)<=128, "Export a shorter schedule for up to 128 calendar entries")
    return artifact("project.ics", "text/calendar", _calendar("VEVENT",events,stamp),
                    events=len(events), workdays=sum(t["days"] for t in scheduled))


def _label(s, width):
    return escape(s if len(s)<=width else s[:width-1]+"…")


def _datestr(day):
    return day[5:].replace("-","/")


@tool("timeline.gantt", "Draw a dependency schedule as an SVG Gantt chart with working-day bars, float tails "
      "and owner collision marks. Weekends and holidays are compressed away.",
      {"scheduled": _SCHEDULED}, {"tasks":5,"working_days":6,"critical_count":4})
def gantt(scheduled: list[dict], title: str = "Project timeline"):
    require(_valid(title,44), "Use a short chart title")
    days = _inspect(scheduled)
    loads = _loads(scheduled)
    occupancy = {(c["owner"], c["day"]) for c in loads["conflicts"]}
    n, y0 = len(scheduled), 164
    end = y0+n*54
    bar = 600 / len(days)
    critical = sum(t["critical"] for t in scheduled)
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{end+61}" viewBox="0 0 1000 {end+61}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">{critical} critical tasks and {loads['conflict_days']} owner conflicts. One column per workday. Red marks critical tasks. Blue marks flexible tasks.</desc>
<rect width="100%" height="100%" fill="#f8f7f3"/>
<g font-family="system-ui,sans-serif" fill="#18334a">
<rect width="1000" height="111" fill="#122a40"/>
<text x="28" y="31" fill="#9ee7db" font-size="13" letter-spacing="2">POCKET  /  PROJECTS</text>
<text x="28" y="79" fill="#fff" font-weight="700" font-size="{min(32,930//len(title))}">{escape(title)}</text>
<text x="970" y="49" fill="#fff" font-size="18" text-anchor="end">{days[0]} → {days[-1]}</text>
<text x="970" y="80" fill="#accede" font-size="15" text-anchor="end">{len(days)} workdays    ·    {n} tasks</text>
<text x="28" y="145" font-size="13">TASK    /    OWNER</text><text x="971" y="145" font-size="13" text-anchor="end">DAYS</text>''']
    for i in range(0,len(days),max(1,(len(days)+6)//7)):
        x = 287+i*bar
        svg.append(f'<path d="M{x:.2f} 152V{end}" stroke="#d1dde4"/><text x="{x:.2f}" y="145" font-size="13">{_datestr(days[i])}</text>')
    timing = _timing([{k:t[k] for k in _KEYS} for t in scheduled])
    for i,t in enumerate(scheduled):
        y = y0+i*54
        offset = days.index(t["start"])
        x = 287+offset*bar
        w = max(1,t["days"]*bar-2)
        color = "#ab402f" if t["critical"] else "#147185"
        row = t["task"]+" · "+t["owner"]+" · "+t["start"]+" → "+t["finish"]
        svg.append(f'''<g><title>{escape(t["id"]+" · "+row)}</title>
<path d="M28 {y+47}H972" stroke="#d9e0e3"/>
<text x="28" y="{y+13}" font-size="15" font-weight="650">{_label(t["task"],23)}</text>
<text x="28" y="{y+34}" font-size="13" fill="#4a6477">{_label(t["id"]+"  /  "+t["owner"],28)}</text>''')
        if t["float_days"]:
            early,late = timing[2][t["id"]], timing[3][t["id"]]
            svg.append(f'<rect x="{287+early*bar:.2f}" y="{y+13}" width="{(late-early+t["days"])*bar:.2f}" height="10" fill="#abd6d6"/>')
        svg.append(f'<rect x="{x:.2f}" y="{y+7}" width="{w:.2f}" height="22" rx="4" fill="{color}"/>')
        # Combine contiguous overloaded slots so long projects stay compact.
        flags = [(t["owner"],day) in occupancy for day in t["work"]] + [False]
        start = None
        for j, flagged in enumerate(flags):
            if flagged and start is None:
                start = j
            if not flagged and start is not None:
                svg.append(f'<path d="M{x+start*bar:.2f} {y+35}h{(j-start)*bar:.2f}" stroke="#cf7a10" stroke-width="4"/>')
                start = None
        svg.append(f'<text x="970" y="{y+22}" text-anchor="end" font-size="17">{t["days"]}</text></g>')
    for x,label,color in [(28,"Critical","#ab402f"),(168,"Flexible","#147185"),(311,"Float","#abd6d6"),(433,"Overbooked","#cf7a10")]:
        svg.append(f'<rect x="{x}" y="{end+19}" width="14" height="14" rx="4" fill="{color}"/><text x="{x+22}" y="{end+32}" font-size="14">{label}</text>')
    svg.append(f'<text x="970" y="{end+32}" text-anchor="end" font-size="14">Working dates only   ·   MM/DD</text></g></svg>')
    return artifact("project.svg","image/svg+xml","".join(svg), tasks=n, working_days=len(days), critical_count=critical)


_JS = """const cards=[...document.querySelectorAll('article')], q=document.querySelector('input'), mode=document.querySelector('select'), count=document.querySelector('output');
function update(){
 let n=0;
 for(const card of cards){
  card.hidden=!(card.textContent.toLowerCase().includes(q.value.trim().toLowerCase())&&(!mode.value||card.classList.contains(mode.value)));
  if(!card.hidden)n++;
 }
 count.textContent=n+' of '+cards.length+' tasks';
}
q.oninput=mode.onchange=update;
document.querySelector('#reset').onclick=()=>{q.value='';mode.value='';update();q.focus()};
document.querySelector('#print').onclick=()=>window.print();
update();"""

_STYLE = """
*{box-sizing:border-box}body{margin:auto;max-width:980px;padding:clamp(12px,4vw,36px);font:16px/1.4 system-ui,sans-serif;color:#193346;background:#f5f6f4;overflow-wrap:anywhere}
header{padding:clamp(15px,4vw,34px);border-radius:20px;color:white;background:#142d46}
header p{color:#b5d1df;margin:12px 0}header small{color:#91ecda;letter-spacing:.15em;font-weight:bold}
h1{font-size:clamp(30px,5vw,52px);line-height:1.05;letter-spacing:-.045em;margin:.4em 0}
section{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:24px}
section div{padding:10px 14px;background:#203e59;color:#d2e6f3;border-radius:12px;font-size:14px}
section strong{display:block;font-size:26px;color:#fff}
form{display:flex;flex-wrap:wrap;align-items:center;gap:7px;margin:20px 0 10px}
input,button,select{font:inherit;border:1px solid #becdd6;background:#fff;color:#1c3546;border-radius:10px;padding:11px;max-width:100%}
input{flex:1 1 240px;min-width:0}button{cursor:pointer}#print{background:#1b5060;color:white}
output,footer{display:block;font-size:14px;color:#52667a;margin:14px 0}
article{display:grid;grid-template-columns:108px minmax(0,1fr) 150px;gap:20px;padding:20px;background:#fff;border-radius:13px;margin:10px 0;border:1px solid #e0e6e8;border-left:5px solid #187e82;break-inside:avoid}
article[hidden]{display:none}article.critical{border-left-color:#aa4437}
h2{font-size:20px;letter-spacing:-.015em;margin:2px 0}
time{display:block;font-variant-numeric:tabular-nums}
article small{display:block;color:#4b6174;font-size:14px}article b{font-size:14px;display:inline-block;border-radius:6px;color:#155d64;background:#dff4ef;padding:3px 7px;margin-bottom:5px}
.critical b{color:#953c31;background:#fcece9}article em{display:block;font:600 14px system-ui;color:#8c4a06;margin:6px 0}
i{display:block;position:relative;height:6px;background:#e0e9ec;border-radius:3px;margin-top:12px}
i::after{content:"";position:absolute;left:var(--x);width:var(--w);min-width:1px;background:#177778;inset-block:0;border-radius:3px}
.critical i::after{background:#b4453b}
@media(max-width:650px){section{grid-template-columns:1fr 1fr}article{grid-template-columns:1fr;gap:10px;padding:14px}time{display:inline}select{flex:1}article>div:first-child small{display:inline}}
@media print{body{background:white;padding:0}form{display:none}header,section div{background:white;color:#153048;padding:0}header p,header small,section strong{color:#153048}article{padding:8px;margin:5px 0;grid-template-columns:108px 1fr 140px}}
"""


@tool("timeline.board", "Create a searchable, printable HTML project board with owner filters, critical tasks, "
      "capacity warnings and dependencies. Works offline without storage or linked scripts.",
      {"scheduled": _SCHEDULED}, {"tasks":5,"owners":3,"conflict_days":2})
def board(scheduled: list[dict], title: str = "Project board"):
    require(_valid(title,100), "Use a short project title")
    days = _inspect(scheduled)
    load = _loads(scheduled)
    overlap = {}
    for row in load["conflicts"]:
        for k in row["tasks"]:
            overlap.setdefault(k, set()).update(x for x in row["tasks"] if x!=k)
    cards = []
    for t in sorted(scheduled,key=lambda t:t["start"]):
        k=t["id"]
        flags = ("critical" if t["critical"] else "flexible")+(" conflict" if k in overlap else "")
        deps = "After "+", ".join(t["depends"]) if t["depends"] else "No predecessors"
        risk = "<em>Owner also assigned to "+escape(", ".join(sorted(overlap[k])))+"</em>" if k in overlap else ""
        label = "Critical" if t["critical"] else f'{t["float_days"]}d float'
        cards.append(f'''<article class="{flags}">
<div><time>{t["start"]}</time> <small>to {t["finish"]}</small></div>
<div><small>{escape(k)} · {escape(t["owner"])}</small><h2>{escape(t["task"])}</h2>
<small>{escape(deps)}</small>{risk}
<i style="--x:{100*days.index(t["start"])/len(days):.3f}%;--w:{100*t["days"]/len(days):.3f}%"></i></div>
<div><b>{label}</b><small>{t["days"]} working day{"s" if t["days"]!=1 else ""}</small></div></article>''')
    digest = base64.b64encode(hashlib.sha256(_JS.encode()).digest()).decode()
    stats = [(len(days),"Workdays"),(len(load["owners"]),"Owners"),(sum(t["critical"] for t in scheduled),"Critical tasks"),
             (load["conflict_days"],"Owner overlaps")]
    metrics = "".join(f"<div><strong>{n}</strong>{name}</div>" for n,name in stats)
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(title)}</title><style>{_STYLE}</style></head><body>
<header><small>POCKET / PROJECTS</small><h1>{escape(title)}</h1><p>{days[0]} → {days[-1]} · Inclusive dates</p>
<section>{metrics}</section></header>
<form role="search"><input type="search" placeholder="Task, owner or date" aria-label="Filter tasks">
<select aria-label="Show tasks"><option value="">All tasks</option><option value="critical">Critical</option>
<option value="flexible">With float</option><option value="conflict">Owner overlaps</option></select>
<button id="reset" type="button">Reset</button><button id="print" type="button">Print</button></form>
<output></output><main>{"".join(cards)}</main>
<footer>Owner overlaps count one conflict per owner per working date. Float measures scheduling flexibility in workdays under the listed dependencies. Bars omit nonworking days.</footer>
<script>{_JS}</script></body></html>'''
    return artifact("project.html","text/html",page,tasks=len(cards),owners=len(load["owners"]),
                    conflict_days=load["conflict_days"])
