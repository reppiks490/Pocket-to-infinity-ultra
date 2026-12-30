"""Bounded task composition over Pocket's existing, reviewed execution bridge.

No LLM, shell, dynamic imports, network client or skill runner here. Only
run_workflow dispatches. Skill descriptions and provider output are data.
A task receipt describes the selected operations, not an arbitrary host action.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from itertools import islice
from pathlib import Path

from analytics import pointer
from pocket_executor import MAX_INPUT, Refused, canonical, digest
from routing import DENIED, PRIVATE_KEY, explicit_routes, recommendation, terms
from routing_contracts import contract
from workflow import run_workflow, scalar, scalar_eq
from workflow_preflight import OUTPUTS

MAX_STEPS = 16
MAX_RESPONSE = 32768
DOMAINS = {
    "software": "software code coding app application website build scaffold release dependency dependencies "
                "package semver python repo repository github api patch manifest lockfile",
    "debugging": "debug debugging diagnose crash failure traceback bug fix failing failed errors error logs log ci",
    "research": "research literature scholarly papers studies citations citation doi crossref europepmc bibliography sources",
    "data": "data analysis analyze analyse analytics dataset csv statistics measurements summary mean median regression "
            "correlation percentile quantile outlier outliers rows schema numbers table",
    "document": "document documents markdown memo report draft brief article proposal write revise replace edit text docx pdf",
    "project": "project schedule scheduling timeline milestones tasks precedence prerequisites topological",
}
HEADINGS = {
    "software": "Change review", "debugging": "Diagnostics", "research": "Research evidence",
    "data": "Analysis", "document": "Document", "project": "Schedule",
}
UNSUPPORTED = re.compile(
    r"\b(deploy|publish|install|transfer funds|place orders?|buy shares|sell shares|"
    r"push (?:to |the )?|merge (?:the |a )?(?:pr|branch|pull request)|"
    r"run (?:the )?(?:shell|terminal)|execute (?:arbitrary )?(?:code|script)|"
    r"(?:send|upload|publish|forward|submit|post|share)\s+(?:this|these|that|those|my|your|the|it|to|a|an|online|via|by)\b|"
    r"(?:send|upload|share|post|email)\s+(?:[a-z0-9_]+\s+){0,5}(?:to|on|online|via|by|with|email|message|dropbox|slack)\b|"
    r"(?:e-?mail|upload|send|forward)\s+(?:this|these|it|the|my|a|an)\b|"
    r"send (?:the |an? )?(?:email|message)|paid (?:api|call|service)|"
    r"delete (?:files?|repository|branch)|trade (?:stocks?|crypto)|private (?:repo|data))\b", re.I)
SECRET = re.compile(
    r"\b(?:bearer\s+\S+|(?:password|authorization|cookie|api[_ -]?key|secret|token|credential)"
    r"""[\s"']*[:=]\s*\S+|(?:sk-|gh[pousr]_|github_pat_)[a-z0-9_-]{12,}|AKIA[A-Z0-9]{16})"""
    r"|-----BEGIN [A-Z ]*PRIVATE KEY|https?://[^/\s]+@[^/\s]+", re.I)
IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,31}")
SKILL_NAME = re.compile(r"[\w][\w .:/+-]{0,119}")
ROUTE = re.compile(r"[a-z][a-z0-9_.-]{2,80}")


def require(test):
    if not test:
        raise Refused("Invalid task request")


def inspect_data(value, depth=0):
    """Reject workflow syntax, credentials, non-JSON data and excessive nesting."""
    require(depth <= 24)
    if isinstance(value, dict):
        for key, item in value.items():
            require(isinstance(key, str) and key not in {"$ref", "__proto__", "prototype", "constructor"}
                    and not PRIVATE_KEY.search(key) and not SECRET.search(key)
                    and not re.search(r"token|secret|private[_-]?key", key, re.I))
            inspect_data(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            inspect_data(item, depth + 1)
    elif isinstance(value, str):
        require(not SECRET.search(value))
    else:
        require(value is None or type(value) in (bool, int, float))


def valid_target(step, path):
    return (isinstance(step, str) and IDENTIFIER.fullmatch(step)
            and isinstance(path, str) and len(path) <= 160
            and path.startswith("/") and not re.search(r"~(?![01])", path))


def validate(request, mode):
    require(mode in ("plan", "execute") and isinstance(request, dict))
    require(not request.keys() - {"goal", "inputs", "permissions", "skills", "execute_authorized", "reviewed_workflow_sha256"})
    raw = canonical(request)
    require(len(raw) <= MAX_INPUT)
    inspect_data(request)
    goal = request.get("goal")
    require(isinstance(goal, str) and 1 <= len(goal.strip()) <= len(goal) <= 512)
    require(type(request.get("execute_authorized", False)) is bool)
    if "reviewed_workflow_sha256" in request:require(isinstance(request["reviewed_workflow_sha256"],str) and re.fullmatch(r"[0-9a-f]{64}",request["reviewed_workflow_sha256"]))
    p = request.get("permissions", {})
    require(isinstance(p, dict) and not p.keys() - {"allow_local_compute", "allow_public_reads", "approved_routes"})
    for field in ("allow_local_compute", "allow_public_reads"):
        require(type(p.get(field, False)) is bool)
    routes = p.get("approved_routes", [])
    require(isinstance(routes, list) and len(routes) <= 128
            and all(isinstance(x, str) and ROUTE.fullmatch(x) for x in routes))
    inputs = request.get("inputs", {})
    require(isinstance(inputs, dict))
    checks = inputs.get("checks", [])
    require(isinstance(checks, list) and len(checks) <= 16)
    for c in checks:
        require(isinstance(c, dict) and valid_target(c.get("step"), c.get("path")))
        if "equals" in c:
            require(set(c) == {"step", "path", "equals"} and scalar(c["equals"]))
        else:
            require(set(c) == {"step", "path", "other_step", "other_path"}
                    and valid_target(c["other_step"], c["other_path"]))
    skills = request.get("skills", [])
    require(isinstance(skills, list) and len(skills) <= 64)
    for s in skills:
        require(isinstance(s, dict) and set(s) == {"name", "description"}
                and isinstance(s["name"], str) and SKILL_NAME.fullmatch(s["name"])
                and isinstance(s["description"], str) and len(s["description"]) <= 1024)
    # Detach caller-owned values before any adapter sees an argument.
    return json.loads(raw)


def select_skills(goal, domains, records, availability):
    wanted = terms(goal) - {"create", "make", "prepare", "help", "my", "this", "new", "all"}
    related = terms(" ".join(DOMAINS[d] for d in domains))
    ranked = {}
    for row in islice(records, 5000):
        if not isinstance(row, dict):
            continue
        name = row.get("name") or row.get("skill")
        if not isinstance(name, str) or not SKILL_NAME.fullmatch(name) or SECRET.search(name):
            continue
        desc = row.get("description")
        label = terms(name)
        words = label | (terms(desc[:1024]) if isinstance(desc, str) else set())
        direct, context = words & wanted, words & related
        score = 5 * len(label & wanted) + 3 * len(direct) + 2 * len(label & related) + min(len(context), 3)
        if score >= 3:
            rank = (score, ", ".join(sorted(direct or context)[:4])[:96])
            ranked[name] = max(rank, ranked.get(name, (0, "")))
    names = sorted(ranked, key=lambda name: (-ranked[name][0], name))[:3]
    return [{"name": n, "reason": ranked[n][1], "availability": availability} for n in names]


# Only the planner can create workflow references. Paths are static and the
# workflow engine also enforces that derived inputs can only enter local routes.
def ref(step, path=""):
    return {"$ref": step, "path": path}


def references(value):
    if isinstance(value, dict):
        if "$ref" in value:
            yield value
        else:
            for child in value.values():
                yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)


def arg_type(value):
    if isinstance(value, dict) and "$ref" in value:
        return "reference"
    return {str: "string", int: "integer", float: "number", bool: "boolean",
            list: "array", dict: "object", type(None): "null"}[type(value)]


# Reviewed handoffs supplement the existing engine's native output shapes.
SHAPES = {
    "dev.unified_hunk_parse": {"/hunks": "array"},
    "dev.patch_lines": {"/lines": "string_array"},
    "dev.patch_verify": {"/matches": "boolean"},
    "data.csv_parse": {"/rows": "array", "/columns": "string_array"},
    "data.csv_render": {"/text": "string"},
    "doc.xlsx_read": {"/headers": "array", "/rows": "array", "/cells": "object"},
    "doc.ods_read": {"/headers": "array", "/rows": "array", "/cells": "object"},
    "doc.docx_read": {"/text": "string", "/paragraphs": "string_array"},
    "doc.odt_read": {"/text": "string", "/paragraphs": "string_array"},
    "doc.pptx_read": {"/text": "string", "/slides": "array"},
    "raster.png_read": {"/colors": "array"},
    "raster.quantize": {"/palette": "string_array", "/pixels": "array"},
    "track.gpx_read": {"/segments":"array"},
    "track.simplify": {"/segments":"array"},
    "track.trim_ends": {"/segments":"array"},
    "track.table": {"/headers":"string_array","/rows":"array"},
    "agenda.ics_read": {"/events":"array"},
    "agenda.table": {"/headers":"string_array","/rows":"array"},
    "timeline.read": {"/tasks":"array"},
    "timeline.schedule": {"/scheduled":"array"},
    "timeline.table": {"/headers":"string_array","/rows":"array"},
    "cashbook.read": {"/entries":"array"},
    "cashbook.table": {"/headers":"string_array","/rows":"array"},
    "manuscript.read": {"/sections":"array"},
    "caption.srt_read": {"/cues":"array"},
    "caption.clear_overlaps": {"/cues":"array"},
    "caption.transcript": {"/paragraphs":"string_array"},
    "timeline.gantt": {"/file":"object"},
    "timeline.calendar": {"/file":"object"},
    "timeline.board": {"/file":"object"},
    "manuscript.reader": {"/file":"object"},
    "manuscript.docx": {"/file":"object"},
    "manuscript.epub": {"/file":"object"},
    "manuscript.srt": {"/file":"object"},
    "caption.reader": {"/file":"object"},
    "caption.webvtt": {"/file":"object"},
    "caption.srt_create": {"/file":"object"},
    "caption.speakers": {"/speakers":"array"},
    "caption.coverage": {"/gaps":"array"},
    "table.sheet_records": {"/columns":"string_array","/rows":"array"},
    "data.cast_columns": {"/rows": "array"},
    "data.columnarize": {"/columns/0/values": "array"},
    "text.replace": {"/text": "string", "/replaced": "integer"},
    "research.reconcile": {"/works": "array"},
    "graph.critical_path": {"/duration": "number", "/path": "integer_array"},
}


class Plan:
    """Keep executable arguments private, project only schema and lineage to the host."""
    def __init__(self, executor, request, out):
        self.executor = executor
        self.permissions = request.get("permissions", {})
        self.out = out
        self.goal = request["goal"].lower()
        self.words = terms(self.goal)
        self.steps = []
        self.document = None
        self.app = None
        self.sources = {}
        self.stages = []

    def missing(self, field):
        if field not in self.out["missing_inputs"]:
            self.out["missing_inputs"].append(field)

    def add(self, route, args, name=None):
        base = name or route.split(".")[-1].replace("-", "_")[:28]
        ident = base
        ids = [s["id"] for s in self.steps]
        if ident in ids:
            ident = f"{base}_{len(ids)}"
        require(len(ids) < MAX_STEPS and IDENTIFIER.fullmatch(ident))
        binding = self.executor.routes.get(route)
        if not binding or binding.kind not in ("local_compute", "public_read"):
            self.out["recovery"].append(f"No reviewed binding for {route}. Use a supported route.")
            return ident
        permission = "allow_public_reads" if binding.kind == "public_read" else "allow_local_compute"
        gates = self.out["permission_gates"]
        if not self.permissions.get(permission, permission == "allow_local_compute") and permission not in gates:
            gates.append(permission)
        if route not in self.permissions.get("approved_routes", [route]):
            gates.append("approved_routes." + route)
        deps = list(references(args))
        if binding.kind=="public_read" and deps:gates.append("derived_public_input."+route)
        shape = SHAPES.get(route) or OUTPUTS.get(route) or {"": "json"}
        self.steps.append({"id": ident, "route": route, "arguments": args})
        self.out["steps"].append({"id": ident, "route": route, "kind": binding.kind,
                                 "depends_on": sorted({d["$ref"] for d in deps}),
                                 "inputs": {k: arg_type(v) for k, v in args.items()}, "outputs": dict(shape),
                                 "references": deps})
        return ident

    def take(self, route, data, required, **defaults):
        names = required.split()
        for key in names:
            if key not in data:
                self.missing(key)
        if all(key in data for key in names):
            args = {key: data[key] for key in names}
            args.update({k: data.get(k, v) for k, v in defaults.items()})
            return self.add(route, args)


def software(plan, a):
    start = len(plan.steps)
    words = plan.words
    if a.keys() & {"source", "hunks", "diff"} or "patch" in words:
        if "diff" in a:
            if "hunks" in a:
                plan.missing("choose one of diff or hunks")
            parsed = plan.add("dev.unified_hunk_parse", {"lines": a["diff"]})
            a = {**a, "hunks": ref(parsed, "/hunks")}
        plan.take("dev.patch_lines", a, "source hunks")
        if "expected" in a or "verify" in words:
            plan.take("dev.patch_verify", a, "source hunks expected")
    if a.keys() & {"installed", "requirements"}:
        plan.take("dev.dependency_audit", a, "installed requirements")
    if "paths" in a:
        plan.take("dev.path_portability_audit", a, "paths")
    if "observed" in a:
        plan.take("dev.manifest_verify", a, "expected observed")
    if "versions" in a:
        plan.take("dev.semver_select", a, "versions constraints", include_prerelease=False)
    if "before" in a or "after" in a:
        route = ("dev.api_contract_diff" if "api" in words else
                 "dev.declaration_diff" if "declarations" in words else "dev.lock_diff")
        plan.take(route, a, "before after")
    if "repo" in a or "github" in words:
        plan.take("github.repository", a, "repo")
        if "ref" in a:
            plan.take("github.check_runs", a, "repo ref", limit=10)
        if "number" in a:
            route = "github.issue" if "issue" in words else "github.pull_request"
            plan.take(route, a, "repo number")
    if "log" in a or "traceback" in a or "debugging" in plan.out["domains"] and "text" in a:
        log = a.get("log", a.get("traceback", a.get("text")))
        plan.add("text.metrics", {"text": log})
        # Anchor on the latest diagnostic unless the caller requested a page.
        lines = re.split(r"\r\n?|\n", log)
        last = next((i for i in reversed(range(len(lines))) if re.search(
            r"error|fatal|exception|failed|traceback|panic|denied|timeout", lines[i], re.I)), 0)
        start = max(1, last - 16) if "limit" not in a else 1
        plan.add("text.lines", {"text": log, "start": a.get("start", start), "limit": a.get("limit", 20)})
    if start == len(plan.steps) and not plan.out["missing_inputs"]:
        if words & {"dependencies", "dependency"}:
            plan.missing("installed and requirements")
        elif "debugging" in plan.out["domains"]:
            plan.missing("log, source with hunks, or installed with requirements")
        else:
            plan.missing("source with hunks, dependency inventory, paths, or public repo")
            plan.out["recovery"].append("Use a connected coding host to create files, compile or run tests.")


def research(plan, a):
    if "sources" in a:
        sources, field = a["sources"], a.get("field")
        if not isinstance(field, str) or not re.fullmatch(r"[^:\r\n]{1,100}", field) or not field.strip():
            plan.missing("field matching a label in the supplied sources")
            return
        require(isinstance(sources, list) and 1 <= len(sources) <= 8)
        if a.keys() & {"doi", "query", "results", "observations", "terms", "bibliography"}:
            plan.missing("choose local sources or one metadata research input")
            return
        plan.field = field.strip()
        for i, source in enumerate(sources):
            require(isinstance(source, dict) and set(source) == {"name", "text"})
            name, text = source["name"], source["text"]
            require(isinstance(name, str) and re.fullmatch(r"[^\r\n]{1,100}", name) and name.strip()
                    and isinstance(text, str) and text.strip())
            if name.strip().lower() in {s.lower() for s in plan.sources.values()}:
                plan.missing("distinct source names")
                return
            if len(re.split(r"\r\n?|\n", text)) > 100:
                plan.missing("source extracts of at most 100 lines each")
                return
            ident = plan.add("text.lines", {"text": text, "start": 1, "limit": 100}, f"source_{i+1}")
            plan.sources[ident] = name.strip()
        return
    if "results" in a:
        results = a["results"]
    elif "doi" in a:
        results = [ref(plan.add("crossref.work", {"doi": a["doi"]}, "crossref"))]
    elif "query" in a:
        args = {"query": a["query"], "limit": a.get("limit", 3)}
        results = [ref(plan.add(provider + ".search", dict(args), provider))
                   for provider in ("crossref", "europepmc")]
    elif "terms" in a:
        plan.take("research.query_plan", a, "terms", limit=3)
        return
    elif "bibliography" in a:
        plan.take("research.citation_coverage", a, "bibliography known")
        return
    elif "observations" in a:
        plan.take("research.source_agreement", a, "observations cutoff")
        return
    else:
        plan.missing("results, doi, query, or terms")
        return
    plan.add("research.reconcile", {"results": results})
    if "collision" in plan.words or "collisions" in plan.words:
        plan.add("research.bibliography_collision", {"results": results})


def infer_grouping(plan, a):
    """Only infer an exact pair of declared, unambiguous column names."""
    match = re.search(r"\b(?:total|sum|average|mean)(?: of)? ([\w.-]+) by ([\w-]+)\b", plan.goal)
    if not match or "group" in a or "value" in a:
        return a
    if "csv" in a:
        header = a["csv"].split("\n", 1)[0].rstrip("\r")
        columns = header.split(",") if '"' not in header else []
    else:
        columns = list(next(iter(a.get("rows", [])), {}))
    value, group = ([c for c in columns if c.lower() == word] for word in match.groups())
    if len(value) != 1 or len(group) != 1 or value == group:
        plan.missing("exact group and value column names")
        return a
    inferred = dict(a, group=group[0], value=value[0])
    if "csv" in a:
        inferred["types"] = {value[0]: "number", **a.get("types", {})}
    return inferred


def data_analysis(plan, a):
    words = plan.words
    initial = len(plan.steps)
    values = a.get("values")
    if "csv" in a or "rows" in a or "csv" in words and "text" in a:
        if "csv" in a and "rows" in a:
            plan.missing("choose one of csv or rows")
            return
        a = infer_grouping(plan, a)
        if "rows" in a:
            rows, columns = a["rows"], a.get("columns")
        else:
            source = plan.add("data.csv_parse", {"text": a.get("csv", a.get("text"))})
            rows, columns = ref(source, "/rows"), a.get("columns", ref(source, "/columns"))
        if "types" in a:
            rows = ref(plan.add("data.cast_columns", {"rows": rows, "types": a["types"]}), "/rows")
        dedup = a.get("deduplicate", bool(words & {"deduplicate", "dedup"}))
        require(type(dedup) is bool)
        if dedup:
            rows = ref(plan.add("data.deduplicate", {"items": rows}), "/items")
        plan.add("data.schema_infer", {"rows": rows})
        if "schema" in a:
            plan.add("data.schema_validate", {"rows": rows, "schema": a["schema"],
                                               "allow_extra": a.get("allow_extra", False)})
        if "keys" in a:
            plan.add("data.composite_unique", {"rows": rows, "keys": a["keys"]})
        if "group" in a:
            plan.take("data.aggregate", {**a, "rows": rows}, "rows group value")
        if "column" in a:
            col = plan.add("data.columnarize", {"rows": rows, "columns": [a["column"]]})
            values = ref(col, "/columns/0/values")
        if (words & {"export", "render"} or a.get("export_csv") is True
                or re.search(r"\b(?:write|generate|output|to|as) (?:an? )?csv\b", plan.goal)):
            if columns is None:
                plan.missing("columns")
            else:
                plan.add("data.csv_render", {"rows": rows, "columns": columns})
    if "values" in a or values is not None:
        if "normalize" in words:
            values = ref(plan.add("math.normalize", {"values": values}), "/values")
        if "window" in a:
            values = ref(plan.add("math.moving_average", {"values": values, "window": a["window"]}), "/values")
        plan.add("math.summary", {"values": values})
        if words & {"outlier", "outliers"}:
            plan.add("stats.outliers", {"values": values})
        if "q" in a or words & {"quantile", "percentile"}:
            plan.take("math.quantile", {**a, "values": values}, "values q")
    if {"x", "y"} & a.keys() or words & {"regression", "correlation"}:
        plan.take("math.correlation", a, "x y")
        plan.take("math.linear_fit", a, "x y")
    if a.keys() & {"left", "right"}:
        plan.take("data.reconcile_keys", a, "left right key")
    if initial == len(plan.steps) and not plan.out["missing_inputs"]:
        plan.missing("values, paired x and y, rows, or csv")


def document(plan, a):
    if "sections" in a:
        sections = a["sections"]
        require(isinstance(sections, list) and 1 <= len(sections) <= 32 and "text" not in a)
        title = a.get("title", "Report")
        require(isinstance(title, str) and 0 < len(title.strip()) <= 160 and "\n" not in title)
        chunks = ["# " + title]
        for s in sections:
            require(isinstance(s, dict) and set(s) == {"heading", "body"}
                    and all(isinstance(x, str) and x.strip() for x in s.values())
                    and len(s["heading"]) <= 160 and "\n" not in s["heading"])
            chunks.append("## " + s["heading"] + "\n\n" + s["body"])
        text = "\n\n".join(chunks)
    elif "text" in a:
        text = a["text"]
    elif plan.steps and not ({"old", "new"} & a.keys()):
        # A compound goal can request a report of the computed evidence alone.
        return
    else:
        plan.missing("text or sections")
        return
    plan.document = text
    if {"old", "new"} & a.keys() or "replace" in plan.words:
        ident = plan.take("text.replace", {**a, "text": text}, "text old new", limit=1000)
        if not ident:
            return
        text = ref(ident, "/text")
    plan.add("text.metrics", {"text": text})
    plan.add("math.sha256", {"text": text})


def project(plan, a):
    if isinstance(a.get("durations"), dict):
        names = sorted(a["durations"])
        indices = {name:i for i,name in enumerate(names)}
        edges = a.get("edges")
        if (not names or not isinstance(edges, list) or
                not all(isinstance(e,list) and len(e)==2 and all(isinstance(k,str) and k in indices for k in e) for e in edges)
                or "nodes" in a and (not isinstance(a["nodes"],list) or sorted(a["nodes"]) != names)):
            plan.missing("durations by stage name and edges between those exact names")
            return
        plan.stages = names
        plan.add("graph.toposort", {"nodes":names, "edges":edges})
        plan.add("graph.critical_path", {"durations":[a["durations"][k] for k in names],
                                         "edges":[[indices[s],indices[t]] for s,t in edges]})
    elif "durations" in a or "critical path" in plan.goal:
        plan.take("graph.critical_path", a, "durations edges")
    else:
        plan.take("graph.toposort", a, "nodes edges")


def compose(plan, inputs):
    """Prefer unambiguous named operations, then complete input-shaped recipes."""
    out, goal, words = plan.out, plan.goal, plan.words
    if DENIED.search(goal) or UNSUPPORTED.search(goal):
        out.update(status="OUT_OF_SCOPE", next_action="Use an authorized host for external changes. No operation ran.")
        return
    if re.search(r"\b(?:not|never|avoid|exclude|without|don.t|except|rather than|instead of)\b", goal):
        plan.missing("a single positive instruction with explicit constraints in permissions")
        return
    if re.match(r"^\s*catalog\s*:", goal):
        out.update(status="REFERENCE_ONLY", next_action="Review the catalog entry separately. No binding or availability is inferred.")
        return

    mentioned, bound = explicit_routes(goal, plan.executor.list())
    selector = bool(re.match(r"^\s*route\s*:", goal))
    if len(mentioned) > 1:
        plan.missing("one explicit route or a structured task")
        return
    if mentioned - bound:
        out.update(status="REFERENCE_ONLY", next_action="No matching execution binding. Check the route in the active runtime.")
        return

    # Grouped data avoids field collisions for multiple domains. Flat inputs
    # require semantic context before selecting a network operation.
    grouped = {name for name in DOMAINS if isinstance(inputs.get(name), dict)}
    domains = grouped.copy()
    hints = {name for name, nouns in DOMAINS.items() if words & set(nouns.split())}
    if "critical path" in goal or "dependency order" in goal:
        hints.add("project")
    args = {k: v for k, v in inputs.items() if k != "checks"}
    from lab_plans import compose_local
    if compose_local(plan,args,mentioned,selector):
        return
    if not selector and not mentioned:
        if words & {"build", "create", "generate", "make", "develop", "write", "implement"}:
            tracker = bool(re.search(r"\b(?:task tracker|to[ -]?do (?:list|app)|checklist app)\b", goal))
            dashboard = bool(re.search(r"\b(?:dashboard|searchable table|data explorer|table app)\b", goal))
            if tracker and dashboard:
                plan.missing("one application per request")
                return
            if tracker or dashboard:
                title = args.get("title", "Task tracker" if tracker else "Data explorer")
                require(isinstance(title, str) and 1 <= len(title.strip()) <= len(title) <= 160)
                plan.app = {"title": title, "tracker": tracker}
                if tracker:
                    tasks = args.get("tasks", [])
                    require(isinstance(tasks, list) and len(tasks) <= 100 and all(
                        isinstance(t, str) and 0 < len(t.strip()) <= len(t) <= 240 for t in tasks))
                    if set(args) - {"title", "tasks"}:
                        plan.missing("only title and tasks for the tracker")
                        return
                    out["domains"] = ["software"]
                    plan.add("data.schema_infer", {"rows": [{"Done": False, "Task": t} for t in tasks]})
                    return
                domains.add("data")
                if not inputs.get("data", inputs).keys() & {"rows", "csv"}:
                    plan.missing("csv or rows for the dashboard")
        if args.keys() & {"source", "hunks", "diff", "installed", "requirements", "paths",
                          "observed", "versions", "before", "after"} or "repo" in args and hints & {"software", "debugging"}:
            domains.add("software")
        if args.keys() & {"log", "traceback"} or "debugging" in hints:
            domains.add("debugging")
        if args.keys() & {"results", "terms", "bibliography", "observations", "sources"} or (
                "research" in hints and args.keys() & {"query", "doi"}):
            domains.add("research")
        if args.keys() & {"csv", "rows", "values", "schema"} or (
                "data" in hints and args.keys() & {"x", "y", "left", "right"}) or "csv" in words:
            domains.add("data")
        if ("durations" in args or "nodes" in args and ("project" in hints or
                isinstance(args["nodes"], list) and all(isinstance(n, str) for n in args["nodes"]))):
            domains.add("project")
        if args.keys() & {"sections", "old", "new"} or (
                "text" in args and not domains & {"debugging", "data"}) or "document" in hints:
            domains.add("document")
        # The same log/CSV text is not a second document unless explicitly grouped.
        if "document" not in grouped and "text" in args and domains & {"debugging", "data"} and "text" in words:
            domains.discard("document")
        if "research" in hints and words & {"research", "literature", "citation", "citations"}:
            domains.add("research")
        if words & {"regression", "correlation", "outliers", "mean", "median", "quantile"}:
            domains.add("data")
    if not domains:
        rec = recommendation(plan.executor, goal, {"route_arguments": args, "allow_public": True, "limit": 3})
        if rec.get("selected"):
            route = rec["selected"]
            prefix = route.partition(".")[0]
            domain = {"dev": "software", "github": "software", "research": "research",
                      "crossref": "research", "europepmc": "research", "text": "document",
                      "math": "data", "stats": "data", "data": "data", "graph": "project"}.get(prefix)
            if domain:
                out["domains"].append(domain)
            plan.add(route, args)
            return
        if selector or mentioned or not hints:
            if selector and rec["status"] == "NO_MATCH":
                out.update(status="REFERENCE_ONLY", next_action="Check this route in the active runtime.")
                return
            choices = [x["route"] for x in rec.get("candidates", [])]
            if choices:
                out["candidates"] = choices
            if rec["status"] == "NEEDS_INPUT":
                shape = contract(plan.executor, choices[0])
                if shape:
                    for field in sorted(set(shape["required"]) - args.keys()):
                        plan.missing(field)
            if not out["missing_inputs"]:
                plan.missing("an unambiguous bound route and its validated arguments")
            return
        domains = hints
    out["domains"] = [name for name in DOMAINS if name in domains]
    if plan.app and "software" not in domains:
        out["domains"].insert(0, "software")
    if domains & {"software", "debugging"}:
        source = inputs.get("software", args)
        require(isinstance(source, dict))
        if "debugging" in grouped:
            source = {**source, **inputs["debugging"]}
        software(plan, source)
    for name, build in (("research", research), ("data", data_analysis),
                        ("project", project), ("document", document)):
        if name in domains:
            a = inputs.get(name, args)
            require(isinstance(a, dict))
            build(plan, a)


def host_actions(plan):
    """Expose requested end products outside the reviewed operation set."""
    actions = plan.out["host_actions"]
    if plan.app and plan.words & {"login", "accounts", "sync", "database", "backend", "storage", "persistent",
                                 "authentication", "android", "ios", "react", "charts", "chart", "graph"}:
        actions.append("The offline HTML covers local interactions only. Implement remaining features in a coding host.")
    if not plan.app and re.search(r"\b(?:build|generate|implement|create|develop|scaffold|write|make)\b.{0,64}"
                 r"\b(?:app|application|website|service|program|software system|package from scratch)\b", plan.goal):
        actions.append("Create the requested software in a connected coding host and verify its behavior.")
    if re.search(r"\b(?:run|execute) (?:the |all |my )?(?:unit |integration |regression )?(?:tests?|test suite|build)\b", plan.goal):
        actions.append("Run the build or tests in the target environment and inspect the actual exit status.")
    produced={s["route"].split(".")[1].split("_")[0] for s in plan.steps if s["route"].startswith("doc.")}
    if any(s["route"]=="manuscript.docx" for s in plan.steps):
        produced.add("docx")
    if (plan.words & {"pdf", "docx", "pptx", "xlsx"}) - produced:
        if plan.words & {"pdf","docx"} and not plan.words & {"pptx","xlsx"}:
            actions.append("Supply a title and text or paragraphs to generate the local file.")
        else:
            actions.append("Render the requested file format in a document host and review the exported file.")
    if any(s["route"] == "research.query_plan" for s in plan.steps) and not plan.words & {"plan", "queries", "strategy"}:
        actions.append("Review the search terms and authorize a new task with a public query to obtain source metadata.")


def preflight(plan, request):
    out = plan.out
    if out["mode"] == "execute" and not request.get("execute_authorized"):
        out["permission_gates"].append("execute_authorized")
    ids = {s["id"] for s in plan.steps}
    checks = request.get("inputs", {}).get("checks", [])
    for c in checks:
        if c["step"] not in ids or c.get("other_step", c["step"]) not in ids:
            plan.missing("checks referencing planned step ids")
    if not out["missing_inputs"] and plan.steps and not out["recovery"]:
        graph = run_workflow(plan.executor, plan.steps)
        if graph["status"] == "WORKFLOW_PLANNED":
            out["workflow_sha256"] = graph["workflow_sha256"]
            out["levels"] = graph["levels"]
            out["validation"] = graph["reference_preflight"]
        else:
            for s in plan.steps:
                if not any(references(s["arguments"])):
                    check = plan.executor.run(s["route"], s["arguments"], "plan")
                    if check.get("status") != "READY_TO_TEST":
                        plan.missing("valid arguments for " + s["route"])
            out["recovery"].append("Check input types, shape, field constraints and size before dispatch.")
    if out["mode"]=="execute" and any(s["kind"]=="public_read" for s in out["steps"]):
        approved=plan.permissions.get("approved_routes")
        if approved is None or any(s["route"] not in approved for s in plan.steps):
            out["permission_gates"].append("explicit_approved_routes")
        pin=out.get("workflow_sha256")
        if not isinstance(pin,str) or request.get("reviewed_workflow_sha256")!=pin:
            out["permission_gates"].append("reviewed_workflow_sha256")
    if out["permission_gates"] or out["missing_inputs"] or out["recovery"] or not plan.steps:
        state = out["missing_inputs"] or out["recovery"] or out["permission_gates"]
        hint = "Supply " if out["missing_inputs"] else "" if out["recovery"] else "Review permission "
        out.update(status="TASK_BLOCKED", next_action=hint + (state[0] if state else "a supported task"))
        if not plan.steps and out["host_actions"]:
            out["next_action"] = out["host_actions"][0]
        return False
    out.update(status="TASK_PLANNED", next_action="Review the plan and use mode=execute with execute_authorized=true to run it.")
    return out["mode"] == "execute"


def check_results(plan, by_id, checks):
    out = plan.out
    for c in checks:
        try:
            observed = pointer(by_id[c["step"]], c["path"])
            expected = (c["equals"] if "equals" in c else
                        pointer(by_id[c["other_step"]], c["other_path"]))
            verdict = "PASS" if scalar_eq(observed, expected) else "MISMATCH"
        except (KeyError, Refused, OverflowError):
            verdict = "UNAVAILABLE"
        out["checks"].append({"step": c["step"], "status": verdict})
        if verdict != "PASS":
            out["contradictions"].append(f'{c["step"]} check {len(out["checks"])} is {verdict.lower()}.')
    # Discovery can succeed by finding a real defect. An assertion of
    # cleanliness or a failed explicit check remains a contradiction.
    discovery = re.search(r"\b(?:which|find|identify|list|audit|detect|locate)\b", plan.goal)
    discovery = discovery and not plan.words & {"verify", "confirm", "ensure", "prove", "assert"}
    for s in plan.steps:
        route, ident, args = s["route"], s["id"], s["arguments"]
        r = by_id.get(ident)
        if not isinstance(r, dict):
            continue
        issues = out["contradictions"]
        findings = out["findings"] if discovery else issues
        if route in ("layout.cargo","layout.nest") and r.get("complete") is False and len(plan.steps)>1:
            issues.append(f"{ident} left {len(r['unplaced'])} inputs unplaced. Review the fit before making a drawing.")
        if route in ("doc.xlsx_read","doc.ods_read"):
            if len(r.get("sheets",[]))>1:
                out["findings"].append("One sheet was selected. Other sheets are available using the sheet input.")
            if r.get("formula_count"):
                out["findings"].append("Formulas were not evaluated. Stored results can be outdated.")
            if r.get("uncached_count"):
                explanation="Some formulas lack stored values. Recalculate in a trusted spreadsheet application and save a fresh copy."
                if len(plan.steps)>1:
                    issues.append(explanation)
                else:
                    out["findings"].append(explanation)
        if route=="doc.delimited_file" and r.get("protected"):
            out["findings"].append(f"{r['protected']} text cells received an apostrophe to guard against spreadsheet interpretation.")
        if route=="knowledge.compress" and not r.get("summary") and len(plan.steps)>1:
            issues.append("No whole sentence fits the word budget. Increase it and review again.")
        if route=="knowledge.verify_citations" and r.get("all_exact") is False:
            issues.append("One or more passage citations do not match the supplied documents.")
        if r.get("valid") is False:
            issues.append(f"{ident} failed validation.")
        if route == "dev.patch_verify" and r.get("matches") is False:
            issues.append(f'Expected patch output differs at index {r["first_mismatch"]}.')
        if route == "dev.dependency_audit" and r.get("findings"):
            findings.append(f'{len(r["findings"])} dependency requirements are unsatisfied.')
        if route == "dev.api_contract_diff" and r.get("compatibility") == "REVIEW_REQUIRED":
            issues.append("Removed or changed public API signatures need compatibility review.")
        if route == "dev.lock_diff" and r.get("same_version_integrity_changed"):
            issues.append("Package integrity changed without a version change.")
        if route == "dev.path_portability_audit" and r.get("portable") is False:
            findings.append("Some bundle paths fail portability checks.")
        if route == "data.reconcile_keys" and any(r.get(k) for k in ("changed", "left_only", "right_only")):
            issues.append("Tables differ by key or field values.")
        if route == "text.replace" and r.get("replaced") == 0:
            issues.append("The requested replacement had no matching text.")
        if route == "research.reconcile":
            works = r["works"]
            for i, work in enumerate(works):
                if work["conflicts"]:
                    issues.append(f'Work {i+1} has conflicting {", ".join(work["conflicts"])}.')
            if not works:
                out["recovery"].append("The observed records contain no works. Refine the query before any new search.")
        if route == "crossref.work":
            returned = r.get("records", {})
            if not isinstance(returned, dict) or str(returned.get("DOI", "")).lower() != args["doi"].lower():
                issues.append("Crossref result does not establish the requested DOI identity.")
        if route == "research.source_agreement" and any(
                x["status"] == "conflicting_latest_observations" for x in r["works"]):
            issues.append("Latest observation digests conflict.")
        if route == "research.bibliography_collision" and r["collisions"]:
            issues.append("Similar titles have different DOI identities.")
        if route == "research.citation_coverage" and r["unresolved"]:
            issues.append("Some citations have no matching supplied identifier.")
    if out["contradictions"]:
        out["recovery"].append("Resolve conflicting or unavailable evidence before relying on the draft.")


def expected_arguments(value, verified):
    """Reconstruct references using only prior verified results. No dispatch."""
    if isinstance(value, list):
        return [expected_arguments(v, verified) for v in value]
    if isinstance(value, dict):
        if "$ref" in value:
            return pointer(verified[value["$ref"]], value["path"])
        return {key: expected_arguments(v, verified) for key, v in value.items()}
    return value


def receipts(plan, flow):
    out = plan.out
    by_id = {}
    budget = 8192
    steps = {s["id"]: s for s in plan.steps}
    issued = flow.get("steps", [])
    if (flow.get("workflow_sha256") != out["workflow_sha256"]
            or flow.get("input_sha256") != out["workflow_sha256"]
            or flow.get("result_sha256") != digest(issued)
            or [s["id"] for s in issued] != [ident for level in out["levels"] for ident in level]):
        out["contradictions"].append("Workflow identity, receipt order or digest differs from the reviewed plan.")
        out["recovery"].append("Inspect the original dispatch record. Do not repeat the request automatically.")
        return {}
    for item in flow.get("steps", []):
        ident, receipt = item["id"], item["receipt"]
        route = steps[ident]["route"]
        binding = plan.executor.routes[route]
        row = {k: receipt[k] for k in ("status", "attempted", "request_id", "input_sha256",
                                       "result_sha256", "finished_at", "evidence_grade") if k in receipt}
        row.update(id=ident, route=route)
        out["receipts"].append(row)
        if receipt["status"] != "EXECUTED":
            hints = {
                "agenda.ics_read":"Use an ICS calendar with UTC or all-day events. Expand repeats and convert local times to UTC before export.",
                "cashbook.read":"Use date,description,amount,category with ISO dates and signed decimals in a single currency.",
                "timeline.read":"Use id,task,days,depends,owner and unique task IDs. Separate dependency IDs with |. Check for missing IDs or cycles.",
                "timeline.schedule":"Check the project start date, working days and dependency graph.",
                "manuscript.read":"Use a short Markdown document with # headings and plain text. Check for unfinished blocks.",
                "caption.srt_read":"Use numbered SubRip cues in order, separated by blank lines, with HH:MM:SS,mmm times.",
                "agenda.free_windows":"Choose a UTC date range of at most 31 days.",
                "track.gpx_read":"Choose a UTF-8 GPX track with 2–512 points and valid coordinates. Keep at least two points per segment.",
                "track.profile_svg":"Use a moving track with elevation readings for every point.",
                "track.trim_ends":"Choose a smaller endpoint radius so that a continuous section remains.",
                "raster.png_read":"Use a still, non-interlaced PNG of up to 22 KiB and 4 megapixels.",
                "insights.csv_report":"Use unique headers, at most 24 columns, 500 rows and 4,000 cells. Try a smaller extract.",
                "table.sheet_records":"Choose a smaller sheet with unique, nonempty text headers.",
            }
            if route in hints and receipt["status"]!="DEPENDENCY_FAILED":
                out["recovery"].append(hints[route])
                continue
            if binding.kind == "public_read" and receipt.get("attempted"):
                out["recovery"].append(f"{ident} was dispatched. Do not retry automatically. Review its receipt before a new request.")
            elif receipt["status"] == "DEPENDENCY_FAILED":
                out["recovery"].append(f"{ident} needs a successful upstream result.")
            else:
                out["recovery"].append(f"Inspect {ident} input shape, size and validation before another request.")
            continue
        if (receipt.get("route") != route or receipt.get("mode") != "execute"
                or receipt.get("attempted") is not True or receipt.get("route_kind") != binding.kind
                or "result" not in receipt or receipt.get("result_sha256") != digest(receipt["result"])):
            row["result_omitted"] = "receipt_mismatch"
            out["contradictions"].append(f"{ident} receipt identity or result hash failed verification.")
            continue
        if any(r["$ref"] not in by_id for r in references(steps[ident]["arguments"])):
            row["result_omitted"] = "unverified_dependency"
            out["contradictions"].append(f"{ident} relies on unverified evidence.")
            continue
        expected = expected_arguments(steps[ident]["arguments"], by_id)
        if receipt.get("input_sha256") != digest(binding.validate(expected)):
            row["result_omitted"] = "input_mismatch"
            out["contradictions"].append(f"{ident} receipt belongs to a different input.")
            continue
        row["hash_verified"] = True
        result = receipt["result"]
        try:
            if route != "research.query_plan":
                inspect_data(result)
        except Refused:
            row["result_omitted"] = "content_policy"
            out["recovery"].append(f"{ident} contained sensitive or unsupported content and was withheld.")
            continue
        by_id[ident] = result
        source = binding.source
        if not isinstance(source, str) or SECRET.search(source):
            source = "reviewed binding"
        out["evidence"].append({"step": ident, "grade": receipt["evidence_grade"], "source": source[:160]})
        size = len(canonical(result))
        if route in ("track.gpx_read","agenda.ics_read","cashbook.read","timeline.read","manuscript.read","caption.srt_read") and len(steps)>1:
            row["result_omitted"]="source_file"
        elif size <= min(4096, budget):
            row["result"] = result
            budget -= size
        else:
            row["result_omitted"] = "size"
    return by_id


def display(value, limit=200):
    """Render external metadata as a single line of inert Markdown text."""
    line = " ".join(str(value).split())[:limit]
    line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\\[\]*_`])", r"\\\1", line)


def literature(result, supplied):
    works = result["works"]
    sources = sum(w["observation_count"] for w in works)
    origin = "Caller-supplied metadata" if supplied else "Public metadata observed during this run"
    lines = ["## Research evidence", f"{origin} covers {len(works)} work(s) from {sources} observation(s). "
             "Only exact DOIs are merged. Metadata alone cannot verify the study conclusions."]
    for index, work in enumerate(works[:8], 1):
        lines.append(f'### {index}. {display(work["doi"] or "No DOI")}')
        for observed in work["observations"][:3]:
            citation = ", ".join(display(observed[k]) for k in ("title", "journal", "year") if observed[k])
            source = display(observed["source_url"], 320)
            lines.append(f'- {citation or "Untitled record"} ({display(observed["provider"])}). Source {source}')
        if work["conflicts"]:
            lines.append("Review inconsistent " + ", ".join(work["conflicts"]) + " before citation.")
    if len(works) > 8 or any(w["observation_count"] > 3 for w in works):
        lines.append("Only the first eight works and the first three observations per work are displayed.")
    return "\n\n".join(lines)


def render_app(plan, results):
    """Render only the rows consumed by the verified schema step."""
    step = next(s for s in plan.steps if s["route"] == "data.schema_infer")
    schema = results[step["id"]]
    rows = step["arguments"]["rows"]
    if isinstance(rows, dict):
        rows = pointer(results[rows["$ref"]], rows["path"])
    columns = ["Done", "Task"] if plan.app["tracker"] else list(dict.fromkeys(k for row in rows for k in row))
    require(columns and len(rows) == schema["row_count"])
    if rows:
        require(set(columns) == {c["name"] for c in schema["columns"]})
    model = canonical(dict(plan.app, rows=rows, columns=columns)).decode().replace("<", "\\u003c")
    template = Path(__file__).with_name("task_app.html").read_text(encoding="utf8")
    require(template.count("__POCKET_MODEL__") == 1)
    html = template.replace("__POCKET_MODEL__", model)
    plan.out["artifact"].update(html=html, html_sha256=hashlib.sha256(html.encode()).hexdigest())


def compare_sources(plan, results):
    """Compare every occurrence without choosing a winner or assuming independent sources."""
    excerpts, values, truncated = [], set(), False
    for ident, name in plan.sources.items():
        matches = 0
        for line_number, line in enumerate(results.get(ident, {}).get("lines", []), 1):
            key, _, value = line.partition(":")
            if key.strip().lower() != plan.field.lower() or not value.strip():
                continue
            matches += 1
            value = value.strip()
            values.add(value)
            truncated |= len(excerpts) >= 24 or len(value) > 256
            if len(excerpts) < 24:
                excerpts.append(f"- {display(value, 256)} ({display(name)}, line {line_number}, {ident})")
        if not matches:
            plan.out["recovery"].append(f"Missing labelled value in {ident}. Check the label and supplied extract.")
    if truncated:
        plan.out["recovery"].append("Narrow the excerpts for a complete citation list.")
    if len(values) > 1:
        plan.out["contradictions"].append("Supplied sources contain conflicting values for this field.")
        plan.out["recovery"].append("Check source dates and authority before choosing between the reported values.")
    caveat = "Exact labelled values from supplied excerpts. Source authenticity and independence are unverified."
    return "## " + display(plan.field) + "\n\n" + caveat + "\n\n" + ("\n".join(excerpts) or "No labelled values found.")


def render(plan, results):
    out, artifact = plan.out, plan.out["artifact"]
    chunks = []
    table = []
    if plan.sources:
        chunks.append(compare_sources(plan, results))
    if plan.app and not out["contradictions"] and not out["recovery"]:
        try:
            render_app(plan, results)
            table.append("Save the HTML as index.html and open it offline. Task tracker edits can be saved in this browser after you opt in; Export all JSON keeps a portable copy.")
        except (OSError, ValueError, KeyError, StopIteration):
            out["recovery"].append("Check the bundled app template and supply a nonempty table with named columns.")
    # Deliver only a hash-checked artifact from the terminal verified extension.
    if plan.steps and not out["contradictions"] and not out["recovery"]:
        last=plan.steps[-1]
        result=results.get(last["id"])
        from lab_core import TOOLS
        if last["route"] in TOOLS and isinstance(result,dict) and "file" in result:
            raw=base64.b64decode(result["file"]["base64"], validate=True)
            if len(raw)!=result["bytes"] or hashlib.sha256(raw).hexdigest()!=result["sha256"]:
                out["recovery"].append("Generated file failed its size or digest check.")
            else:
                artifact["file"]={k:result[k] for k in ("file","sha256","bytes")}
                table.append("Verified file "+display(result["file"]["name"])+" ("+str(len(raw))+" bytes).")
    document_text = plan.document
    for step in plan.steps:
        ident, route = step["id"], step["route"]
        if ident not in results or ident in plan.sources:
            continue
        result = results[ident]
        if route == "text.replace":
            document_text = result["text"]
        elif route == "dev.patch_lines":
            if not out["contradictions"] and results.get("patch_verify", {}).get("matches", True) and (
                    "patch_verify" in results or not any(s["route"] == "dev.patch_verify" for s in plan.steps)):
                artifact["patched_lines"] = result["lines"]
            table.append(f'Patch {result["removed"]} lines removed, {result["inserted"]} inserted in memory. No files changed.')
        elif route == "dev.patch_verify":
            match = "matches" if result["matches"] else "differs from"
            table.append(f"The computed patch {match} the supplied expected lines. No program was run.")
        elif route == "dev.path_portability_audit":
            paths = step["arguments"]["paths"]
            if result["portable"]:
                table.append("All supplied bundle paths passed the portability checks.")
            for i in result["invalid_indices"][:8]:
                table.append(f"Invalid bundle path at index {i} — {display(paths[i])}.")
            for indices in result["case_or_duplicate_groups"][:8]:
                group = ", ".join(display(paths[i]) for i in indices[:4])
                table.append(f"Case-insensitive path collision — {group}.")
            for key in ("file_directory_conflicts", "directory_case_conflicts"):
                if result[key]:
                    table.append(f'{len(result[key])} {key.replace("_", " ")}. Inspect the receipt indices.')
        elif route == "dev.dependency_audit":
            table.append(f'{result["satisfied"]} of {result["checked"]} declared requirements are satisfied.')
            for f in result["findings"][:8]:
                table.append(f'{display(f["dependency"])} requires {display(f["constraint"])}. {f["status"]}.')
        elif route == "data.csv_render":
            if step is plan.steps[-1]:
                artifact["csv"] = result["text"]
                table.append("CSV output is included. Treat cells as untrusted text when importing.")
        elif route in {"crossref.search", "europepmc.search"} and "reconcile" not in results:
            lines = ["## Unreconciled metadata", "Cross-check unavailable. Metadata does not establish study conclusions.",
                     "Source " + display(result["source_url"], 320)]
            for record in result["records"][:8]:
                title = record.get("title")
                if isinstance(title, list):
                    title = next(iter(title), None)
                doi = record.get("DOI") or record.get("doi") or "No DOI"
                lines.append(f'- {display(title or "Untitled")} ({display(doi)})')
            chunks.append("\n\n".join(lines))
        elif route == "research.reconcile":
            chunks.append(literature(result, not list(references(step["arguments"]))))
        elif route == "research.source_agreement":
            table.append("Only caller-supplied observations at or before the cutoff were compared.")
            for work in result["works"][:8]:
                table.append(f'{display(work["identifier"])} — {work["status"].replace("_", " ")}.')
        elif route == "research.query_plan":
            table.append("Prepared provider queries for review. No literature search was dispatched.")
            for item in result["steps"][:2]:
                table.append(f'{item["route"]} — {display(item["arguments"]["query"])}')
        elif route == "text.lines":
            lines = [line for line in result["lines"] if re.search(
                r"error|fatal|exception|failed|traceback|panic|denied|timeout", line, re.I)]
            for pattern, suggestion in (
                (r"ModuleNotFoundError|Cannot find module", "Compare the missing import with the active environment and lockfile."),
                (r"TypeError|ValueError", "Compare the failing argument type and value with the function contract."),
                (r"IndexError", "The index is outside the sequence bounds. Check its length before indexing and handle empty inputs. For iteration, use the elements directly or enumerate them."),
                (r"KeyError", "Check the available mapping keys and the input schema. Validate required keys before access."),
                (r"FileNotFoundError", "Check the working directory and resolved path against the expected input location."),
                (r"ZeroDivisionError", "Check for a zero denominator and define how a missing or zero total should be handled."),
                (r"PermissionError|permission denied", "Verify the process identity and expected access to the named resource."),
                (r"SyntaxError", "Inspect the reported source line and the preceding delimiter or indentation."),
                (r"AssertionError", "Compare expected and observed values in the smallest failing test."),
                (r"timed? ?out", "Inspect the operation deadline and recent provider response times before any new request."),
            ):
                if any(re.search(pattern, line, re.I) for line in lines):
                    table.append(suggestion)
            if lines:
                chunks.append("## Diagnostic excerpts\n\n" + "\n".join("> " + display(t, 300) for t in lines[:6]))
            table.append(f'{len(result["lines"])} of {result["total"]} lines inspected. Reproduce failures in the target environment.')
        elif route == "math.summary":
            table.append("For {count} observations the mean is {mean:.6g}, median {median:.6g}, "
                         "range {minimum:.6g} to {maximum:.6g}, and population SD {population_stddev:.6g}.".format(**result))
        elif route == "math.linear_fit":
            table.append("Least squares gives slope {slope:.6g}, intercept {intercept:.6g}, "
                         "and R² {r_squared:.6g}. Association alone does not imply causation.".format(**result))
        elif route == "stats.outliers":
            table.append(f'Tukey fences flagged {len(result["indices"])} observations at indices {result["indices"][:10]}.')
        elif route == "data.schema_infer":
            table.append(f'{result["row_count"]} rows and {len(result["columns"])} observed columns.')
            for col in result["columns"][:8]:
                table.append(f'{display(col["name"])} has {col["missing"]} absent and {col["nulls"]} null values.')
        elif route == "data.aggregate":
            for group in result["groups"][:10]:
                unit = "row" if group["count"] == 1 else "rows"
                table.append(f'{display(group["key"])} has {group["count"]} {unit}, total {group["sum"]:.6g}, mean {group["mean"]:.6g}.')
        elif route == "graph.critical_path":
            path = str(result["path"][:32])
            if plan.stages and "toposort" in results:
                path = " → ".join(display(plan.stages[i]) for i in result["path"])
                artifact["schedule"] = {name:{"start": result["start"][i], "finish": result["finish"][i]}
                                        for i,name in enumerate(plan.stages)}
            table.append(f'Critical path {path} takes {result["duration"]:.6g} time units under unlimited parallel capacity.')
        elif route == "graph.toposort":
            table.append("Dependency order " + " → ".join(display(x, 50) for x in result["order"][:32]))
        elif route not in {"text.metrics", "math.sha256", "data.csv_parse", "dev.unified_hunk_parse",
                           "data.columnarize", "crossref.search", "europepmc.search", "crossref.work"}:
            if isinstance(result, dict):
                scalars = [f"{display(k)} = {display(v)}" for k, v in result.items()
                           if type(v) in (int, float, bool, str) and len(str(v)) <= 100]
                if scalars:
                    table.append(f'{ident} — {", ".join(scalars[:5])}.')
    if isinstance(document_text, str) and "sha256" in results:
        chunks.insert(0, document_text)
    if table:
        chunks.append("## Findings\n\n" + "\n".join("- " + item for item in table))
    if chunks and out["contradictions"]:
        chunks.append("## Open issues\n\n" + "\n".join("- " + c for c in out["contradictions"][:8]))
    if chunks:
        draft = "\n\n".join(chunks)
        if len(draft.encode()) > 16000:
            draft = draft.encode()[:15500].decode("utf-8", errors="ignore") + "\n\n[Excerpt ends here]"
            out["recovery"].append("Draft truncated. Split the input into smaller sections for complete output.")
        artifact.update(state="DRAFT", draft=draft, sha256=hashlib.sha256(draft.encode()).hexdigest())


def bounded(out):
    """Preserve operation IDs, outcomes and hashes before previews."""
    if len(canonical(out)) <= MAX_RESPONSE:
        return out
    for receipt in out["receipts"]:
        if "result" in receipt:
            receipt.pop("result")
            receipt["result_omitted"] = "size"
    if len(canonical(out)) <= MAX_RESPONSE:
        return out
    artifact = out["artifact"]
    for key in ("file", "patched_lines", "csv", "schedule", "html", "draft"):
        if key in artifact:
            artifact.pop(key)
            if key == "file":
                out["recovery"].append("For a larger file use the reviewed final route and resolved input directly.")
            if key == "html":
                artifact.pop("html_sha256", None)
            if key == "draft":
                artifact.pop("sha256", None)
                artifact["state"] = "GUIDANCE"
            out["status"] = "TASK_PARTIAL"
            out["next_action"] = "Output exceeded the task budget. Review receipts before requesting a smaller artifact."
            out["recovery"].append(f"{key} omitted due to size.")
        if len(canonical(out)) <= MAX_RESPONSE:
            return out
    out["steps"] = [{k: s[k] for k in ("id", "route", "kind", "depends_on")} for s in out["steps"]]
    out["contradictions"] = out["contradictions"][:16]
    out["skill_references"] = []
    return out


def run_task(executor, request: dict, mode: str = "plan", *, capture_flow=None, local_delivery=False) -> dict:
    """Plan by default. Execution requires explicit mode and authorization."""
    out = {"status": "REFUSED", "mode": mode if mode in ("plan", "execute") else None,
           "attempted": False, "domains": [], "steps": [], "skills": [], "skill_references": [],
           "missing_inputs": [], "permission_gates": [], "receipts": [], "evidence": [], "checks": [],
           "contradictions": [], "findings": [], "host_actions": [], "recovery": [], "next_action": "Check the task shape and remove sensitive input.",
           "artifact": {"state": "GUIDANCE", "format": "markdown", "sections": []}}
    dispatched = False
    try:
        request = validate(request, mode)
        inputs = request.get("inputs", {})
        plan = Plan(executor, request, out)
        plan.local_delivery = local_delivery
        compose(plan, inputs)
        if out["status"] in ("OUT_OF_SCOPE", "REFERENCE_ONLY"):
            return out
        if (local_delivery and not plan.app and
                [step["route"] for step in plan.steps]==["data.csv_parse","data.schema_infer"]
                and not re.search(r"\b(?:inspect|infer|parse|describe|check|profile|schema|analyse|analyze|preview|validate|examine|explore|characteri[sz]e|structure)\b",plan.goal)):
            plan.missing("a specific result such as an Excel file, a dashboard or a schema")

        out["skills"] = select_skills(plan.goal, out["domains"], request.get("skills", []), "HOST_DECLARED")
        inventory = getattr(executor, "skill_inventory", [])
        out["skill_references"] = select_skills(plan.goal, out["domains"], inventory, "REFERENCE_ONLY")
        out["artifact"]["sections"] = [HEADINGS[d] for d in out["domains"]]
        host_actions(plan)
        ready = preflight(plan, request)
        if local_delivery and "bundle" in out and out.get("workflow_sha256"):
            from local_packs import review_id
            out["review_sha256"] = review_id(out)
        if not ready:
            return bounded(out)
        if local_delivery:
            if any(s["kind"]!="local_compute" for s in out["steps"]):
                out.update(status="TASK_BLOCKED",next_action="Choose a local tool. External requests cannot run here.")
                return bounded(out)
            pin = out.get("review_sha256", out["workflow_sha256"])
            if request.get("reviewed_workflow_sha256",pin)!=pin:
                out.update(status="TASK_BLOCKED",next_action="The plan changed. Review the new steps before running.")
                out["permission_gates"].append("reviewed_workflow_sha256")
                return bounded(out)
        dispatched = True
        flow = run_workflow(executor, plan.steps, "execute")
        out["attempted"] = flow.get("attempted", True)
        out["request_id"] = flow["request_id"]
        out["workflow_status"] = flow["status"]
        # Pass only the original native receipt to the operator's existing
        # ledger. Its schema and redaction policy remain authoritative.
        if capture_flow is not None:
            capture_flow(flow)
        by_id = receipts(plan, flow)
        check_results(plan, by_id, inputs.get("checks", []))
        render(plan, by_id)
        out["recovery"].extend(out["host_actions"])
        if out["recovery"] or flow["status"] != "WORKFLOW_EXECUTED":
            out["status"] = "TASK_PARTIAL"
            out["next_action"] = next(iter(out["recovery"]), "Review the workflow receipt. Do not retry automatically.")
        else:
            out["status"] = "TASK_EXECUTED"
            out["next_action"] = ("Review patched lines and run tests in the authorized coding host."
                                  if "patched_lines" in out["artifact"] else
                                  "Review the evidence before using the result.")
        if local_delivery and out["status"]=="TASK_EXECUTED":
            from local_delivery import deliver
            deliver(plan,by_id)
            return out
        return bounded(out)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError):
        # A post-dispatch exception must never appear to be a safe-to-retry refusal.
        if dispatched:
            if local_delivery:
                for field in ("file","value","value_sha256"):
                    out["artifact"].pop(field,None)
            out.update(status="TASK_PARTIAL", attempted=True, next_action="Inspect the dispatch record. Do not retry automatically.")
            out["recovery"].append("Task output could not be verified after dispatch.")
        else:
            out.update(status="REFUSED", attempted=False)
        return bounded(out)
