"""Strict scoped parser for known reviewed offline verifier logs.

Counts and identity comparison only, not log authenticity or actual execution
authority. Resource warnings explicitly distinguish pass from clean pass.
"""
import hashlib
import json
import re

MAX_BYTES=4*1024*1024
MAX_LINES=40000
TEST=re.compile(r"^(test_[A-Za-z0-9_]+) \(([A-Za-z0-9_.]+)\) \.\.\. (.*)$")
RAN=re.compile(r"^Ran ([0-9]+) tests? in ([0-9]+(?:\.[0-9]+)?)s$")
PACK=re.compile(r"^([a-z]+) ([0-9]+) examples, independent checks, null, unknown-field and negative cases PASS$")
LEDGER=re.compile(r"^Verified ([0-9]+) offline executions and ([0-9]+) negative controls against the ledger\.$")
WARN=re.compile(r"^(?:[^\r\n]+\.py|<[^<>]+>):[1-9][0-9]*: ResourceWarning: unclosed database in <[^\r\n]+>$")
TRACE="ResourceWarning: Enable tracemalloc to get the object allocation traceback"

def need(ok,reason):
    if not ok:raise ValueError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()

def parse(raw,*,expected_tests,expected_packs,expected_pairs):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"bounded log bytes required")
    need(type(expected_tests) is int and 1<=expected_tests<=MAX_LINES and type(expected_pairs) is int and 0<=expected_pairs<=MAX_LINES
         and type(expected_packs) is dict and 0<len(expected_packs)<=32 and all(type(k) is str and type(v) is int and v>=0 for k,v in expected_packs.items()),
         "explicit expected counts required")
    try:text=raw.decode("utf-8").replace("\r\n","\n")
    except UnicodeError:raise ValueError("invalid log text") from None
    # Only physical LF/CRLF is a reviewed line boundary. Do not let the
    # general Unicode splitlines() method convert control text into receipts.
    need(not any(ch in text for ch in "\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"),
         "unsupported log line separator")
    lines=text.split("\n")
    need(len(lines)<=MAX_LINES,"log line limit")
    ids=set();warnings=0;pending=None;seen_sep=False;ran=None;ok=False;packs={};pairs=None
    warning_source_allowed=False;warning_trace_allowed=False
    for line in lines:
        if not line:continue
        if pending is not None:
            if WARN.fullmatch(line):
                warnings+=1;warning_source_allowed=True;warning_trace_allowed=True;continue
            if warning_source_allowed and line.startswith("  "):
                warning_source_allowed=False;continue
            if warning_trace_allowed and line==TRACE:
                warning_trace_allowed=False;warning_source_allowed=False;continue
            need(line=="ok","pending test result incomplete or failed")
            ids.add(pending);pending=None;continue
        if not seen_sep:
            match=TEST.fullmatch(line)
            if match:
                method,name,remainder=match.groups()
                need(name.rsplit(".",1)[-1]==method and name not in ids,"duplicate or malformed test identity")
                if remainder=="ok":ids.add(name)
                elif WARN.fullmatch(remainder):
                    warnings+=1;pending=name;warning_source_allowed=True;warning_trace_allowed=True
                else:raise ValueError("nonpassing test or unrecognized result")
                continue
            if line and set(line)=={"-"} and len(line)>=20:seen_sep=True;continue
            raise ValueError("unclaimed output before test summary")
        if ran is None:
            match=RAN.fullmatch(line);need(match is not None,"test summary missing")
            ran=int(match.group(1));continue
        if not ok:
            need(line=="OK","test pass summary missing");ok=True;continue
        need(pairs is None,"unexpected output after ledger")
        match=PACK.fullmatch(line)
        if match:
            name,count=match.groups();need(name not in packs,"duplicate pack receipt");packs[name]=int(count);continue
        match=LEDGER.fullmatch(line)
        if match:pairs=tuple(map(int,match.groups()));continue
        raise ValueError("unrecognized post-test evidence")
    need(pending is None and seen_sep and ok and ran==len(ids)==expected_tests,"test identities/count incomplete")
    need(packs==expected_packs and pairs==(expected_pairs,expected_pairs),"pack or ledger counts mismatch")
    semantic={"tests":sorted(ids),"packs":packs,"execution_refusal_pairs":list(pairs)}
    return {"status":"PASSED_WITH_RESOURCE_WARNINGS" if warnings else "PASSED_CLEAN",
            "log_sha256":sha(raw),"test_result_sha256":sha(json.dumps(semantic,sort_keys=True,separators=(",",":")).encode()),
            "tests":len(ids),"packs":packs,"execution_refusal_pairs":list(pairs),
            "unclosed_database_warnings":warnings,"execution_authorized":False,
            "scope":"scoped_log_shape_only","source_authenticity_verified":False}
