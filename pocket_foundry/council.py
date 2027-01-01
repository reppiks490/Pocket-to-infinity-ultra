"""Optional on-device model planners. Model responses have no execution authority."""
from http.client import HTTPConnection
from contextlib import closing
import json
import re

from .store import encode, ensure
from .catalog import workflows

MAX_BYTES = 512_000


def local_request(path, body=None):
    """Use a fixed loopback origin without a proxy, redirects or model downloads."""
    with closing(HTTPConnection("127.0.0.1", 11434, timeout=90)) as client:
        client.request("POST" if body else "GET", path, body=encode(body) if body else None,
                       headers={"Content-Type": "application/json"})
        res = client.getresponse()
        raw = res.read(MAX_BYTES + 1)
        ensure(res.status == 200 and len(raw) <= MAX_BYTES, "Local model service did not return a bounded result.")
        return json.loads(raw)


def models():
    tags = local_request("/api/tags")["models"]
    return [t["name"] for t in tags if type(t.get("name")) is str and t.get("size", 0) > 0
            and re.fullmatch(r"[\w./:-]{1,100}", t["name"]) and "cloud" not in t["name"].lower()
            and not t.get("remote_host") and not t.get("remote_model")]


def council(engine, request):
    """Propose alternative paths, ask an independent critic, and validate its selection."""
    model, goal = request["model"], request["goal"]
    ensure(isinstance(goal, str) and 1 <= len(goal.strip()) <= 1800, "Describe a goal in up to 1,800 characters.")
    ensure(model in models(), "Choose an installed local model. Pocket never downloads a model automatically.")
    details = local_request("/api/show", {"model": model})
    ensure(not details.get("remote_model") and not details.get("remote_host"), "A local model is required.")
    candidates = [t for t in engine.catalog.listings(engine.store) if t["kind"] == "native"]
    # A small local model can echo unrelated entries from a long schema. Retrieve
    # relevant operations first. Never include saved tools or user data in prompts.
    words = set(re.findall("[a-z0-9]+", goal.lower()))
    ranked = [t for t in engine.catalog.match(goal, engine.store) if t["kind"] == "native"]
    direct = [t for t in ranked if words.intersection(t["id"].split("."))]
    shortlist = direct or ranked[:5] or candidates
    options = {t["id"]: t["description"] for t in shortlist}
    sales_check = ("sales.dashboard" in options and
                   bool(words & {"reconcile", "reconciled", "verify", "check", "validate", "audit", "compare"}))
    if sales_check:
        options["verify.equal"] = "Check the dashboard total against an independently supplied value."
    allowed = list(options)
    schema = {"type": "object", "properties": {
        "tools": {"type": "array", "items": {"type": "string", "enum": allowed}, "minItems": 1, "maxItems": 4},
        "reason": {"type": "string", "maxLength": 800}}, "required": ["tools", "reason"]}

    def ask(role, context, shape):
        body = {"model": model, "stream": False, "format": shape, "think": False,
                "system": role + " Return JSON. Use only the listed options. No commands or external actions.",
                "prompt": encode(context), "options": {"temperature": 0, "num_predict": 480, "num_ctx": 4096}}
        reply = local_request("/api/generate", body)
        result = json.loads(reply["response"])
        ensure(type(result) is dict and isinstance(result.get("reason"), str) and len(result["reason"]) <= 800,
               "The local model omitted its decision summary.")
        return result

    choices = []
    for role in ["Select the smallest useful set of tools.", "Prioritize evidence, verification and edge cases."]:
        answer = ask(role, {"goal": goal, "catalog": options}, schema)
        ids = answer["tools"]
        ensure(type(ids) is list and 1 <= len(ids) <= 4 and all(name in allowed for name in ids),
               "The model proposed an unsupported operation.")
        ordered = list(dict.fromkeys(ids))
        if sales_check:
            extras = [name for name in ordered if name not in ("sales.dashboard", "verify.equal")]
            ordered = ["sales.dashboard", *extras[:2], "verify.equal"]
        choices.append({"tools": ordered, "reason": answer["reason"]})
    verdict = ask("Act as an independent reviewer. Choose the proposal that best covers the goal.",
                  {"goal": goal, "proposals": choices},
                  {"type": "object", "properties": {"choice": {"type": "integer", "enum": [0, 1]},
                                                   "reason": schema["properties"]["reason"]},
                   "required": ["choice", "reason"]})
    index = verdict["choice"]
    ensure(type(index) is int and index in (0, 1), "The reviewer returned an invalid selection.")
    names = choices[index]["tools"]
    proposed = {"inputs": {}, "steps": []}
    if sales_check:
        proposed = next(w["request"] for w in workflows() if w["id"] == "sales")
        check = proposed["steps"].pop()
        names = names[1:-1]
    for i, name in enumerate(names, 1):
        slot = f"input{i}"
        proposed["inputs"][slot] = next(t["example"] for t in candidates if t["id"] == name)
        proposed["steps"].append({"id": f"task{i}", "tool": name, "args": {"$input": slot}})
    if sales_check:
        proposed["steps"].append(check)
    engine.plan(proposed)
    return {"model": model, "proposals": choices, "choice": index, "summary": verdict["reason"],
            "request": proposed, "executed": False, "example_inputs": True}
