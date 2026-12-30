"""Bounded transformations for spreadsheet matrices and CSV records.

Column names are literal. Source row numbers start at 1, excluding headers.
Numbers compare numerically, booleans and text have separate identities.
Grouping follows first occurrence. No formulas or expressions are interpreted.
"""
from datetime import date, timedelta
from decimal import Decimal, localcontext
import math
import re

from lab_core import MAX_INPUT, canonical, require, tool


_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")
_ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_TYPES = ("text", "number", "integer", "percent", "boolean", "date", "dmy", "mdy", "excel_date", "excel_1904")
_NUM = (int, float)


def _names(headers, maximum):
    require(1 <= len(headers) <= maximum and
            all(type(h) is str and h.strip() and len(h) <= 128 and not _CONTROL.search(h) for h in headers)
            and len(headers) == len(set(headers)),
            f"Provide 1–{maximum} unique, nonblank text headers up to 128 characters each")


def _check(x):
    require(x is None or type(x) is bool or type(x) is str and not _CONTROL.search(x)
            or type(x) in _NUM and abs(x) <= 10**12 and math.isfinite(x),
            "Use spreadsheet-safe scalar cells and finite numbers up to 1e12")


def _frame(headers, rows):
    _names(headers, 512)
    require(len(rows) <= 512 and len(headers)*len(rows) <= 4096, "Limit input to 512 rows and 4096 cells")
    records = bool(rows) and type(rows[0]) is dict
    names = set(headers)
    data = []
    for row in rows:
        if records:
            require(type(row) is dict and row.keys() == names, "CSV record keys must match all headers")
            row = [row[h] for h in headers]
        require(type(row) is list and len(row) == len(headers), "Use rectangular rows in header order")
        for x in row:
            _check(x)
        data.append(row)
    return data


def _bounds(width, height):
    require(width <= 64 and height <= 500 and width*height <= 4000,
            "Result exceeds 64 columns, 500 rows or 4000 cells. Select fewer rows or columns.")


def _emit(headers, rows, **meta):
    _names(headers, 64)
    _bounds(len(headers), len(rows))
    # Enforce the next route's input envelope incrementally, including joins
    # and reshapes that might otherwise replicate a large string many times.
    request = dict(operation="execute", route="doc.xlsx_create", arguments=dict(headers=headers, rows=[]))
    size = len(canonical(request))+max(0, len(rows)-1)
    for row in rows:
        require(len(row) == len(headers), "Inconsistent result width")
        for value in row:
            _check(value)
        size += len(canonical(row))
        require(size <= MAX_INPUT, "Result table exceeds the 32 KiB writer input. Select a smaller table.")
    return dict(headers=headers, rows=rows, row_count=len(rows), **meta)


def _columns(headers, names, empty=False):
    require((names or empty) and all(type(h) is str and h in headers for h in names)
            and len(names) == len(set(names)), "Choose distinct columns from headers")
    return [headers.index(h) for h in names]


def _pick(row, cols):
    return [row[i] for i in cols]


def _typed(x):
    return ("number" if type(x) in _NUM else type(x).__name__, x)


def _key(row, cols):
    return tuple(_typed(row[i]) for i in cols)


def _blank(x):
    return x is None or type(x) is str and not x.strip()


def _display(x):
    if type(x) is str:
        return x
    if type(x) is float and x.is_integer():
        x = int(x)
    return canonical(x).decode()


def _decimal(x):
    if type(x) in _NUM:
        return Decimal(str(x))
    if type(x) is not str or len(x) > 64 or not _DECIMAL.fullmatch(x):
        raise ValueError
    return Decimal(x)


def _numeric(value):
    if abs(value) > 10**12 or value and not float(value):
        raise ValueError
    return int(value) if value == value.to_integral_value() else float(value)


def _convert(x, kind):
    if x is None:
        return None
    if kind == "text":
        return _display(x)
    if kind == "boolean":
        label = _display(x).lower()
        if label in ("true", "false", "0", "1"):
            return label in ("true", "1")
    elif kind == "integer":
        d = _decimal(x)
        if d == d.to_integral_value():
            return _numeric(d)
    elif kind in ("number", "percent"):
        if kind == "percent" and type(x) is str and x.endswith("%"):
            return _numeric(_decimal(x[:-1])/100)
        return _numeric(_decimal(x))
    elif kind == "date":
        if type(x) is str and _ISO.fullmatch(x):
            return date.fromisoformat(x).isoformat()
    elif kind in ("dmy", "mdy"):
        if type(x) is str and re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}", x):
            a, b, y = map(int, x.split("/"))
            m, d = (b, a) if kind == "dmy" else (a, b)
            return date(y, m, d).isoformat()
    elif kind in ("excel_date", "excel_1904"):
        serial = _convert(x, "integer")
        if kind == "excel_date" and 1 <= serial <= 2958465 and serial != 60:
            # Excel's 1900 leap-day bug creates a fictitious day at serial 60.
            return (date(1899, 12, 31)+timedelta(days=serial-(serial > 60))).isoformat()
        if kind == "excel_1904" and 0 <= serial <= 2957003:
            return (date(1904, 1, 1)+timedelta(days=serial)).isoformat()
    raise ValueError


@tool("table.sheet_records",
      "Convert a rectangular sheet to keyed JSON records, preserving types and blank cells. "
      "Optionally skip all-empty rows and return the original one-based data row numbers.",
      {"headers":["Site","Reading"],"rows":[["North",0],[None,None],["West",3]],"skip_empty":True},
      {"columns":["Site","Reading"],"rows":[{"Site":"North","Reading":0},{"Site":"West","Reading":3}],
       "source_rows":[1,3]})
def sheet_records(headers: list[str],rows: list,skip_empty: bool=False):
    _bounds(len(headers),len(rows))
    data=_frame(headers,rows)
    require(not set(headers)&{"__proto__","constructor","prototype","$ref"}, "Choose ordinary header labels")
    kept=[i for i,row in enumerate(data) if not skip_empty or any(x is not None and x!="" for x in row)]
    require(sum(len(canonical(k))+2 for k in headers)*len(kept)<=MAX_INPUT,
            "Shorten headers or use fewer rows for keyed records")
    result={"columns":headers,"rows":[dict(zip(headers,data[i])) for i in kept],"source_rows":[i+1 for i in kept]}
    require(len(canonical(result))<=MAX_INPUT-256,"Choose fewer cells for keyed records")
    return result


@tool("table.normalize",
      "Convert spreadsheet rows or CSV records by explicit column types. Unspecified IDs stay literal. "
      "Choose text, number, integer, percent (12% to 0.12), boolean, date (ISO), dmy/mdy (slashes), "
      "excel_date (1900) or excel_1904. Optional trim, blanks to null, invalid error/null/keep. "
      "Invalid cell coordinates are one-based [data row,column].",
      {"headers": ["ID", "Sale", "Date"], "rows": [{"ID": "007", "Sale": " 15% ", "Date": "29/02/2024"}],
       "types": {"Sale": "percent", "Date": "dmy"}, "trim": True},
      {"rows": [["007", 0.15, "2024-02-29"]], "invalid_cells": []})
def normalize(headers: list[str], rows: list, types: dict = {}, trim: bool = False,
              blanks: bool = False, invalid: str = "error"):
    data = _frame(headers, rows)
    require(types.keys() <= set(headers) and all(t in _TYPES for t in types.values()),
            "Specify a supported type for each named column")
    require(invalid in ("error", "null", "keep"), "Use invalid error, null or keep")
    bad, out = [], []
    for i, row in enumerate(data, 1):
        result = []
        for j, (h, x) in enumerate(zip(headers, row), 1):
            if trim and type(x) is str:
                x = x.strip()
            if blanks and _blank(x):
                x = None
            if h in types:
                try:
                    x = _convert(x, types[h])
                except (ValueError, ArithmeticError):
                    require(invalid != "error", f"Cannot convert data row {i}, column {j} to {types[h]}")
                    bad.append([i, j])
                    if invalid == "null":
                        x = None
            result.append(x)
        out.append(result)
    return _emit(headers, out, invalid_cells=bad, invalid_count=len(bad))


def _predicate(headers, clause):
    require(type(clause) is list and len(clause) in (2, 3), "Use [column, operation, value] filters")
    col, op = clause[:2]
    i, = _columns(headers, [col])
    if len(clause) == 2:
        require(op in ("is_null", "not_null", "blank", "not_blank"), "Missing filter operand")
        test = _blank if op in ("blank", "not_blank") else lambda x: x is None
        return lambda row: test(row[i]) == (op in ("is_null", "blank"))
    value = clause[2]
    if op in ("in", "not_in"):
        require(type(value) is list, "Use a list for membership filters")
        for x in value:
            _check(x)
        allowed = {_typed(x) for x in value}
        return lambda row: (_typed(row[i]) in allowed) == (op == "in")
    _check(value)
    if op in ("eq", "ne"):
        return lambda row: (_typed(row[i]) == _typed(value)) == (op == "eq")
    if op in ("contains", "starts_with", "ends_with"):
        require(type(value) is str, "Text filters require literal text")
        match = {"contains": str.__contains__, "starts_with": str.startswith, "ends_with": str.endswith}[op]
        return lambda row: type(row[i]) is str and match(row[i], value)
    require(op in ("lt", "lte", "gt", "gte") and type(value) in (int, float, str),
            "Use eq, ne, lt, lte, gt, gte, in, not_in, contains, starts_with or ends_with")

    def compare(row):
        x = row[i]
        if x is None:
            return False
        require(_typed(x)[0] == _typed(value)[0], "Normalize the column before comparing mixed types")
        return {"lt": x < value, "lte": x <= value, "gt": x > value, "gte": x >= value}[op]
    return compare


@tool("table.query",
      "Filter by ANDed [column,op,value] tests (eq/ne/lt/lte/gt/gte/in/not_in/contains/starts_with/ends_with) "
      "or [column,is_null/not_null/blank/not_blank]. Stable [column,asc/desc] order, nulls last. Project columns.",
      {"headers": ["SKU", "Bin", "Units"], "rows": [["07", "B", 8], ["08", "A", 2], ["09", "A", 5]],
       "where": [["Units", "gte", 3]], "order": [["Bin", "asc"], ["Units", "desc"]], "select": ["SKU", "Units"]},
      {"headers": ["SKU", "Units"], "rows": [["09", 5], ["07", 8]], "source_rows": [3, 1]})
def query(headers: list[str], rows: list, where: list = [], order: list = [],
          select: list[str] = [], limit: int = 500):
    data = _frame(headers, rows)
    require(len(where) <= 32 and len(order) <= 16 and 1 <= limit <= 500, "Use up to 32 filters, 16 sorts and 500 rows")
    require(all(type(c) is list and len(c) == 2 and c[1] in ("asc", "desc") for c in order),
            "Use [column, asc or desc] order pairs")
    sort_cols = _columns(headers, [c[0] for c in order], True)
    cols = _columns(headers, select or headers)
    tests = [_predicate(headers, clause) for clause in where]
    ids = [i for i, row in enumerate(data) if all(test(row) for test in tests)]
    for j, (_, direction) in reversed(list(zip(sort_cols, order))):
        present = [i for i in ids if data[i][j] is not None]
        require(len({_typed(data[i][j])[0] for i in present}) <= 1, "Normalize mixed types before sorting")
        present.sort(key=lambda i: data[i][j], reverse=direction == "desc")
        ids = present+[i for i in ids if data[i][j] is None]
    keep = ids[:limit]
    return _emit(select or headers, [_pick(data[i], cols) for i in keep],
                 source_rows=[i+1 for i in keep], matched_count=len(ids), truncated=len(ids) > limit)


_AGGS = ("sum", "mean", "median", "min", "max", "count", "size", "distinct", "unique")
_SALES = dict(headers=["Site", "Day", "Units"],
              rows=[["Bay", "Mon", 3], ["Hill", "Tue", 8], ["Bay", "Mon", 4], ["Bay", "Tue", 1]])


def _aggregate(values, op):
    if op == "size":
        return len(values)
    if op == "unique":
        require(len(values) == 1, "Repeated coordinate. Choose an aggregate or extend the grouping key.")
        return values[0]
    xs = [x for x in values if x is not None]
    if op == "count":
        return len(xs)
    if op == "distinct":
        return len({_typed(x) for x in xs})
    if not xs:
        return None
    require(all(type(x) in _NUM for x in xs), "Use table.normalize to convert the measure to numeric values")
    if op == "min":
        return min(xs)
    if op == "max":
        return max(xs)
    # Decimal input spellings preserve cents across sums and reversals.
    with localcontext() as ctx:
        ctx.prec = 360
        if op == "median":
            xs.sort()
            mid = len(xs)//2
            return _numeric((_decimal(xs[mid])+_decimal(xs[(len(xs)-1)//2]))/2)
        total = sum(map(_decimal, xs))
        return _numeric(total/len(xs) if op == "mean" else total)


def _groups(data, cols, keys=False):
    grouped = {}
    for i, row in enumerate(data):
        if keys:
            require(not any(_blank(row[j]) for j in cols), f"Missing key at data row {i+1}")
        grouped.setdefault(_key(row, cols), []).append(i)
    return grouped


def _labels(groups):
    labels = [" / ".join(_display(x) for x in group) for group in groups]
    if len(set(labels)) != len(labels) or any(not s.strip() for s in labels):
        return [canonical(group).decode() for group in groups]
    return labels


@tool("table.summarize",
      "Group by one or more columns (or [] for all). Measures are [column,aggregate,output name]. "
      "Use sum/mean/median/min/max/count/distinct excluding nulls, size including nulls, or unique. "
      "One grouped measure also supplies labels and values for plots.",
      dict(_SALES, group=["Site"], measures=[["Units", "sum", "Total"], ["Day", "distinct", "Days"]]),
      {"headers": ["Site", "Total", "Days"], "rows": [["Bay", 8, 2], ["Hill", 8, 1]]})
def summarize(headers: list[str], rows: list, group: list[str], measures: list):
    data = _frame(headers, rows)
    by = _columns(headers, group, True)
    require(measures and all(type(m) is list and len(m) == 3 and m[1] in _AGGS for m in measures),
            "Use [column, aggregate, output name] measures")
    names = group+[m[2] for m in measures]
    _names(names, 64)
    specs = [(_columns(headers, [h])[0], op) for h, op, _ in measures]
    groups = _groups(data, by) if by else {(): list(range(len(data)))}
    _bounds(len(names), len(groups))
    out = []
    for ids in groups.values():
        base = _pick(data[ids[0]], by) if by else []
        out.append(base+[_aggregate([data[i][j] for i in ids], op) for j, op in specs])
    plots = {}
    if by and len(specs) == 1:
        plots = dict(labels=_labels([r[:-1] for r in out]), values=[r[-1] for r in out])
    return _emit(names, out, **plots)


@tool("table.pivot",
      "Spread a column into first-seen categories by index columns. Aggregate repeats by sum, mean, median, "
      "min, max, count, size or distinct. Use unique for lossless reshaping. fill_zero fills empty numeric "
      "results. Pass labels, categories and values to plot.heatmap.",
      dict(_SALES, index=["Site"], column="Day", value="Units", fill_zero=True),
      {"headers": ["Site", "Mon", "Tue"], "rows": [["Bay", 7, 1], ["Hill", 0, 8]],
       "values": [[7, 1], [0, 8]], "labels": ["Bay", "Hill"]})
def pivot(headers: list[str], rows: list, index: list[str], column: str, value: str,
          aggregate: str = "sum", fill_zero: bool = False):
    data = _frame(headers, rows)
    require(data and aggregate in _AGGS, "Provide observations and a supported aggregate")
    *by, cat, val = _columns(headers, index+[column, value])
    levels, groups = {}, {}
    for row in data:
        require(not _blank(row[cat]), "Category labels must be nonblank")
        level = _typed(row[cat])
        levels.setdefault(level, _display(row[cat]))
        token = _key(row, by)
        if token not in groups:
            groups[token] = (_pick(row, by), {})
        groups[token][1].setdefault(level, []).append(row[val])
    categories = list(levels.values())
    names = index+categories
    _names(names, 64)
    _bounds(len(names), len(groups))
    values, rows_out, labels = [], [], []
    for base, cells in groups.values():
        result = []
        for level in levels:
            x = _aggregate(cells[level], aggregate) if level in cells else None
            result.append(0 if fill_zero and x is None else x)
        values.append(result)
        rows_out.append(base+result)
        labels.append(base)
    return _emit(names, rows_out, labels=_labels(labels) if by else ["All"], categories=categories, values=values)


@tool("table.unpivot",
      "Keep the index columns and stack all remaining columns into variable and value pairs in row order. "
      "Nulls are retained by default. Invert with table.pivot using aggregate unique.",
      {"headers": ["ID", "Jan", "Feb"], "rows": [["002", 4, None], ["007", 5, 8]], "index": ["ID"]},
      {"headers": ["ID", "variable", "value"],
       "rows": [["002", "Jan", 4], ["002", "Feb", None], ["007", "Jan", 5], ["007", "Feb", 8]]})
def unpivot(headers: list[str], rows: list, index: list[str], variable: str = "variable",
            value: str = "value", drop_null: bool = False):
    data = _frame(headers, rows)
    by = _columns(headers, index, True)
    names = index+[variable, value]
    _names(names, 64)
    fields = [j for j in range(len(headers)) if j not in by]
    require(fields, "Choose at least one column outside the index")
    out = []
    for row in data:
        for j in fields:
            if drop_null and row[j] is None:
                continue
            _bounds(len(names), len(out)+1)
            out.append(_pick(row, by)+[headers[j], row[j]])
    return _emit(names, out)


def _extend(headers, extra, prefix):
    names = list(headers)
    for name in extra:
        if name in names:
            name = prefix+"."+name
        require(name not in names, "Output column collision. Rename the conflicting heading first.")
        names.append(name)
    _names(names, 64)
    return names


def _join_index(data, cols, unique):
    groups, tokens = {}, []
    for i, row in enumerate(data):
        token = None if any(_blank(row[j]) for j in cols) else _key(row, cols)
        tokens.append(token)
        if token is not None:
            require(not unique or token not in groups, f"Join cardinality violated at data row {i+1}")
            groups.setdefault(token, []).append(i)
    return groups, tokens


@tool("table.join",
      "Flat left, inner, right or full join on composite typed keys. Blank keys never match. "
      "Validate many_to_one (default), one_to_one, one_to_many or many_to_many before expanding. "
      "Right-side name collisions receive a right. prefix. Source pairs are one-based.",
      {"headers": ["ID", "Qty"], "rows": [["01", 3], ["02", 5]], "keys": ["ID"],
       "right_headers": ["Code", "Item"], "right_keys": ["Code"], "right_rows": [["02", "Rope"], ["03", "Tape"]],
       "how": "full"},
      {"headers": ["ID", "Qty", "Item"], "rows": [["01", 3, None], ["02", 5, "Rope"], ["03", None, "Tape"]],
       "source_pairs": [[1, None], [2, 1], [None, 2]]})
def join(headers: list[str], rows: list, right_headers: list[str], right_rows: list, keys: list[str],
         right_keys: list[str] = [], how: str = "left", cardinality: str = "many_to_one"):
    left, right = _frame(headers, rows), _frame(right_headers, right_rows)
    lk, rk = _columns(headers, keys), _columns(right_headers, right_keys or keys)
    require(len(lk) == len(rk), "Choose equally many left and right key columns")
    require(how in ("inner", "left", "right", "full") and cardinality in
            ("one_to_one", "one_to_many", "many_to_one", "many_to_many"), "Unknown join mode or cardinality")
    extras = [i for i in range(len(right_headers)) if i not in rk]
    names = _extend(headers, _pick(right_headers, extras), "right")
    li, lt = _join_index(left, lk, cardinality.startswith("one_"))
    ri, rt = _join_index(right, rk, cardinality.endswith("_one"))
    matched = sum(len(ri.get(k, ())) for k in lt)
    only_left = sum(k not in ri for k in lt)
    only_right = sum(k not in li for k in rt)
    size = matched+(only_left if how in ("left", "full") else 0)+(only_right if how in ("right", "full") else 0)
    _bounds(len(names), size)
    out, source = [], []

    def add(i, j):
        base = left[i] if i is not None else [None]*len(headers)
        if i is None:
            for a, b in zip(lk, rk):
                base[a] = right[j][b]
        out.append(base+(_pick(right[j], extras) if j is not None else [None]*len(extras)))
        source.append([None if i is None else i+1, None if j is None else j+1])

    if how == "right":
        for j, token in enumerate(rt):
            for i in li.get(token, (None,)):
                add(i, j)
    else:
        for i, token in enumerate(lt):
            for j in ri.get(token, () if how == "inner" else (None,)):
                add(i, j)
        if how == "full":
            for j, token in enumerate(rt):
                if token not in li:
                    add(None, j)
    return _emit(names, out, source_pairs=source, matched_pairs=matched,
                 left_unmatched=only_left, right_unmatched=only_right)


@tool("table.reconcile",
      "Compare snapshots by complete unique composite keys. Report changed cells and left_only/right_only "
      "fields, including right minus left for numeric changes beyond an absolute tolerance. "
      "Select compare columns explicitly when schemas differ.",
      {"headers": ["ID", "Units"], "rows": [["01", 3], ["02", 5]], "keys": ["ID"],
       "right_headers": ["ID", "Units"], "right_rows": [["02", 6], ["03", 7]]},
      {"rows": [["01", "left_only", "Units", 3, None, None], ["02", "changed", "Units", 5, 6, 1],
                ["03", "right_only", "Units", None, 7, None]], "changed": 1, "unchanged": 0})
def reconcile(headers: list[str], rows: list, right_headers: list[str], right_rows: list, keys: list[str],
              compare: list[str] = [], tolerance: float = 0):
    left, right = _frame(headers, rows), _frame(right_headers, right_rows)
    lk, rk = _columns(headers, keys), _columns(right_headers, keys)
    require(tolerance >= 0, "Use a nonnegative absolute tolerance")
    require(compare or set(headers) == set(right_headers), "Specify compare columns when the headers differ")
    fields = compare or [h for h in headers if h not in keys]
    require(not set(fields).intersection(keys), "Compare non-key columns")
    a, b = _columns(headers, fields, True), _columns(right_headers, fields, True)
    li, ri = _groups(left, lk, True), _groups(right, rk, True)
    require(all(len(ids) == 1 for idx in (li, ri) for ids in idx.values()), "Reconciliation requires unique keys")
    names = _extend(keys, ["status", "field", "left", "right", "delta"], "change")
    counts = dict(left_only=0, right_only=0, changed=0, unchanged=0)
    out = []
    for token in dict.fromkeys([*li, *ri]):
        lrow = left[li[token][0]] if token in li else None
        rrow = right[ri[token][0]] if token in ri else None
        key = _pick(lrow, lk) if lrow is not None else _pick(rrow, rk)
        status = "left_only" if rrow is None else "right_only" if lrow is None else "changed"
        before = len(out)
        for field, j, k in zip(fields, a, b):
            x = lrow[j] if lrow is not None else None
            y = rrow[k] if rrow is not None else None
            delta = None
            if status == "changed":
                if _typed(x) == _typed(y):
                    continue
                if type(x) in _NUM and type(y) in _NUM:
                    with localcontext() as ctx:
                        ctx.prec = 360
                        diff = _decimal(y)-_decimal(x)
                        if abs(diff) <= _decimal(tolerance):
                            continue
                        delta = _numeric(diff)
            out.append(key+[status, field, x, y, delta])
            _bounds(len(names), len(out))
        if status != "changed" and not fields:
            out.append(key+[status, None, None, None, None])
        counts[status if len(out) != before else "unchanged"] += 1
    return _emit(names, out, **counts)


@tool("table.deduplicate",
      "Collapse identical rows by complete typed keys. Conflicting records require an explicit first or last "
      "choice. Merge fills nulls only where populated values agree. Report source row groups and conflicts.",
      {"headers": ["ID", "Town", "Qty"], "rows": [["07", "Bay", None], ["09", "Hill", 2], ["07", None, 6]],
       "keys": ["ID"], "keep": "merge"},
      {"rows": [["07", "Bay", 6], ["09", "Hill", 2]], "removed": 1, "source_groups": [[1, 3], [2]]})
def deduplicate(headers: list[str], rows: list, keys: list[str], keep: str = "error"):
    data = _frame(headers, rows)
    cols = _columns(headers, keys)
    require(keep in ("error", "first", "last", "merge"), "Use keep error, first, last or merge")
    groups = _groups(data, cols, True)
    out, source, conflicts = [], [], []
    for ids in groups.values():
        numbers = [i+1 for i in ids]
        source.append(numbers)
        row = list(data[ids[-1] if keep == "last" else ids[0]])
        different = []
        if len(ids) > 1:
            for j, h in enumerate(headers):
                values = [data[i][j] for i in ids]
                if keep == "merge":
                    values = [v for v in values if v is not None]
                    row[j] = values[0] if values else None
                if len({_typed(x) for x in values}) > 1:
                    different.append(h)
        if different:
            require(keep in ("first", "last"), f"Conflicting rows at data row {ids[0]+1}. Choose first or last.")
            conflicts.append({"rows": numbers, "columns": different})
        out.append(row)
    return _emit(headers, out, removed=len(data)-len(out), source_groups=source, conflicts=conflicts)


def _rule(spec):
    require(type(spec) is dict and spec and spec.keys() <= {"required", "type", "min", "max", "allowed"},
            "Use nonempty rules with required, type, min, max or allowed")
    kind = spec.get("type", "any")
    require(kind in ("text", "number", "integer", "boolean", "date", "any") and
            type(spec.get("required", False)) is bool, "Use a supported type and a boolean required flag")
    bounded = "min" in spec or "max" in spec
    low, high = spec.get("min", -10**12), spec.get("max", 10**12)
    require(type(low) in _NUM and type(high) in _NUM and low <= high
            and (not bounded or kind in ("any", "number", "integer")), "Use ordered numeric bounds on numbers")
    allowed = None
    if "allowed" in spec:
        vals = spec["allowed"]
        require(type(vals) is list and vals and None not in vals, "Use a nonempty list of non-null allowed values")
        for x in vals:
            _check(x)
        allowed = {_typed(x) for x in vals}

    def check(x):
        if _blank(x):
            return "required" if spec.get("required") else None
        if kind == "date":
            try:
                _convert(x, "date")
            except ValueError:
                return "date"
        if ((kind == "number" or bounded) and type(x) not in _NUM
                or kind == "integer" and (type(x) not in _NUM or int(x) != x)
                or kind == "boolean" and type(x) is not bool or kind == "text" and type(x) is not str):
            return "type"
        if bounded and not low <= x <= high:
            return "range"
        if allowed is not None and _typed(x) not in allowed:
            return "allowed"
        return None
    return check


@tool("table.quality",
      "Flag source rows with missing/duplicate composite keys or column rule failures. Rules accept required, "
      "type (text/integer/number/boolean/date), inclusive numeric min/max and allowed values. "
      "Return a flagged spreadsheet plus clean_headers and clean_rows.",
      {"headers": ["ID", "Qty"], "rows": [["01", 1], ["02", -3], ["01", 4], ["03", 0]], "keys": ["ID"],
       "rules": {"Qty": {"type": "integer", "min": 0, "required": True}}},
      {"row_count": 3, "clean_rows": [["03", 0]], "issue_counts": {"duplicate_key": 2, "range": 1}})
def quality(headers: list[str], rows: list, rules: dict, keys: list[str] = []):
    data = _frame(headers, rows)
    require((rules or keys) and rules.keys() <= set(headers), "Specify keys or column rules")
    checks = [(j, _rule(rules[h])) for j, h in enumerate(headers) if h in rules]
    cols = _columns(headers, keys, True)
    index, tokens = _join_index(data, cols, False) if keys else ({}, [])
    names = _extend(headers, ["source_row", "issues"], "check")
    counts, flagged, clean = {}, [], []
    for i, row in enumerate(data):
        issues = []
        if keys:
            token = tokens[i]
            if token is None:
                issues.append(("", "missing_key"))
            elif len(index[token]) > 1:
                issues.append(("", "duplicate_key"))
        for j, check in checks:
            issue = check(row[j])
            if issue:
                issues.append((headers[j], issue))
        if issues:
            for _, code in issues:
                counts[code] = counts.get(code, 0)+1
            message = " | ".join(f"{h} {code}" if h else code for h, code in issues)
            flagged.append(row+[i+1, message])
        else:
            clean.append(row)
    _bounds(len(headers), len(clean))
    return _emit(names, flagged, clean_headers=headers, clean_rows=clean,
                 clean_count=len(clean), issue_counts=counts)
