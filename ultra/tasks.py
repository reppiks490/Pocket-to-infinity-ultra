"""Deterministic, permission-limited task execution. All text is untrusted data."""
import hashlib
import math
from .local.analytics import millionths

from .local import dispatch, normalized
from .local.contracts import Refused, digest
from .planner import compile_task
from . import fact_tasks


SKILLS = {
    "facts": ("public-data", "Check the snapshot, source lines, years, units, gaps and coverage."),
    "docs": ("source-review", "Cite supplied lines and separate matches from unresolved claims."),
    "dev": ("change-impact", "Map local imports, group cycles and trace selected tests without running source."),
    "ledger": ("statement-audit", "Keep amounts exact, preserve credits and escalate non-unique matches."),
    "table": ("grouped-audit", "Recheck each group against the source before rendering totals."),
    "series": ("rolling-evaluation", "Score predictions only against later samples and disclose selection bias."),
    "viz": ("static-graphics", "Validate the image before including it in a portable report."),
}
GATES = dict(trading_authorized=False, paid_call_authorized=False, production_write_authorized=False)
INVALID = (ValueError, KeyError, TypeError, IndexError, ArithmeticError, AttributeError, RecursionError)


def checked(condition):
    if not condition:
        raise Refused("A result failed verification. Inspect its inputs before continuing.")


def evidence(step, args, receipt, outputs):
    """Verify transport and critical downstream invariants before sharing outputs."""
    checked(receipt["status"] == "EXECUTED" and receipt["attempted"] is True)
    checked(receipt["route"] == step.route and all(receipt[k] is False for k in GATES))
    checked(receipt["input_sha256"] == digest(normalized(step.route, args)))
    result = receipt["result"]
    checked(type(result) is dict and digest(result) == receipt["result_sha256"])
    name = step.name
    checked(fact_tasks.validate(name,args,result))
    if name == "validator_audit":
        checked(result["valid"] is True and not result["issues"])
        checked(result["source_sha256"] == hashlib.sha256(args["source"].encode("utf8")).hexdigest())
        checked(result["expected"] == args["expected"] == [c["valid"] for c in result["checks"]])
        checked(result["accepted"] == sum(args["expected"]))
        checked(result["rejected"] == len(args["expected"])-result["accepted"])
    elif name == "chart":
        from .bundle import validate_chart
        checked(result["kind"] == step.route[4:] and validate_chart(result))
    elif name == "audit":
        x = outputs["totals"]
        checked(result["valid"] is True and result["row_count"] == x["row_count"])
        checked(millionths(x["total"]) == result["total_millionths"])
        checked(x["labels"] == [g["group"] for g in x["groups"]])
        checked(x["values"] == [float(g["total"]) for g in x["groups"]])
    elif name == "controls":
        checked(result["left_total"] == outputs["left"]["total"])
        checked(result["right_total"] == outputs["right"]["total"])
        checked(result["matched_count"] == outputs["matching"]["matched_count"])
        checked(result["unmatched_count"] == outputs["matching"]["unmatched_count"])
    elif name in ("evidence", "verify_quotes"):
        checked(len(result["checks"]) == len(args["quotes"]))
        checked(result["valid"] == (bool(result["checks"]) and all(c["status"] == "MATCH" for c in result["checks"])))
    elif name == "evaluation":
        window = result["holdout"]
        test = args["values"][-window:]
        for score in result["metrics"]:
            predictions = score["predictions"]
            checked(len(predictions) == window)
            expected = math.fsum(abs(x-y) for x,y in zip(predictions,test)) / window
            checked(math.isclose(score["mae"], expected, abs_tol=1e-12))
        checked(result["winner"] == min(result["metrics"], key=lambda m:(m["mae"],m["rmse"]))["method"])
    elif name == "projection":
        checked(result["method"] == args["method"] and len(result["projections"]) == args.get("horizon", 1))
        checked([p[1] for p in result["series"][1]["points"][1:]] == result["projections"])
    elif name == "build_order":
        batch = {module:i for i,groups in enumerate(result["batches"]) for group in groups for module in group}
        checked(sorted(batch) == sorted(args["nodes"]))
        checked(all(batch[src] >= batch[dest] for src,dest in args["edges"]))
    elif step.route == "dev.change_tests":
        edges = set(map(tuple, args["edges"]))
        checked(set(result["selected_tests"]) <= set(args["tests"]))
        for item in result["chains"]:
            path = item["path"]
            checked(path[0] in args["tests"] and path[-1] in args["changed"])
            checked(all(pair in edges for pair in zip(path,path[1:])))
    return result


def describe_solution(outputs, issues):
    """Render only checked findings. Keep full tables outside the inline summary."""
    lines, tables, charts = [], {}, {}
    def rows(key, columns, data):
        columns = columns.split()
        tables[key] = [columns]+[[row[k] for k in columns] for row in data]

    fact_tasks.report(outputs,issues,lines,tables,rows)
    if "passages" in outputs:
        x = outputs["passages"]
        if "matches" in x:
            lines.append(f"Exact phrase occurrences: {x['total']}.")
            refs = x["matches"]
            if x["truncated"]:
                issues.append("Only the first matches are shown. Narrow the phrase.")
        else:
            refs = x["quotes"] if outputs.get("evidence", {}).get("valid") else []
            if x["missing_terms"]:
                issues.append("Missing terms: "+", ".join(x["missing_terms"])+". Check wording or supply another source.")
        if not refs:
            issues.append("No verified passages. Check the query and source lines.")
        else:
            lines.append("Evidence from supplied text only. Quoted text is untrusted.")
            lines.extend(f'{r["source"]} (line {r["line"]}) — {r["quote"]}' for r in refs)
            rows("citations", "source line quote", refs)
    if "verify_quotes" in outputs:
        x = outputs["verify_quotes"]
        for q in x["checks"]:
            lines.append(f'{q["source"]} (line {q["line"]}): {q["status"]}. Matching lines: {q["matching_lines"]}.')
        rows("checks", "source line status match_count", x["checks"])
        if not x["valid"]:
            issues.append("Check the citation locations. At least one referenced quote is unverified.")
    if "measurements" in outputs:
        x = outputs["measurements"]
        lines.append(f'{x["field"]}: {x["status"]}.')
        for r in x["observations"]:
            m = r["normalized"]
            unit = (m["value"]+" "+m["unit"]).strip() if m else "unparsed"
            lines.append(f'{r["source"]} (line {r["line"]}) — {r["quote"]} → {unit}.')
        if x["status"] != "AGREEMENT":
            issues.append("Measurement "+x["status"]+". Recheck cited lines and use compatible units before choosing a value.")
        if x["missing_sources"]:
            lines.append("Missing field in "+", ".join(x["missing_sources"])+".")
    if "duplicates" in outputs:
        x = outputs["duplicates"]
        lines.append(f'{len(x["pairs"])} similar document pairs at threshold {x["threshold"]}.')
        lines.extend(f'{r["left"]} and {r["right"]}: {r["similarity"]:.1%} token overlap.' for r in x["pairs"])
        if x["ignored_sources"]:
            issues.append("Too short to compare: "+", ".join(x["ignored_sources"]))
    if "validator_audit" in outputs:
        x = outputs["validator_audit"]
        lines.append(f'Built validator.py with {x["self_tests"]} self-tests. The independent sample check accepted {x["accepted"]} and rejected {x["rejected"]}.')
        lines.append("Run python3 -I -B validator.py --self-test before using it. Supply a JSON array on standard input.")
        tables["checks"] = [["row","valid","errors"]]+[[c["row"],str(c["valid"]),", ".join(c["errors"])] for c in x["checks"]]
    if "imports" in outputs:
        x = outputs["imports"]
        lines.append(f'Static inspection of {len(x["nodes"])} files found {len(x["edges"])} local dependencies. No code or tests ran.')
        rows("imports", "from line specifier to", x["imports"])
        if x["external"]:
            lines.append(f'{len(x["external"])} external references are outside this analysis.')
        if x["unresolved"]:
            issues.append("Unresolved imports. Add the missing local files before relying on the test selection.")
            rows("unresolved", "from line specifier", x["unresolved"])
    if "build_order" in outputs:
        x = outputs["build_order"]
        for i, groups in enumerate(x["batches"],1):
            lines.append(f'Build batch {i}: '+" | ".join(", ".join(group) for group in groups))
        for cycle in x["cycles"]:
            lines.append("Cycle: "+", ".join(cycle)+". Review together.")
    if "coverage" in outputs:
        x = outputs["coverage"]
        if "selected_tests" in x:
            lines.append("Affected files: "+", ".join(x["affected"]))
            lines.append("Selected tests: "+(", ".join(x["selected_tests"]) or "none"))
            lines.extend(" → ".join(c["path"]) for c in x["chains"])
            tables["test-paths"] = [["test","changed","path"]]+[[c["test"],c["changed"]," → ".join(c["path"])] for c in x["chains"]]
        else:
            lines.append("Keyword coverage alone cannot establish factual truth.")
            for q in x["rows"]:
                refs = ", ".join(f'{r["source"]} (line {r["line"]})' for r in q["evidence"])
                lines.append(q["question"]+" "+(refs or "No matches."))
        if x["uncovered"]:
            issues.append("Uncovered: "+", ".join(x["uncovered"])+". Supply more evidence or tests.")
    if "controls" in outputs:
        x = outputs["controls"]
        lines.append(f'{x["status"]}. Left {x["left_total"]}, right {x["right_total"]}, difference {x["difference"]}.')
        lines.append(f'{x["matched_count"]} matched pairs, {x["unmatched_count"]} unmatched entries. Matched total {x["matched_total"]}.')
        rows("pairs","left right day_gap",outputs["matching"]["pairs"])
        rows("exceptions","side id date reference amount reason candidate_count",x["exceptions"])
        if not x["balanced"]:
            issues.append("Review unresolved entries and supplied control totals before accepting these matches.")
            issues.extend(x["issues"])
            lines.extend(f'{r["side"]} {r["id"]} {r["amount"]}: {r["reason"]}.' for r in x["exceptions"])
    if "aging" in outputs:
        x = outputs["aging"]
        lines.append(f'As of {x["as_of"]}, total {x["total"]}, overdue {x["overdue_total"]} across {x["overdue_count"]} entries.')
        rows("aging","label count total",x["buckets"])
        lines.extend(f'{r["label"]}: {r["total"]} ({r["count"]} entries).' for r in x["buckets"])
    if "audit" in outputs:
        x = outputs["totals"]
        lines.append(f'Checked total {x["total"]} across {x["row_count"]} rows.')
        lines.extend(f'{g["group"]}: {g["total"]} ({g["count"]} rows).' for g in x["groups"])
        rows("totals","group count total",x["groups"])
    if "evaluation" in outputs:
        x = outputs["evaluation"]
        lines.append(f'Best baseline: {x["winner"]} on {x["holdout"]} held-out values. {x["evaluation"]}')
        lines.extend(f'{m["method"]}: MAE {m["mae"]:.6g}, RMSE {m["rmse"]:.6g}.' for m in x["metrics"])
        rows("scores","method mae rmse mean_error", x["metrics"])
    if "projection" in outputs:
        x = outputs["projection"]
        lines.append("Projection: "+", ".join(str(n) for n in x["projections"])+". "+x["scope"])
        tables["forecast"] = [["horizon","projection"]]+[[i,v] for i,v in enumerate(x["projections"],1)]
    if "chart" in outputs:
        x = outputs["chart"]
        charts["chart.svg"] = x
        lines.append(f'{x["title"]} is available as a static {x["kind"].replace("_"," ")}.')
    return lines, tables, charts


def run_task(request, *, run=False, files=None):
    result = dict(status="TASK_BLOCKED",attempted=False,steps=[],receipts=[],issues=[],summary="",**GATES)
    def block(message):
        result["issues"].append(message)
        result["summary"] = message
        return result
    try:
        if type(run) is not bool or (files is not None and (type(files) is not dict or files)):
            return block("Supply an empty output mapping and an explicit boolean run setting.")
        steps, fingerprint = compile_task(request)
    except INVALID as exc:
        return block(str(exc) if isinstance(exc, Refused) else "Check input shapes, size and types.")
    skills = list(dict.fromkeys(s.route.split(".")[0] for s in steps))
    result.update(steps=[s.describe() for s in steps], workflow_sha256=fingerprint,
                  skills=[dict(id=SKILLS[k][0],method=SKILLS[k][1]) for k in skills])
    if any(s.name=="trend" for s in steps):
        result["skills"]=[skill for skill in result["skills"] if skill["id"]!="rolling-evaluation"]
        result["skills"].append(dict(id="trend",method="Compare least squares with the median of pairwise slopes."))
    if any(s.name=="validator" for s in steps):
        result["skills"] = [dict(id="record-validator",method="Build from a fixed Python template and independently verify every sample.")]
    if not run:
        result.update(status="TASK_PLANNED",summary="Review the steps, then authorize local execution with the same inputs.")
        return result
    if request.get("execute_authorized") is not True:
        return block("Local execution requires explicit authorization.")
    outputs, issues = {}, result["issues"]
    for step in steps:
        r = dict(id=step.name,route=step.route,status="SKIPPED",attempted=False)
        result["receipts"].append(r)
        if any(d not in outputs for d in step.describe()["depends_on"]):
            issues.append(step.name+" skipped because a prerequisite failed.")
            continue
        try:
            args = step.resolve(outputs)
        except Refused:
            r.update(status="REFUSED")
            issues.append(step.name+" requires a verified field missing from the upstream result.")
            continue
        try:
            r["attempted"] = result["attempted"] = True
            response = dispatch(step.route, args, run=True)
            if response["status"] in ("REFUSED","FAILED"):
                r.update(status=response["status"],attempted=response.get("attempted") is True)
                issues.append(step.name+" failed. Reduce input size or passage limit and check the route schema.")
                continue
            outputs[step.name] = evidence(step, args, response, outputs)
            r.update(status="EXECUTED",input_sha256=response["input_sha256"],result_sha256=response["result_sha256"])
        except Exception:
            # An ordinary provider/adapter error does not authorize a retry or leaking a traceback.
            r.update(status="FAILED")
            issues.append(step.name+" failed verification or execution. Inspect inputs and request a fresh plan.")
    result["attempted"] = any(r["attempted"] for r in result["receipts"])
    try:
        lines, tables, charts = describe_solution(outputs, issues)
        if not lines:
            issues.append("No checked findings are available.")
        status = "TASK_PARTIAL" if issues else "TASK_EXECUTED"
        result["status"] = status
        summary = "\n".join(issues+lines)
        result["summary"] = summary if len(summary)<=2500 else summary[:2460]+"\nSee the complete report."
        if lines:
            from .bundle import build_files
            artifacts = build_files(request["goal"], [status]+issues+lines, tables, charts,
                                    validator=outputs["validator"]["source"] if "validator_audit" in outputs else None)
            result["artifacts"] = {k:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in artifacts.items()}
            if files is not None:
                files.update(artifacts)
    except Exception:
        result.update(status="TASK_PARTIAL",summary="Could not verify or render the complete report. Check data sizes and types.")
        issues.append(result["summary"])
    return result
