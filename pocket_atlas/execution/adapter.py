#!/usr/bin/env python3
"""Name-addressed, deny-by-default adapter for the pinned Pocket v0.20 runtime."""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sys
import tempfile
import threading
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

if sys.version_info < (3, 10):
    raise SystemExit("Pocket Atlas portable execution requires Python 3.10 or newer.")

OUTER_SHA256 = "caf872707813a3680e9f1d67148b6b1d3440fcba2162bf1b4e72e323b68f874e"
INNER_SHA256 = "0a0166b096839fa7ad4c209b9cc2964eb191619b208125201823f2aa490bd7d9"
ORIGINAL_OUTER_SHA256 = "c45fd8688268dc75a0f7cfd8c001f680bab08a8cdec3ae9ffe3afb2cf74d7dcd"
ORIGINAL_INNER_SHA256 = "27d466f6db8cdfca86c45e07534020ae4c0d0bccbed9e76e4e33c44cdff4abfe"
BASE_COMMIT = "8d064d5afcaebd62bd6d395255eb833e6377b2ba"
MAX_INPUT_BYTES = 32768
STATUS = ("verified_browser", "verified_portable", "authorized_connected", "setup_required", "unavailable")
PUBLIC_READ_GRANTS = frozenset(("github.repository", "github.commit", "github.pull_request",
                                "huggingface.model", "huggingface.dataset"))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def safe_extract(zf: zipfile.ZipFile, target: Path):
    """Extract regular files only, rejecting traversal, links, duplicates and bombs."""
    names = set()
    total = 0
    for info in zf.infolist():
        p = PurePosixPath(info.filename)
        mode = info.external_attr >> 16
        if p.is_absolute() or ".." in p.parts or "" in p.parts or info.filename in names:
            raise ValueError("unsafe or duplicate source archive member")
        if mode and (mode & 0o170000) not in (0, 0o100000, 0o040000):
            raise ValueError("source archive links and special files are refused")
        if info.file_size > 20_000_000:
            raise ValueError("source archive member exceeds size bound")
        names.add(info.filename)
        total += info.file_size
        if total > 40_000_000:
            raise ValueError("source archive exceeds extraction bound")
    zf.extractall(target)


class PocketAdapter:
    """Invoke supported route names directly; local-only unless a future grant is explicit."""
    def __init__(self, source_root: str | Path | None = None, bundle: str | Path | None = None,
                 authorized_public_routes=()):
        self._tmp = tempfile.TemporaryDirectory(prefix="pocket-atlas-runtime-")
        base = Path(self._tmp.name)
        if source_root is not None:
            source = Path(source_root).resolve()
            bridge = source / "execution-bridge"
        else:
            bundle = Path(bundle) if bundle else Path(__file__).parent / "vendor" / "source-v0.20.0.zip"
            if not bundle.is_file() or sha(bundle.read_bytes()) != OUTER_SHA256:
                raise ValueError("pinned full source archive is missing or its SHA-256 differs")
            with zipfile.ZipFile(bundle) as outer:
                inner_bytes = outer.read("SOURCE_FULL.zip")
            if sha(inner_bytes) != INNER_SHA256:
                raise ValueError("pinned source payload SHA-256 differs")
            inner_path = base / "SOURCE_FULL.zip"
            inner_path.write_bytes(inner_bytes)
            with zipfile.ZipFile(inner_path) as inner:
                safe_extract(inner, base / "source")
            source = base / "source" / "source"
            bridge = source / "execution-bridge"
        if not bridge.is_dir():
            raise ValueError("portable execution bridge is missing")
        self.source_root = source
        self._bridge = bridge
        sys.path.insert(0, str(bridge))
        self.executor = importlib.import_module("pocket_executor").Executor()
        catalog = importlib.import_module("offline_catalog").Catalog(source / "remote-registry.json.gz")
        self.executor.routes.update(catalog.routes())
        self.routes = self.executor.routes
        self._receipts = []
        self._verified = {}
        self._heads = {}
        self._lock = threading.Lock()
        if len(self.routes) != 549:
            raise ValueError(f"pinned route count mismatch: expected 549, found {len(self.routes)}")
        self.route_kinds = {name: route.kind for name, route in self.routes.items()}
        self.authorized_public_routes = frozenset(authorized_public_routes)
        if any(name not in self.routes or self.routes[name].kind != "public_read" for name in self.authorized_public_routes):
            raise ValueError("public grants must name bound public-read routes")

    def list_routes(self, query: str = ""):
        q = str(query).casefold()
        return [{"name": name, "description": route.description, "kind": route.kind,
                 "status": self._verified.get(name, "setup_required")}
                for name, route in sorted(self.routes.items())
                if q in (name + " " + route.description).casefold()]

    def invoke_by_name(self, name: str, arguments: dict, *, persist_to: str | Path | None = None):
        """Execute only an exact bound name and only locally reviewed local_compute routes."""
        request_id = str(uuid.uuid4())
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_.-]{2,80}", name):
            return {"request_id": request_id, "status": "REFUSED", "attempted": False,
                    "detail": "Use a valid exact route name."}
        route = self.routes.get(name)
        if route is None:
            return {"request_id": request_id, "route": name, "status": "UNAVAILABLE",
                    "attempted": False, "detail": "No bound execution adapter for this name."}
        if route.kind == "public_read" and name not in self.authorized_public_routes:
            return {"request_id": request_id, "route": name, "status": "SETUP_REQUIRED",
                    "attempted": False, "detail": "This public route needs an explicit no-key read grant."}
        if route.kind not in ("local_compute", "public_read"):
            return {"request_id": request_id, "route": name, "status": "UNAVAILABLE",
                    "attempted": False, "detail": "This route kind has no reviewed adapter."}
        try:
            raw = canonical(arguments)
            if len(raw) > MAX_INPUT_BYTES:
                raise ValueError("input exceeds 32 KiB")
        except (TypeError, ValueError):
            return {"request_id": request_id, "route": name, "status": "REFUSED",
                    "attempted": False, "detail": "Arguments must be bounded finite JSON."}
        receipt = self.executor.run(name, arguments, "execute")
        if receipt.get("status") != "EXECUTED" or receipt.get("evidence_grade") not in ("local_compute", "observed_public_read"):
            failed = {"request_id": request_id, "route": name, "status": receipt.get("status", "FAILED"),
                      "attempted": bool(receipt.get("attempted")), "detail": receipt.get("detail", "execution failed"),
                      "input_sha256": receipt.get("input_sha256"), "runtime_source_sha256": INNER_SHA256,
                      "source_archive_sha256": OUTER_SHA256}
            if persist_to is not None:
                self.persist(failed, None, Path(persist_to))
            return failed
        result = receipt["result"]
        evidence_grade = receipt["evidence_grade"]
        execution_status = "verified_portable" if evidence_grade == "local_compute" else "authorized_connected"
        public_receipt = {
            "request_id": request_id, "route": name, "status": "EXECUTED",
            "execution_status": execution_status, "evidence_grade": evidence_grade,
            "source_commit": BASE_COMMIT, "source_archive_sha256": OUTER_SHA256,
            "runtime_payload_sha256": INNER_SHA256, "input_sha256": receipt["input_sha256"],
            "result_sha256": sha(canonical(result)), "started_at": receipt["started_at"],
            "finished_at": receipt["finished_at"], "duration_ms": receipt["duration_ms"],
            "production_write_authorized": False, "paid_call_authorized": False,
            "trading_authorized": False,
        }
        if persist_to is not None:
            self.persist(public_receipt, result, Path(persist_to))
        self._verified[name] = execution_status
        return {**public_receipt, "result": result}

    def persist(self, receipt: dict, result: dict, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        directory = directory.resolve()
        result_file = None
        if result is not None:
            result_dir = directory / "results"
            result_dir.mkdir(parents=True, exist_ok=True)
            result_file = result_dir / f"{receipt['request_id']}.json"
            result_file.write_bytes(canonical(result) + b"\n")
        with self._lock:
            ledger = directory / "receipts.jsonl"
            key = str(directory)
            head = self._heads.get(key)
            if head is None:
                head = "0" * 64
                if ledger.exists():
                    with ledger.open(encoding="utf-8") as stream:
                        for line_number, line in enumerate(stream, start=1):
                            try:
                                previous = json.loads(line)
                                declared = previous.pop("receipt_sha256")
                                if previous.get("previous_receipt_sha256") != head or declared != sha(canonical(previous)):
                                    raise ValueError("receipt chain or digest differs")
                                head = declared
                            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                                raise ValueError(f"existing receipt ledger line {line_number} is invalid") from exc
                self._heads[key] = head
            chain = {**receipt, "previous_receipt_sha256": head}
            if result_file is not None:
                chain["result_file"] = f"results/{result_file.name}"
            chain["receipt_sha256"] = sha(canonical(chain))
            self._heads[key] = chain["receipt_sha256"]
            with ledger.open("ab") as f:
                f.write(canonical(chain) + b"\n")


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", nargs="?", help="Exact bound route name, for example math.summary")
    p.add_argument("--args", default="{}", help="JSON object arguments")
    p.add_argument("--list", action="store_true", help="List routes or filter by name")
    p.add_argument("--query", default="")
    p.add_argument("--persist", help="Directory for durable receipt and result output")
    a = p.parse_args()
    runtime = PocketAdapter()
    if a.list:
        print(json.dumps(runtime.list_routes(a.query), indent=2))
    elif a.name:
        result = runtime.invoke_by_name(a.name, json.loads(a.args), persist_to=a.persist)
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        p.error("provide a route name or --list")


if __name__ == "__main__":
    main()
