#!/usr/bin/env python3
"""Pocket ULTRA. Built-in research, verified portable runtime and optional Muse registry."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from ultra import invoke, registry, runtime
from ultra.common import Refusal, bounded_file, parse, require
from ultra.portable import Portable, exchange, verify_receipt


DB = ROOT / "index" / "catalog.sqlite"


def rows(sql, args=()):
    """Read-only Python helper retained for existing registry consumers."""
    with registry.connection(DB) as c:
        return [dict(row) for row in c.execute(sql, args)]


class UsageError(Refusal):
    """Bad arguments detected before dispatch. CLI exit status 2."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError("invalid command or option, see --help")


def options():
    p = Parser(description=__doc__,allow_abbrev=False)
    p.add_argument("--portable", type=Path, help="Exact W08 portable/Pocket.zip")
    p.add_argument("--node", type=Path, help="Explicit absolute path to trusted Node 24+ for spreadsheet routes")
    sub = p.add_subparsers(dest="cmd",required=True)
    for name in ("counts","doctor","refs","queue","serve"):
        sub.add_parser(name)
    for name in ("routes","search","routes-list"):
        s = sub.add_parser(name)
        if name!="routes-list":
            s.add_argument("query")
        else:
            s.add_argument("--invocable",action="store_true",help="Eligible local operations and guarded smokes")
        if name!="routes":
            s.add_argument("--kind")
        s.add_argument("--limit",type=int,default=10 if name=="search" else 20 if name=="routes" else 50)
    sub.add_parser("get").add_argument("name")
    v = sub.add_parser("invoke")
    v.add_argument("id")
    v.add_argument("rest",nargs=argparse.REMAINDER,help="--run [--timeout SECONDS]")
    x = sub.add_parser("execute")
    x.add_argument("route")
    x.add_argument("arguments",help="JSON object, or - to read standard input")
    x.add_argument("--plan",action="store_true")
    z = sub.add_parser("vet-skills")
    z.add_argument("directory",type=Path)
    z.add_argument("--previous",type=Path,help="Compare against a complete prior JSON report")
    return p.parse_args()


def dispatch(a):
    if a.cmd == "search":
        if not 0 <= a.limit <= 1000:
            raise UsageError("search limit must be 0 to 1000")
        if a.limit == 0:
            return [],0
    elif hasattr(a,"limit") and not 1 <= a.limit <= 100:
        raise UsageError("route limit must be 1 to 100")
    if a.cmd == "execute":
        try:
            data = parse(sys.stdin.buffer.read(524289) if a.arguments=="-" else a.arguments)
        except Refusal as exc:
            raise UsageError("execute requires valid bounded JSON") from exc
        if type(data) is not dict:
            raise UsageError("execute requires a JSON object")
    if a.cmd == "vet-skills":
        from ultra.skills import scan, diff
        result = scan(a.directory)
        if a.previous:
            result = diff(parse(bounded_file(a.previous,32_000_000),32_000_000),result)
        return result, 4 if result["status"]=="INCOMPLETE" else 0
    if a.cmd == "queue":
        from ultra.queue import report
        out = report(ROOT)
        return out,0 if out["ok"] else 4
    if a.node:
        require(a.node.is_absolute() and a.node.name=="node" and a.node.is_file(), "invalid Node path")
    app = ROOT/"app"
    installed = (app/"MCPLaunch.py").is_file() and not app.is_symlink()
    rt = runtime.Runtime(Portable(a.portable,a.node) if a.portable else None)
    if a.cmd=="serve":
        runtime.serve(rt)
        return None,0
    if a.cmd=="doctor":
        reg = registry.doctor(ROOT)
        return dict(registry=reg, local_runtime=rt.counts(), installed_launcher_present=installed,
                    installed_launcher_exercised=False, trading_authorized=False), 4 if reg["status"]=="REVIEW" else 0
    if a.cmd=="counts":
        return dict(registry.counts(ROOT), local_runtime=rt.counts()),0
    if a.cmd=="refs":
        return registry.references(ROOT),0
    if a.cmd=="get":
        if a.name in rt.catalog:
            return rt.discover(route=a.name),0
        records = registry.catalog(ROOT,a.name,exact=True)
        require(records, "no matching record")
        return records,0
    if a.cmd=="routes-list":
        refs = registry.listing(ROOT,a.invocable,a.kind,a.limit)
        bound = []
        for name, r in rt.catalog.items():
            kind = {"local_compute":"local","public_read":"remote"}.get(r["kind"],r["kind"])
            if (not a.kind or a.kind==kind) and (kind!="remote" or not a.invocable):
                bound.append(dict(name=name,kind=kind,state="plan_only" if kind=="remote" else "local"))
        return (refs+bound)[:a.limit],0
    if a.cmd=="invoke":
        refs = registry.lookup(ROOT,a.id)
        if refs:
            return invoke.handle(ROOT,refs,a.rest)
        require(a.id in rt.catalog,"unknown ID or missing registry, no launch attempted")
        require(not a.rest,"use execute with explicit arguments for a calculation")
        return rt.discover(route=a.id),0
    if a.cmd in ("search","routes"):
        candidates = [d for d in rt.catalog.values() if not getattr(a,"kind",None) or
                      a.kind=={"local_compute":"local","public_read":"remote"}.get(d["kind"],d["kind"])]
        hits = runtime.ranked(candidates,a.query,a.limit,maximum=1000 if a.cmd=="search" else 100)
        if a.cmd=="search":
            rows = registry.catalog(ROOT,a.query,a.kind,a.limit)
            return (hits+rows)[:a.limit],0
        out = dict(matches=hits)
        if not a.portable and installed:
            out["installed"] = exchange(app,[("pocket_execution_routes",dict(query=a.query,limit=a.limit))],a.node)[0]
        return out,0
    if a.cmd=="execute":
        mode = "plan" if a.plan else "execute"
        if a.route in rt.catalog:
            r = rt.call(a.route,data,mode)
        else:
            require(not a.portable and installed, "unknown route or missing reviewed runtime")
            request = dict(route=a.route, arguments=data, mode=mode)
            r = verify_receipt(exchange(app,[("pocket_execute",request)],a.node)[0],a.route,mode)
        return r, 0 if r["status"] in ("EXECUTED","READY_TO_TEST") else 3
    raise Refusal("unknown command")


def main():
    try:
        out, code = dispatch(options())
    except UsageError as exc:
        out,code = dict(status="REFUSED",reason=str(exc)),2
    except Refusal as exc:
        out,code = dict(status="REFUSED",reason=str(exc)),3
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError, RuntimeError, OverflowError):
        out,code = dict(status="UNAVAILABLE",reason="invalid input, registry or runtime unavailable"),4
    except KeyboardInterrupt:
        out,code = dict(status="INTERRUPTED"),130
    if out is not None:
        print(json.dumps(out,allow_nan=False,indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
