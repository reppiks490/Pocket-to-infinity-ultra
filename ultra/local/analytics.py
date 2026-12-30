"""Small-table auditing and descriptive forecasting over equally spaced data."""
import csv
from decimal import Decimal, Context, localcontext
import io
import math
import re
from statistics import median

from .contracts import Refused, Route, fields


def require(condition, message):
    if not condition:
        raise Refused(message)


def parse_table(a):
    fields(a, ["csv", "group", "value"])
    for key in a:
        require(isinstance(a[key], str) and a[key].strip(), "Provide CSV, group and value fields.")
    try:
        records = list(csv.reader(io.StringIO(a["csv"], newline=""), strict=True))
    except csv.Error as exc:
        raise Refused("Check the CSV quoting.") from exc
    require(2 <= len(records) <= 501, "Use 1 to 500 data rows and one header.")
    keys = [k.strip() for k in records[0]]
    require(len(set(keys)) == len(keys) <= 40 and all(keys), "Use distinct named headers.")
    x, y = a["group"], a["value"]
    require(x in keys and y in keys and x != y, "Choose two distinct, exact column names.")
    values = []
    for i, row in enumerate(records[1:], 2):
        require(len(row) == len(keys), f"Row {i} has a different column count.")
        label, number = row[keys.index(x)].strip(), row[keys.index(y)].strip()
        require(0 < len(label) <= 48 and not re.search(r"[\r\n\t]", label), f"Row {i} has an invalid group.")
        require(re.fullmatch(r"[+-]?[0-9]{1,9}(?:\.[0-9]{1,6})?", number),
                f"Row {i} needs a decimal value with up to six decimal places.")
        values.append([label, number])
    require(len({row[0] for row in values}) <= 60, "Use at most 60 groups.")
    return {"records": values}


def totals(records):
    grouped = {}
    for label, number in records:
        grouped.setdefault(label, []).append(Decimal(number))
    with localcontext(Context(prec=32)):
        sums = {k: sum(v) for k, v in grouped.items()}
        grand_total = sum(sums.values())
    rows = [{"group": k, "count": len(grouped[k]), "total": format(s, "f")} for k, s in sums.items()]
    return {"groups": rows, "labels": list(sums), "values": list(map(float, sums.values())),
            "total": format(grand_total, "f"), "row_count": len(records)}


def audit_table(a):
    f = {k: v for k, v in a.items() if k != "groups"}
    rows = parse_table(f)["records"]
    groups = a.get("groups")
    require(type(groups) is list and 1 <= len(groups) <= 60, "Supply aggregate rows.")
    for g in groups:
        fields(g, ["group", "count", "total"])
        require(type(g["group"]) is str and type(g["count"]) is int and 1 <= g["count"] <= 500 and
                type(g["total"]) is str and re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", g["total"]),
                "Use exact aggregate rows.")
    return dict(records=rows, groups=groups)


def millionths(text):
    whole, _, frac = text.lstrip("+-").partition(".")
    return (-1 if text.startswith("-") else 1) * (int(whole)*1_000_000+int(frac.ljust(6,"0")))


def prove_totals(records, groups):
    # Recount and cross-foot in integer millionths, independent of the decimal grouping pass.
    units = [(k, millionths(n)) for k, n in records]
    errors = []
    if sorted(g["group"] for g in groups) != sorted(set(k for k, n in units)):
        errors.append("GROUP_SET")
    for i, g in enumerate(groups):
        samples = [v for k, v in units if k == g["group"]]
        if len(samples) != g["count"] or sum(samples) != millionths(g["total"]):
            errors.append("GROUP_" + str(i+1))
    return {"valid": not errors, "issues": errors, "row_count": len(records),
            "total_millionths": sum(n for _, n in units)}


def series_args(a):
    fields(a, ["values"], ["period", "holdout"])
    values, period = a["values"], a.get("period", 1)
    require(type(values) is list and 8 <= len(values) <= 500 and
            all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= 1e8 for v in values),
            "Supply 8 to 500 finite equally spaced observations with magnitude at most 100 million.")
    holdout = a.get("holdout", min(30, max(3, len(values)//4)))
    require(type(period) is int and 1 <= period <= 60 and
            type(holdout) is int and 3 <= holdout <= 100 and len(values)-holdout >= max(4, 2*period),
            "Keep at least four training points, two full periods and 3 to 100 test points.")
    return dict(values=values, period=period, holdout=holdout)


def estimate(history, period, method, step=1):
    if method == "last":
        return history[-1]
    if method == "seasonal":
        return history[-period + (step-1) % period]
    if method == "median_5":
        return median(history[-5:])
    return history[-1] + step*(history[-1]-history[0])/(len(history)-1)


def backtest(values, period, holdout):
    candidates = ["last", "median_5", "drift"] + (["seasonal"] if period > 1 else [])
    start = len(values)-holdout
    metrics = []
    for name in candidates:
        pred = [estimate(values[:i], period, name) for i in range(start, len(values))]
        errors = [p-y for p, y in zip(pred, values[start:])]
        metrics.append(dict(method=name, mae=math.fsum(map(abs, errors))/holdout,
                            rmse=math.sqrt(math.fsum(e*e for e in errors)/holdout),
                            mean_error=math.fsum(errors)/holdout, predictions=pred))
    best = min(metrics, key=lambda r: (r["mae"], r["rmse"]))
    return dict(winner=best["method"], metrics=metrics, training_count=start, holdout=holdout,
                evaluation="Rolling one-step predictions, no future observations in training. Selection uses the same test window.")


def project_args(a):
    fields(a, ["values", "method"], ["horizon", "period"])
    base = series_args(dict(values=a["values"], period=a.get("period", 1), holdout=3))
    base.pop("holdout")
    method, horizon = a["method"], a.get("horizon", 1)
    require(method in ["last", "median_5", "drift", "seasonal"] and type(horizon) is int and 1 <= horizon <= 30,
            "Select a listed method and a horizon of 1 to 30.")
    return dict(**base, method=method, horizon=horizon)


def project(values, method, period, horizon):
    future = [estimate(values, period, method, i+1) for i in range(horizon)]
    offset = max(0, len(values)-60)
    series = [{"label": "Observed", "points": [[i+1, values[i]] for i in range(offset, len(values))]},
              {"label": "Projection", "points": [[len(values), values[-1]]] +
               [[len(values)+i+1, v] for i, v in enumerate(future)]}]
    return dict(method=method, horizon=horizon, projections=future, series=series,
                scope="Descriptive projection from supplied samples only. No prediction guarantee.")


def routes():
    text = {"type": "string", "minLength": 1}
    table = dict(csv=text, group=text, value=text)
    samples = dict(values={"type": "array", "minItems": 8, "maxItems": 500, "items": {"type": "number"}},
                   period={"type": "integer", "minimum": 1, "maximum": 60})
    specs = {
        "table.totals": ("Parse a CSV and total one decimal column by group.", parse_table, totals, table, list(table)),
        "table.check_totals": ("Cross-check CSV groups, counts and totals against original rows in millionths.",
            audit_table, prove_totals, dict(**table, groups={"type":"array","items":{"type":"object"}}), [*table,"groups"]),
        "series.backtest": ("Compare rolling one-step baseline models on a supplied series.", series_args,
            backtest, dict(**samples, holdout={"type":"integer","minimum":3,"maximum":100}), ["values"]),
        "series.project": ("Project an equally spaced series and build paired chart coordinates.", project_args,
            project, dict(**samples, method={"enum":["last","drift","median_5","seasonal"]},
                          horizon={"type":"integer","minimum":1,"maximum":30}), ["values","method"]),
    }
    return {name: Route(desc,"Pocket local analysis","local_compute",lambda a, _, fn=fn: fn(**a), validate,
                        dict(type="object",properties=props,required=required,additionalProperties=False))
            for name,(desc,validate,fn,props,required) in specs.items()}
