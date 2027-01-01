#!/usr/bin/env python3
"""Pocket ULTRA. Read-only catalog, approved smoke entrypoints and first-party offline calculations."""
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import sqlite3
import stat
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


def catalog_identity_valid(value):
    return int(isinstance(value, str) and bool(value.strip())
               and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value))


def route_input_valid(value):
    if not isinstance(value, str) or len(value) > 4096 or not catalog_identity_valid(value):
        return False
    try:
        return len(value.encode("utf-8")) <= 4096
    except UnicodeError:
        return False


def route_label_valid(value):
    return int(value is None or (isinstance(value, str)
               and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value)))


# Computed binding columns must never be supplied by the catalog schema.
ROUTE_RESULT_ROWS = 512
ROUTE_RESULT_BYTES = 2 * 1024 * 1024
ROUTE_SQLITE_CELL_BYTES = 4 * 1024 * 1024
ROUTE_VM_INTERVAL = 1000
ROUTE_VM_CALLBACKS = 50_000

ROUTE_RESULT_ALIASES = frozenset(("_present", "_record_count", "_identity_count",
                                  "_invoke_count", "_base_idx", "_base_kind", "_name_count"))


def rows(sql, args=(), *, required_tables=(), route_alias_guard=False):
    if not DB.is_file() or DB.resolve() != DB:
        raise Refusal("CATALOG_UNAVAILABLE", "Restore the verified body for registry records. Offline ULTRA tools remain available.", 4)
    with_db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5)
    with_db.row_factory = sqlite3.Row
    try:
        with_db.execute("PRAGMA trusted_schema=OFF")
        with_db.execute("PRAGMA query_only=ON")
        if route_alias_guard:
            with_db.execute("PRAGMA temp_store=MEMORY")
            with_db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, ROUTE_SQLITE_CELL_BYTES)
            steps = iter(range(ROUTE_VM_CALLBACKS))
            with_db.set_progress_handler(lambda: next(steps, None) is None, ROUTE_VM_INTERVAL)
        if required_tables:
            with_db.execute("BEGIN")
            kinds = dict(with_db.execute("SELECT name,type FROM pragma_table_list WHERE schema='main'"))
            if any(kinds.get(table) != "table" for table in required_tables):
                raise sqlite3.DatabaseError("Required ordinary table missing")
            if route_alias_guard:
                for table,needed in (("records",{"idx","kind","name"}),("invoke_registry",{"idx","kind","name","invoke_status","installed_path","blocker","entrypoint"})):
                    ordinary={r[1] for r in with_db.execute(f"PRAGMA main.table_xinfo({table})") if r[6]==0}
                    if not needed<=ordinary:
                        raise sqlite3.DatabaseError("Required ordinary route columns missing")
                columns = {r[1].casefold() for r in with_db.execute("PRAGMA main.table_xinfo(invoke_registry)")}
                if columns & ROUTE_RESULT_ALIASES:
                    raise sqlite3.DatabaseError("Reserved binding result alias")
        # Use the same admission policy in discovery, before applying LIMIT.
        with_db.create_function("pocket_policy_blocked", 4,
            lambda idx, name, installed_path, entrypoint: int(activation.blocked({
                "idx": idx, "name": name, "installed_path": installed_path, "entrypoint": entrypoint
            })), deterministic=True)
        with_db.create_function("pocket_identity_valid", 1, catalog_identity_valid, deterministic=True)
        with_db.create_function("pocket_route_label_valid", 1, route_label_valid, deterministic=True)
        with_db.create_function("pocket_entrypoint_admitted", 2, activation.entrypoint_admitted, deterministic=True)
        if route_alias_guard:
            result=[];size=0
            for raw in with_db.execute(sql,args):
                if len(result)>=ROUTE_RESULT_ROWS:
                    raise sqlite3.DatabaseError("Route binding row budget exceeded")
                row=dict(raw)
                size+=sum(len(v.encode("utf-8")) if isinstance(v,str) else len(v) if isinstance(v,bytes) else 32 for v in row.values())
                if size>ROUTE_RESULT_BYTES:
                    raise sqlite3.DatabaseError("Route binding byte budget exceeded")
                result.append(row)
            return result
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


def local_rows(query="", kind=None):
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


def route_metadata_valid(row):
    if any(row.get(k) is not None and not isinstance(row[k], str)
           for k in ("invoke_status", "installed_path", "entrypoint", "blocker")):
        return False
    if not all(route_label_valid(row.get(k)) for k in ("invoke_status", "installed_path")):
        return False
    if not activation.entrypoint_admitted(row.get("invoke_status"), row.get("entrypoint")):
        return False
    # Do not execute before discovering that the corresponding receipt cannot
    # represent the catalog row as finite JSON.
    try:
        json.dumps(row, allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError):
        return False
    return True


def route_rows(sql, args=()):
    try:
        return rows(sql, args, required_tables=("records", "invoke_registry"), route_alias_guard=True)
    except (sqlite3.Error, UnicodeError, OSError):
        raise Refusal("CATALOG_QUERY_FAILED", "Route catalog could not establish a binding.", 4) from None


def run_ref(a):
    """An unrecognized registry ID never gets passed to another execution mechanism."""
    if type(a.run) is not bool:
        raise Refusal("INPUT_INVALID", "Execution mode must be an explicit boolean.")
    # Bind each invocation row to one exact base record and one storage ID
    # in the same SQL snapshot; do not inspect paths from conflicting rows.
    select = """SELECT
      (SELECT count(*) FROM records r WHERE r.idx=i.idx) AS _record_count,
      (SELECT count(*) FROM records r WHERE typeof(r.idx)='integer' AND r.idx=i.idx
       AND typeof(r.kind)='text' AND typeof(r.name)='text'
       AND typeof(i.kind)='text' AND typeof(i.name)='text'
       AND r.kind COLLATE BINARY=i.kind AND r.name COLLATE BINARY=i.name) AS _identity_count,
      (SELECT count(*) FROM invoke_registry other WHERE other.idx=i.idx) AS _invoke_count,
      CASE WHEN ? THEN 0 ELSE (SELECT count(*) FROM records r
        WHERE typeof(r.name)='text' AND r.name COLLATE BINARY=i.name COLLATE BINARY) END AS _name_count, i.*
      FROM invoke_registry i WHERE """
    if not route_input_valid(a.id):
        raise Refusal("INPUT_INVALID", "Registry route must have a nonblank text identity without controls.")
    numeric = a.id.isdecimal()
    if numeric:
        if not a.id.isascii() or len(a.id) > 18:
            raise Refusal("INVALID_ID", "Use an ASCII registry ID of at most 18 digits.")
        key = int(a.id)
        found = route_rows(select + "i.idx=?", (1,key))
    else:
        key = a.id
        found = route_rows(select + "i.name COLLATE BINARY=? ORDER BY i.idx", (0,key))
    if not found:
        col = "idx" if numeric else "name COLLATE BINARY"
        matches = route_rows("SELECT idx,kind,name FROM records WHERE " + col + "=? AND kind COLLATE BINARY IN ('local','remote')", (key,))
        if len(matches) != 1:
            raise Refusal("NOT_FOUND", "No unique registry entry or bound route.")
        if type(matches[0]["idx"]) is not int or matches[0]["idx"] < 0:
            raise Refusal("INVALID_ID", "Registry entry has an invalid ID.")
        if a.extra:
            raise Refusal("INPUT_INVALID", "Use --args for a bound route; extra flags are only for smoke checks.")
        return bound(matches[0]["name"], a.arguments, a.run, matches[0]["kind"], expected_idx=matches[0]["idx"])
    if any(type(row["idx"]) is not int or row["idx"] < 0 for row in found):
        raise Refusal("INVALID_ID", "Registry entry has an invalid ID.")
    if any(not catalog_identity_valid(row.get("kind")) or not catalog_identity_valid(row.get("name")) for row in found):
        raise Refusal("IDENTITY_CONFLICT", "Invocation has a malformed catalog identity.")
    if any(not route_metadata_valid(row) for row in found):
        raise Refusal("IDENTITY_CONFLICT", "Invocation has malformed metadata.")
    # One invocation row does not resolve an independently colliding base
    # name. Exact numeric selection retains its separate unique-ID contract.
    named_counts=[row.pop("_name_count") for row in found]
    if not numeric and len(found)==1 and named_counts[0]>1:
        raise Refusal("IDENTITY_CONFLICT", "Invocation name matches multiple stored records; select an exact numeric ID.")
    bindings = [(row.pop("_record_count"), row.pop("_identity_count"), row.pop("_invoke_count")) for row in found]
    rec = found[0]
    ambiguous = len(found) > 1
    active = not ambiguous and isinstance(rec.get("invoke_status"), str) and activation.category(rec) == "declared_active"
    if active and bindings[0] != (1, 1, 1):
        raise Refusal("IDENTITY_CONFLICT", "Invocation lacks one matching record and one unique registry ID.")
    if a.run and active:
        if not activation.smoke_flags_valid(a.extra):
            raise Refusal("INPUT_INVALID", "Only reviewed smoke display flags are accepted.")
        if a.arguments is not None:
            raise Refusal("INPUT_INVALID", "Smoke checks do not take calculation arguments.")
        if not activation.smoke_timeout_valid(a.timeout):
            raise Refusal("TIMEOUT_INVALID", "Use a finite smoke timeout above zero up to 900 seconds.")
    act = activation.inspect(rec, ACTIVATED) if active else None
    runnable = bool(not ambiguous and act and not act.get("broken"))
    command_status = ("AMBIGUOUS" if ambiguous else "NOT_RUNNABLE" if not runnable
                      else "UNADDRESSABLE_ID" if rec["idx"]>=10**18 else "HEALTH_CHECK_ONLY")
    out = {"record": rec,
           "invoke_command": f"pocket.py invoke {rec['idx']} --run" if command_status=="HEALTH_CHECK_ONLY" else None,
           "numeric_command_status": command_status,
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
    if problem:
        out.update(run_refusal=activation.refuse(rec, problem), run_error=problem)
        return output(out, code)
    out["run"] = activation.smoke(act, a.timeout, a.extra)
    return output(out, out["run"]["exit_code"])


def finite_bridge_argument_decimal(raw):
    """Refuse a legacy wire literal that would change before bridge dispatch."""
    try:
        number = float(raw)
        if math.isfinite(number) and Decimal(raw) == Decimal(str(number)):
            return number
    except (InvalidOperation, ValueError, OverflowError):
        pass
    raise ValueError("Legacy bridge argument loses decimal precision")


def finite_bridge_argument_integer(raw):
    # Preserve the boundary between ordinary integer zero and signed
    # decimal zero. Python int cannot retain the wire spelling -0.
    if raw=="-0":
        raise ValueError("Legacy bridge integer negative zero cannot be preserved")
    return int(raw)


def bound(route, arguments, run, kind=None, expected_idx=None):
    if (expected_idx is not None and (type(expected_idx) is not int or expected_idx < 0)
            or kind is not None and (type(kind) is not str or kind not in ("local", "remote"))):
        raise Refusal("INPUT_INVALID", "Catalog route selection requires a typed ID and kind.")
    if type(run) is not bool:
        raise Refusal("INPUT_INVALID", "Execution mode must be an explicit boolean.")
    if not route_input_valid(route):
        raise Refusal("INPUT_INVALID", "Bound route must have a nonblank text identity without controls.")
    if route.startswith("ultra."):
        if expected_idx is not None or kind is not None:
            raise Refusal("IDENTITY_CONFLICT", "Catalog selection cannot redirect to an offline operation.")
        if not run and arguments is None:
            return core.local("offline.describe", {"id": route})
        args = core.read_json(arguments) if arguments is not None else {}
        return core.local("offline.call", {"id": route, "args": args, "mode": "execute" if run else "plan"})
    if activation.blocked({"name": route}):
        raise Refusal("POLICY_BLOCKED", "Route is subject to an explicit denial.")
    # A nonregular or unreadable catalog is not an absent standalone install.
    try:
        catalog_info = DB.lstat()
    except FileNotFoundError:
        catalog_info = None
    except OSError:
        raise Refusal("CATALOG_UNAVAILABLE", "Route catalog is unavailable.", 4) from None
    if catalog_info is not None and not stat.S_ISREG(catalog_info.st_mode):
        raise Refusal("CATALOG_UNAVAILABLE", "Route catalog is not a regular file.", 4)
    if (expected_idx is not None or kind is not None) and catalog_info is None:
        raise Refusal("CATALOG_UNAVAILABLE", "Selected route catalog no longer exists.", 4)
    if catalog_info is not None:
        # Base identity and all conflicting invocation rows come from one
        # statement snapshot. The fallback ID must still designate this route;
        # the bridge accepts a name, not the selected numeric ID or kind, so
        # count exact stored names across all kinds before name-only dispatch.
        matches = route_rows("""SELECT r.idx AS _base_idx,r.kind AS _base_kind,
          (SELECT count(*) FROM records other WHERE other.idx=r.idx) AS _record_count,
          (SELECT count(*) FROM records other WHERE typeof(other.name)='text'
            AND other.name COLLATE BINARY=r.name COLLATE BINARY) AS _name_count,
          i.* FROM records r LEFT JOIN
            (SELECT 1 AS _present,* FROM invoke_registry) i
            ON i.idx=r.idx OR i.name COLLATE BINARY=r.name
          WHERE typeof(r.name)='text' AND typeof(r.kind)='text'
          AND r.name COLLATE BINARY=? AND r.kind COLLATE BINARY IN ('local','remote')""", (route,))
        if not matches or any(row["_name_count"] != 1 for row in matches):
            raise Refusal("NOT_FOUND", "Select an exact bound route from the catalog.")
        base = matches[0]
        idx, base_kind = base["_base_idx"], base["_base_kind"]
        if type(idx) is not int or idx < 0:
            raise Refusal("INVALID_ID", "Registry entry has an invalid ID.")
        if base["_record_count"] != 1 or (expected_idx is not None and idx != expected_idx):
            raise Refusal("IDENTITY_CONFLICT", "Bound route does not have the selected unique record ID.")
        if kind is not None and kind != base_kind:
            raise Refusal("NOT_FOUND", "Catalog route kind no longer matches.")
        if activation.blocked({"idx": idx, "name": route}):
            raise Refusal("POLICY_BLOCKED", "Route is subject to an explicit denial.")
        registry = [row for row in matches if row["_present"] == 1]
        if any(not route_metadata_valid(row) for row in registry):
            raise Refusal("IDENTITY_CONFLICT", "Bound route has malformed metadata.")
        if any(activation.blocked(row) or (isinstance(row.get("invoke_status"), str)
                and activation.category(row) == "quarantined") for row in registry):
            raise Refusal("POLICY_BLOCKED", "Catalog route has a blocked or quarantined invocation record.")
        if len(registry) > 1 or any(
                type(row["idx"]) is not int
                or (row["idx"], row["kind"], row["name"]) != (idx, base_kind, route)
                for row in registry):
            raise Refusal("IDENTITY_CONFLICT", "Catalog route and invocation identity do not uniquely agree.")
        if any(not isinstance(row.get("invoke_status"), str)
               or row["invoke_status"] not in (activation.ACTIVE | activation.HOST)
               for row in registry):
            raise Refusal("ROUTE_NOT_ADMITTED", "Catalog invocation status is not an admitted route declaration.")
        kind = base_kind
    # Retain the original execute interface for verified standalone app installations.
    if kind is None and not (APP / "MCPLaunch.py").is_file():
        raise Refusal("BRIDGE_UNAVAILABLE", "Restore the reviewed body for original routes.", 4)
    args = core.read_json(arguments, parse_float=finite_bridge_argument_decimal, parse_int=finite_bridge_argument_integer) if arguments is not None else {}
    result = mcp_call("pocket_execute", {"route": route, "arguments": args, "mode": "execute" if run else "plan"})
    # Known successful receipt states are mode-specific. A verified plan
    # is not execution evidence, and an execution-shaped reply to plan is
    # contradictory evidence; no claim about actual dispatch follows.
    if isinstance(result,dict):
        reported=result.get("status")
        expected_mode="execute" if run else "plan"
        explicit_conflict=(reported in ("PLANNED","SHAPE_CHECKED","EXECUTED") and "mode" in result
                           and (type(result["mode"]) is not str or result["mode"]!=expected_mode))
        if ((run and reported in ("PLANNED","SHAPE_CHECKED")) or (not run and reported=="EXECUTED")
                or explicit_conflict):
            raise Refusal("BRIDGE_MODE_MISMATCH", "Bridge receipt contradicts requested mode.", 3)
        # A recognized success with an explicit route echo must bind the
        # exact requested name. Omitted legacy echoes and unknown data-shaped
        # labels retain their old behavior; no execution authority inferred.
        if (reported in ("PLANNED","SHAPE_CHECKED","EXECUTED") and "route" in result
                and (type(result["route"]) is not str or result["route"]!=route)):
            raise Refusal("BRIDGE_ROUTE_MISMATCH", "Bridge receipt contradicts requested route.", 3)
        # Explicit error evidence cannot accompany recognized success.
        # An omitted/null error code and an omitted/null/false error flag
        # are compatible legacy no-error shapes. Do not truth-test an
        # empty object, zero or empty text into a successful receipt.
        if (reported in ("PLANNED","SHAPE_CHECKED","EXECUTED") and
                (result.get("error_code") is not None or
                 (result.get("error") is not None and result["error"] is not False))):
            raise Refusal("BRIDGE_ERROR_CONFLICT","Bridge success receipt contains contradictory error evidence.",3)
    # Keep the existing legacy UNBOUND refusal and recognize the reviewed
    # offline host's other explicit non-success outcomes as failures too.
    # Unknown data labels and status-less legacy JSON retain their shape.
    bad = isinstance(result, dict) and (result.get("error") or result.get("status") in
                                        ("REFUSED", "FAILED", "UNBOUND", "PARTIAL", "STOPPED"))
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


def main():
    a = parse()
    if hasattr(a, "handler"):
        return a.handler(a)
    if a.cmd == "queue":
        return output(readiness.audit(a.body))
    if a.cmd in ("counts", "doctor"):
        return output(inventory())
    if a.cmd == "refs":
        return output(rows("SELECT class,installed_status,count(*) n FROM ref_install GROUP BY class,installed_status"))
    if a.cmd == "get":
        if a.name.startswith("ultra."):
            return core.local("offline.describe", {"id": a.name})
        if a.name.isdecimal():
            return output(rows("SELECT * FROM records WHERE idx=?", (int(a.name),)))
        return output(rows("SELECT * FROM records WHERE name=?", (a.name,)))
    if a.cmd == "search":
        legacy = registry_search(a) if DB.is_file() else []
        found = local_rows(a.query, a.kind)
        if legacy and not a.query.startswith("ultra."):
            return output((legacy + found)[:a.limit])
        return output((found + legacy)[:a.limit])
    if a.cmd == "routes":
        if type(a.limit) is not int or not 1<=a.limit<=500:
            raise Refusal("INVALID_LIMIT","Use a limit of 1 to 500.")
        if type(a.query) is not str or "\x00" in a.query or len(a.query)>4096:
            raise Refusal("INPUT_INVALID","Route discovery query must be bounded UTF-8 text without NUL.")
        try:
            if len(a.query.encode("utf-8"))>4096:raise ValueError("query byte limit")
        except (ValueError,UnicodeError):
            raise Refusal("INPUT_INVALID","Route discovery query must be bounded valid UTF-8 text.") from None
        # Casefold is only a discovery preference; exact invocation
        # namespace grammar is unchanged.
        if a.query.casefold().startswith("ultra."):
            return output(local_rows(a.query)[:a.limit])
        bridge=APP/"MCPLaunch.py"
        try:
            info=bridge.lstat()
        except FileNotFoundError:
            return output(local_rows(a.query)[:a.limit])
        except OSError:
            raise Refusal("BRIDGE_UNAVAILABLE","Bridge path is unavailable.",4) from None
        if not stat.S_ISREG(info.st_mode) or bridge.resolve()!=bridge:
            raise Refusal("BRIDGE_UNAVAILABLE","Bridge path is not an ordinary file.",4)
        return output(mcp_call("pocket_execution_routes", {"query": a.query, "limit": a.limit}))
    if a.cmd == "routes-list":
        # Explicit empty or malformed filters must not become an omitted
        # filter; validate before either local fallback or catalog reads.
        if a.kind is not None and not route_input_valid(a.kind):
            raise Refusal("INPUT_INVALID", "Route kind must be bounded nonblank UTF-8 text without controls.")
        if type(a.invocable) is not bool:
            raise Refusal("INPUT_INVALID", "Route declaration filter must be an explicit boolean.")
        if type(a.limit) is not int or not 1<=a.limit<=500:
            raise Refusal("INVALID_LIMIT", "Use a limit of 1 to 500.")
        # An explicit local filter selects only the existing offline
        # surface, not a fallback inferred from catalog path errors.
        if a.kind=="local":
            return output(local_rows(kind=a.kind)[:a.limit] if not a.invocable or core.node_runtime() else [])
        try:
            catalog_info=DB.lstat()
        except FileNotFoundError:
            return output(local_rows(kind=a.kind)[:a.limit] if not a.invocable or core.node_runtime() else [])
        except OSError:
            raise Refusal("CATALOG_UNAVAILABLE","Route catalog path is unavailable.",4) from None
        if not stat.S_ISREG(catalog_info.st_mode):
            raise Refusal("CATALOG_UNAVAILABLE","Route catalog path is not a regular file.",4)
        sql = "SELECT i.idx,i.kind,i.name,i.invoke_status,i.installed_path,i.blocker FROM invoke_registry i WHERE 1=1"
        args = []
        if a.invocable:
            states = sorted(activation.ACTIVE | activation.HOST)
            # Group every storage representation before the integer check:
            # SQLite numeric equality also matches REAL 3.0 to INTEGER 3.
            sql = """WITH record_ids AS (
                SELECT idx,min(kind) kind,min(name) name FROM records
                GROUP BY idx HAVING count(*)=1 AND min(typeof(idx))='integer' AND idx>=0
              ), invoke_ids AS (
                SELECT idx FROM invoke_registry
                GROUP BY idx HAVING count(*)=1 AND min(typeof(idx))='integer' AND idx>=0
              )
              SELECT i.idx,i.kind,i.name,i.invoke_status,i.installed_path,i.blocker,
                (SELECT count(*) FROM records x WHERE typeof(x.name)='text' AND x.name COLLATE BINARY=i.name COLLATE BINARY) AS _record_name_count,
                (SELECT count(*) FROM invoke_registry x WHERE typeof(x.name)='text' AND x.name COLLATE BINARY=i.name COLLATE BINARY) AS _invoke_name_count
              FROM invoke_registry i
              JOIN invoke_ids u ON u.idx=i.idx JOIN record_ids r ON r.idx=i.idx
                AND typeof(r.kind)='text' AND typeof(r.name)='text'
                AND typeof(i.kind)='text' AND typeof(i.name)='text'
                AND r.kind COLLATE BINARY=i.kind AND r.name COLLATE BINARY=i.name
              WHERE typeof(i.idx)='integer' AND i.idx>=0
                AND pocket_identity_valid(i.kind)=1 AND pocket_identity_valid(i.name)=1
                AND typeof(i.installed_path) IN ('null','text') AND typeof(i.entrypoint) IN ('null','text')
                AND typeof(i.blocker) IN ('null','text')
                AND pocket_route_label_valid(i.installed_path)=1 AND pocket_route_label_valid(i.invoke_status)=1
                AND pocket_entrypoint_admitted(i.invoke_status,i.entrypoint)=1
                AND pocket_policy_blocked(i.idx,i.name,i.installed_path,i.entrypoint)=0
                AND i.invoke_status COLLATE BINARY IN (""" + ",".join("?" for _ in states) + ")"
            args.extend(states)
        if a.kind:
            sql += " AND i.kind COLLATE BINARY=?"
            args.append(a.kind)
        selected=route_rows(sql + " ORDER BY i.idx LIMIT ?", args + [a.limit])
        if a.invocable:
            for row in selected:
                rc,ic=row.pop("_record_name_count",None),row.pop("_invoke_name_count",None)
                unique_name=type(rc) is int and rc==1 and type(ic) is int and ic==1
                name=row["name"]
                literal=route_input_valid(name) and not name.startswith("ultra.") and unique_name
                active=row["invoke_status"] in activation.ACTIVE
                row["selector_evidence"]={"scope":"declared_catalog_selector_shape_only",
                    "numeric_smoke_selector":active and row["idx"]<10**18,
                    "literal_smoke_selector":active and literal and not name.isdecimal(),
                    "bound_name_selector":literal and row["kind"] in ("local","remote"),
                    "runtime_verified":False,"execution_authorized":False}
        return output(selected)
    if a.cmd == "invoke":
        if not activation.smoke_timeout_valid(a.timeout):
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
