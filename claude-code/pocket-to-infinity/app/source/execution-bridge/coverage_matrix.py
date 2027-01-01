"""Reconcile bundled connector references with one caller-supplied native snapshot.

The original action inventory is descriptive. A native declaration becoming visible
does not grant it, and this module never dispatches a tool. Host grants are supplied
as exact, active in-memory grant projections by a trusted caller.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from host_negotiation import HostGrant, MAX_TTL, Rejected, declaration_sha256, exact_name
from pocket_executor import Executor

ORIGINAL_ACTION_COUNT = 3484
MAX_RECORDS = 20_000
MAX_DECLARATION_BYTES = 16_000_000
HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)
IDENT = re.compile(r"[A-Za-z0-9_.-]{1,120}", re.ASCII)
HISTORICAL_DECLARATION = re.compile(r"exec tool declaration:\s*```ts\s*(.*?)```", re.S)
ACTION_FIELDS = {"name", "namespace", "toolset", "description"}
SNAPSHOT_FIELDS = {
    "schema_version", "adapter_id", "session_id", "generation", "transport",
    "connection", "inventory_scope", "declarations",
}
BINDING_FIELDS = {"tool_name", "target", "declaration_sha256", "session_id", "expires_at"}
STATUSES = ("native", "host_authorized", "unavailable", "unverified")


def _historical_fingerprint(action: dict) -> str | None:
    """Return a fingerprint only when the archived TS declaration is complete."""
    match = HISTORICAL_DECLARATION.search(action["description"])
    if not match:
        return None
    declaration = match.group(1).strip()
    try:
        return declaration_sha256(action["name"], declaration)
    except Rejected:
        # The historical export contains a small number of clipped declarations.
        # Preserve those records as unverified instead of guessing their schema.
        return None


def _validate_actions(actions: object) -> list[dict]:
    if not isinstance(actions, list) or len(actions) > MAX_RECORDS:
        raise Rejected("invalid bounded original action inventory")
    seen = set()
    result = []
    for row in actions:
        if not isinstance(row, dict) or set(row) != ACTION_FIELDS:
            raise Rejected("original action record must have exact registry fields")
        name = exact_name(row["name"])
        if name in seen:
            raise Rejected("duplicate original action name")
        seen.add(name)
        if not isinstance(row["namespace"], str) or not row["namespace"] or len(row["namespace"]) > 120:
            raise Rejected("invalid original action namespace")
        if not isinstance(row["toolset"], str) or not row["toolset"] or len(row["toolset"]) > 200:
            raise Rejected("invalid original action toolset")
        if not isinstance(row["description"], str) or len(row["description"].encode("utf-8")) > 1_000_000:
            raise Rejected("invalid original action description")
        result.append(row)
    return result


def load_original_actions(path: str | Path | None = None) -> list[dict]:
    """Read and validate the packaged original ``registry.actions`` list."""
    source = Path(path) if path is not None else Path(__file__).resolve().parent.parent / "remote-registry.json.gz"
    try:
        # Packaged data may use the documented embedded Galaxy index.
        from offline_catalog import Catalog
        catalog=Catalog(source)
        rows=catalog.groups.get("tool",[])
        if catalog.data.get("embedded_galaxy_index") is True:
            # This compact presentation index preserves identities but not the
            # complete original TypeScript declarations; never fingerprint a
            # truncated description or claim a native match from it.
            actions=_validate_actions([{"name":r["name"],"namespace":r["route_or_input"],"toolset":r["origin"],"description":""} for r in rows])
        else:
            actions=_validate_actions([{k:r[k] for k in ACTION_FIELDS} for r in rows])
    except Rejected:
        raise
    except (OSError, EOFError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError):
        raise Rejected("invalid bundled registry archive") from None
    if len(actions) != ORIGINAL_ACTION_COUNT:
        raise Rejected("bundled registry action count changed")
    return actions


def _validate_snapshot(snapshot: object) -> tuple[dict, dict[str, dict], bool]:
    if not isinstance(snapshot, dict) or set(snapshot) != SNAPSHOT_FIELDS:
        raise Rejected("invalid native snapshot envelope")
    if type(snapshot["schema_version"]) is not int or snapshot["schema_version"] != 1:
        raise Rejected("unsupported native snapshot version")
    for field in ("adapter_id", "session_id", "generation"):
        value = snapshot[field]
        if not isinstance(value, str) or not IDENT.fullmatch(value):
            raise Rejected("invalid native snapshot identity")
    if snapshot["transport"] != "native_connector":
        raise Rejected("native connector snapshot required")
    if snapshot["connection"] not in ("OWNER_CONNECTED", "DISCONNECTED", "UNKNOWN"):
        raise Rejected("invalid native connection state")
    if snapshot["inventory_scope"] not in ("partial", "complete"):
        raise Rejected("invalid native inventory scope")
    rows = snapshot["declarations"]
    if not isinstance(rows, list) or len(rows) > MAX_RECORDS:
        raise Rejected("invalid bounded native declaration inventory")
    total_bytes = 0
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"name", "declaration"}:
            raise Rejected("native declaration rows must have exact fields")
        name = exact_name(row["name"])
        if name in indexed:
            raise Rejected("duplicate live native tool name")
        declaration = row["declaration"]
        if declaration is not None and not isinstance(declaration, str):
            raise Rejected("invalid live native declaration")
        if isinstance(declaration, str):
            total_bytes += len(declaration.encode("utf-8"))
            if not declaration or len(declaration) > 256_000:
                raise Rejected("invalid live native declaration size")
            try:
                fingerprint = declaration_sha256(name, declaration)
            except Rejected:
                raise Rejected("malformed live native declaration") from None
        else:
            fingerprint = None
        indexed[name] = {"declaration": declaration, "schema_sha256": fingerprint}
        if total_bytes > MAX_DECLARATION_BYTES:
            raise Rejected("native declaration byte budget exceeded")
    current = snapshot["connection"] == "OWNER_CONNECTED"
    return snapshot, indexed, current


def _validate_bindings(bindings: object, snapshot: dict, now: int | float | None) -> list[dict]:
    if bindings is None:
        return []
    if not isinstance(bindings, list) or len(bindings) > MAX_RECORDS:
        raise Rejected("invalid bounded host binding list")
    if bindings and (type(now) not in (int, float) or not math.isfinite(now)):
        raise Rejected("finite caller clock required for active host bindings")
    seen = set()
    normalized = []
    for row in bindings:
        if not isinstance(row, dict) or set(row) != BINDING_FIELDS:
            raise Rejected("host binding record must match exact grant fields")
        name = exact_name(row["tool_name"])
        target = row["target"]
        fingerprint = row["declaration_sha256"]
        if not isinstance(fingerprint, str) or not HEX.fullmatch(fingerprint):
            raise Rejected("invalid host binding schema fingerprint")
        session = row["session_id"]
        if not isinstance(session, str) or not IDENT.fullmatch(session):
            raise Rejected("invalid host binding session")
        expires = row["expires_at"]
        if type(expires) not in (int, float) or not math.isfinite(expires):
            raise Rejected("invalid host binding expiry")
        try:
            HostGrant(name, target, fingerprint, session, expires)
        except Rejected:
            raise Rejected("host binding is not a reviewed exact grant") from None
        remaining = expires - now
        if remaining > MAX_TTL:
            raise Rejected("host binding expiry exceeds reviewed lifetime")
        key = (name, target)
        if key in seen:
            raise Rejected("duplicate host binding identity")
        seen.add(key)
        normalized.append({
            "tool_name": name,
            "target": target,
            "declaration_sha256": fingerprint,
            "session_id": session,
            "expires_at": expires,
            "active": session == snapshot["session_id"] and expires > now,
        })
    return normalized


def _route_inventory(routes: object | None) -> dict:
    if routes is None:
        routes = Executor().list()
    if not isinstance(routes, list) or len(routes) > 50_000:
        raise Rejected("invalid bounded executable route inventory")
    seen = set()
    rows = []
    counts = {"local_compute": 0, "public_read": 0}
    state_counts: dict[str, int] = {}
    origins: dict[str, dict] = {}
    for route in routes:
        if not isinstance(route, dict) or not isinstance(route.get("route"), str) or not route["route"]:
            raise Rejected("invalid executable route record")
        name = route["route"]
        if name in seen:
            raise Rejected("duplicate executable route name")
        seen.add(name)
        kind = route.get("kind")
        source = route.get("source")
        state = route.get("state")
        if not isinstance(kind, str) or kind not in counts or not isinstance(source, str) or not source or not isinstance(state, str):
            raise Rejected("invalid executable route classification")
        provider_tool = route.get("provider_tool")
        if provider_tool is not None and not isinstance(provider_tool, str):
            raise Rejected("invalid executable provider tool reference")
        counts[kind] += 1
        state_counts[state] = state_counts.get(state, 0) + 1
        origin = origins.setdefault(source, {"total": 0, "counts": {"local_compute": 0, "public_read": 0}})
        origin["total"] += 1
        origin["counts"][kind] += 1
        projected = {"route": name, "kind": kind, "source": source, "state": state}
        if provider_tool is not None:
            projected["provider_tool"] = provider_tool
        rows.append(projected)
    return {
        "total": len(rows),
        "counts": counts,
        "inventory_semantics": "registered_route_definitions_only",
        "reachability": "not_evaluated",
        "state_counts": dict(sorted(state_counts.items())),
        "per_origin": dict(sorted(origins.items())),
        "routes": sorted(rows, key=lambda row: row["route"]),
        "original_action_mapping": None,
    }


def build_coverage(
    registry_actions: list[dict],
    live_snapshot: dict,
    *,
    host_bindings: list[dict] | None = None,
    now: int | float | None = None,
    executable_routes: list[dict] | None = None,
) -> dict:
    """Build exact evidence for original connector actions and separate local routes.

    ``host_bindings`` is a trusted local projection of active ``HostGrant`` records
    with exactly their tool, target, declaration hash, session, and expiry fields.
    ``now`` must use the same clock domain as those expiries.
    """
    actions = _validate_actions(registry_actions)
    snapshot, live_by_name, connected = _validate_snapshot(live_snapshot)
    grants = _validate_bindings(host_bindings, snapshot, now)
    by_action: dict[str, list[dict]] = {}
    for grant in grants:
        by_action.setdefault(grant["tool_name"], []).append(grant)

    action_rows = []
    counts = {status: 0 for status in STATUSES}
    per_origin: dict[str, dict] = {}
    complete_current = connected and snapshot["inventory_scope"] == "complete"
    for action in actions:
        name = action["name"]
        original_fp = _historical_fingerprint(action)
        live = live_by_name.get(name)
        live_name_visible = live is not None
        live_fp = live["schema_sha256"] if live is not None else None
        native_visible = connected and live_name_visible
        schema_match = (original_fp == live_fp) if original_fp is not None and live_fp is not None else None
        binding_evidence = []
        matching_active = []
        for grant in by_action.get(name, []):
            binding_schema_match = original_fp is not None and live_fp is not None and grant["declaration_sha256"] == original_fp == live_fp
            evidence = {
                "target": grant["target"],
                "session_id": grant["session_id"],
                "expires_at": grant["expires_at"],
                "active": grant["active"] and connected,
                "declaration_sha256": grant["declaration_sha256"],
                "schema_match": binding_schema_match,
            }
            binding_evidence.append(evidence)
            if evidence["active"] and binding_schema_match:
                matching_active.append(evidence)

        if complete_current and not live_name_visible:
            status, reason = "unavailable", "absent_from_complete_connected_snapshot"
        elif not connected:
            status, reason = "unverified", "snapshot_not_connected"
        elif not live_name_visible:
            status, reason = "unverified", "absent_from_partial_snapshot"
        elif original_fp is None:
            status, reason = "unverified", "original_schema_missing_or_truncated"
        elif live_fp is None:
            status, reason = "unverified", "live_schema_missing"
        elif not schema_match:
            status, reason = "unverified", "schema_drift"
        elif matching_active:
            status, reason = "host_authorized", "active_exact_host_binding"
        else:
            status, reason = "native", "exact_native_declaration_visible_without_active_binding"

        counts[status] += 1
        origin = action["namespace"]
        bucket = per_origin.setdefault(origin, {"total": 0, "counts": {key: 0 for key in STATUSES}})
        bucket["total"] += 1
        bucket["counts"][status] += 1
        action_rows.append({
            "name": name,
            "origin": origin,
            "toolset": action["toolset"],
            "status": status,
            "native_visible": native_visible,
            "live_name_visible": live_name_visible,
            "host_authorized": status == "host_authorized",
            "executed": False,
            "original_schema_sha256": original_fp,
            "live_schema_sha256": live_fp,
            "schema_match": schema_match,
            "host_bindings": binding_evidence,
            "evidence_reason": reason,
        })

    return {
        "classification_only": True,
        "execution_verified": False,
        "host_grants_created": False,
        "original_actions": {
            "total": len(action_rows),
            "counts": counts,
            "per_origin": dict(sorted(per_origin.items())),
            "snapshot": {
                "adapter_id": snapshot["adapter_id"],
                "session_id": snapshot["session_id"],
                "generation": snapshot["generation"],
                "transport": snapshot["transport"],
                "connection": snapshot["connection"],
                "inventory_scope": snapshot["inventory_scope"],
                "complete_current_inventory": complete_current,
            },
            "actions": action_rows,
        },
        "executable_routes": _route_inventory(executable_routes),
    }
