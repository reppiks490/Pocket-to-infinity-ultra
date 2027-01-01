#!/usr/bin/env python3
"""Pocket ULTRA. Read-only catalog, approved smoke entrypoints and first-party offline calculations."""
import argparse
from collections import Counter
import json
import math
import re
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
CATALOG_MAX_CATEGORY_COUNT = 4096
CATALOG_MAX_CATEGORY_PAYLOAD_BYTES = 1024 * 1024
CATALOG_MAX_RECORD_ROWS = 1_000_000
CATALOG_MAX_INVOCATION_ROWS = 100_000
CATALOG_MAX_INVOCATION_PAYLOAD_BYTES = 32 * 1024 * 1024
CATALOG_MAX_IDENTITY_WORK_BYTES = 64 * 1024 * 1024


def catalog_identity_valid(value):
    return int(isinstance(value, str) and bool(value.strip())
               and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value))


def rows(sql, args=()):
    if not DB.is_file() or DB.resolve() != DB:
        raise Refusal("CATALOG_UNAVAILABLE", "Restore the verified body for registry records. Offline ULTRA tools remain available.", 4)
    with_db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5)
    with_db.row_factory = sqlite3.Row
    try:
        with_db.execute("PRAGMA trusted_schema=OFF")
        with_db.execute("PRAGMA query_only=ON")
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


CATALOG_RESERVED_KIND_LABELS=frozenset(("catalog_available","catalog_status",
    "bridge_present","offline","total","executable","references","registry"))

def catalog_kind_valid(kind):
    return catalog_identity_valid(kind) and kind not in CATALOG_RESERVED_KIND_LABELS


def catalog_counts_and_refs():
    """One SQLite snapshot for both record and invocation aggregates."""
    if not DB.is_file() or DB.resolve() != DB:
        raise Refusal("CATALOG_UNAVAILABLE", "Restore the verified catalog snapshot.", 4)
    db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        # Only ordinary stored tables can supply authoritative catalog counts;
        # a view or virtual table may synthesize rows that are not catalog records.
        kinds = dict(db.execute("SELECT name,type FROM pragma_table_list WHERE schema='main'"))
        if any(kinds.get(table) != "table" for table in ("records", "invoke_registry")):
            raise ValueError("Required ordinary catalog table missing")
        # Ordinary tables can still expose generated columns. Required
        # count/metadata fields must be stored, and a generated optional
        # blocker cannot be silently ignored while inspecting an active row.
        record_columns = {r[1] for r in db.execute("PRAGMA main.table_xinfo(records)") if r[6]==0}
        invocation_schema = {r[1]:r[6] for r in db.execute("PRAGMA main.table_xinfo(invoke_registry)")}
        invoke_columns = {name for name,hidden in invocation_schema.items() if hidden==0}
        required_invocation={"idx","name","installed_path","invoke_status","entrypoint"}
        if ("kind" not in record_columns or not required_invocation<=invoke_columns or
                ("blocker" in invocation_schema and "blocker" not in invoke_columns)):
            raise ValueError("Required ordinary catalog fields missing")
        # Bound row work independently of stored bytes. Empty or repeated
        # labels cannot hide arbitrarily many identity/UDF/join inputs.
        # A LIMIT admission query stops after the first excess row.
        record_rows=db.execute(
            "SELECT count(*) FROM (SELECT 1 FROM records LIMIT ?)",
            (CATALOG_MAX_RECORD_ROWS+1,)).fetchone()[0]
        if record_rows>CATALOG_MAX_RECORD_ROWS:
            raise ValueError("Catalog record row budget exceeded")
        # The invocation projection limit used below is too late to bound
        # the identity byte aggregate and taxonomy work above materialization.
        # Admit its row count before either full-table scan in this snapshot.
        invocation_rows=db.execute(
            "SELECT count(*) FROM (SELECT 1 FROM invoke_registry LIMIT ?)",
            (CATALOG_MAX_INVOCATION_ROWS+1,)).fetchone()[0]
        if invocation_rows>CATALOG_MAX_INVOCATION_ROWS:
            raise ValueError("Invocation row budget exceeded")
        blocker_column = ",blocker" if "blocker" in invoke_columns else ""
        # Refuse an oversized projection before unrelated identity/taxonomy
        # scans. Bound the same-snapshot Python materialization before copying any
        # metadata into Python. This is a projection payload/row cap, not a
        # SQLite process-memory or total catalog-size guarantee.
        projection = "idx,name,installed_path,invoke_status,entrypoint" + blocker_column
        payload = "+".join("coalesce(length(CAST("+field+" AS BLOB)),0)" for field in projection.split(","))
        projected_rows,projected_bytes=db.execute(
            "SELECT count(*),coalesce(sum("+payload+"),0) FROM (SELECT "+projection+
            " FROM invoke_registry LIMIT ?)",(CATALOG_MAX_INVOCATION_ROWS+1,)).fetchone()
        if (projected_rows>CATALOG_MAX_INVOCATION_ROWS or
                projected_bytes>CATALOG_MAX_INVOCATION_PAYLOAD_BYTES):
            raise ValueError("Invocation materialization budget exceeded")
        # The identity UDFs and join also consume record names and invocation
        # kinds not included in the output projection. Bound their aggregate
        # stored byte input before invoking Python or materializing references.
        # This is not a SQLite scan-time or total process-memory bound.
        identity_bytes=0
        for table,columns in (("records",record_columns),("invoke_registry",invoke_columns)):
            if {"idx","kind","name"}<=columns:
                identity_bytes+=db.execute(
                    f"SELECT coalesce(sum(coalesce(length(CAST(kind AS BLOB)),0)+"
                    f"coalesce(length(CAST(name AS BLOB)),0)),0) FROM {table}").fetchone()[0]
                if identity_bytes>CATALOG_MAX_IDENTITY_WORK_BYTES:
                    raise ValueError("Catalog identity payload budget exceeded")
        # Bound the distinct taxonomy projection before converting stored
        # labels to Python dict keys. Repeated record rows charge their label
        # once. This bounds output structure, not SQLite grouping work.
        category_count,category_bytes=db.execute(
            "SELECT count(*),coalesce(sum(coalesce(length(CAST(kind AS BLOB)),0)),0) "
            "FROM (SELECT kind FROM records GROUP BY kind COLLATE BINARY LIMIT ?)",
            (CATALOG_MAX_CATEGORY_COUNT+1,)).fetchone()
        if category_count>CATALOG_MAX_CATEGORY_COUNT or category_bytes>CATALOG_MAX_CATEGORY_PAYLOAD_BYTES:
            raise ValueError("Catalog category projection budget exceeded")
        counts = {r["kind"]: r["n"] for r in db.execute("SELECT kind,count(*) n FROM records GROUP BY kind COLLATE BINARY")}
        # A malformed category invalidates the inventory regardless of
        # invocation data. Refuse before copying refs or scanning identities.
        if any(not catalog_kind_valid(k) for k in counts):
            raise ValueError("Invalid catalog kind")
        refs = [dict(r) for r in db.execute("SELECT "+projection+" FROM invoke_registry")]
        identity_columns = {"idx", "kind", "name"}
        matched = None
        db.create_function("pocket_identity_valid", 1, catalog_identity_valid, deterministic=True)
        record_health = {"record_identity_status": "unavailable",
                         "record_valid_id_rows": None, "record_distinct_valid_ids": None,
                         "record_invalid_id_rows": None, "record_duplicate_surplus_rows": None,
                         "record_invalid_identity_rows": None,
                         "record_ids_above_numeric_lookup": None, "numeric_lookup_max_ascii_digits": 18}
        if identity_columns <= record_columns:
            valid, distinct, invalid, bad_identity, above = db.execute("""
                SELECT count(*) FILTER (WHERE typeof(idx)='integer' AND idx>=0),
                  count(DISTINCT CASE WHEN typeof(idx)='integer' AND idx>=0 THEN idx END),
                  count(*) FILTER (WHERE typeof(idx)!='integer' OR idx<0),
                  count(*) FILTER (WHERE NOT pocket_identity_valid(kind) OR NOT pocket_identity_valid(name)),
                  count(DISTINCT CASE WHEN typeof(idx)='integer' AND idx>999999999999999999 THEN idx END)
                FROM records""").fetchone()
            record_health.update(record_identity_status="checked", record_valid_id_rows=valid,
                record_distinct_valid_ids=distinct, record_invalid_id_rows=invalid,
                record_duplicate_surplus_rows=valid-distinct, record_invalid_identity_rows=bad_identity,
                record_ids_above_numeric_lookup=above)
        if identity_columns <= record_columns and identity_columns <= invoke_columns:
            # Count numeric-equal storage rows before requiring one integer.
            # Otherwise REAL 3.0 is discarded before detecting INTEGER 3.
            matched = {row[0] for row in db.execute("""WITH r AS (
                SELECT idx,min(kind) kind,min(name) name FROM records
                GROUP BY idx HAVING count(*)=1 AND min(typeof(idx))='integer' AND idx>=0
              ), i AS (
                SELECT idx,min(kind) kind,min(name) name FROM invoke_registry
                GROUP BY idx HAVING count(*)=1 AND min(typeof(idx))='integer' AND idx>=0
              )
              SELECT i.idx FROM i JOIN r ON i.idx=r.idx
              AND pocket_identity_valid(i.kind)=1 AND pocket_identity_valid(i.name)=1
              AND pocket_identity_valid(r.kind)=1 AND pocket_identity_valid(r.name)=1
              AND i.kind COLLATE BINARY=r.kind AND i.name COLLATE BINARY=r.name""")}
        return counts, refs, matched, record_health
    finally:
        db.close()


_ENTRY_STRING_MARK=re.compile(r'["\\]')


def entrypoint_lexical_budget(text):
    """Bound nodes and nesting before allocation; not JSON validation."""
    n=depth=i=0;length=len(text);delimiters='{}[],: \t\r\n"'
    while i<length:
        ch=text[i];i+=1
        if ch in ' \t\r\n,:':continue
        if ch in '}]':
            depth-=1
            if depth<0:return False
            continue
        n+=1
        if n>4096 or depth>64:return False
        if ch in '{[':depth+=1
        elif ch=='"':
            while i<length:
                mark=_ENTRY_STRING_MARK.search(text,i)
                if mark is None:return False
                i=mark.end()
                if mark[0]=='"':break
                i+=1
        else:
            while i<length and text[i] not in delimiters:i+=1
    return depth==0


def active_entrypoint_metadata_valid(text):
    # Match the route-entrypoint shape limits before inventory inspection.
    # Bound decoder input and subsequent traversal without constructing a
    # second escaped JSON representation; scalar and finite checks are explicit.
    if type(text) is not str or len(text)>1024*1024:
        return False
    def unique(pairs):
        obj=dict(pairs)
        if len(obj)!=len(pairs):raise ValueError("duplicate entrypoint key")
        return obj
    try:
        if len(text.encode("utf-8"))>1024*1024:return False
        if not entrypoint_lexical_budget(text):return False
        value=json.loads(text,object_pairs_hook=unique)
        stack=[(value,0)];seen=0
        while stack:
            item,depth=stack.pop();seen+=1
            if seen>4096 or depth>64:return False
            if type(item) is str:item.encode("utf-8")
            elif type(item) is dict:
                if len(item)*2+len(stack)+seen>4096:return False
                for k,v in item.items():stack.extend(((k,depth+1),(v,depth+1)))
            elif type(item) is list:
                if len(item)+len(stack)+seen>4096:return False
                stack.extend((v,depth+1)for v in item)
            elif type(item) is float and not math.isfinite(item):return False
        return type(value) is dict or (type(value) is list and all(type(item) is dict for item in value))
    except (ValueError,TypeError,RecursionError):
        return False


def inventory():
    info = core.manifest()
    result = {"catalog_available": False, "catalog_status": "missing",
              "bridge_present": (APP / "MCPLaunch.py").is_file(),
              "offline": {"registered": len(info["tools"]), "node_on_path": bool(core.node_runtime()),
                          "source_sha256": info["digest"], "packs": dict(Counter(t["pack"] for t in info["tools"]))},
              "total": None, "executable": None, "references": None, "registry": None}
    if not DB.exists() and not DB.is_symlink():
        return result
    try:
        counts, refs, matched, record_health = catalog_counts_and_refs()
        if any(not isinstance(k, str) or not k.strip() or k in result
               or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in k) for k in counts):
            raise ValueError("Invalid catalog kind")
        classes = Counter()
        valid = set()
        invalid_metadata = 0
        for rec in refs:
            metadata_ok = all(rec.get(k) is None or isinstance(rec[k], str)
                              for k in ("invoke_status", "installed_path", "entrypoint", "blocker"))
            if metadata_ok:
                metadata_ok = not any(
                    ord(c) < 32 or 127 <= ord(c) <= 159
                    for k in ("invoke_status", "installed_path") for c in (rec.get(k) or ""))
            kind = (activation.category(rec) if rec.get("invoke_status") is None
                    or isinstance(rec["invoke_status"], str) else
                    "policy_blocked" if activation.blocked(rec) else "other_or_unknown")
            # Only active smoke declarations require structured entrypoints.
            # Preserve legacy metadata-only text and absent optional entrypoints.
            if metadata_ok and kind == "declared_active" and rec.get("entrypoint"):
                metadata_ok = active_entrypoint_metadata_valid(rec["entrypoint"])
            if not metadata_ok:
                invalid_metadata += 1
            classes[kind] += 1
            if metadata_ok and matched is not None and type(rec["idx"]) is int and rec["idx"] in matched and kind == "declared_active":
                act = activation.inspect(rec, ACTIVATED)
                if act and not act.get("broken"):
                    valid.add(act["dir"])
    except (Refusal, sqlite3.Error, OSError, ValueError, TypeError):
        result["catalog_status"] = "invalid"
        return result
    result.update(counts)
    result["total"] = sum(counts.values())
    result["executable"] = counts.get("local", 0) + counts.get("remote", 0)
    result["references"] = result["total"] - result["executable"]
    result["registry"] = {"rows": len(refs), "classes": dict(classes),
                          "identity_status": "checked" if matched is not None else "unavailable",
                          **record_health,
                          "metadata_invalid_rows": invalid_metadata,
                          "identity_matched_rows": len(matched) if matched is not None else None,
                          "identity_unmatched_or_ambiguous_rows": len(refs)-len(matched) if matched is not None else None,
                          "distinct_valid_smoke_paths": len(valid) if matched is not None else None, "dispatched": 0}
    result["catalog_available"] = True
    result["catalog_status"] = "ready"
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
