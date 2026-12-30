"""Small data-only workflow runner: declarative routes, no shell or code evaluation."""
from __future__ import annotations
import json
import hashlib
import os
import re
import tempfile
import uuid
from pathlib import Path
from adapter import PocketAdapter, MAX_INPUT_BYTES, canonical

WORKFLOW_ID = re.compile(r"[a-z][a-z0-9_-]{0,79}")
STEP_ID = re.compile(r"[a-z][a-z0-9_-]{0,39}")
REF = re.compile(r"[a-z][a-z0-9_-]{0,39}/result(?:/(?:[^~/]|~[01])*)*")
RUN_ID = re.compile(r"[a-z][a-z0-9_-]{0,79}")
MAX_STATE_BYTES = 64 * 1024 * 1024


def resolve(value, outputs):
    if isinstance(value, dict):
        if set(value) == {"$ref"}:
            ref = value["$ref"]
            if not isinstance(ref, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*/(?:result)(?:/(?:[^~/]|~[01])*)*", ref):
                raise ValueError("invalid workflow reference")
            step, *path = ref.split("/")
            current = outputs[step]
            for part in path:
                part = part.replace("~1", "/").replace("~0", "~")
                current = current[int(part)] if isinstance(current, list) else current[part]
            return current
        return {k: resolve(v, outputs) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v, outputs) for v in value]
    return value


def _validate_references(value, prior_ids):
    """Check reference shape and direction before any workflow step is invoked."""
    if isinstance(value, dict):
        if "$ref" in value:
            if set(value) != {"$ref"} or not isinstance(value["$ref"], str) or not REF.fullmatch(value["$ref"]):
                raise ValueError("workflow references must use a single valid $ref")
            parts = value["$ref"].split("/")
            if parts[0] not in prior_ids:
                raise ValueError("workflow references must point to an earlier step")
            return
        for item in value.values():
            _validate_references(item, prior_ids)
    elif isinstance(value, list):
        for item in value:
            _validate_references(item, prior_ids)


def preflight_workflow(adapter: PocketAdapter, spec: dict):
    """Validate the full declarative plan before the first route is invoked."""
    if not isinstance(spec, dict) or set(spec) != {"id", "title", "steps"}:
        raise ValueError("workflow envelope must contain id, title and steps only")
    if not isinstance(spec["id"], str) or not WORKFLOW_ID.fullmatch(spec["id"]):
        raise ValueError("workflow id must be a short lowercase identifier")
    if not isinstance(spec["title"], str) or not spec["title"].strip() or len(spec["title"]) > 160:
        raise ValueError("workflow title must be a nonempty string of at most 160 characters")
    steps = spec["steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= 24:
        raise ValueError("workflow must contain between 1 and 24 steps")

    seen = set()
    public_reads = []
    local_steps = 0
    for step in steps:
        if not isinstance(step, dict) or set(step) != {"id", "route", "args"}:
            raise ValueError("each workflow step must contain id, route and args only")
        if not isinstance(step["id"], str) or not STEP_ID.fullmatch(step["id"]):
            raise ValueError("workflow step id must be a short lowercase identifier")
        if step["id"] in seen:
            raise ValueError("duplicate workflow step id")
        if not isinstance(step["route"], str) or step["route"] not in adapter.routes:
            raise ValueError("workflow names an unbound route")
        if not isinstance(step["args"], dict):
            raise ValueError("workflow step arguments must be an object")
        route = adapter.routes[step["route"]]
        if route.kind == "local_compute":
            local_steps += 1
        elif route.kind == "public_read" and step["route"] in adapter.authorized_public_routes:
            public_reads.append(step["route"])
        else:
            raise ValueError("workflow route is unavailable or lacks an explicit read grant")
        _validate_references(step["args"], seen)
        try:
            encoded = canonical(step["args"])
        except (TypeError, ValueError):
            raise ValueError("workflow arguments must be finite JSON values") from None
        if len(encoded) > MAX_INPUT_BYTES:
            raise ValueError("workflow step input exceeds 32 KiB")
        if not any(isinstance(x, dict) and "$ref" in x for x in _walk(step["args"])):
            try:
                route.validate(step["args"])
            except Exception as exc:
                detail = str(exc).strip()
                raise ValueError("step " + step["id"] + " input is invalid" + (": " + detail[:160] if detail else "")) from None
        seen.add(step["id"])
    return {"workflow_id": spec["id"], "title": spec["title"], "step_count": len(steps),
            "local_steps": local_steps, "authorized_public_reads": public_reads,
            "attempted": False}


def _walk(value):
    yield value
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


def _digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _write_state(path, state):
    raw = canonical(state) + b"\n"
    if len(raw) > MAX_STATE_BYTES:
        raise ValueError("workflow state exceeds 64 MiB")
    fd, temporary = tempfile.mkstemp(prefix=".workflow-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _load_state(path):
    raw = path.read_bytes()
    if len(raw) > MAX_STATE_BYTES:
        raise ValueError("workflow state exceeds 64 MiB")
    value = json.loads(raw.decode("utf-8", errors="strict"))
    if not isinstance(value, dict):
        raise ValueError("workflow state is not an object")
    return value


def _lock(lock_path):
    """Claim a run across processes, reclaiming a lock only when its PID is gone."""
    for _ in range(2):
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as stream:
                stream.write(str(os.getpid()) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            return
        except FileExistsError:
            try:
                pid = int(lock_path.read_text(encoding="ascii").strip())
                os.kill(pid, 0)
                raise RuntimeError("run is already in progress")
            except ProcessLookupError:
                try:
                    lock_path.unlink()
                except FileNotFoundError:
                    pass
            except (PermissionError, ValueError, OSError):
                raise RuntimeError("run is already in progress") from None
    raise RuntimeError("run is already in progress")


def _recoverable_prefix(adapter, spec, state, workflow_sha256):
    if state.get("workflow_sha256") != workflow_sha256 or state.get("status") != "RUNNING":
        raise ValueError("workflow state does not match the requested run")
    outputs, receipts = state.get("outputs"), state.get("receipts")
    if not isinstance(outputs, dict) or not isinstance(receipts, list) or len(receipts) > len(spec["steps"]):
        raise ValueError("workflow checkpoint is malformed")
    if len(outputs) != len(receipts):
        raise ValueError("workflow checkpoint has mismatched results and receipts")
    expected_ids = [step["id"] for step in spec["steps"][:len(receipts)]]
    if set(outputs) != set(expected_ids):
        raise ValueError("workflow checkpoint is not a completed step prefix")
    for step, receipt in zip(spec["steps"], receipts):
        if not isinstance(receipt, dict) or receipt.get("status") != "EXECUTED" or receipt.get("route") != step["route"]:
            raise ValueError("workflow checkpoint receipt does not match its step")
        row = outputs[step["id"]]
        if not isinstance(row, dict) or set(row) != {"result", "result_sha256"} or _digest(row["result"]) != row["result_sha256"]:
            raise ValueError("workflow checkpoint result digest differs")
    return outputs, receipts


def run_workflow(adapter: PocketAdapter, spec: dict, *, persist_to=None, run_id=None):
    try:
        plan = preflight_workflow(adapter, spec)
    except (TypeError, ValueError) as exc:
        return {"workflow_id": spec.get("id") if isinstance(spec, dict) else None,
                "status": "REFUSED", "attempted": False, "detail": str(exc)}
    if run_id is not None and (not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id)):
        return {"workflow_id": spec["id"], "status": "REFUSED", "attempted": False,
                "detail": "run_id must be a short lowercase identifier"}
    if run_id is not None and persist_to is None:
        return {"workflow_id": spec["id"], "status": "SETUP_REQUIRED", "attempted": False,
                "detail": "a stable run_id requires POCKET_ATLAS_STATE_DIR or an explicit persistence directory"}
    run_id = run_id or str(uuid.uuid4())
    workflow_sha256 = _digest(spec)
    state_path = lock_path = None
    outputs, receipts, start_index = {}, [], 0
    if persist_to is not None:
        state_dir = Path(persist_to) / "workflow-runs"
        state_dir.mkdir(parents=True, exist_ok=True)
        state_path = state_dir / (run_id + ".json")
        lock_path = state_dir / (run_id + ".lock")
        if state_path.exists():
            try:
                prior = _load_state(state_path)
                if prior.get("workflow_sha256") != workflow_sha256:
                    return {"workflow_id": spec["id"], "run_id": run_id, "status": "REFUSED",
                            "attempted": False, "detail": "run_id is already bound to a different workflow"}
                if prior.get("status") in ("EXECUTED", "FAILED") and isinstance(prior.get("result"), dict):
                    return {**prior["result"], "run_id": run_id, "attempted": False, "replayed": True}
                outputs, receipts = _recoverable_prefix(adapter, spec, prior, workflow_sha256)
                start_index = len(receipts)
            except (OSError, UnicodeError, ValueError, TypeError, json.JSONDecodeError):
                return {"workflow_id": spec["id"], "run_id": run_id, "status": "RECOVERY_REQUIRED",
                        "attempted": False, "detail": "workflow checkpoint failed validation; preserve it and choose a new run_id"}
        try:
            _lock(lock_path)
        except RuntimeError as exc:
            return {"workflow_id": spec["id"], "run_id": run_id, "status": "IN_PROGRESS",
                    "attempted": False, "detail": str(exc)}
        if not state_path.exists():
            try:
                _write_state(state_path, {"run_id": run_id, "workflow_id": spec["id"],
                                          "workflow_sha256": workflow_sha256, "status": "RUNNING",
                                          "outputs": {}, "receipts": []})
            except OSError:
                try:
                    lock_path.unlink()
                except FileNotFoundError:
                    pass
                return {"workflow_id": spec["id"], "run_id": run_id, "status": "FAILED",
                        "attempted": False, "detail": "could not persist the workflow checkpoint"}

    try:
      for step in spec["steps"][start_index:]:
        try:
            arguments = resolve(step["args"], outputs)
        except (KeyError, IndexError, TypeError, ValueError):
            result = {"workflow_id": spec["id"], "status": "FAILED", "failed_step": step["id"],
                      "attempted": any(row.get("attempted") for row in receipts),
                      "completed_steps": len(outputs), "detail": "A prior output reference was invalid.",
                      "receipts": receipts}
            if state_path is not None:
                _write_state(state_path, {"run_id": run_id, "workflow_id": spec["id"], "workflow_sha256": workflow_sha256,
                                          "status": "FAILED", "outputs": outputs, "receipts": receipts, "result": result})
            return {**result, "run_id": run_id}
        receipt = adapter.invoke_by_name(step["route"], arguments, persist_to=persist_to)
        receipts.append(receipt)
        if receipt.get("status") != "EXECUTED":
            result = {"workflow_id": spec["id"], "status": "FAILED", "failed_step": step["id"],
                      "failed_route": step["route"], "attempted": any(row.get("attempted") for row in receipts),
                      "completed_steps": len(outputs), "detail": receipt.get("detail", "route execution failed"),
                      "receipts": receipts}
            if state_path is not None:
                _write_state(state_path, {"run_id": run_id, "workflow_id": spec["id"], "workflow_sha256": workflow_sha256,
                                          "status": "FAILED", "outputs": outputs, "receipts": receipts, "result": result})
            return {**result, "run_id": run_id}
        result_value = receipt["result"]
        outputs[step["id"]] = {"result": result_value, "result_sha256": _digest(result_value)}
        if state_path is not None:
            _write_state(state_path, {"run_id": run_id, "workflow_id": spec["id"], "workflow_sha256": workflow_sha256,
                                      "status": "RUNNING", "outputs": outputs, "receipts": receipts})
    finally:
        if lock_path is not None:
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass
    public_outputs = {key: {"result": row["result"]} for key, row in outputs.items()}
    result = {"workflow_id": spec["id"], "title": spec["title"], "status": "EXECUTED", "attempted": start_index < len(spec["steps"]),
              "completed_steps": len(outputs), "receipts": receipts, "outputs": public_outputs,
              "resumed_from_step": start_index}
    if state_path is not None:
        _write_state(state_path, {"run_id": run_id, "workflow_id": spec["id"], "workflow_sha256": workflow_sha256,
                                  "status": "EXECUTED", "outputs": outputs, "receipts": receipts, "result": result})
    return {**result, "run_id": run_id, "replayed": False}


def load_workflow(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
