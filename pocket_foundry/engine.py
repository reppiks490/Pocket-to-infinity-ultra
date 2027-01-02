"""Bounded dataflow execution over a fixed Pocket tool registry. No user code."""
import json
import re
from time import perf_counter

from .catalog import Catalog, TOOLS, workflows, equal
from .store import Store, digest, encode, ensure, key, stamp

SLUG = re.compile(r"[a-z][a-z0-9_-]{1,47}")
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


def walk(value, resolve, depth=0):
    ensure(depth < 32, "Input nesting exceeds 32 levels.")
    if isinstance(value, list):
        return [walk(x, resolve, depth + 1) for x in value]
    if not isinstance(value, dict):
        return value
    if "$input" in value or "$ref" in value:
        ensure(len(value) == 1, "References must contain exactly one field.")
        kind, ref = next(iter(value.items()))
        ensure(isinstance(ref, str) and 0 < len(ref) < 256, "Invalid input or reference name.")
        return resolve(kind, ref)
    return {k: walk(v, resolve, depth + 1) for k, v in value.items()}


def lookup(obj, path):
    for name in path.split("."):
        if type(obj) is list and name.isdigit() and len(name) <= 6 and int(name) < len(obj):
            obj = obj[int(name)]
        elif type(obj) is dict and name in obj:
            obj = obj[name]
        else:
            raise ValueError(f"Missing output field in {path}.")
    return obj


def normalize(req):
    if "tool" in req:
        ensure("steps" not in req and "inputs" not in req, "Use a tool or a workflow, not both.")
        args = req.get("args", {})
        ensure(type(args) is dict, "Tool arguments must be an object.")
        return {"inputs": args, "steps": [{"id": "result", "tool": req["tool"],
                                           "args": {k: {"$input": k} for k in args}}]}
    ensure("steps" in req and "args" not in req, "Supply a tool with args or workflow steps with inputs.")
    return {"steps": req["steps"], "inputs": req.get("inputs", {})}


class Engine:
    def __init__(self, path, catalog=None):
        self.catalog = catalog or Catalog()
        self.store = Store(path)

    def close(self):
        self.store.db.close()

    def pin(self, tool, version=None):
        ensure(isinstance(tool, str) and len(tool) <= 120, "Invalid tool ID.")
        if tool.startswith("saved."):
            return digest(self.store.version(tool, version))
        ensure(tool in TOOLS or tool in self.catalog.gateway, "Unknown tool. Use discover to check local availability.")
        current = self.catalog.versions.get(tool, self.catalog.pins)
        ensure(version is None or current == version, "The recorded tool version changed. Review and rerun before promotion.")
        return current

    def plan(self, req):
        spec = normalize(req)
        steps, values = spec["steps"], spec["inputs"]
        ensure(type(steps) is list and 1 <= len(steps) <= 32 and type(values) is dict,
               "Provide 1 to 32 steps and an object of named inputs.")
        ordered, pending, fields = [], {}, set()
        for s in steps:
            ensure(type(s) is dict and {"id", "tool", "args"} <= set(s) <= {"id", "tool", "args", "version"}
                   and type(s["args"]) is dict and isinstance(s["id"], str) and IDENT.fullmatch(s["id"])
                   and s["id"] not in pending, "Each step needs a unique simple id, a tool and an args object.")
            deps = set()

            def inspect(kind, name):
                if kind == "$input":
                    fields.add(name)
                else:
                    deps.add(name.split(".")[0])

            walk(s["args"], inspect)
            pending[s["id"]] = dict(s, version=self.pin(s["tool"], s.get("version")), depends=sorted(deps))
        ensure(set(values) == fields, "Input names must match the workflow. Required fields: " + ", ".join(sorted(fields)))
        while pending:
            ready = [s for s in pending.values() if set(s["depends"]) <= {x["id"] for x in ordered}]
            ensure(ready, "Dependency cycle or missing step reference.")
            for s in ready:
                ordered.append(pending.pop(s["id"]))
        return {"steps": ordered, "inputs": sorted(fields), "output": steps[-1]["id"]}

    def execute(self, req, *, fresh=False, persist=True, context=None, level=0):
        start = perf_counter()
        ensure(level < 8, "Nested tool depth exceeded.")
        plan = self.plan(req)
        fields = normalize(req)["inputs"]
        if context is None:
            context = {"count": 0, "bytes": 0, "entries": [], "start": start}
        outputs, trace = {}, []
        for s in plan["steps"]:
            context["count"] += 1
            ensure(context["count"] <= 64 and perf_counter() - context["start"] < 90,
                   "Execution limit reached. Split the workflow.")
            tick = perf_counter()
            tool, version = s["tool"], s["version"]
            resolved_bytes = 0

            def resolve(kind, ref):
                nonlocal resolved_bytes
                value = fields[ref] if kind == "$input" else lookup(outputs, ref)
                resolved_bytes += len(encode(value))
                ensure(resolved_bytes <= 4_500_000, "Expanded step data is too large.")
                return value

            args = walk(s["args"], resolve)
            ensure(type(args) is dict and len(encode(args)) <= 4_500_000, "Expected bounded tool arguments.")
            fingerprint = digest([tool, version, args])
            wrapper = tool.startswith("saved.")
            out = None if fresh or wrapper else self.store.cached(fingerprint)
            hit = out is not None
            children = []
            if not hit:
                try:
                    if wrapper:
                        saved = self.store.version(tool, version)
                        nested = self.execute({"steps": saved["steps"], "inputs": args}, fresh=fresh,
                                              persist=False, context=context, level=level + 1)
                        out = dict(nested["result"])
                        files = list(out.get("attachments", []))
                        for step in nested["steps"]:
                            if step["id"] == nested["output_step"]:
                                continue
                            piece = step["output"]
                            file = piece.get("artifact") or piece.get("file")
                            if isinstance(file, dict) and "name" in file:
                                files.append(file)
                            files.extend(piece.get("attachments", []))
                        if files and not (out.get("artifact") or out.get("file")):
                            out["artifact"] = files.pop(0)
                        if files:
                            out["attachments"] = files
                        children = [{k: v for k, v in c.items() if k != "output"} for c in nested["steps"]]
                    else:
                        out = self.catalog.call(tool, args)
                except KeyError as exc:
                    raise ValueError(f"{s['id']} requires field {exc.args[0]}.") from None
                except ValueError as exc:
                    raise ValueError(f"{s['id']} ({tool}): {str(exc)[:380]}") from None
                ensure(type(out) is dict, "Expected an object result.")
                if not wrapper:
                    context["entries"].append((fingerprint, encode(out), digest(out), stamp()))
            context["bytes"] += len(encode(out))
            ensure(context["bytes"] <= 12_000_000, "Workflow output exceeds the local limit.")
            outputs[s["id"]] = out
            trace.append({"id": s["id"], "tool": tool, "version": version, "depends": s["depends"],
                          "cached": hit, "input_hash": digest(args), "output_hash": digest(out), "children": children,
                          "ms": round((perf_counter() - tick) * 1000, 3), "output": out})
        request = {k: req[k] for k in ("tool", "args", "steps", "inputs") if k in req}
        run = {"id": key(), "request": request, "created": stamp(), "steps": trace,
               "result": outputs[plan["output"]], "output_step": plan["output"],
               "ms": round((perf_counter() - start) * 1000, 3)}
        run["checksum"] = digest(run)
        if persist:
            self.store.commit_run(run, context["entries"])
        return run

    def trial(self, body):
        ensure(type(body) is dict and set(body) == {"tool", "description", "steps", "inputs", "expected"}
               and type(body["tool"]) is str and body["tool"].startswith("saved.")
               and SLUG.fullmatch(body["tool"][6:]) and type(body["description"]) is str
               and len(body["description"]) <= 400, "Malformed tool definition.")
        spec = {"steps": body["steps"], "inputs": body["inputs"]}
        self.plan(spec)
        ensure(all(s.get("version") for s in spec["steps"]), "Tool versions must be pinned.")
        result = self.execute(spec, fresh=True, persist=False)
        observed = {s["id"]: s["output_hash"] for s in result["steps"]}
        return {"passed": observed == body["expected"], "observed": observed, "expected": body["expected"],
                "ms": result["ms"]}

    def save(self, req):
        record = self.store.get(req["id"])
        name = req["name"].removeprefix("saved.")
        ensure(SLUG.fullmatch(name), "Use 2–48 lowercase letters, digits, hyphens or underscores. Begin with a letter.")
        spec = normalize(record["request"])
        pins = {s["id"]: s["version"] for s in record["steps"]}
        body = {"tool": "saved." + name, "description": req.get("description") or "Reusable Pocket workflow",
                "steps": [dict(s, version=pins[s["id"]]) for s in spec["steps"]],
                "inputs": spec["inputs"], "expected": {s["id"]: s["output_hash"] for s in record["steps"]}}
        ensure(len(encode(body)) < 1_500_000, "Tool example too large for a reusable pack.")
        ensure(self.trial(body)["passed"], "Replay differed from the original. The current version was preserved.")
        return self.store.activate(body, "save")

    def export_pack(self, tool):
        items = {}

        def visit(body):
            version = digest(body)
            if version in items:
                return
            for s in body["steps"]:
                if s["tool"].startswith("saved."):
                    visit(self.store.version(s["tool"], s["version"]))
            items[version] = body
            ensure(len(items) <= 24, "Too many packed dependencies.")

        visit(self.store.version(tool))
        pack = {"format": "pocket-tool/1", "tools": list(items.values())}
        ensure(len(encode(pack)) < 1_900_000, "This pack is too large. Split the workflow.")
        return dict(pack, checksum=digest(pack))

    def import_pack(self, pack):
        ensure(isinstance(pack, dict) and set(pack) == {"tools", "format", "checksum"}
               and pack["format"] == "pocket-tool/1" and isinstance(pack["tools"], list)
               and 1 <= len(pack["tools"]) <= 24 and pack["checksum"] == digest(
                   {"tools": pack["tools"], "format": pack["format"]}), "Invalid or altered tool pack.")
        db = self.store.db
        with db:
            for body in pack["tools"]:
                ensure(self.trial(body)["passed"], "Example replay mismatch. Import rolled back.")
                version = digest(body)
                db.execute("INSERT OR IGNORE INTO versions VALUES(?,?,?,?)",
                           (body["tool"], version, stamp(), encode(body)))
            db.execute("INSERT OR REPLACE INTO active VALUES(?,?)", (body["tool"], version))
            self.store.event("import", body["tool"], {"version": version})
        return {"tool": body["tool"], "version": version}

    def compare(self, req):
        """Compare two tools with independent user expectations, without activation."""
        cases = req["cases"]
        ensure(isinstance(cases, list) and 1 <= len(cases) <= 12, "Use 1 to 12 held-out test cases.")
        scores = []
        for label in ("baseline", "candidate"):
            tool = req[label]
            results = []
            for case in cases:
                try:
                    report = self.execute({"tool": tool, "args": case["args"]}, fresh=True, persist=False)
                    match = equal(lookup(report["result"], case["field"]), case["expected"])
                    results.append({"passed": match, "ms": report["ms"], "hash": digest(report["result"])})
                except (KeyError, TypeError, ValueError):
                    results.append({"passed": False, "ms": 0})
            scores.append({"tool": tool, "passed": sum(x["passed"] for x in results), "cases": results})
        return {"results": scores, "recommendation": "candidate" if scores[1]["passed"] == len(cases)
                and scores[1]["passed"] > scores[0]["passed"] else "retain baseline", "activated": False}

    def dispatch(self, q):
        ensure(type(q) is dict, "Use a JSON object.")
        act = q["action"]
        st = self.store
        if act in ("models", "council"):
            from .council import models, council
            return models() if act == "models" else council(self, q)
        if act == "rate":
            run = st.get(q["id"])
            ensure(q["verdict"] in ("useful", "miss"), "Rate a run useful or miss.")
            with st.db:
                st.event("rating", run["id"], {"tools": sorted({s["tool"] for s in run["steps"]}),
                                              "verdict": q["verdict"]})
            return {"rated": run["id"], "verdict": q["verdict"]}
        if act == "recall":
            query = q["query"]
            ensure(type(query) is str and 0 < len(query.strip()) <= 200, "Supply a search term.")
            rows = st.db.execute("SELECT id,created,tools FROM runs WHERE instr(lower(record),lower(?))>0 "
                                 "ORDER BY created DESC LIMIT 30", (query,))
            return {"notes": st.search(query), "runs": [dict(r, tools=json.loads(r["tools"])) for r in rows]}
        if act == "catalog":
            return {"tools": list(self.catalog.listings(st)), "workflows": workflows()}
        if act == "discover":
            return self.catalog.match(q["query"], st)
        if act == "task":
            ranked = self.catalog.match(q["goal"], st)
            ensure(ranked, "No local matches. Try a more specific goal.")
            tool = ranked[0]["id"]
            return {"suggestion": {"action": "run", "tool": tool, "args": q.get("inputs", {})},
                    "candidates": [r["id"] for r in ranked], "executed": False}
        if act == "plan":
            return self.plan(q)
        if act == "run":
            return self.execute(q, fresh=q.get("fresh") is True)
        if act == "get":
            return st.get(q["id"])
        if act == "history":
            return st.history()
        if act == "note":
            return st.note(q["title"], q["text"])
        if act == "search":
            return st.search(q["query"])
        if act == "save":
            return self.save(q)
        if act == "versions":
            return st.versions(q["tool"])
        if act == "export":
            return self.export_pack(q["tool"])
        if act == "export_text":
            return encode(self.export_pack(q["tool"]))
        if act == "import_text":
            from .cli import decode
            return self.import_pack(decode(q["text"].encode()))
        if act == "import":
            return self.import_pack(q["pack"])
        if act in ("test", "rollback"):
            body = st.version(q["tool"], q.get("version"))
            trial = self.trial(body)
            if act == "test":
                return trial
            ensure(trial["passed"], "Version failed replay. Active version is unchanged.")
            return st.activate(body, "rollback")
        if act == "compare":
            return self.compare(q)
        if act == "audit":
            return [dict(row) for row in st.db.execute("SELECT * FROM events ORDER BY created DESC LIMIT 200")]
        if act == "deliver":
            from .delivery import deliver
            return deliver(st, q)
        if act in ("preview", "approve"):
            run = st.get(q["id"])
            ensure(isinstance(q["destination"], str) and 0 < len(q["destination"]) <= 240,
                   "Specify the intended destination.")
            fingerprint = digest([run["checksum"], q["destination"], q["audience"], q["cost"]])
            if act == "approve":
                ensure(q["fingerprint"] == fingerprint, "Content, audience, destination or cost changed. Review again.")
                with st.db:
                    st.db.execute("INSERT OR IGNORE INTO approvals VALUES (?,?,?,?,?)",
                                  (fingerprint, run["id"], fingerprint, stamp(), "reviewed locally"))
                    st.event("approval", run["id"], {"fingerprint": fingerprint})
            return {"fingerprint": fingerprint, "reviewed": act == "approve", "sent": False}
        raise ValueError("Unknown Foundry action.")
