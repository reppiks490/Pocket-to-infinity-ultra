"""Offline deliverables made only from the checked results of a reviewed plan."""
import base64
from hashlib import sha256
import re

from lab_capsules import seal, zip_bytes
from pocket_executor import canonical, digest, Refused


def specify(plan, name, outputs):
    """Fixed output names and source steps are part of the local review identity."""
    plan.out["bundle"] = {"name": name + ".zip", "outputs": outputs}


def review_id(out):
    return digest({"workflow": out["workflow_sha256"], "bundle": out["bundle"]})


def deliver_pack(out, results):
    spec = out["bundle"]
    receipts = {r["id"]: r for r in out["receipts"]}
    if (out.get("review_sha256") != review_id(out) or
            set(results) != set(receipts) or set(results) != {s["id"] for s in out["steps"]}):
        raise Refused("Incomplete review")
    steps, files, inventory = [], {}, []
    for step in out["steps"]:
        ident = step["id"]
        r = receipts[ident]
        if (not r.get("hash_verified") or step["kind"] != "local_compute" or
                step["route"] != r["route"] or r["result_sha256"] != digest(results[ident])):
            raise Refused("Unverified result")
        steps.append({k: r[k] for k in ("id", "route", "input_sha256", "result_sha256")})
    for ident, name in spec["outputs"].items():
        result = results[ident]
        if (not re.fullmatch(r"[a-z][a-z0-9_-]{0,40}\.[a-z0-9]{2,8}", name)
                or name in files or name == "manifest.json"):
            raise Refused("Unexpected bundle member")
        if "file" in result:
            raw = base64.b64decode(result["file"]["base64"], validate=True)
            if result["bytes"] != len(raw) or sha256(raw).hexdigest() != result["sha256"]:
                raise Refused("File changed")
        else:
            if not name.endswith(".json"):
                raise Refused("Expected a data file")
            raw = canonical(result) + b"\n"
        files[name] = raw
        inventory.append({"name": name, "step": ident, "bytes": len(raw), "sha256": sha256(raw).hexdigest()})
    files["manifest.json"] = canonical({"schema": "pocket.delivery/1", "steps": steps, "files": inventory,
        "workflow_sha256": out["workflow_sha256"], "review_sha256": out["review_sha256"]}) + b"\n"
    data = zip_bytes(seal(files))
    if len(data) > 135 * 1024:
        raise Refused("Use a smaller file or run a single export")
    metrics = {}
    for key in ("stats","workload","profile","image","coverage","schedule","monthly","review"):
        if key in results:
            metrics.update({k:v for k,v in results[key].items() if isinstance(v,(int,float)) and type(v)!=bool})
    return {"bytes": len(data), "sha256": sha256(data).hexdigest(), "members": inventory, "metrics": metrics,
            "file": {"name": spec["name"], "base64": base64.b64encode(data).decode(), "mime": "application/zip"}}
