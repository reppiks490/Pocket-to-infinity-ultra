#!/usr/bin/env python3
"""Pocket ULTRA. Read-only catalog, approved smoke entrypoints and first-party offline calculations."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))  # Also works with python3 -I -B.
import activation
import offline_cli as core
import skill_audit
import readiness
from offline_cli import Refusal

DB = ROOT / "index" / "catalog.sqlite"
APP = ROOT / "app"
ACTIVATED = ROOT / "activated"


def rows(sql, args=(), *, required_tables=()):
    if not DB.is_file() or DB.resolve() != DB:
        raise Refusal("CATALOG_UNAVAILABLE", "Restore the verified body for registry records. Offline ULTRA tools remain available.", 4)
    with_db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5)
    with_db.row_factory = sqlite3.Row
    try:
        with_db.execute("PRAGMA trusted_schema=OFF")
        with_db.execute("PRAGMA query_only=ON")
        if required_tables:
            with_db.execute("BEGIN")
            kinds = dict(with_db.execute("SELECT name,type FROM pragma_table_list WHERE schema='main'"))
            if any(kinds.get(table) != "table" for table in required_tables):
                raise sqlite3.DatabaseError("Required ordinary table missing")
        return [dict(r) for r in with_db.execute(sql, args)]
    finally:
        with_db.close()


def output(value, status=0):
    print(json.dumps(value, ensure_ascii=True, allow_nan=False))
    return status


def mcp_call(tool, arguments):
    # Original vetted, restored Pocket bridge only. Never forward proxies or account environment.
    path = APP / "MCPLaunch.py"
    if not path.is_file() or path.resolve() != path:
        raise Refusal("BRIDGE_UNAVAILABLE", "Restore the reviewed Pocket MCP app for bound catalog routes.", 4)
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                    "clientInfo": {"name": "pocket-cli", "version": "2.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
    ]
    data = "".join(json.dumps(m) + "\n" for m in msgs).encode()
    if len(data) > core.LIMIT:
        raise Refusal("INPUT_LIMIT", "Bridge request too large.")
    # Use a private disposable home, including when the host has cloud config files.
    with tempfile.TemporaryDirectory(prefix=".pocket-", dir=ROOT) as home:
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home, "TMPDIR": home, "LANG": "C.UTF-8"}
        try:
            p = subprocess.run([sys.executable, "-I", "-B", str(path)], cwd=APP, env=env, input=data,
                               capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out.", 124) from None
    replies = []
    for line in p.stdout.splitlines():
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if isinstance(msg, dict) and msg.get("id") == 2 and msg.get("jsonrpc") == "2.0":
            replies.append(msg)
    if p.returncode or len(replies) != 1 or "error" in replies[0]:
        raise Refusal("BRIDGE_FAILED", "No unique successful bridge reply.", 4)
    value = replies[0].get("result")
    if not isinstance(value, dict) or value.get("isError"):
        raise Refusal("BRIDGE_REFUSED", "Bridge declined the request.")
    result = value.get("structuredContent")
    if not isinstance(result, dict):
        try:
            result = json.loads(value["content"][0]["text"])
        except (ValueError, TypeError, KeyError, IndexError):
            raise Refusal("INVALID_RESPONSE", "Bridge returned malformed content.", 4) from None
    if not isinstance(result, (dict, list)):
        raise Refusal("INVALID_RESPONSE", "Expected a JSON object or list.", 4)
    return result


def inventory():
    info = core.manifest()
    result = {"catalog_available": DB.is_file(), "bridge_present": (APP / "MCPLaunch.py").is_file(),
              "offline": {"registered": len(info["tools"]), "node_on_path": bool(core.node_runtime()),
                          "source_sha256": info["digest"], "packs": dict(Counter(t["pack"] for t in info["tools"]))},
              "total": None, "executable": None, "references": None, "registry": None}
    if DB.is_file():
        counts = {r["kind"]: r["n"] for r in rows("SELECT kind,count(*) n FROM records GROUP BY kind")}
        result.update(counts)
        result["total"] = sum(counts.values())
        result["executable"] = counts.get("local", 0) + counts.get("remote", 0)
        result["references"] = result["total"] - result["executable"]
        refs = rows("SELECT idx,name,installed_path,invoke_status,entrypoint FROM invoke_registry")
        classes = Counter(activation.category(r) for r in refs)
        valid = set()
        for rec in refs:
            if activation.category(rec) == "declared_active":
                act = activation.inspect(rec, ACTIVATED)
                if act and not act.get("broken"):
                    valid.add(act["dir"])
        result["registry"] = {"rows": len(refs), "classes": dict(classes),
                              "distinct_valid_smoke_paths": len(valid), "dispatched": 0}
    return result


def validate_discovery_query(query):
    if not isinstance(query, str) or "\x00" in query or len(query) > 4096:
        raise Refusal("INPUT_INVALID", "Discovery query must be UTF-8 text of at most 4096 bytes without NUL.")
    try:
        size = len(query.encode("utf-8"))
    except UnicodeError:
        raise Refusal("INPUT_INVALID", "Discovery query must be valid UTF-8 text.") from None
    if size > 4096:
        raise Refusal("INPUT_INVALID", "Discovery query exceeds 4096 UTF-8 bytes.")


def local_rows(query="", kind=None):
    validate_discovery_query(query)
    if kind not in (None, "local"):
        return []
    words = query.casefold().split()
    matches = []
    for t in core.manifest()["tools"]:
        if all(w in (t["id"] + " " + t["title"]).casefold() for w in words):
            matches.append({"name": t["id"], "kind": "local", "description": t["title"],
                            "origin": "ultra_offline", "permission": "local_compute"})
    return matches


def registry_search(a):
    q = "%" + a.query + "%"
    sql = """SELECT r.idx,r.kind,r.name,r.description,r.origin,r.url,r.status,
             f.class AS ref_class,f.installed_status,i.invoke_status,i.installed_path,i.blocker
             FROM records r LEFT JOIN ref_install f ON f.idx=r.idx
             LEFT JOIN invoke_registry i ON i.idx=r.idx
             WHERE (r.name LIKE ? OR r.description LIKE ? OR r.origin LIKE ?)"""
    args = [q, q, q]
    if a.kind:
        sql += " AND r.kind=?"
        args.append(a.kind)
    sql += " ORDER BY CASE WHEN r.name=? THEN 0 WHEN r.kind='local' THEN 1 WHEN r.kind='remote' THEN 2 ELSE 3 END,r.idx LIMIT ?"
    return rows(sql, [*args, a.query, a.limit])


def run_ref(a):
    """An unrecognized registry ID never gets passed to another execution mechanism."""
    if a.id.isdecimal():
        if len(a.id) > 18:
            raise Refusal("INVALID_ID", "Registry ID too long.")
        found = rows("SELECT * FROM invoke_registry WHERE idx=?", (int(a.id),))
    else:
        found = rows("SELECT * FROM invoke_registry WHERE name=? ORDER BY idx", (a.id,))
    if not found:
        col = "idx" if a.id.isdecimal() else "name"
        matches = rows("SELECT idx,kind,name FROM records WHERE " + col + "=? AND kind IN ('local','remote')", (a.id,))
        if len(matches) != 1:
            raise Refusal("NOT_FOUND", "No unique registry entry or bound route.")
        return bound(matches[0]["name"], a.arguments, a.run, matches[0]["kind"])
    rec = found[0]
    active = activation.category(rec) == "declared_active"
    act = activation.inspect(rec, ACTIVATED) if active else None
    ambiguous = len(found) > 1
    runnable = bool(not ambiguous and act and not act.get("broken"))
    out = {"record": rec, "invoke_command": f"pocket.py invoke {rec['idx']} --run",
           "exec": {"runnable": runnable, "entrypoint": act, "scope": "health_check_only"}}
    if ambiguous:
        out["name_matches"] = [{"idx": r["idx"], "invoke_status": r["invoke_status"]} for r in found]
    if not a.run:
        return output(out)
    problem, code = None, 3
    if ambiguous:
        problem, code = "Ambiguous name. Use the numeric registry ID.", 2
    elif not active:
        problem = "No activated venv permission. Check the registry blocker or host requirement."
    elif not act:
        problem = "No supported activated smoke entrypoint."
    elif act.get("broken"):
        problem, code = act["broken"], 4
    elif a.arguments is not None:
        problem = "Smoke checks do not take calculation arguments."
    if problem:
        out.update(run_refusal=activation.refuse(rec, problem), run_error=problem)
        return output(out, code)
    out["run"] = activation.smoke(act, a.timeout, a.extra)
    return output(out, out["run"]["exit_code"])


def bound(route, arguments, run, kind=None):
    if route.startswith("ultra."):
        if not run and arguments is None:
            return core.local("offline.describe", {"id": route})
        args = core.read_json(arguments) if arguments is not None else {}
        return core.local("offline.call", {"id": route, "args": args, "mode": "execute" if run else "plan"})
    if kind is None and DB.is_file():
        match = rows("SELECT kind FROM records WHERE name=? AND kind IN ('local','remote')", (route,))
        if len(match) != 1:
            raise Refusal("NOT_FOUND", "Select an exact bound route from the catalog.")
        kind = match[0]["kind"]
    # Retain the original execute interface for verified standalone app installations.
    if kind is None and not (APP / "MCPLaunch.py").is_file():
        raise Refusal("BRIDGE_UNAVAILABLE", "Restore the reviewed body for original routes.", 4)
    args = core.read_json(arguments) if arguments is not None else {}
    result = mcp_call("pocket_execute", {"route": route, "arguments": args, "mode": "execute" if run else "plan"})
    bad = isinstance(result, dict) and (result.get("error") or result.get("status") in ("REFUSED", "FAILED", "UNBOUND"))
    return output(result, 3 if bad else 0)


def parse():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for key in ("counts", "refs"):
        sub.add_parser(key)
    for key, default in (("search", 10), ("routes", 20), ("routes-list", 50)):
        parser = sub.add_parser(key)
        parser.add_argument("--limit", type=int, default=default)
        if key != "routes-list":
            parser.add_argument("query")
        if key != "routes":
            parser.add_argument("--kind")
        if key == "routes-list":
            parser.add_argument("--invocable", action="store_true")
    sub.add_parser("get").add_argument("name")
    e = sub.add_parser("execute")
    e.add_argument("route")
    e.add_argument("arguments")
    e.add_argument("--plan", action="store_true")
    iv = sub.add_parser("invoke")
    iv.add_argument("id")
    iv.add_argument("--run", action="store_true")
    iv.add_argument("--args", dest="arguments", help="JSON calculation arguments or - for stdin")
    iv.add_argument("--timeout", type=float, default=300, help="Smoke health check deadline, 0–900 seconds")
    queue = sub.add_parser("queue", help="Check the U2 report against a read-only registry snapshot")
    queue.add_argument("--body", type=Path, default=ROOT)
    core.configure(sub)
    skill_audit.configure_parser(sub)
    argv = sys.argv[1:]
    extra = []
    if argv[:1] == ["invoke"] and "--" in argv:
        n = argv.index("--")
        extra, argv = argv[n+1:], argv[:n]
    a = ap.parse_args(argv)
    a.extra = extra
    if not 1 <= getattr(a, "limit", 1) <= 500:
        raise Refusal("INVALID_LIMIT", "Use a limit of 1 to 500.")
    return a


def matched_numeric_bounds(distinct,above,matched):
    """Tight aggregate set-intersection bounds, not route addressability."""
    if not all(type(v) is int and 0<=v<2**63 for v in (distinct,above,matched)):
        return None
    if above>min(distinct,2**63-10**18) or distinct-above>10**18 or matched>distinct:
        return None
    return max(0,matched-above),min(matched,distinct-above)


def active_overlap_bounds(rows,active,matched,metadata_valid,*,inspected_paths=0):
    """Tight three-set intersection bounds from aggregate cardinalities only."""
    if not all(type(v) is int and 0<=v<2**63 for v in (rows,active,matched,metadata_valid)):
        return None
    if max(active,matched,metadata_valid)>rows:
        return None
    upper=min(active,matched,metadata_valid)
    if type(inspected_paths) is not int or not 0<=inspected_paths<=upper:
        return None
    # Every distinct inspected smoke path was supported by at least one
    # matched, active, metadata-valid row. Paths are not execution receipts.
    return max(inspected_paths,active+matched+metadata_valid-2*rows),upper


def active_blocker_partition_bounds(rows,active,matched,metadata_valid,*,inspected_paths=0):
    """Tight marginal four-cell active partition, not joint endpoint evidence.

    Reserve a coherent observed number of supporting rows, then solve exact
    three-set cardinality bounds on the remaining population. Each cell
    bound is individually attainable; their endpoints may not coexist.
    """
    if active_overlap_bounds(rows,active,matched,metadata_valid,inspected_paths=inspected_paths) is None:
        return None
    p=inspected_paths
    n,a,m,v=rows-p,active-p,matched-p,metadata_valid-p
    def cell(x,y,offset=0):
        lo,hi=active_overlap_bounds(n,a,x,y)
        return lo+offset,hi+offset
    return {"supporting":cell(m,v,p),
            "metadata_only":cell(m,n-v),
            "identity_only":cell(n-m,v),
            "both":cell(n-m,n-v)}


def joint_numeric_overlap_bounds(rows,active,matched,metadata_valid,numeric_bounds,*,inspected_paths=0):
    """Tight bounds for active ∩ metadata-valid ∩ numeric matched subset.

    The numeric subset lies within the exact matched rows; its cardinality
    may vary within the catalog-side interval. No claim of route resolution.
    """
    if active_overlap_bounds(rows,active,matched,metadata_valid,inspected_paths=inspected_paths) is None:
        return None
    if (type(numeric_bounds) is not tuple or len(numeric_bounds)!=2 or
            not all(type(x) is int for x in numeric_bounds)):
        return None
    low,high=numeric_bounds
    if not 0<=low<=high<=matched:return None
    return max(0,active+metadata_valid+low-2*rows,inspected_paths-(matched-low)),min(active,metadata_valid,high)


def main():
    a = parse()
    if hasattr(a, "handler"):
        return a.handler(a)
    if a.cmd == "queue":
        return output(readiness.audit(a.body))
    if a.cmd in ("counts", "doctor"):
        result = inventory()
        if a.cmd == "doctor" and a.summary:
            # SQLite count() returns a signed 64-bit integer; reject
            # impossible receipt counts before rendering derived claims.
            def count_ok(value):return type(value) is int and 0<=value<2**63
            offline = result.get("offline")
            offline = offline if type(offline) is dict else {}
            registered = offline.get("registered")
            count_valid = count_ok(registered)
            if "packs" in offline:
                packs = offline["packs"]
                count_valid = (count_valid and type(packs) is dict
                               and all(type(k) is str and bool(k) and count_ok(n)
                                       for k,n in packs.items())
                               and sum(packs.values()) == registered)
            count_label = f"{registered} registered" if count_valid else "unknown"
            node_flag = offline.get("node_on_path")
            node = ("Node on PATH (version not tested)" if node_flag is True else
                    "Node unavailable" if node_flag is False else "Node status unknown")
            catalog = result.get("catalog_status")
            available = result.get("catalog_available")
            # An absent status is a legacy shape; an explicit unrecognized
            # status is not evidence of a present or missing catalog.
            if "catalog_status" not in result:
                catalog = "present" if available is True else "missing" if available is False else "unknown"
            elif type(catalog) is not str or catalog not in {"ready", "invalid", "missing"}:
                catalog = "unknown"
            if ((catalog in ("ready", "present") and available is not True)
                    or (catalog in ("invalid", "missing") and available is not False)):
                catalog = "unknown"
            bridge_flag = result.get("bridge_present")
            bridge = ("present; not a connectivity test" if bridge_flag is True else
                      "missing" if bridge_flag is False else "unknown")
            print(f"Offline tools: {count_label}; {node}")
            print(f"Catalog: {catalog}" + (" (structural inventory only)" if catalog == "ready" else ""))
            total, local_remote, references = (result.get(k) for k in ("total", "executable", "references"))
            # Exact inventory emits present local/remote counts and treats
            # an absent category as zero. When both are absent, preserve
            # legacy summary receipts rather than invent missing evidence.
            category_coherent=True
            if "local" in result or "remote" in result:
                categories=[result.get(k,0) for k in ("local","remote")]
                category_coherent=(all(count_ok(n) for n in categories)
                                   and type(local_remote) is int and sum(categories)==local_remote)
            # Under the current flattened inventory contract, additional
            # non-reserved keys are explicit reference taxonomy counts.
            # An entirely omitted reference taxonomy remains legacy evidence;
            # a supplied taxonomy must reconcile to the declared denominator.
            reserved={"offline","catalog_available","catalog_status","bridge_present",
                      "total","executable","references","registry","local","remote"}
            reference_categories={k:n for k,n in result.items() if k not in reserved}
            if reference_categories:
                category_coherent=(category_coherent and type(references) is int
                    and all(type(k) is str and bool(k.strip()) and
                            not any(ord(c)<32 or 127<=ord(c)<=159 for c in k)
                            and count_ok(n) for k,n in reference_categories.items())
                    and sum(reference_categories.values())==references)
            if (catalog in ("ready", "present")
                    and all(count_ok(n) for n in (total, local_remote, references))
                    and total == local_remote + references and category_coherent):
                print(f"Declared catalog: {total} records; {local_remote} local/remote; {references} references")
            else:
                print("Declared catalog: unknown")
            registry = result.get("registry")
            registry = registry if isinstance(registry, dict) else {}
            valid_ids, distinct_ids, invalid_ids, surplus, malformed_records = (registry.get(k) for k in
                ("record_valid_id_rows", "record_distinct_valid_ids", "record_invalid_id_rows",
                 "record_duplicate_surplus_rows", "record_invalid_identity_rows"))
            base_checked = (catalog in ("ready", "present") and registry.get("record_identity_status") == "checked"
                            and all(count_ok(n) for n in
                                    (total, valid_ids, distinct_ids, invalid_ids, surplus, malformed_records))
                            and valid_ids + invalid_ids == total and distinct_ids + surplus == valid_ids
                            and bool(valid_ids)==bool(distinct_ids)
                            and malformed_records <= total)
            if base_checked:
                print(f"Record IDs: {distinct_ids} distinct valid; {invalid_ids} invalid rows; {surplus} duplicate surplus")
                print(f"Malformed record identities: {malformed_records}")
            else:
                print("Record IDs: unknown")
                print("Malformed record identities: unknown")
            above = registry.get("record_ids_above_numeric_lookup")
            digits = registry.get("numeric_lookup_max_ascii_digits")
            # Nonnegative signed SQLite IDs occupy [0, 2**63-1];
            # the decimal selector accepts only the first 10**18 IDs.
            # A partition can reconcile arithmetically yet be impossible.
            numeric_checked=(base_checked and type(digits) is int and digits == 18 and count_ok(above)
                             and 0<=above<=min(distinct_ids,2**63-10**18)
                             and distinct_ids-above<=10**18)
            if numeric_checked:
                print(f"Numeric lookup ({digits} digits): {above} distinct record IDs above limit")
            else:
                print("Numeric lookup: unknown")
            row_count, matched, missing = (registry.get(k) for k in
                ("rows", "identity_matched_rows", "identity_unmatched_or_ambiguous_rows"))
            # A positive duplicate surplus proves at least one distinct stored
            # integer ID cannot satisfy the exact unique-row match contract.
            identity_checked = (catalog in ("ready", "present") and registry.get("identity_status") == "checked"
                                and all(count_ok(n) for n in (row_count, matched, missing))
                                and row_count == matched + missing
                                and ("total" not in result or
                                     (count_ok(total) and 0<=matched<=total))
                                and ("record_identity_status" not in registry or
                                     (base_checked and matched <= min(distinct_ids - int(surplus > 0), total - malformed_records))))
            if identity_checked:
                print(f"Registry identity: {matched} matched; {missing} unmatched/ambiguous")
            else:
                print("Registry identity: unknown")
            bounds=matched_numeric_bounds(distinct_ids,above,matched) if numeric_checked and identity_checked else None
            if bounds is None:
                print("Matched IDs within numeric grammar: unknown")
            else:
                print(f"Matched IDs within numeric grammar: {bounds[0]}–{bounds[1]} (aggregate bounds only)")
            malformed = registry.get("metadata_invalid_rows")
            metadata_checked = (catalog in ("ready", "present") and count_ok(row_count)
                                and count_ok(malformed) and malformed <= row_count)
            if metadata_checked:
                print(f"Malformed invocation metadata: {malformed} rows")
            else:
                print("Malformed invocation metadata: unknown")
            paths = registry.get("distinct_valid_smoke_paths")
            # Missing legacy fields are distinct from explicitly malformed
            # evidence. When class totals are supplied, a smoke-path count
            # cannot exceed the declared-active row denominator.
            classes=registry.get("classes")
            known_classes={"policy_blocked","declared_active","host_or_public","quarantined",
                           "metadata_only","blocked_on_connect","other_or_unknown"}
            class_checked=(type(classes) is dict and count_ok(row_count)
                           and all(type(k) is str and k in known_classes and count_ok(n)
                                   for k,n in classes.items()) and sum(classes.values())==row_count)
            # Current inventory is inspection-only and emits integer zero
            # dispatches. An explicit contradictory value cannot support
            # that claim; legacy omission remains accepted.
            dispatch_consistent=("dispatched" not in registry or
                                 (type(registry["dispatched"]) is int and registry["dispatched"]==0))
            inspection_checked = (identity_checked and dispatch_consistent and type(paths) is int and 0 <= paths <= matched
                    and ("metadata_invalid_rows" not in registry or
                         (metadata_checked and paths <= row_count - malformed))
                    and ("classes" not in registry or
                         (class_checked and paths <= classes.get("declared_active",0))))
            inspected_paths=paths if inspection_checked else 0
            overlap=(active_overlap_bounds(row_count,classes.get("declared_active",0),matched,row_count-malformed,inspected_paths=inspected_paths)
                     if class_checked and identity_checked and metadata_checked else None)
            if overlap is None:
                print("Active matched metadata-valid rows: unknown")
            else:
                print(f"Active matched metadata-valid rows: {overlap[0]}–{overlap[1]} (aggregate bounds only)")
            partition=(active_blocker_partition_bounds(row_count,classes.get("declared_active",0),matched,
                                                      row_count-malformed,inspected_paths=inspected_paths)
                       if overlap is not None else None)
            if partition is None:
                print("Active blocker ranges: unknown")
            else:
                def interval(key):
                    lo,hi=partition[key];return f"{lo}–{hi}"
                print(f"Active blocker ranges: identity only {interval('identity_only')}; metadata only {interval('metadata_only')}; both {interval('both')} (individual aggregate bounds only)")
            joint=(joint_numeric_overlap_bounds(row_count,classes.get("declared_active",0),matched,
                                                 row_count-malformed,bounds,inspected_paths=inspected_paths)
                   if overlap is not None and bounds is not None else None)
            if joint is None:
                print("Active matched metadata-valid IDs within numeric grammar: unknown")
            else:
                print(f"Active matched metadata-valid IDs within numeric grammar: {joint[0]}–{joint[1]} (aggregate bounds only)")
            if inspection_checked:
                print(f"Matched smoke paths: {paths} (inspection only)")
            else:
                print("Matched smoke paths: unknown")
            print(f"Bridge: {bridge}")
            print("Registration is not a completed invocation.")
            return 0
        return output(result)
    if a.cmd == "refs":
        return output(rows("SELECT class,installed_status,count(*) n FROM ref_install GROUP BY class,installed_status"))
    if a.cmd == "get":
        name = a.name
        if (not isinstance(name, str) or not name.strip() or len(name) > 4096
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in name)):
            raise Refusal("INPUT_INVALID", "Use a nonblank exact name without controls, at most 4096 UTF-8 bytes.")
        try:
            name_size = len(name.encode("utf-8"))
        except UnicodeError:
            raise Refusal("INPUT_INVALID", "Exact name must be valid UTF-8.") from None
        if name_size > 4096:
            raise Refusal("INPUT_INVALID", "Exact name exceeds 4096 UTF-8 bytes.")
        if a.name.startswith("ultra."):
            return core.local("offline.describe", {"id": a.name})
        if a.name.isdecimal():
            if not a.name.isascii() or len(a.name) > 18:
                raise Refusal("INVALID_ID", "Use an ASCII registry ID of at most 18 digits.")
            sql, key = "SELECT * FROM records WHERE typeof(idx)='integer' AND idx=?", int(a.name)
        else:
            sql, key = "SELECT * FROM records WHERE typeof(name)='text' AND name COLLATE BINARY=? ORDER BY idx", a.name
        try:
            payload = json.dumps(rows(sql, (key,), required_tables=("records",)), ensure_ascii=True, allow_nan=False)
        except (sqlite3.Error, OSError, TypeError, ValueError):
            raise Refusal("CATALOG_QUERY_FAILED", "Catalog record could not be represented as JSON.", 4) from None
        print(payload)
        return 0
    if a.cmd == "search":
        validate_discovery_query(a.query)
        legacy = registry_search(a) if DB.is_file() else []
        found = local_rows(a.query, a.kind)
        if legacy and not a.query.casefold().startswith("ultra."):
            return output((legacy + found)[:a.limit])
        return output((found + legacy)[:a.limit])
    if a.cmd == "routes":
        validate_discovery_query(a.query)
        if a.query.startswith("ultra.") or not (APP / "MCPLaunch.py").is_file():
            return output(local_rows(a.query)[:a.limit])
        return output(mcp_call("pocket_execution_routes", {"query": a.query, "limit": a.limit}))
    if a.cmd == "routes-list":
        if not DB.is_file() or a.kind == "local":
            return output(local_rows(kind=a.kind)[:a.limit] if not a.invocable or core.node_runtime() else [])
        sql = "SELECT idx,kind,name,invoke_status,installed_path,blocker FROM invoke_registry WHERE 1=1"
        args = []
        if a.invocable:
            states = sorted(activation.ACTIVE | activation.HOST)
            sql += " AND idx NOT IN (7879,7887) AND invoke_status IN (" + ",".join("?" for _ in states) + ")"
            args.extend(states)
        if a.kind:
            sql += " AND kind=?"
            args.append(a.kind)
        return output(rows(sql + " ORDER BY idx LIMIT ?", args + [a.limit]))
    if a.cmd == "invoke":
        if not math.isfinite(a.timeout) or not 0 < a.timeout <= 900:
            raise Refusal("TIMEOUT_INVALID", "Use a finite smoke timeout above zero up to 900 seconds.")
        if a.id.startswith("ultra."):
            if a.extra:
                raise Refusal("INPUT_INVALID", "Use --args for a local calculation.")
            return bound(a.id, a.arguments, a.run)
        return run_ref(a)
    if a.cmd == "execute":
        return bound(a.route, a.arguments, not a.plan)
    return core.command(a)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Refusal as e:
        sys.exit(output({"status": "REFUSED", "error_code": e.code, "detail": str(e)}, e.status))
    except (sqlite3.Error, OSError, ValueError, OverflowError, RuntimeError):
        sys.exit(output({"status": "REFUSED", "error_code": "LOCAL_ERROR",
                         "detail": "Check the local files, registry schema and arguments."}, 4))
