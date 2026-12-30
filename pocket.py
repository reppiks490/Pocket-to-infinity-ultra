#!/usr/bin/env python3
"""Pocket ULTRA. Built-in research, verified portable runtime and optional Muse registry."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import offline_cli as core
import skill_audit
from collections import Counter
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
    sub.add_parser("queue").add_argument("--body", type=Path, default=ROOT)
    if (ROOT/"orbit"/"pilot.py").is_file():
        from orbit.pilot import configure
        configure(sub)
    core.configure(sub)
    skill_audit.configure_parser(sub)
    for name in ("counts","refs","serve"):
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
    z = sub.add_parser("review-skills")
    z.add_argument("directory",type=Path)
    z.add_argument("--previous",type=Path,help="Compare against a complete prior JSON report")
    return p.parse_args()


def dispatch(a):
    if a.cmd == "search":
        if not 0 <= a.limit <= 1000:
            raise UsageError("search limit must be 0 to 1000")
        if a.limit == 0:
            return [],0
    elif a.cmd=="routes-list":
        if not 1 <= a.limit <= 500:
            raise UsageError("listing limit must be 1 to 500")
    elif hasattr(a,"limit") and not 1 <= a.limit <= 100:
        raise UsageError("route limit must be 1 to 100")
    if a.cmd == "execute":
        try:
            limit = core.LIMIT if a.route.startswith("ultra.") else 524288
            data = parse(sys.stdin.buffer.read(limit+1) if a.arguments=="-" else a.arguments, limit)
        except Refusal as exc:
            raise UsageError("execute requires valid bounded JSON") from exc
        if type(data) is not dict:
            raise UsageError("execute requires a JSON object")
    if hasattr(a,"handler"):
        return None,a.handler(a)
    if a.cmd in ("suggest","workflow","verify-workflow","batch","mcp"):
        return None,core.command(a)
    if a.cmd == "review-skills":
        from ultra.skills import scan, diff
        result = scan(a.directory)
        if a.previous:
            result = diff(parse(bounded_file(a.previous,32_000_000),32_000_000),result)
        return result, 4 if result["status"]=="INCOMPLETE" else 0
    if a.cmd == "queue":
        from ultra.queue import report
        out = report(ROOT)
        if not out["ok"]:
            return out,4
        import readiness
        return dict(readiness.audit(a.body),snapshot=out),0
    if a.node:
        require(a.node.is_absolute() and a.node.name=="node" and a.node.is_file(), "invalid Node path")
    app = ROOT/"app"
    installed = (app/"MCPLaunch.py").is_file() and not app.is_symlink()
    rt = runtime.Runtime(Portable(a.portable,a.node) if a.portable else None)
    if a.cmd=="pilot":
        from orbit.pilot import command
        return command(a,rt.app)
    if a.cmd=="serve":
        from ultra.combined import Combined
        runtime.serve(Combined(rt.app))
        return None,0
    if a.cmd in ("doctor","counts"):
        manifest = core.manifest()
        meta = dict(registered=len(manifest["tools"]), node_on_path=bool(core.node_runtime()),
                    source_sha256=manifest["digest"],packs=dict(Counter(t["pack"] for t in manifest["tools"])))
        stats = dict(total=None, executable=None, references=None)
        stats.update(registry.counts(ROOT))
        stats.update(offline=meta, local_runtime=rt.counts(), installed_launcher_present=installed,
                     installed_launcher_exercised=False, trading_authorized=False)
        if a.cmd=="doctor" or registry.available(ROOT):
            stats["registry"] = registry.doctor(ROOT)
            if stats["registry"]["status"]=="REVIEW":
                return stats,4
        return stats,0
    if a.cmd=="refs":
        return registry.references(ROOT),0
    if a.cmd in ("get","describe"):
        if a.cmd=="describe":
            a.name=a.id
        if a.name.startswith("ultra."):
            return None,core.local("offline.describe",{"id":a.name})
        if a.name in rt.catalog:
            return rt.discover(route=a.name),0
        if not registry.available(ROOT):
            return dict(status="REFUSED",error_code="CATALOG_UNAVAILABLE"),4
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
        if (a.kind is None or a.kind=="local") and (not a.invocable or core.node_runtime()):
            bound += [dict(name=t["id"],kind="local",state="node_required") for t in core.manifest()["tools"]]
        return (refs+bound)[:a.limit],0
    if a.cmd=="invoke":
        # Registry values never determine which first-party module runs.
        route=a.id
        if not route.startswith("ultra.") and route not in rt.catalog:
            refs = registry.lookup(ROOT,route)
            if refs:
                return invoke.handle(ROOT,refs,a.rest)
            matches=registry.catalog(ROOT,route,exact=True)
            require(not a.portable and len(matches)==1 and matches[0]["kind"] in ("local","remote"),
                    "unknown ID or missing registry, no launch attempted")
            route=matches[0]["name"]
            require(not route.startswith("ultra.") and route not in rt.catalog, "ambiguous local name")
        opts=Parser(add_help=False,allow_abbrev=False)
        opts.add_argument("--args")
        opts.add_argument("--run",action="store_true")
        flags=opts.parse_args(a.rest)
        if not flags.run and flags.args is None:
            if route.startswith("ultra."):
                return None,core.local("offline.describe",{"id":route})
            if route in rt.catalog:
                return rt.discover(route=route),0
        return dispatch(argparse.Namespace(cmd="execute",node=a.node,portable=a.portable,
                                           route=route,arguments=flags.args if flags.args is not None else "{}",
                                           plan=not flags.run))
    if a.cmd in ("search","routes"):
        candidates = [d for d in rt.catalog.values() if not getattr(a,"kind",None) or
                      a.kind=={"local_compute":"local","public_read":"remote"}.get(d["kind"],d["kind"])]
        hits = runtime.ranked(candidates,a.query,a.limit,maximum=1000 if a.cmd=="search" else 100)
        if not getattr(a,"kind",None) or a.kind=="local":
            # Preserve whole-word matching from the project-only inventory.
            words=a.query.casefold().split()
            extra=[dict(name=t["id"],route=t["id"],description=t["title"],kind="local",
                        origin="ultra_offline",permission="local_compute")
                   for t in core.manifest()["tools"]
                   if all(w in (t["id"]+" "+t["title"]).casefold() for w in words)]
            hits=(extra+hits if a.query.startswith("ultra.") else hits+extra)[:a.limit]
        if a.cmd=="search":
            rows = registry.catalog(ROOT,a.query,a.kind,a.limit)
            return (hits+rows)[:a.limit],0
        out = dict(matches=hits)
        if not a.portable and installed:
            out["installed"] = exchange(app,[("pocket_execution_routes",dict(query=a.query,limit=a.limit))],a.node)[0]
        return out,0
    if a.cmd=="execute":
        mode = "plan" if a.plan else "execute"
        if a.route.startswith("ultra."):
            return None,core.local("offline.call",dict(id=a.route,args=data,mode=mode))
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
    except core.Refusal as exc:
        out,code = dict(status="REFUSED",error_code=exc.code,detail=str(exc)),exc.status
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
