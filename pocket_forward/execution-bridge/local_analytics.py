"""Conservative local task planning for numerical questions.

Inspect supplied table structure to resolve labels. All computations, including
CSV parsing and numeric casts, still go through the reviewed workflow routes.
"""
import csv
import io
import re

from pocket_executor import Refused, nums
from structured_data import cast, rows as validate_rows

_AVERAGE = re.compile(r"\b(?:averages?|means?|avg)\b")
_GROUP = re.compile(r"\b(?:by|per|each|every)\s+")
_TOTAL = re.compile(r"\b(?:sums?|totals?|totalled|totaled|add up|how much)\b")
_COUNT = re.compile(r"\b(?:count|how many|number of) (?:the )?(?:records|rows|entries|items)\b")
_OTHER = re.compile(
    r"\b(?:rolling|moving|running|cumulative|percentile|percentages?|ratio|geometric|harmonic|"
    r"deviation|variance|growth|trimmed|highest|lowest|largest|smallest|minimum|maximum|"
    r"top|bottom|rank|where|filter\w*|excluding|only|above|below|before|after|greater|less|"
    r"more than|at least|at most|between|last (?:week|month|year)|(?:for|in|since) \d+)\b|[<>=]")
_SHEET = re.compile(r"\b(?:spreadsheets?|worksheets?|sheets?|cells?|formulae|formulas?)\b")
_CALCULATE = re.compile(
    r"\b(?:recalculate|calculate|compute|evaluate|recompute|work out|solve|sum|total|add up|"
    r"what (?:is|are) the (?:result|value)s? of)\b")
_OWN_SHEET_ROUTE = re.compile(
    r"\b(?:dependencies|precedents|dependents|goal[- ]seek|scenarios?|sensitivity|fill|"
    r"export|save|convert|create|build|generate|xlsx|ods|pdf|chart|dashboard)\b")


class Clarify(Exception):
    """An analytics request needs a narrower goal or unambiguous inputs."""


def require(condition, hint):
    if not condition:
        raise Clarify(hint)


def normalize(text):
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def _table(data):
    require(("rows" in data) != ("csv" in data), "one table as rows or CSV")
    if "csv" in data:
        text = data["csv"]
        require(isinstance(text, str) and len(text) <= 16000, "bounded CSV text")
        parsed = csv.reader(io.StringIO(text, newline=""), strict=True)
        names = next(parsed, [])
        records = []
        for row in parsed:
            require(len(row) == len(names), "the same number of cells in each CSV row")
            records.append(dict(zip(names, row)))
        validate_rows(records)
    else:
        records = validate_rows(data["rows"])
        names = list(dict.fromkeys(name for row in records for name in row))
    require(records and 1 <= len(names) <= 64, "a nonempty table with named columns")
    by_name = {normalize(name): name for name in names}
    require("" not in by_name and len(by_name) == len(names), "distinct, unambiguous column names")
    return records, by_name


def _label(labels, tail):
    """Resolve one column at a phrase boundary. Never pick the first near match."""
    if tail.strip() in labels:
        return labels[tail.strip()]
    found = [name for key, name in labels.items() if tail.startswith(key + " ")]
    require(len(found) == 1, "a single matching column name")
    return found[0]


def _numbers(records, column, types):
    target = types.get(column, "number")
    if target not in ("integer", "number"):
        return None
    try:
        values = [cast(row[column], target) for row in records]
        return values if None not in values else None
    except (KeyError, Refused):
        return None


def _resolve(goal, data, records, labels, types, weighted, count):
    """Use explicit field bindings or exact labels, never row position."""
    phrase = normalize(goal)
    weight = data.get("weight")
    if weighted:
        named = re.search(r"\b(?:weighted by|weights? (?:from|in)) (.+)", phrase)
        using = re.search(r"\b(?:using|with) (.+?) as (?:the )?weights?\b", phrase)
        for match in (named, using):
            if match:
                chosen = _label(labels, match[1])
                require(weight is None or weight == chosen, "one consistent weight column")
                weight = chosen
                # The preposition in "weighted by" identifies a weight, not a group.
                replacement = match[1][len(normalize(weight)):] if match is named else ""
                phrase = phrase.replace(match[0], replacement, 1)
        require(isinstance(weight, str) and weight in labels.values(), "an explicit weight column")
    else:
        require(weight is None, "an explicit weighted average request for the weight column")

    groups = data.get("group_keys", [data["group"]] if "group" in data else [])
    require("group_keys" not in data or groups, "a nonempty group_keys list")
    require(isinstance(groups, list) and not ("group_keys" in data and "group" in data)
            and all(isinstance(k, str) and k in labels.values() for k in groups)
            and len(set(groups)) == len(groups), "distinct group column names")
    group_spans = []
    for marker in _GROUP.finditer(phrase):
        tail = phrase[marker.end():]
        if tail.startswith(("each ", "every ")):
            continue
        chosen = _label(labels, tail)
        if not groups:
            groups = [chosen]
        require(chosen in groups, "one consistent grouping")
        stop = marker.end() + len(normalize(chosen))
        group_spans.append((marker.end(), stop))
        rest = phrase[stop:].strip()
        require(not rest or rest.split()[0] in {
            "for", "from", "in", "using", "with", "based", "across", "on", "please", "of", "as"
        }, "a single group label, or specify group_keys separately")
    require((weighted or len(groups) == 1) and weight not in groups,
            "one grouping separate from any weight column")
    require(all(row.get(key) not in ("", None) for row in records for key in groups),
            "a group label on every record")
    if count:
        require("value" not in data, "either a row count or a numeric measure")
        return groups, None, None

    available = [c for c in labels.values() if c not in groups and c != weight]
    # A label inside a group name is not a separate requested measure.
    measures = phrase
    for start, stop in reversed(group_spans):
        measures = measures[:start] + " " + measures[stop:]
    mentioned = [c for c in available if " " + normalize(c) + " " in " " + measures + " "]
    value = data.get("value")
    if value is None and len(mentioned) == 1:
        value = mentioned[0]
    if value is None and not mentioned and re.search(
            r"\b(?:(?:averages?|means?|avg|medians?|totals?|sums?) (?:by|per|for|in|at|each)|"
            r"how much (?:did|does|do|was|were|is|are|has|have|per|for|in|at|each))\b", phrase):
        # A partially missing measure still makes a second numeric column
        # ambiguous. Check completeness again once the user picks a column.
        numeric = [k for k in available if any(
            _numbers([row], k, types) is not None for row in records)]
        if len(numeric) == 1:
            value = numeric[0]
    require(value in available and all(c == value for c in mentioned),
            "one exact numeric value column separate from the group and weight")
    return groups, value, weight


def _grouped(plan, goal, data, weighted):
    from task_intelligence import data_analysis, ref

    count = bool(_COUNT.search(goal))
    median = bool(re.search(r"\bmedian\b", goal))
    basic = not (weighted or count or median)
    fields = {"rows", "csv", "group", "value", "types"}
    if weighted:
        fields.update(("weight", "group_keys"))
    if basic:
        fields.update(("deduplicate", "schema", "allow_extra", "keys", "columns", "export_csv"))
    require(not data.keys() - fields, "a single table calculation with matching field names")
    require(not (count and (weighted or median or _AVERAGE.search(goal)))
            and not (median and (weighted or _AVERAGE.search(goal) or _TOTAL.search(goal))),
            "one kind of grouped statistic")
    require(basic or not re.search(r"\b(?:dedup\w*|export|render|unique|distinct)\b", goal),
            "a single calculation on the original records")
    records, labels = _table(data)
    declared = data.get("types", {})
    require(isinstance(declared, dict) and all(k in labels.values() for k in declared),
            "column types matching the table")
    types = dict(declared)
    groups, value, weight = _resolve(goal, data, records, labels, types, weighted, count)
    for name in (value, weight):
        if name is None:
            continue
        numbers = _numbers(records, name, types)
        require(numbers is not None, "a valid decimal in every selected numeric cell")
        if any(isinstance(row[name], str) for row in records):
            types.setdefault(name, "number")
        if name == weight:
            positive = {}
            for row, number in zip(records, numbers):
                key = tuple((type(row[k]), row[k]) for k in groups)
                require(number >= 0, "nonnegative weights")
                positive[key] = positive.get(key, False) or number > 0
            require(all(positive.values()), "at least one positive weight per group")
    if basic:
        inferred = dict(data, group=groups[0], value=value)
        if types:
            inferred["types"] = types
        data_analysis(plan, inferred)
        return
    rows = data.get("rows")
    if "csv" in data:
        rows = ref(plan.add("data.csv_parse", {"text": data["csv"]}), "/rows")
    if types:
        rows = ref(plan.add("data.cast_columns", {"rows": rows, "types": types}), "/rows")
    if count:
        plan.add("data.group_count", {"rows": rows, "key": groups[0]})
    elif median:
        plan.add("data.group_robust", {"rows": rows, "group": groups[0], "value": value})
    elif groups:
        plan.add("data.group_weighted_summary", {"rows": rows, "group_keys": groups,
                                                "value": value, "weight": weight})
    else:
        columns = plan.add("data.columnarize", {"rows": rows, "columns": [value, weight]})
        plan.add("math.weighted_mean", {"values": ref(columns, "/columns/0/values"),
                                        "weights": ref(columns, "/columns/1/values")})


def _sheet(plan, goal, data):
    changes = "changes" in data
    require(set(data) <= {"cells", "changes"} and isinstance(data.get("cells"), dict),
            "an A1 cells object containing the formulas to calculate")
    require(not changes or isinstance(data["changes"], dict), "an A1 changes object")
    cells = {k.lower().replace("$", ""): v for mapping in (data["cells"], data.get("changes", {}))
             for k, v in mapping.items()}
    require(any(isinstance(v, str) and v.startswith("=") for v in cells.values()),
            "at least one formula beginning with = in the supplied cells")
    addresses = set(re.findall(r"\b[a-z]{1,3}[1-9]\d*\b", goal))
    require(addresses <= cells.keys(), "the referenced A1 cells")
    plan.add("sheet.recalculate" if changes else "sheet.calculate", data)


def compose_analytics(plan, args):
    """Handle a recognized local request, or leave unrelated goals to other recipes."""
    goal = " ".join(plan.goal.lower().split())
    data = args.get("data", args)
    if not isinstance(data, dict):
        return False
    if re.search(r"\b(?:dashboard|tracker|xlsx|docx|pdf|charts?|histogram|what[- ]if scenarios?)\b", goal):
        return False
    address = "cells" in data and re.search(r"\b[a-z]{1,3}[1-9]\d*\b", goal)
    sheet = (_SHEET.search(goal) or address) and _CALCULATE.search(goal) and not _OWN_SHEET_ROUTE.search(goal)
    average = _AVERAGE.search(goal)
    weights = (re.search(r"\bweighted\b|\b(?:using|with|as|apply) (?:the |these |my )?weights?\b", goal)
               or "weights" in data or "weight" in data)
    weighted = weights and (average or re.search(r"\b(?:median|quantile|sum|percentile|variance)\b", goal))
    grouped = (("csv" in data or "rows" in data) and (_GROUP.search(goal) or "group" in data)
               and (average or _TOTAL.search(goal) or _COUNT.search(goal) or "median" in plan.words))
    if not (sheet or weighted or grouped):
        return False
    plan.out["domains"] = ["data"]
    try:
        require(data is args or set(args) == {"data"}, "a separate data request")
        if sheet:
            _sheet(plan, goal, data)
        else:
            require(not _OTHER.search(goal), "one unconditional calculation using the supplied data")
            require(not weighted or (average and not re.search(r"\b(?:unweighted|simple)\b", goal)),
                    "a weighted arithmetic mean, or an explicit alternative")
            if weighted and not data.keys() & {"rows", "csv"}:
                require(set(data) == {"values", "weights"} and not re.search(
                    r"\b(?:by|per|each|every|median|total|sum)\b", goal),
                    "paired values and weights for one weighted mean")
                values = nums({"values": data["values"]})["values"]
                weights = nums({"values": data["weights"]})["values"]
                require(len(values) == len(weights) and min(weights) >= 0 and max(weights) > 0,
                        "equal-length values and nonnegative weights with a positive total")
                plan.add("math.weighted_mean", data)
            else:
                _grouped(plan, goal, data, bool(weighted))
    except Clarify as exc:
        plan.missing(str(exc))
    except (Refused, csv.Error, OverflowError):
        plan.missing("valid numbers, table structure and column names")
    return True
