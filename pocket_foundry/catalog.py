"""Expose Pocket's pinned local gateway alongside native and user-created operations."""
import hashlib
from pathlib import Path
import re

from portable_unified import unified
from . import decisions, domain
from .store import digest, ensure

HERE = Path(__file__).resolve().parent
GATEWAY_SAMPLES = {
    "text.paragraph_spans": {"text": "First paragraph.\n\nSecond paragraph."},
    "calendar.free_windows": {"bounds": [540, 1020], "busy": [[600, 660], [900, 975]], "minimum_minutes": 45},
    "html.outline": {"html": "<h1>Project</h1><h2>Evidence</h2>"},
    "caption.srt_read": {"text": "1\n00:00:00,000 --> 00:00:02,000\nHello.\n"},
}


def launch(args):
    capacity, booked = args["capacity"], args["booked"]
    title, confirmed = args["title"], args["confirmed"]
    ensure(type(capacity) is int and type(booked) is int and min(capacity, booked) >= 0
           and type(confirmed) is bool and isinstance(title, str) and 0 < len(title) <= 100,
           "Expected title, nonnegative whole seats and a confirmation flag.")
    status = "needs review" if not confirmed else "oversold" if booked > capacity else "ready"
    offer = capacity - booked if status == "ready" else None
    line = f"{offer} places available" if offer is not None else "Seat count withheld pending review."
    return {"status": status, "available": offer, "draft": f"{title} — {line}",
            "artifact": {"name": "launch.txt", "mime": "text/plain", "text": f"{title}\n{line}\n"}}


def equal(actual, expected):
    numbers = type(actual) in (int, float) and type(expected) in (int, float)
    return (numbers and actual == expected) or digest(actual) == digest(expected)


def review(args):
    actual, expected = args["actual"], args["expected"]
    ensure(equal(actual, expected), "Acceptance check failed. The actual and expected values differ.")
    return {"passed": True, "verified": actual}


TOOLS = {**domain.TOOLS, **decisions.TOOLS,
         "release.offer": ("Prepare a reviewed seat offer or withhold unverified counts.",
                           {"capacity": 240, "booked": 184, "confirmed": True, "title": "Field workshop"}, launch),
         "verify.equal": ("Stop a workflow unless the two supplied values match exactly.",
                          {"actual": 480, "expected": 480}, review)}


def workflows():
    return [
        {"id": "venue", "title": "Workshop launch", "description": "Change capacity from 240 to 200 and rerun. The unrelated caption branch is reused.",
         "request": {"inputs": {"title": "Field workshop", "booked": 184, "capacity": 240,
                                "confirmed": True, "srt": TOOLS["studio.captions"][1]["srt"]},
                     "steps": [
                         {"id": "seats", "tool": "business.capacity",
                          "args": {"capacity": {"$input": "capacity"}, "booked": {"$input": "booked"},
                                   "price": 30, "fixed_cost": 2000, "unit_cost": 8}},
                         {"id": "captions", "tool": "studio.captions", "args": {"srt": {"$input": "srt"}}},
                         {"id": "offer", "tool": "release.offer",
                          "args": {"title": {"$input": "title"}, "confirmed": {"$input": "confirmed"},
                                   "capacity": {"$input": "capacity"}, "booked": {"$ref": "seats.booked"}}}]}},
        {"id": "sales", "title": "Reconciled sales dashboard", "description": "Render a sortable report and independently check its total.",
         "request": {"inputs": {"csv": "product,region,sales\nPrints,North,140\nPhotos,South,220\nPrints,South,120",
                                "expected": 480},
                     "steps": [{"id": "dashboard", "tool": "sales.dashboard", "args": {"csv": {"$input": "csv"}}},
                               {"id": "reconcile", "tool": "verify.equal",
                                "args": {"actual": {"$ref": "dashboard.total"}, "expected": {"$input": "expected"}}}]}},
        {"id": "desk", "title": "Research and training", "description": "Run an evidence audit alongside a local training quiz.",
         "request": {"inputs": {"sources": TOOLS["research.evidence"][1], "lesson": TOOLS["studio.quiz"][1]},
                     "steps": [{"id": "review", "tool": "research.evidence", "args": {"$input": "sources"}},
                               {"id": "lesson", "tool": "studio.quiz", "args": {"$input": "lesson"}}]}}
    ]


class Catalog:
    def __init__(self):
        self.names, descriptors = unified.load()
        self.gateway = {d["name"]: d for d in descriptors}
        self.pins = hashlib.sha256((unified.HERE / "source_pins.json").read_bytes()).hexdigest()
        def pin(*files):
            return digest([(name, hashlib.sha256((HERE / name).read_bytes()).hexdigest()) for name in files])
        business = pin("decisions.py")
        media = digest([self.pins, pin("domain.py", "domain_pages.py")])
        checks = pin("catalog.py")
        self.versions = {k: media if k in domain.TOOLS else business if k in decisions.TOOLS else checks
                         for k in TOOLS}

    def listings(self, store):
        for name, (desc, sample, _) in TOOLS.items():
            yield {"id": name, "description": desc, "example": sample, "kind": "native", "version": self.versions[name]}
        for row in store.db.execute("SELECT tool,version FROM active ORDER BY tool"):
            obj = store.version(row["tool"], row["version"])
            yield {"id": obj["tool"], "description": obj["description"], "example": obj["inputs"],
                   "kind": "saved", "version": row["version"]}
        for name, d in self.gateway.items():
            yield {"id": name, "description": d["description"], "inputSchema": d["inputSchema"],
                   "example": GATEWAY_SAMPLES.get(name, {}), "kind": "gateway", "version": self.pins}

    def match(self, goal, store):
        words = set(re.findall(r"[a-z0-9]+", goal.lower())) - {"a", "the", "my", "build", "to", "for", "an"}
        def score(d):
            name = set(re.findall(r"[a-z0-9]+", d["id"].lower()))
            body = set(re.findall(r"[a-z0-9]+", d["description"].lower()))
            return 4 * len(name & words) + len(body & words)
        return sorted([d for d in self.listings(store) if score(d)], key=score, reverse=True)[:12]

    def call(self, name, args):
        if name in TOOLS:
            return TOOLS[name][2](args)
        if name in self.names:
            return unified.invoke(self.names, name, args)
        raise ValueError("Unknown local tool.")
