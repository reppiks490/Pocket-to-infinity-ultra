#!/usr/bin/env python3
"""Pocket ULTRA. Read-only catalog, approved smoke entrypoints and first-party offline calculations."""
import argparse
import hashlib
import heapq
from itertools import islice
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
import json
import re
import math
import time
import signal
import selectors
import os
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
CATALOG_MAX_CATEGORY_COUNT = 4096
CATALOG_MAX_CATEGORY_PAYLOAD_BYTES = 1024 * 1024
CATALOG_MAX_RECORD_ROWS = 1_000_000
CATALOG_MAX_INVOCATION_ROWS = 100_000
CATALOG_MAX_INVOCATION_PAYLOAD_BYTES = 32 * 1024 * 1024
CATALOG_MAX_IDENTITY_WORK_BYTES = 64 * 1024 * 1024
CATALOG_MAX_INVALID_ID_WORK_BYTES = 32 * 1024 * 1024


_CATALOG_CONTROL=re.compile(r"[\x00-\x1f\x7f-\x9f]")

def catalog_identity_valid(value):
    return int(isinstance(value, str) and bool(value.strip())
               and _CATALOG_CONTROL.search(value) is None)


def route_input_valid(value):
    if not isinstance(value, str) or len(value) > 4096 or not catalog_identity_valid(value):
        return False
    try:
        return len(value.encode("utf-8")) <= 4096
    except UnicodeError:
        return False


def route_label_valid(value):
    return int(value is None or (isinstance(value, str)
               and _CATALOG_CONTROL.search(value) is None))


# Computed binding columns must never be supplied by the catalog schema.
ROUTE_RESULT_ROWS = 512
ROUTE_RESULT_BYTES = 2 * 1024 * 1024
ROUTE_SQLITE_CELL_BYTES = 4 * 1024 * 1024
ROUTE_VM_INTERVAL = 1000
ROUTE_VM_CALLBACKS = 50_000

ROUTE_RESULT_ALIASES = frozenset(("_present", "_record_count", "_identity_count",
                                  "_invoke_count", "_base_idx", "_base_kind", "_name_count"))


SEARCH_RESULT_BYTES = 1024 * 1024
SEARCH_WIRE_BYTES = 2 * 1024 * 1024
SEARCH_SQLITE_CELL_BYTES = 4 * 1024 * 1024
SEARCH_VM_INTERVAL = 1000
SEARCH_VM_CALLBACKS = 50_000


def rows(sql, args=(), *, required_tables=(), route_alias_guard=False, search_budget=False):
    if not DB.is_file() or DB.resolve() != DB:
        raise Refusal("CATALOG_UNAVAILABLE", "Restore the verified body for registry records. Offline ULTRA tools remain available.", 4)
    with_db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5)
    with_db.row_factory = sqlite3.Row
    try:
        with_db.execute("PRAGMA trusted_schema=OFF")
        with_db.execute("PRAGMA query_only=ON")
        if route_alias_guard and search_budget:
            raise sqlite3.DatabaseError("Overlapping query budget profiles")
        if route_alias_guard:
            with_db.execute("PRAGMA temp_store=MEMORY")
            with_db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, ROUTE_SQLITE_CELL_BYTES)
            steps = iter(range(ROUTE_VM_CALLBACKS))
            with_db.set_progress_handler(lambda: next(steps, None) is None, ROUTE_VM_INTERVAL)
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


def cleanup_bridge_process(process):
    """Bound direct-child reap; distinguish unverified cleanup from success.

    Group signal plus direct-child wait is not a whole-process sandbox or
    proof that descendants did not escape the process group.
    """
    clean=True
    try:
        os.killpg(process.pid,signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError:
        clean=False
        try:process.kill()
        except OSError:pass
    for stream in (process.stdin,process.stdout,process.stderr):
        try:
            if stream is not None:stream.close()
        except (OSError,ValueError):clean=False
    try:process.wait(timeout=1)
    except (subprocess.TimeoutExpired,OSError,ValueError):clean=False
    if not clean:
        raise Refusal("BRIDGE_CLEANUP_UNVERIFIED","Pocket bridge cleanup could not be confirmed within its bounded grace.",4)


def close_bridge_selector(selector):
    try:selector.close()
    except (OSError,ValueError):
        raise Refusal("BRIDGE_CLEANUP_UNVERIFIED","Pocket bridge selector cleanup could not be confirmed.",4) from None


def bounded_bridge(argv, cwd, env, data, timeout=60, limit=core.LIMIT):
    """Bound combined process output and elapsed time; never expose stderr."""
    if os.name != "posix":
        raise Refusal("BRIDGE_UNAVAILABLE", "Bounded bridge execution requires POSIX process pipes.", 4)
    if (type(timeout) not in (int, float) or not 0 < timeout <= 900
            or type(limit) is not int or not 0 < limit <= core.LIMIT
            or type(data) is not bytes or len(data) > core.LIMIT):
        raise Refusal("INPUT_INVALID", "Invalid bridge bounds or request bytes.")
    deadline = time.monotonic() + timeout
    stdout = bytearray()
    total = sent = stdout_newlines = 0
    # Obtain the pipe selector before launching a child; setup failure must
    # not leave an unbounded subprocess context waiting for exit.
    try:
        sel = selectors.DefaultSelector()
    except (OSError,ValueError):
        raise Refusal("BRIDGE_UNAVAILABLE", "Pocket bridge pipe selector unavailable.", 4) from None
    if time.monotonic() >= deadline:
        close_bridge_selector(sel)
        raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out before process launch.", 124)
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True)
    except (OSError,ValueError):
        close_bridge_selector(sel)
        raise Refusal("BRIDGE_UNAVAILABLE", "Pocket bridge process could not start.", 4) from None
    except BaseException:
        close_bridge_selector(sel)
        raise
    p=process
    try:
        try:
            for stream, event, name in ((p.stdout, selectors.EVENT_READ, "stdout"),
                                         (p.stderr, selectors.EVENT_READ, "stderr"),
                                         (p.stdin, selectors.EVENT_WRITE, "stdin")):
                os.set_blocking(stream.fileno(), False)
                sel.register(stream, event, name)
            while sel.get_map():
                left = deadline - time.monotonic()
                if left <= 0:
                    raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out.", 124)
                for key, _ in sel.select(min(left, .1)):
                    # Readiness can arrive after the monotonic deadline, or
                    # processing an earlier ready pipe can exhaust the budget.
                    if time.monotonic() >= deadline:
                        raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out.", 124)
                    stream = key.fileobj
                    if key.data == "stdin":
                        try:
                            if sent < len(data):
                                sent += os.write(key.fd, data[sent:sent+65536])
                        except BlockingIOError:
                            continue
                        except BrokenPipeError:
                            raise Refusal("BRIDGE_INPUT_INCOMPLETE", "Bridge closed its input before request delivery completed.", 4) from None
                        if sent >= len(data):
                            sel.unregister(stream)
                            stream.close()
                    else:
                        try:
                            block = os.read(key.fd, min(65536, limit-total+1))
                        except BlockingIOError:
                            continue
                        if not block:
                            sel.unregister(stream)
                            stream.close()
                            continue
                        total += len(block)
                        if total > limit:
                            raise Refusal("OUTPUT_LIMIT", "Pocket bridge output exceeds the byte limit.", 4)
                        if key.data == "stdout":
                            stdout_newlines+=block.count(b"\n")
                            frames=stdout_newlines+int(not block.endswith(b"\n"))
                            if frames>MAX_BRIDGE_FRAMES:
                                raise Refusal("OUTPUT_LIMIT", "Pocket bridge output exceeds the frame limit.", 4)
                            stdout.extend(block)
            # Completion must be observed within the same absolute deadline,
            # even if all pipes closed and wait can return immediately.
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out.", 124)
            try:
                code = p.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out.", 124) from None
            if time.monotonic() >= deadline:
                raise Refusal("DEADLINE_EXCEEDED", "Pocket bridge timed out.", 124)
            return subprocess.CompletedProcess(argv, code, bytes(stdout), b"")
        except (OSError,ValueError,KeyError):
            # Post-spawn pipe/selector faults cannot certify a response.
            # Preserve cleanup below without exposing platform diagnostics.
            raise Refusal("BRIDGE_IO_FAILED", "Pocket bridge pipe I/O failed.", 4) from None
        finally:
            # Never rely on Popen.__exit__, which performs an unbounded
            # wait even after a failed signal/reap. The grace is separate
            # from the request completion deadline; refusal is not cleanup proof.
            cleanup_bridge_process(p)
    finally:
        close_bridge_selector(sel)


_BRIDGE_STRING_MARK = re.compile(r'["\\]')


def preflight_bridge_nodes(text,limit):
    """Count lexical value/key/container tokens before decoder allocation.

    For valid JSON this equals the ordinary-tree node count. This is not a
    syntax validator: malformed tokens still require the strict JSON decoder.
    """
    n=0;i=0;length=len(text);delimiters='{}[],: \t\r\n"'
    while i<length:
        ch=text[i]
        if ch in ' \t\r\n,]}:':
            i+=1;continue
        n+=1
        if n>limit:
            raise Refusal("INVALID_RESPONSE","Bridge JSON node budget exceeded before decoding.",4)
        i+=1
        if ch=='"':
            # Short strings retain the simple scan. For long quoted spans,
            # jump to the next quote/backslash with a linear disjoint marker
            # search, without materializing tokens or backtracking.
            short_end=min(i+32,length)
            closed=False;escapes=0
            while i<short_end:
                c=text[i];i+=1
                if c=='\\':i+=1;escapes+=1
                elif c=='"':
                    closed=True;break
            # Dense escaping makes per-marker calls more expensive than a
            # simple character walk. The prefix is only a cost heuristic,
            # never an admission or syntax decision.
            if not closed and escapes>=4:
                while i<length:
                    c=text[i];i+=1
                    if c=='\\':i+=1
                    elif c=='"':break
            elif not closed:
                while i<length:
                    marker=_BRIDGE_STRING_MARK.search(text,i)
                    if marker is None:
                        i=length;break
                    i=marker.end()
                    if marker[0]=='"':break
                    i+=1
        elif ch not in '{[':
            while i<length and text[i] not in delimiters:i+=1
    return n


_BRIDGE_DEPTH_MARK=re.compile(r'[{}\[\]"]')
_BRIDGE_EMPTY_CLOSE=re.compile(r'[ \t\r\n]*[}\]]')

def preflight_bridge_depth(text):
    """Bound JSON container depth without decoding or copying scalar text.

    A depth-100 container (101 open containers) can be empty; any child
    would exceed the existing tree limit. Quoted delimiters and escaped
    quotes do not affect depth. Full syntax validation remains downstream.
    """
    depth=0;i=0
    while True:
        mark=_BRIDGE_DEPTH_MARK.search(text,i)
        if mark is None:return
        i=mark.end();ch=mark[0]
        if ch=='"':
            while True:
                q=_BRIDGE_STRING_MARK.search(text,i)
                if q is None:return
                i=q.end()
                if q[0]=='"':break
                i+=1
        elif ch in '{[':
            depth+=1
            if depth>101 or (depth==101 and _BRIDGE_EMPTY_CLOSE.match(text,i) is None):
                raise Refusal("INVALID_RESPONSE","Bridge JSON depth exceeds the predecode limit.",4)
        else:
            depth=max(0,depth-1)


_BRIDGE_UNESCAPED_STRING=re.compile(r'"[^"]*"')

def bridge_shallow_depth_proven(text):
    # Bounded, escape-free input only. Removing whole quoted strings is
    # safe for a depth upper bound; strict syntax is still checked later.
    if len(text)>131072 or "\\" in text or text.count('"')%2:
        return False
    structural=_BRIDGE_UNESCAPED_STRING.sub("",text)
    upper=0
    for offset in range(0,len(structural),256):
        block=structural[offset:offset+256]
        opens=block.count("[")+block.count("{")
        closes=block.count("]")+block.count("}")
        if upper+opens>100:return False
        # Worst case for the clipped scanner: all closes precede opens.
        upper=max(upper+opens-closes,opens)
    return True


def bridge_node_admission(text,limit):
    """Skip exact lexical traversal only when a conservative bound fits.

    Every parsed node consumes a distinct character. In addition, a JSON
    tree's root is one node; each opening container allows at most one
    first child, commas allow subsequent siblings, and colons allow object
    values. Counts inside quoted strings can only increase this bound.
    The same upper bound covers any prefix parsed before a syntax error.
    Neither bound validates syntax or replaces strict post-parse checking.
    """
    # Even when node admission can use a conservative fast bound, an
    # excessive nesting depth must not reach the decoder. Opening counts
    # are a safe upper bound; only potentially deep input needs a scan.
    openings=text.count('[')+text.count('{')
    if openings>100 and not bridge_shallow_depth_proven(text):
        preflight_bridge_depth(text)
    if len(text)<=limit:
        return
    upper=1+text.count(',')
    if upper<=limit:
        upper+=openings+text.count(':')
        if upper<=limit:
            return
    preflight_bridge_nodes(text,limit)


def strict_bridge_json(data, *, node_budget=None):
    def unique(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise Refusal("INVALID_RESPONSE", "Bridge JSON contains duplicate keys.", 4)
        return value

    def constant(_):
        raise Refusal("INVALID_RESPONSE", "Bridge JSON contains a nonfinite number.", 4)

    # The direct helper also enforces a raw UTF-8 frame cap. The transport
    # already caps its aggregate output, but callers may supply a string or
    # a single standalone frame. Charge before JSON decoder allocation.
    raw_bytes=type(data) is bytes
    if raw_bytes:
        if len(data)>MAX_BRIDGE_RAW_BYTES:
            raise Refusal("INVALID_RESPONSE", "Bridge response exceeds the raw byte limit.", 4)
        try:
            data = data.decode("utf-8", errors="strict")
        except UnicodeError:
            raise Refusal("INVALID_RESPONSE", "Bridge response must be UTF-8.") from None
    def finite_decimal(raw):
        # Validate the literal before binary float conversion can silently
        # collapse a different value into an apparently matching receipt.
        # This is decimal display-roundtrip identity, not exact binary math.
        if len(raw)>MAX_BRIDGE_DECIMAL_LITERAL_BYTES:
            raise Refusal("INVALID_RESPONSE", "Bridge JSON decimal literal exceeds the length limit.", 4)
        try:
            number = float(raw)
            if math.isfinite(number) and Decimal(raw) == Decimal(str(number)):
                return number
        except (InvalidOperation, ValueError, OverflowError):
            pass
        raise Refusal("INVALID_RESPONSE", "Bridge JSON number is nonfinite or loses decimal precision.", 4)

    def bounded_integer(raw):
        # Python int(-0) erases a wire distinction observable by other
        # JSON consumers. Refuse rather than certify a changed receipt.
        # Signed decimal zero remains a distinct float and is preserved.
        if raw=="-0":
            raise Refusal("INVALID_RESPONSE", "Bridge JSON integer negative zero cannot be preserved.", 4)
        if len(raw)-(raw.startswith("-"))>MAX_BRIDGE_INTEGER_LITERAL_DIGITS:
            raise Refusal("INVALID_RESPONSE", "Bridge JSON integer literal exceeds the digit limit.", 4)
        return int(raw)

    if type(data) is not str:
        raise Refusal("INVALID_RESPONSE","Bridge response must be UTF-8 text.",4)
    if len(data)>MAX_BRIDGE_RAW_BYTES:
        raise Refusal("INVALID_RESPONSE","Bridge response exceeds the raw byte limit.",4)
    if not raw_bytes and len(data)>MAX_BRIDGE_RAW_BYTES//4:
        size=0
        try:
            for i in range(0,len(data),16384):
                size+=len(data[i:i+16384].encode("utf-8",errors="strict"))
                if size>MAX_BRIDGE_RAW_BYTES:
                    raise Refusal("INVALID_RESPONSE","Bridge response exceeds the raw byte limit.",4)
        except UnicodeError:
            raise Refusal("INVALID_RESPONSE","Bridge response must be UTF-8.",4) from None
    bridge_node_admission(data,MAX_BRIDGE_JSON_NODES if node_budget is None else min(MAX_BRIDGE_JSON_NODES,node_budget.remaining))
    try:
        value = json.loads(data, object_pairs_hook=unique, parse_constant=constant,
                           parse_float=finite_decimal,parse_int=bounded_integer)
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise Refusal("INVALID_RESPONSE","Bridge response is not an ordinary JSON receipt.",4) from None
    try:
        used=validate_bridge_data(value,node_limit=None if node_budget is None else node_budget.remaining)
        if node_budget is not None:node_budget.remaining-=used
        # Ordinary finite JSON and Unicode scalar validity were checked in
        # the bounded traversal. Do not allocate a complete escaped frame
        # just to repeat that validation.
    except (ValueError, OverflowError, RecursionError):
        raise Refusal("INVALID_RESPONSE", "Bridge JSON is not a finite receipt.", 4) from None
    return value


MAX_BRIDGE_RAW_BYTES = core.LIMIT
MAX_BRIDGE_DECIMAL_LITERAL_BYTES = 4096
MAX_BRIDGE_INTEGER_LITERAL_DIGITS = 4300
MAX_BRIDGE_JSON_NODES = 50_000
MAX_BRIDGE_RESPONSE_NODES = 100_000

class BridgeResponseNodeBudget:
    def __init__(self):
        self.remaining=MAX_BRIDGE_RESPONSE_NODES
MAX_BRIDGE_TEXT_BYTES = core.LIMIT
# Preserve exact Python JSON integers within the ordinary decimal conversion
# envelope; cross-language consumers still need their own exact-number schema.
MAX_BRIDGE_INTEGER_MAGNITUDE = 10**4300


class BridgeTextBudget(ValueError):
    pass


def validate_bridge_data(value, depth=0, *, node_limit=None):
    # Bound caller-owned traversal before serialization and parsed response
    # traversal before publication. Raw receive bytes are separately capped;
    # this does not claim a bound on json.loads allocation.
    limit=MAX_BRIDGE_JSON_NODES if node_limit is None else min(MAX_BRIDGE_JSON_NODES,node_limit)
    pending=[(value,depth)]
    seen=0
    text_bytes=0
    def check_text(text):
        nonlocal text_bytes
        if len(text)>MAX_BRIDGE_TEXT_BYTES-text_bytes:
            raise BridgeTextBudget("request scalar text budget")
        # Encode small slices, not a potentially oversized caller-owned string.
        for start in range(0,len(text),16384):
            text_bytes+=len(text[start:start+16384].encode("utf-8",errors="strict"))
            if text_bytes>MAX_BRIDGE_TEXT_BYTES:
                raise BridgeTextBudget("request scalar text budget")
    while pending:
        item,level=pending.pop()
        seen+=1
        if level>100 or seen>limit:
            raise ValueError("request depth or node budget")
        if type(item) is dict:
            if seen+len(pending)+2*len(item)>limit:
                raise ValueError("request node budget")
            for key,child in item.items():
                if type(key) is not str:
                    raise ValueError("request key")
                check_text(key)
                seen+=1
                pending.append((child,level+1))
        elif type(item) is list:
            if seen+len(pending)+len(item)>limit:
                raise ValueError("request node budget")
            pending.extend((child,level+1) for child in item)
        elif type(item) is str:
            check_text(item)
        elif type(item) is int:
            if item>=MAX_BRIDGE_INTEGER_MAGNITUDE or item<=-MAX_BRIDGE_INTEGER_MAGNITUDE:
                raise ValueError("request integer digit budget")
        elif type(item) is float:
            if not math.isfinite(item):
                raise ValueError("nonfinite request number")
        elif type(item) not in (bool,type(None)):
            raise ValueError("request type")
    return seen


class BridgeWireBudget(ValueError):
    pass


def admit_bridge_request_wire(messages, limit):
    """Measure default ASCII JSON plus LF frames before allocating the wire.

    Called after ordinary-JSON validation. Escape only bounded scalar slices;
    do not create a complete escaped string or request to discover overflow.
    The existing final byte check remains authoritative.
    """
    if type(limit) is not int or limit<0:
        raise ValueError("invalid bridge wire budget")
    used=0
    def charge(size):
        nonlocal used
        used+=size
        if used>limit:raise BridgeWireBudget("bridge request wire budget")
    def text_size(value):
        charge(2)
        for start in range(0,len(value),16384):
            charge(len(json.encoder.encode_basestring_ascii(value[start:start+16384]))-2)
    def visit(value):
        kind=type(value)
        if kind is dict:
            charge(2+2*max(0,len(value)-1)+2*len(value))
            for key,child in value.items():
                text_size(key);visit(child)
        elif kind is list:
            charge(2+2*max(0,len(value)-1))
            for child in value:visit(child)
        elif kind is str:text_size(value)
        elif kind is int:charge(len(str(value)))
        elif kind is float:charge(len(repr(value)))
        elif kind is bool:charge(4 if value else 5)
        elif value is None:charge(4)
        else:raise ValueError("unvalidated bridge wire value")
    for message in messages:
        charge(1);visit(message)
    return used


def same_bridge_json(left,right):
    """Exact typed equality of already validated ordinary JSON values.

    Preserve canonical JSON distinctions (including int/float/bool and
    signed zero) without serializing both entire receipts.
    """
    pending=[(left,right)]
    while pending:
        a,b=pending.pop();kind=type(a)
        if kind is not type(b):return False
        if kind is dict:
            if a.keys()!=b.keys():return False
            pending.extend((a[key],b[key]) for key in a)
        elif kind is list:
            if len(a)!=len(b):return False
            pending.extend(zip(a,b))
        elif kind is float:
            if repr(a)!=repr(b):return False
        elif kind in (str,int,bool,type(None)):
            if a!=b:return False
        else:return False
    return True


_BRIDGE_SCALAR_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?\Z")


def bridge_standalone_scalar_text(raw):
    """Recognize standalone JSON scalar-shaped text without numeric decode.

    Structured tool results must be objects/lists. An entire scalar text
    alongside one is ambiguous evidence, not an ordinary human summary.
    A quoted phrase embedded in prose remains ordinary human text.
    """
    value=raw.strip().lstrip("\ufeff").strip()
    if value in ("true","false","null","NaN","Infinity","-Infinity"):
        return True
    if _BRIDGE_SCALAR_NUMBER.fullmatch(value) is not None:
        return True
    if not value.startswith('"'):return False
    i=1
    while i<len(value):
        ch=value[i]
        if ch=='"':return i==len(value)-1
        if ord(ch)<32:return False
        if ch=="\\":
            i+=1
            if i>=len(value):return False
            escape=value[i]
            if escape=="u":
                if i+4>=len(value) or any(c not in "0123456789abcdefABCDEF" for c in value[i+1:i+5]):return False
                i+=4
            elif escape not in '"\\/bfnrt':return False
        i+=1
    return False


def bridge_protocol_label(value):
    if (type(value) is not str or not value.strip() or len(value)>4096
            or any(ord(c)<32 or 127<=ord(c)<=159 for c in value)):
        return False
    try:
        return len(value.encode("utf-8"))<=4096
    except UnicodeError:
        return False


MAX_BRIDGE_FRAMES = 4096


def bridge_physical_frames(raw):
    """Yield strict LF/CRLF/EOF frames individually; no split-list allocation."""
    start=0
    while start<len(raw):
        end=raw.find(b"\n",start)
        if end==-1:
            line=raw[start:];start=len(raw)
        else:
            line=raw[start:end];start=end+1
            if line.endswith(b"\r"):line=line[:-1]
        if b"\r" in line:
            raise Refusal("INVALID_RESPONSE","Bridge stdout had an invalid physical frame boundary.",4)
        if line.strip(b" \t"):yield line


def mcp_call(tool, arguments):
    # A tools/call envelope has a named tool and an argument object.
    if (type(tool) is not str or not tool.strip() or len(tool)>4096
            or any(ord(c)<32 or 127<=ord(c)<=159 for c in tool)
            or type(arguments) is not dict):
        raise Refusal("INPUT_INVALID", "Bridge call requires a nonblank tool name and argument object.")
    try:
        if len(tool.encode("utf-8"))>4096:
            raise ValueError("tool name byte limit")
    except (ValueError, UnicodeError):
        raise Refusal("INPUT_INVALID", "Bridge tool name must be bounded UTF-8.") from None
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
    try:
        validate_bridge_data(msgs)
        admit_bridge_request_wire(msgs,core.LIMIT)
        data = "".join(json.dumps(m, allow_nan=False) + "\n" for m in msgs).encode("utf-8")
    except BridgeTextBudget:
        raise Refusal("INPUT_LIMIT", "Bridge scalar text budget exceeded.") from None
    except BridgeWireBudget:
        raise Refusal("INPUT_LIMIT", "Bridge request too large.") from None
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise Refusal("INPUT_INVALID", "Bridge request must be finite serializable JSON.") from None
    if len(data) > core.LIMIT:
        raise Refusal("INPUT_LIMIT", "Bridge request too large.")
    # Use a private disposable home, including when the host has cloud config files.
    try:
        temporary_home=tempfile.TemporaryDirectory(prefix=".pocket-", dir=ROOT)
    except (OSError,ValueError):
        raise Refusal("BRIDGE_UNAVAILABLE","Pocket bridge disposable home could not be created.",4) from None
    try:
        home=temporary_home.name
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home, "TMPDIR": home, "LANG": "C.UTF-8"}
        p = bounded_bridge([sys.executable, "-I", "-B", str(path)], APP, env, data)
    finally:
        # A response cannot be published if disposal failed. Refusal does
        # not prove complete cleanup or bound arbitrary directory contents.
        try:
            temporary_home.cleanup()
            # Observe absence without following a replacement link. This
            # remains a point-in-time check, not continuous filesystem proof.
            try:Path(home).lstat()
            except FileNotFoundError:pass
            else:raise OSError("disposable home still present")
        except (OSError,ValueError):
            raise Refusal("BRIDGE_CLEANUP_UNVERIFIED","Pocket bridge disposable home cleanup could not be confirmed.",4) from None
    # Keep the receive boundary independently accountable even if the
    # transport adapter returns a malformed completion or violates its cap.
    if (type(p) is not subprocess.CompletedProcess or type(getattr(p,"returncode",None)) is not int
            or type(getattr(p,"stdout",None)) is not bytes or type(getattr(p,"stderr",None)) is not bytes
            or p.stderr!=b""):
        # The bounded adapter always redacts stderr; a different completion
        # shape cannot attest to that boundary. Never expose its contents.
        raise Refusal("INVALID_RESPONSE","Bridge completion has an invalid receipt shape.",4)
    if p.returncode:
        raise Refusal("BRIDGE_FAILED", "No unique successful bridge reply.", 4)
    if len(p.stdout)>core.LIMIT:
        raise Refusal("OUTPUT_LIMIT","Pocket bridge aggregate output exceeds the byte limit.",4)
    node_budget=BridgeResponseNodeBudget()
    replies = []
    initialized = False
    # Physical frames are LF-delimited, optionally CRLF. Keep the existing
    # final EOF frame compatibility, but never treat a bare CR as a delimiter.
    frame_count = p.stdout.count(b"\n") + bool(p.stdout and not p.stdout.endswith(b"\n"))
    if frame_count > MAX_BRIDGE_FRAMES:
        raise Refusal("OUTPUT_LIMIT", "Pocket bridge output exceeds the frame limit.", 4)
    for line in bridge_physical_frames(p.stdout):
        try:
            msg = strict_bridge_json(line,node_budget=node_budget)
        except (ValueError, TypeError, RecursionError):
            raise Refusal("INVALID_RESPONSE", "Bridge stdout contained an invalid JSON-RPC frame.", 4) from None
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            raise Refusal("INVALID_RESPONSE", "Bridge stdout contained an invalid JSON-RPC frame.", 4)
        if "id" not in msg:
            if (not bridge_protocol_label(msg.get("method")) or "result" in msg or "error" in msg
                    or ("params" in msg and not isinstance(msg["params"], (dict, list)))):
                raise Refusal("INVALID_RESPONSE", "Bridge notification is not a valid protocol frame.", 4)
            continue
        response_id = msg["id"]
        if type(response_id) is not int or response_id not in (1, 2) or "method" in msg or (("result" in msg) == ("error" in msg)):
            raise Refusal("INVALID_RESPONSE", "Bridge response has an unexpected ID or shape.", 4)
        if response_id == 1:
            # Preserve the separately supported legacy no-initialize-output
            # case, but an explicit negotiation must be timely and match the
            # one protocol revision this client offered.
            if (initialized or replies or "error" in msg or not isinstance(msg["result"], dict)
                    or msg["result"].get("protocolVersion") != msgs[0]["params"]["protocolVersion"]):
                raise Refusal("BRIDGE_FAILED", "Bridge initialization did not produce a unique, compatible, ordered reply.", 4)
            # The legacy minimal response may omit metadata. Explicitly
            # supplied negotiation fields must nonetheless be well typed;
            # server-provided instructions are data, never authority.
            negotiation=msg["result"]
            info=negotiation.get("serverInfo")
            if (("capabilities" in negotiation and type(negotiation["capabilities"]) is not dict)
                    or ("serverInfo" in negotiation and
                        (type(info) is not dict or not bridge_protocol_label(info.get("name"))
                         or not bridge_protocol_label(info.get("version"))))
                    or ("instructions" in negotiation and type(negotiation["instructions"]) is not str)):
                raise Refusal("BRIDGE_FAILED","Bridge initialization metadata is malformed.",4)
            capabilities=negotiation.get("capabilities",{})
            if "tools" in capabilities:
                tools=capabilities["tools"]
                if (type(tools) is not dict or
                        ("listChanged" in tools and type(tools["listChanged"]) is not bool)):
                    raise Refusal("BRIDGE_FAILED","Bridge tool capability metadata is malformed.",4)
            initialized = True
        else:
            if replies or "error" in msg:
                raise Refusal("BRIDGE_FAILED", "No unique successful bridge reply.", 4)
            replies.append(msg)
    if len(replies) != 1:
        raise Refusal("BRIDGE_FAILED", "No unique successful bridge reply.", 4)
    value = replies[0].get("result")
    if isinstance(value, dict) and "isError" in value and type(value["isError"]) is not bool:
        raise Refusal("INVALID_RESPONSE", "Bridge error state must be boolean.", 4)
    if not isinstance(value, dict) or value.get("isError"):
        raise Refusal("BRIDGE_REFUSED", "Bridge declined the request.")
    result = value.get("structuredContent")
    if "structuredContent" not in value:
        try:
            content = value["content"]
            if (not isinstance(content, list) or len(content) != 1
                    or not isinstance(content[0], dict)
                    or content[0].get("type", "text") != "text"
                    or not isinstance(content[0].get("text"), str)):
                raise ValueError()
            result = strict_bridge_json(content[0]["text"],node_budget=node_budget)
        except (ValueError, TypeError, KeyError, IndexError):
            raise Refusal("INVALID_RESPONSE", "Bridge returned malformed content.", 4) from None
    if not isinstance(result, (dict, list)):
        raise Refusal("INVALID_RESPONSE", "Expected a JSON object or list.", 4)
    # The bounded raw receive cap does not bound ASCII escape expansion
    # during CLI publication. Measure the complete result plus its newline
    # before returning it to an output encoder, keeping the same wire cap.
    try:admit_bridge_request_wire([result],core.LIMIT)
    except BridgeWireBudget:
        raise Refusal("OUTPUT_LIMIT", "Bridge result exceeds the JSON output byte limit.", 4) from None
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise Refusal("INVALID_RESPONSE", "Bridge result cannot be represented as finite JSON.", 4) from None
    if "structuredContent" in value and "content" in value:
        # Backward-compatible JSON text must not contradict the structured
        # receipt. Human summaries are never treated as execution evidence.
        if not isinstance(value["content"], list):
            raise Refusal("INVALID_RESPONSE", "Bridge content envelope is malformed.", 4)
        for item in value["content"]:
            if not isinstance(item, dict):
                raise Refusal("INVALID_RESPONSE", "Bridge content envelope is malformed.", 4)
            content_type=item.get("type", "text")
            if not bridge_protocol_label(content_type):
                raise Refusal("INVALID_RESPONSE", "Bridge content type label is malformed.", 4)
            if content_type != "text":
                continue
            raw = item.get("text")
            if not isinstance(raw, str):
                raise Refusal("INVALID_RESPONSE", "Bridge text content is malformed.", 4)
            if not re.match(r"^[\s\ufeff]*[\[{]",raw):
                if bridge_standalone_scalar_text(raw):
                    raise Refusal("INVALID_RESPONSE","Bridge structured and scalar text receipts disagree.",4)
                continue
            try:
                text_result = strict_bridge_json(raw,node_budget=node_budget)
                if not same_bridge_json(text_result,result):
                    raise ValueError()
            except (ValueError, TypeError, RecursionError, OverflowError):
                raise Refusal("INVALID_RESPONSE", "Bridge structured and JSON text receipts disagree.", 4) from None
    return result


CATALOG_RESERVED_KIND_LABELS=frozenset(("catalog_available","catalog_status",
    "bridge_present","offline","total","executable","references","registry"))

def catalog_kind_valid(kind):
    return catalog_identity_valid(kind) and kind not in CATALOG_RESERVED_KIND_LABELS


@contextmanager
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
        invalid_id_bytes=0
        for table,columns in (("records",record_columns),("invoke_registry",invoke_columns)):
            if "idx" in columns:
                invalid_id_bytes+=db.execute(f"SELECT coalesce(sum(length(CAST(idx AS BLOB))),0) FROM {table} WHERE typeof(idx) IN ('text','blob')").fetchone()[0]
                if invalid_id_bytes>CATALOG_MAX_INVALID_ID_WORK_BYTES:
                    raise ValueError("Catalog invalid stored ID payload budget exceeded")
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
        refs=(dict(row) for row in db.execute("SELECT "+projection+" FROM invoke_registry"))
        yield counts, refs, matched, record_health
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
        with catalog_counts_and_refs() as (counts, refs, matched, record_health):
            if any(not isinstance(k, str) or not k.strip() or k in result
                   or _CATALOG_CONTROL.search(k) is not None for k in counts):
                raise ValueError("Invalid catalog kind")
            classes = Counter()
            valid = set()
            invalid_metadata = 0
            refs_count = 0
            for rec in refs:
                refs_count += 1
                metadata_ok = all(rec.get(k) is None or isinstance(rec[k], str)
                                  for k in ("invoke_status", "installed_path", "entrypoint", "blocker"))
                if metadata_ok:
                    metadata_ok = not any(_CATALOG_CONTROL.search(rec.get(k) or "") is not None
                            for k in ("invoke_status", "installed_path"))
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
    result["registry"] = {"rows": refs_count, "classes": dict(classes),
                          "identity_status": "checked" if matched is not None else "unavailable",
                          **record_health,
                          "metadata_invalid_rows": invalid_metadata,
                          "identity_matched_rows": len(matched) if matched is not None else None,
                          "identity_unmatched_or_ambiguous_rows": refs_count-len(matched) if matched is not None else None,
                          "distinct_valid_smoke_paths": len(valid) if matched is not None else None, "dispatched": 0}
    result["catalog_available"] = True
    result["catalog_status"] = "ready"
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


def validate_discovery_kind(kind):
    if kind is None:return
    if type(kind) is not str or len(kind)>4096 or not catalog_identity_valid(kind):
        raise Refusal("INPUT_INVALID","Search kind must be bounded nonblank UTF-8 text without controls.")
    try:
        if len(kind.encode("utf-8"))>4096:raise ValueError()
    except (ValueError,UnicodeError):
        raise Refusal("INPUT_INVALID","Search kind must be bounded valid UTF-8 text.") from None


def descriptor_snapshot_digest(descriptors):
    """Hash exactly the canonical array bytes without allocating the array text."""
    enc=json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True)
    digest=hashlib.sha256()
    digest.update(b"[")
    for index,descriptor in enumerate(sorted(descriptors,key=lambda t:t["id"])):
        if index:digest.update(b",")
        digest.update(enc.encode(descriptor).encode("ascii"))
    digest.update(b"]")
    return digest.hexdigest()


def local_rows(query="", kind=None, *, limit=None):
    validate_discovery_query(query)
    validate_discovery_kind(kind)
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
        snapshot=descriptor_snapshot_digest(descriptors)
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
    chunks=["["]
    for index,row in enumerate(selected):
        encoded=json.dumps(row,ensure_ascii=True,allow_nan=False)
        wire_bytes+=len(encoded)+(2 if index else 0)
        if wire_bytes>SEARCH_WIRE_BYTES:
            raise Refusal("CATALOG_QUERY_FAILED","Combined search result exceeds JSON output budget.",4)
        if index:chunks.append(", ")
        chunks.append(encoded)
    if wire_bytes>SEARCH_WIRE_BYTES:
        raise Refusal("CATALOG_QUERY_FAILED","Combined search result exceeds JSON output budget.",4)
    chunks.append("]\n")
    sys.stdout.writelines(chunks)
    return 0


def validate_search_input(a):
    if type(a.limit) is not int or not 1 <= a.limit <= 500:
        raise Refusal("INVALID_LIMIT", "Use a limit of 1 to 500.")
    validate_discovery_query(a.query)
    validate_discovery_kind(a.kind)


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
        if reported in ("PLANNED","SHAPE_CHECKED","EXECUTED"):
            attempts=result.get("attempts")
            retries=result.get("retries")
            present_attempts="attempts" in result; present_retries="retries" in result
            bad_counter=any(type(result[k]) is not int or result[k]<0 for k in ("attempts","retries") if k in result)
            if (bad_counter or (not run and ((present_attempts and attempts!=0) or (present_retries and retries!=0)))
                    or (run and present_attempts and attempts==0)
                    or (run and present_attempts and present_retries and retries>=attempts)):
                raise Refusal("BRIDGE_ATTEMPT_CONFLICT","Bridge success receipt contains contradictory attempt counters.",3)
        if reported in ("PLANNED","SHAPE_CHECKED","EXECUTED"):
            # Canonical receipt counter fields, as declared by the offline
            # engine. Keep the separately recognized earlier candidate aliases.
            aa="attempt_count";rr="retry_count"
            if (any(type(result[k]) is not int or result[k]<0 for k in (aa,rr) if k in result)
                or (not run and any(result[k]!=0 for k in (aa,rr) if k in result))
                or (run and aa in result and result[aa]==0)
                or (run and aa in result and rr in result and result[rr]>=result[aa])
                or any(k in result and alias in result and result[k]!=result[alias]
                       for k,alias in ((aa,"attempts"),(rr,"retries")))):
                raise Refusal("BRIDGE_ATTEMPT_CONFLICT","Bridge success receipt contains contradictory attempt counters.",3)
            for key in ("input_sha256","result_sha256","file_sha256"):
                if key in result and (type(result[key]) is not str or re.fullmatch(r"[0-9a-fA-F]{64}",result[key]) is None):
                    raise Refusal("BRIDGE_PROVENANCE_CONFLICT","Bridge success receipt has malformed digest shape.",3)
            if ("bytes" in result and (type(result["bytes"]) is not int or result["bytes"]<0)
                or "validated_output" in result and type(result["validated_output"]) is not bool):
                raise Refusal("BRIDGE_PROVENANCE_CONFLICT","Bridge success receipt has malformed output evidence.",3)
            if not run and any(k in result for k in ("result_sha256","file_sha256","bytes","validated_output")):
                raise Refusal("BRIDGE_PROVENANCE_CONFLICT","Bridge plan receipt includes execution result evidence.",3)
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


def active_repair_flag_bounds(rows,active,matched,metadata_valid,affected,*,inspected_paths=0):
    """Exact defect-flag bounds conditional on an affected-active-row count."""
    overlap=active_overlap_bounds(rows,active,matched,metadata_valid,inspected_paths=inspected_paths)
    if overlap is None or type(affected)is not int:return None
    support=active-affected
    if not overlap[0]<=support<=overlap[1]:return None
    outside=rows-active
    xlo=max(0,matched-outside-support); xhi=min(affected,matched-support)
    ylo=max(0,metadata_valid-outside-support); yhi=min(affected,metadata_valid-support)
    if xlo>xhi or ylo>yhi or xlo+ylo>affected:return None
    return 2*affected-min(affected,xhi+yhi),2*affected-xlo-ylo


def active_joint_partition_bounds(rows,active,matched,metadata_valid,affected,flags,*,inspected_paths=0):
    possible=active_repair_flag_bounds(rows,active,matched,metadata_valid,affected,inspected_paths=inspected_paths)
    if possible is None or type(flags)is not int or not possible[0]<=flags<=possible[1]:return None
    support=active-affected
    both=flags-affected
    single=affected-both
    outside=rows-active
    xlo=max(0,matched-outside-support);xhi=min(affected,matched-support)
    ylo=max(0,metadata_valid-outside-support);yhi=min(affected,metadata_valid-support)
    low=max(xlo,single-yhi);high=min(xhi,single-ylo)
    if low>high:return None
    return {"supporting":(support,support),"metadata_only":(low,high),
            "identity_only":(single-high,single-low),"both":(both,both)}


def active_repair_profile(rows,active,matched,metadata_valid,*,inspected_paths=0):
    overlap=active_overlap_bounds(rows,active,matched,metadata_valid,inspected_paths=inspected_paths)
    if overlap is None:return None
    lo,hi=active-overlap[1],active-overlap[0]
    # Total defect flags are two active-set defects (separate checks); reserve
    # the witnessed supporting rows, so both failures can occur elsewhere.
    minflags=max(0,active-matched)+max(0,active-metadata_valid)
    maxflags=min(active-inspected_paths,rows-matched)+min(active-inspected_paths,rows-metadata_valid)
    return {"affected_active_rows":(lo,hi),"defect_flags":(minflags,maxflags)}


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


def numeric_support_partition(rows,active,matched,metadata_valid,numeric_bounds,support=None,*,inspected_paths=0):
    inside=joint_numeric_overlap_bounds(rows,active,matched,metadata_valid,numeric_bounds,inspected_paths=inspected_paths)
    if inside is None:return None
    lo,hi=numeric_bounds
    outside=joint_numeric_overlap_bounds(rows,active,matched,metadata_valid,(matched-hi,matched-lo),inspected_paths=inspected_paths)
    if support is None:return {"inside":inside,"outside":outside}
    overlap=active_overlap_bounds(rows,active,matched,metadata_valid,inspected_paths=inspected_paths)
    if type(support)is not int or not overlap[0]<=support<=overlap[1]:return None
    low=max(0,support-(matched-lo));high=min(support,hi)
    if low>high:return None
    return {"inside":(low,high),"outside":(support-high,support-low)}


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
            profile=(active_repair_profile(row_count,classes.get("declared_active",0),matched,
                                           row_count-malformed,inspected_paths=inspected_paths)
                     if overlap is not None else None)
            if profile is None:
                print("Active defect profile: unknown")
            else:
                a0,a1=profile["affected_active_rows"]; f0,f1=profile["defect_flags"]
                print(f"Active defect profile: affected rows {a0}–{a1}; failed checks {f0}–{f1} (aggregate bounds, not repair effort)")
            joint=(joint_numeric_overlap_bounds(row_count,classes.get("declared_active",0),matched,
                                                 row_count-malformed,bounds,inspected_paths=inspected_paths)
                   if overlap is not None and bounds is not None else None)
            if joint is None:
                print("Active matched metadata-valid IDs within numeric grammar: unknown")
            else:
                print(f"Active matched metadata-valid IDs within numeric grammar: {joint[0]}–{joint[1]} (aggregate bounds only)")
            numeric_parts=(numeric_support_partition(row_count,classes.get("declared_active",0),matched,
                                row_count-malformed,bounds,inspected_paths=inspected_paths) if joint is not None else None)
            if numeric_parts is None:
                print("Active matched metadata-valid IDs outside numeric grammar: unknown")
            else:
                lo,hi=numeric_parts["outside"]
                print(f"Active matched metadata-valid IDs outside numeric grammar: {lo}–{hi} (aggregate bounds only)")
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
        validate_search_input(a)
        validate_discovery_query(a.query)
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
            return output(local_rows(a.query, limit=a.limit))
        bridge=APP/"MCPLaunch.py"
        try:
            info=bridge.lstat()
        except FileNotFoundError:
            return output(local_rows(a.query, limit=a.limit))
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
            return output(local_rows(kind=a.kind, limit=a.limit) if not a.invocable or core.node_runtime() else [])
        try:
            catalog_info=DB.lstat()
        except FileNotFoundError:
            return output(local_rows(kind=a.kind, limit=a.limit) if not a.invocable or core.node_runtime() else [])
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
