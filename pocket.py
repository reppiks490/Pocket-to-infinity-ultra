#!/usr/bin/env python3
"""Pocket ULTRA. Read-only catalog, approved smoke entrypoints and first-party offline calculations."""
import argparse
import hashlib
import heapq
from itertools import islice
from collections import Counter
import json
import re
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


SEARCH_RESULT_BYTES = 1024 * 1024
SEARCH_WIRE_BYTES = 2 * 1024 * 1024
SEARCH_SQLITE_CELL_BYTES = 4 * 1024 * 1024
SEARCH_VM_INTERVAL = 1000
SEARCH_VM_CALLBACKS = 50_000


def rows(sql, args=(), *, required_tables=(), search_budget=False):
    if not DB.is_file() or DB.resolve() != DB:
        raise Refusal("CATALOG_UNAVAILABLE", "Restore the verified body for registry records. Offline ULTRA tools remain available.", 4)
    with_db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5)
    with_db.row_factory = sqlite3.Row
    try:
        with_db.execute("PRAGMA trusted_schema=OFF")
        with_db.execute("PRAGMA query_only=ON")
        if search_budget:
            with_db.execute("PRAGMA temp_store=MEMORY")
            with_db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, SEARCH_SQLITE_CELL_BYTES)
            steps = iter(range(SEARCH_VM_CALLBACKS))
            with_db.set_progress_handler(lambda: next(steps, None) is None, SEARCH_VM_INTERVAL)
        if required_tables:
            with_db.execute("BEGIN")
            kinds = dict(with_db.execute("SELECT name,type FROM pragma_table_list WHERE schema='main'"))
            if any(kinds.get(table) != "table" for table in required_tables):
                raise sqlite3.DatabaseError("Required ordinary table missing")
            if search_budget:
                for table,needed in (("records",{"idx","kind","name","description","origin","url","status"}),("invoke_registry",{"idx","kind","name","invoke_status","installed_path","blocker"}),("ref_install",{"idx","class","installed_status"})):
                    ordinary={row[1] for row in with_db.execute(f"PRAGMA main.table_xinfo({table})") if row[6]==0}
                    if not needed<=ordinary:
                        raise sqlite3.DatabaseError("Required ordinary search evidence columns missing")
        with_db.create_function("pocket_identity_valid", 1, catalog_identity_valid, deterministic=True)
        if search_budget:
            result = []
            size = 0
            for raw in with_db.execute(sql, args):
                row = dict(raw)
                size += sum(len(v.encode("utf-8")) if isinstance(v, str)
                            else len(v) if isinstance(v, bytes) else 32
                            for v in row.values())
                if size > SEARCH_RESULT_BYTES:
                    raise sqlite3.DatabaseError("Search candidate byte budget exceeded")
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


def local_rows(query="", kind=None, *, limit=None):
    if limit is not None and (type(limit) is not int or not 1<=limit<=500):
        raise Refusal("INVALID_LIMIT","Use a limit of 1 to 500.")
    if kind not in (None, "local"):
        return []
    folded = query.casefold()
    # Repetition cannot change conjunction eligibility or token tiers.
    # Preserve the full folded phrase for the existing exact/prefix rules.
    words = list(dict.fromkeys(folded.split()))
    manifest=core.manifest();tools=manifest.get("tools") if type(manifest) is dict else None
    # The manifest file-pin digest does not authenticate titles/descriptor
    # labels. Validate shape and bind the exact discovery projection separately.
    try:
        if type(tools) is not list or len(tools)>10_000:raise ValueError()
        descriptors=[];seen=set();size=0
        for t in tools:
            if type(t) is not dict:raise ValueError()
            ident,title=t.get("id"),t.get("title")
            if (type(ident) is not str or len(ident)>4096 or re.fullmatch(r"ultra\.[A-Za-z0-9_.-]+",ident) is None
                    or ident in seen or type(title) is not str or not title.strip() or len(title)>4096
                    or any(ord(c)<32 or 127<=ord(c)<=159 for c in title)):
                raise ValueError()
            size+=len(ident.encode("utf-8"))+len(title.encode("utf-8"))
            if size>2*1024*1024:raise ValueError()
            seen.add(ident);descriptors.append({"id":ident,"title":title})
        snapshot=hashlib.sha256(json.dumps(sorted(descriptors,key=lambda t:t["id"]),sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()
        source=manifest.get("digest")
        source=source if type(source) is str and re.fullmatch(r"[a-f0-9]{64}",source) else None
    except (ValueError,TypeError,UnicodeError):
        raise Refusal("COMPONENT_INVALID","Offline discovery descriptor inventory is malformed or oversized.",4) from None
    def ranked():
        for t in descriptors:
            ident=t["id"].casefold()
            title=t["title"].casefold()
            haystack=ident+" "+title
            if all(w in haystack for w in words):
                if t["id"]==query:rank=0
                elif ident==folded:rank=1
                elif ident.startswith(folded):rank=2
                elif folded in ident:rank=3
                elif all(w in ident for w in words):rank=4
                elif any(w in ident for w in words):rank=5
                else:rank=6
                yield rank,t,ident,title
    # Validate and hash the ENTIRE descriptor inventory above; bound only
    # ranked candidates and expensive result dictionaries. Blank browsing
    # preserves manifest order; all other ranks keep exact tie ordering.
    key=lambda item:(item[0],item[1]["id"])
    if words:
        selected=sorted(ranked(),key=key) if limit is None else heapq.nsmallest(limit,ranked(),key=key)
    else:
        selected=ranked() if limit is None else islice(ranked(),limit)
    return [{"name":t["id"],"kind":"local","description":t["title"],
             "origin":"ultra_offline","permission":"local_compute",
             "discovery_matched_fields":[k for k,value in (("name",ident),("description",title)) if words and any(w in value for w in words)],
             "local_discovery_rank":rank if words else None,
             "local_discovery_basis":("exact_descriptor_id","casefold_exact_descriptor_id","descriptor_id_prefix","descriptor_id_infix","all_id_tokens","mixed_id_title_tokens","title_only_tokens")[rank] if words else "browse",
             "descriptor_snapshot_sha256":snapshot,"source_file_manifest_sha256":source,
             "selection_authority_verified":False,"runtime_verified":False}
            for rank,t,ident,title in selected]


def search_output(selected):
    """Bound the selected combined JSON array, including ASCII escaping."""
    wire_bytes=2
    for index,row in enumerate(selected):
        wire_bytes+=len(json.dumps(row,ensure_ascii=True,allow_nan=False))+(2 if index else 0)
        if wire_bytes>SEARCH_WIRE_BYTES:
            raise Refusal("CATALOG_QUERY_FAILED","Combined search result exceeds JSON output budget.",4)
    if wire_bytes>SEARCH_WIRE_BYTES:
        raise Refusal("CATALOG_QUERY_FAILED","Combined search result exceeds JSON output budget.",4)
    return output(selected)


def validate_search_input(a):
    if type(a.limit) is not int or not 1 <= a.limit <= 500:
        raise Refusal("INVALID_LIMIT", "Use a limit of 1 to 500.")
    if not isinstance(a.query, str) or "\x00" in a.query or len(a.query) > 4096:
        raise Refusal("INPUT_INVALID", "Search query must be UTF-8 text of at most 4096 bytes without NUL.")
    try:
        query_size = len(a.query.encode("utf-8"))
    except UnicodeError:
        raise Refusal("INPUT_INVALID", "Search query must be valid UTF-8 text.") from None
    if query_size > 4096:
        raise Refusal("INPUT_INVALID", "Search query exceeds 4096 UTF-8 bytes.")
    # An explicit filter is never coerced into a broader unfiltered query.
    if a.kind is not None:
        if type(a.kind) is not str or len(a.kind)>4096 or not catalog_identity_valid(a.kind):
            raise Refusal("INPUT_INVALID", "Search kind must be bounded nonblank UTF-8 text without controls.")
        try:
            if len(a.kind.encode("utf-8"))>4096:
                raise ValueError("kind byte limit")
        except (ValueError, UnicodeError):
            raise Refusal("INPUT_INVALID", "Search kind must be bounded valid UTF-8 text.") from None


def registry_search(a):
    validate_search_input(a)
    # Search terms are literal text, not SQL LIKE patterns.
    q = "%" + a.query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    prefix = q[1:]
    # Rank distinct valid IDs, then inspect every matching identity for
    # those IDs. Conflicts may explain a hit but cannot supply a chosen
    # identity or multiply results. Count equal INTEGER/REAL rows before
    # admitting only singleton INTEGER metadata; keep the selected integer ID.
    sql = """WITH selected AS (
                 SELECT r.idx,min(CASE WHEN typeof(r.name)='text' AND instr(r.name,char(0))=0 AND r.name COLLATE BINARY=? THEN 0
                             WHEN typeof(r.name)='text' AND instr(r.name,char(0))=0 AND r.name COLLATE NOCASE=?
                               AND length(CAST(r.name AS BLOB))=length(CAST(? AS BLOB)) THEN 1
                             ELSE (CASE WHEN typeof(r.name)='text' AND instr(r.name,char(0))=0 AND r.name LIKE ? ESCAPE char(92) THEN 2
                                        WHEN typeof(r.name)='text' AND instr(r.name,char(0))=0 AND r.name LIKE ? ESCAPE char(92) THEN 5
                                        WHEN (typeof(r.description)='text' AND instr(r.description,char(0))=0 AND r.description LIKE ? ESCAPE char(92))
                                          OR (typeof(r.origin)='text' AND instr(r.origin,char(0))=0 AND r.origin LIKE ? ESCAPE char(92)) THEN 8
                                        WHEN (typeof(r.description)='text' AND instr(r.description,char(0))=0 AND r.description LIKE ? ESCAPE char(92))
                                          OR (typeof(r.origin)='text' AND instr(r.origin,char(0))=0 AND r.origin LIKE ? ESCAPE char(92)) THEN 11
                                        ELSE 14 END)
                               + (CASE WHEN r.kind COLLATE BINARY='local' THEN 0
                                       WHEN r.kind COLLATE BINARY='remote' THEN 1 ELSE 2 END) END) AS rank
                 FROM records r
                 WHERE typeof(r.idx)='integer' AND r.idx>=0
                 AND ((typeof(r.name)='text' AND instr(r.name,char(0))=0 AND r.name LIKE ? ESCAPE char(92))
                      OR (typeof(r.description)='text' AND instr(r.description,char(0))=0 AND r.description LIKE ? ESCAPE char(92))
                      OR (typeof(r.origin)='text' AND instr(r.origin,char(0))=0 AND r.origin LIKE ? ESCAPE char(92)))"""
    literal=q[1:-1]
    args = [a.query, a.query, a.query, prefix, q, literal, literal, prefix, prefix, q, q, q]
    if a.kind is not None:
        sql += " AND typeof(r.kind)='text' AND r.kind COLLATE BINARY=?"
        args.append(a.kind)
    sql += """ GROUP BY r.idx ORDER BY rank,r.idx LIMIT ?
             ), r AS (
                 SELECT idx,count(*) n,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(pocket_identity_valid(kind) AND pocket_identity_valid(name)) END AS valid,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(kind) END AS kind,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(name) END AS name,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(description) END AS description,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(origin) END AS origin,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(url) END AS url,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(status) END AS status
                 FROM records WHERE typeof(idx) IN ('integer','real') AND idx>=0
                   AND idx IN (SELECT idx FROM selected) GROUP BY idx
             ), f AS (
                 SELECT idx,count(*) n,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(class) END AS ref_class,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(installed_status) END AS installed_status
                 FROM ref_install WHERE typeof(idx) IN ('integer','real') AND idx>=0
                   AND idx IN (SELECT idx FROM selected WHERE typeof(idx)='integer' AND idx>=0) GROUP BY idx
             ), i AS (
                 SELECT idx,count(*) n,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(kind) END AS kind,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(name) END AS name,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(invoke_status) END AS invoke_status,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(installed_path) END AS installed_path,
                        CASE WHEN count(*)=1 AND min(typeof(idx))='integer' THEN max(blocker) END AS blocker
                 FROM invoke_registry WHERE typeof(idx) IN ('integer','real') AND idx>=0
                   AND idx IN (SELECT idx FROM selected WHERE typeof(idx)='integer' AND idx>=0) GROUP BY idx
             ), selected_names AS (
                 SELECT DISTINCT CAST(name AS BLOB) AS key FROM r WHERE valid=1
             ), rn AS (
                 SELECT CAST(name AS BLOB) AS key,count(*) AS n FROM records
                 WHERE typeof(name)='text' AND CAST(name AS BLOB) IN (SELECT key FROM selected_names)
                 GROUP BY CAST(name AS BLOB)
             ), iname AS (
                 SELECT CAST(name AS BLOB) AS key,count(*) AS n FROM invoke_registry
                 WHERE typeof(name)='text' AND CAST(name AS BLOB) IN (SELECT key FROM selected_names)
                 GROUP BY CAST(name AS BLOB)
             )
             SELECT s.idx,CASE WHEN r.valid=1 THEN printf('%d,%d',rn.n,coalesce(iname.n,0)) ELSE '' END AS name_counts,
                    CASE WHEN r.valid=1 THEN s.rank END AS discovery_rank,CASE WHEN r.valid=1 THEN r.kind END AS kind,CASE WHEN r.valid=1 THEN r.name END AS name,CASE WHEN r.valid=1 THEN r.description END AS description,CASE WHEN r.valid=1 THEN r.origin END AS origin,CASE WHEN r.valid=1 THEN r.url END AS url,CASE WHEN r.valid=1 THEN r.status END AS status,
                    CASE WHEN r.valid=1 THEN f.ref_class END AS ref_class,
                    CASE WHEN r.valid=1 THEN f.installed_status END AS installed_status,
                    CASE WHEN r.valid=1 AND i.n=1 AND typeof(r.kind)='text' AND typeof(r.name)='text' AND typeof(i.kind)='text' AND typeof(i.name)='text' AND i.kind COLLATE BINARY=r.kind COLLATE BINARY AND i.name COLLATE BINARY=r.name COLLATE BINARY THEN i.invoke_status END AS invoke_status,
                    CASE WHEN r.valid=1 AND i.n=1 AND typeof(r.kind)='text' AND typeof(r.name)='text' AND typeof(i.kind)='text' AND typeof(i.name)='text' AND i.kind COLLATE BINARY=r.kind COLLATE BINARY AND i.name COLLATE BINARY=r.name COLLATE BINARY THEN i.installed_path END AS installed_path,
                    CASE WHEN r.valid=1 AND i.n=1 AND typeof(r.kind)='text' AND typeof(r.name)='text' AND typeof(i.kind)='text' AND typeof(i.name)='text' AND i.kind COLLATE BINARY=r.kind COLLATE BINARY AND i.name COLLATE BINARY=r.name COLLATE BINARY THEN i.blocker END AS blocker,
                    CASE WHEN r.n=1 AND i.n=1 THEN CASE WHEN r.valid=1 AND i.n=1 AND typeof(r.kind)='text' AND typeof(r.name)='text' AND typeof(i.kind)='text' AND typeof(i.name)='text' AND i.kind COLLATE BINARY=r.kind COLLATE BINARY AND i.name COLLATE BINARY=r.name COLLATE BINARY THEN 1 ELSE 0 END END AS invoke_identity_match,
                    r.valid AS record_identity_valid,r.n AS record_match_count,coalesce(f.n,0) AS ref_match_count,coalesce(i.n,0) AS invoke_match_count
             FROM selected s JOIN r ON r.idx=s.idx
             LEFT JOIN f ON f.idx=r.idx LEFT JOIN i ON i.idx=r.idx
             LEFT JOIN rn ON rn.key=CAST(r.name AS BLOB) LEFT JOIN iname ON iname.key=CAST(r.name AS BLOB)
             ORDER BY s.rank,s.idx"""
    try:
        result = rows(sql, [*args, a.limit], required_tables=("records", "invoke_registry", "ref_install"), search_budget=True)
    except (sqlite3.Error, UnicodeError):
        # A malformed TEXT value or failed query cannot establish a clean
        # discovery result. Do not echo catalog bytes or partial results.
        raise Refusal("CATALOG_QUERY_FAILED", "Registry search could not read consistent text results.", 4) from None
    # SQLite storage classes are not guaranteed by a declared TEXT affinity.
    # Preserve the result ID while masking malformed metadata instead of
    # emitting binary values or breaking the JSON discovery response.
    # SQLite LIKE is ASCII-folded literal matching after escaping. The
    # exact same singleton row values are available here; no extra SQL
    # projection columns or enlarged raw row budget.
    query_pattern=re.compile(re.escape(a.query),re.ASCII|re.IGNORECASE) if a.query else None
    wire_bytes = 2  # JSON array braces; count final escaped rows and separators.
    for index, row in enumerate(result):
        invalid = []
        nul_fields = []
        for key in ("description", "origin", "url", "status", "ref_class",
                    "installed_status", "invoke_status", "installed_path", "blocker"):
            if row[key] is not None and not isinstance(row[key], str):
                row[key] = None
                invalid.append(key)
            elif isinstance(row[key], str) and "\x00" in row[key]:
                row[key] = None
                nul_fields.append(key)
        rank=row["discovery_rank"]
        if rank is None:
            basis="unverified_identity"
        elif not a.query:
            basis="browse"
        elif rank==0:
            basis="exact_name"
        elif rank==1:
            basis="ascii_casefold_exact_name"
        elif rank<=4:
            basis="literal_name_prefix"
        elif rank<=7:
            basis="literal_name_infix"
        else:
            basis="literal_metadata_only"
        row["discovery_match_basis"]=basis
        row["discovery_metadata_basis"]=(None if basis!="literal_metadata_only" else
                                         "exact" if rank<=10 else "prefix" if rank<=13 else "infix")
        row["discovery_matched_fields"]=None if rank is None else [key for key in ("name","description","origin") if query_pattern is not None and type(row[key]) is str and query_pattern.search(row[key]) is not None]
        # Explain the existing run_ref selector grammar separately from
        # literal relevance. Global exact-name counts include rows outside
        # the search filter and are not a successful binding or permission.
        name=row["name"]
        counts=row.pop("name_counts")
        if row["record_identity_valid"]==1:
            record_count,invoke_count=map(int,counts.split(","))
        else:
            record_count=invoke_count=None
        row["name_record_match_count"]=record_count
        row["name_invoke_match_count"]=invoke_count
        row["numeric_id_grammar"]="within_limit" if row["idx"]<10**18 else "above_limit"
        selector=None
        if row["record_identity_valid"]==1:
            if len(name)>4096 or len(name.encode("utf-8"))>4096:
                selector="name_input_rejected"
            elif name.startswith("ultra."):
                # This literal passes text grammar but is reserved by the
                # CLI's case-sensitive offline dispatch boundary.
                selector="offline_namespace_reserved"
            elif name.isdecimal():
                selector=("decimal_rejected" if not name.isascii() or len(name)>18 else
                          "numeric_same_id" if int(name)==row["idx"] else "numeric_other_id")
            else:
                selector="literal_shape_only"
        row["name_selector_grammar"]=selector
        # Separate literal lookup structure from the search score, and
        # distinguish a unique name from a matching invocation identity.
        # None of these labels authenticates a route or grants permission.
        if selector is None:
            evidence="unverified_identity"
        elif selector!="literal_shape_only":
            evidence="nonliteral_selector_grammar"
        elif record_count!=1:
            evidence="ambiguous_record_name"
        elif invoke_count>1:
            evidence="ambiguous_invocation_name"
        elif row["invoke_match_count"] and row["invoke_identity_match"]!=1:
            evidence="conflicting_invocation_identity"
        elif not invoke_count:
            evidence="no_exact_invocation_observed"
        elif row["invoke_identity_match"]!=1:
            evidence="unverified_exact_invocation_identity"
        else:
            evidence="one_matching_stored_invocation_identity"
        row["literal_selection_evidence"]=evidence
        row["selection_authority_verified"]=False
        row["nontext_metadata_fields"] = invalid
        row["nul_metadata_fields"] = nul_fields
        wire_bytes += len(json.dumps(row, ensure_ascii=True, allow_nan=False)) + (2 if index else 0)
        if wire_bytes > SEARCH_WIRE_BYTES:
            raise Refusal("CATALOG_QUERY_FAILED", "Registry search result exceeds JSON output budget.", 4)
    return result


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
        validate_search_input(a)
        # Missing is an expected offline installation; a nonregular or
        # unreadable catalog is not evidence of absence.
        try:
            catalog_info=DB.lstat()
        except FileNotFoundError:
            catalog_info=None
        except OSError:
            raise Refusal("CATALOG_UNAVAILABLE","Catalog path is unavailable.",4) from None
        if catalog_info is not None and not stat.S_ISREG(catalog_info.st_mode):
            raise Refusal("CATALOG_UNAVAILABLE","Catalog path is not a regular file.",4)
        legacy = registry_search(a) if catalog_info is not None else []
        found = local_rows(a.query, a.kind, limit=a.limit)
        if not legacy or a.query.casefold().startswith("ultra."):
            return search_output((found + legacy)[:a.limit])
        if not a.query.strip():
            return search_output((legacy + found)[:a.limit])
        # Preserve each surface's deterministic ordering and legacy-name
        # preference, but do not let metadata-only or unverified catalog
        # candidates starve a direct first-party descriptor-name hit.
        legacy_name=[row for row in legacy if type(row.get("discovery_rank")) is int and row["discovery_rank"]<=7]
        legacy_other=[row for row in legacy if not (type(row.get("discovery_rank")) is int and row["discovery_rank"]<=7)]
        words=list(dict.fromkeys(a.query.casefold().split()))
        local_name=[row for row in found if all(w in row["name"].casefold() for w in words)]
        local_other=[row for row in found if not all(w in row["name"].casefold() for w in words)]
        return search_output((legacy_name+local_name+legacy_other+local_other)[:a.limit])
    if a.cmd == "routes":
        if a.query.startswith("ultra.") or not (APP / "MCPLaunch.py").is_file():
            return output(local_rows(a.query, limit=a.limit))
        return output(mcp_call("pocket_execution_routes", {"query": a.query, "limit": a.limit}))
    if a.cmd == "routes-list":
        if not DB.is_file() or a.kind == "local":
            return output(local_rows(kind=a.kind, limit=a.limit) if not a.invocable or core.node_runtime() else [])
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
