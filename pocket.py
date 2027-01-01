#!/usr/bin/env python3
"""Pocket ULTRA. Read-only catalog, approved smoke entrypoints and first-party offline calculations."""
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import json
import math
import os
import re
from pathlib import Path
import selectors
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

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
    if openings>100:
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


def bridge_protocol_label(value):
    if (type(value) is not str or not value.strip() or len(value)>4096
            or any(ord(c)<32 or 127<=ord(c)<=159 for c in value)):
        return False
    try:
        return len(value.encode("utf-8"))<=4096
    except UnicodeError:
        return False


MAX_BRIDGE_FRAMES = 4096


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
    lines = p.stdout.split(b"\n")
    for index, line in enumerate(lines):
        if index < len(lines)-1 and line.endswith(b"\r"):
            line = line[:-1]
        if b"\r" in line:
            raise Refusal("INVALID_RESPONSE", "Bridge stdout had an invalid physical frame boundary.", 4)
        if not line.strip(b" \t"):
            continue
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
            if not raw.lstrip().startswith(("{", "[")):
                continue
            try:
                text_result = strict_bridge_json(raw,node_budget=node_budget)
                if not same_bridge_json(text_result,result):
                    raise ValueError()
            except (ValueError, TypeError, RecursionError, OverflowError):
                raise Refusal("INVALID_RESPONSE", "Bridge structured and JSON text receipts disagree.", 4) from None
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
