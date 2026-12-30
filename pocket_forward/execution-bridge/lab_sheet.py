"""A single-sheet, in-memory formula interpreter for JSON cell maps.

The pinned handsontable/formula-parser selection at
4ef971bfa550af631d1c79636455c4cb7730123d illustrates formula syntax and
A1 addressing. This is an independent implementation with a fixed grammar,
a closed function table, a dependency graph and its own calculation rules.
There is no workbook loading, host language evaluation or extension mechanism.

A string beginning with = is a formula. Prefix text with an apostrophe to
force a literal. Unspecified cells are blank. Arithmetic treats blanks as
zero and booleans as 0/1, and rejects text. Aggregates use numeric cells only.
Comparisons ignore case, and criteria use literal strings without wildcards.
Ranges are row-major rectangles. Values use finite binary64 arithmetic and
ROUND breaks decimal ties away from zero. There are no spilled arrays, named
ranges, volatile functions, external references, dates or custom formats.
Static dependencies cover both IF branches. Active dependencies follow only
the selected branch. Errors carry an originating address in the result.
"""
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN, ROUND_UP, localcontext
import heapq
import math
import re
from statistics import median

from lab_core import MAX_INPUT, MAX_RESULT, canonical, require, tool


_CELL = re.compile(r"(\$?)([A-Za-z]{1,3})(\$?)([1-9][0-9]{0,6})")
_NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
_TOKEN = re.compile(
    r'(?P<space>\s+)|(?P<string>"(?:[^"]|"")*")|(?P<number>'+_NUMBER+r')|'
    r'(?P<cell>\$?[A-Za-z]{1,3}\$?[1-9][0-9]{0,6})(?![A-Za-z0-9_])|'
    r'(?P<name>[A-Za-z][A-Za-z0-9_]*)|(?P<op><=|>=|<>|[()+*/%&^=,:<>-])'
)
_COMPARISONS = ("<>", "<=", ">=", "=", "<", ">")
# Excel-style unary signs bind before exponentiation. All binary operators
# of the same precedence, including powers, associate left to right.
_PREC = {**dict.fromkeys(_COMPARISONS, 1), "&": 2, "+": 3, "-": 3, "*": 4, "/": 4, "^": 5, "%": 6}
_AGGREGATES = frozenset("SUM PRODUCT AVERAGE COUNT COUNTA COUNTBLANK MIN MAX MEDIAN AND OR CONCAT".split())
_CRITERIA = frozenset("COUNTIF COUNTIFS SUMIF SUMIFS AVERAGEIF AVERAGEIFS".split())
_ARITY = {
    **dict.fromkeys(_AGGREGATES, (1, 32)),
    **dict.fromkeys("ABS INT SQRT NOT LEN LOWER UPPER TRIM".split(), (1, 1)),
    **dict.fromkeys("ROUND ROUNDUP ROUNDDOWN MOD POWER IFERROR COUNTIF".split(), (2, 2)),
    "IF": (2, 3), "TRUE": (0, 0), "FALSE": (0, 0), "SUMPRODUCT": (1, 16),
    "SUMIF": (2, 3), "AVERAGEIF": (2, 3), "COUNTIFS": (2, 32),
    "SUMIFS": (3, 31), "AVERAGEIFS": (3, 31),
    "INDEX": (2, 3), "XLOOKUP": (3, 4), "PMT": (3, 5), "NPV": (2, 32),
}
_MAX_TEXT = 2048
_MAX_REFS = 4096


def _position(label):
    m = _CELL.fullmatch(label) if type(label) is str else None
    require(m, "Use an A1 cell address")
    col = 0
    for ch in m[2].upper():
        col = 26*col+ord(ch)-64
    row = int(m[4])
    require(col <= 16384 and row <= 1048576, "Cell is outside A1:XFD1048576")
    return row, col


def _address(row, col, lock_row="", lock_col=""):
    require(1 <= row <= 1048576 and 1 <= col <= 16384, "Translated cell falls outside the worksheet")
    letters = ""
    while col:
        col, digit = divmod(col-1, 26)
        letters = chr(65+digit)+letters
    return lock_col+letters+lock_row+str(row)


def _key(label):
    return _address(*_position(label))


def _ordered(labels):
    return sorted(labels, key=_position)


@dataclass(frozen=True)
class _Area:
    rows: int
    cols: int
    cells: tuple


def _area(start, end):
    (r1, c1), (r2, c2) = _position(start), _position(end)
    lo, hi = sorted((r1, r2))
    left, right = sorted((c1, c2))
    rows, cols = hi-lo+1, right-left+1
    require(rows*cols <= 512, "Limit each rectangular range to 512 cells")
    return _Area(rows, cols, tuple(_address(r, c) for r in range(lo, hi+1) for c in range(left, right+1)))


def _literal(text):
    amount = float(text)
    coefficient = text.lower().split("e", 1)[0]
    require(math.isfinite(amount) and abs(amount) <= 1e12 and
            (amount != 0 or not any(c in "123456789" for c in coefficient)),
            "Use finite literal numbers up to 1e12 without underflow")
    return amount


def _tokens(formula):
    require(type(formula) is str and formula.startswith("=") and len(formula) <= 1024,
            "Begin formulas with = and use at most 1024 characters")
    pos = 1
    tokens = []
    while pos < len(formula):
        match = _TOKEN.match(formula, pos)
        require(match, f"Unsupported formula syntax at character {pos+1}")
        pos = match.end()
        if match.lastgroup != "space":
            require(len(tokens) < 256, "Limit each formula to 256 tokens")
            tokens.append((match.lastgroup, match.group(), match.start(), pos))
    tokens.append(("end", "", pos, pos))
    return tokens


@dataclass(frozen=True)
class _Node:
    op: str
    data: object
    depth: int = 1


def _branch(op, children):
    depth = 1+max((child.depth for child in children), default=0)
    require(depth <= 40, "Formula expression is too deep")
    require(all(child.op != "range" for child in children) or op in _ARITY,
            "Use ranges as direct inputs to range functions")
    return _Node(op, tuple(children), depth)


def _call_node(name, args):
    low, high = _ARITY[name]
    require(low <= len(args) <= high, "Incorrect argument count for "+name)
    ranges = set()
    if name in ("COUNTIF", "SUMIF", "AVERAGEIF"):
        ranges = {0, 2}
    elif name in ("COUNTIFS", "SUMIFS", "AVERAGEIFS"):
        offset = int(name != "COUNTIFS")
        require((len(args)-offset) % 2 == 0, "Use range and criterion pairs")
        ranges = set(range(offset, len(args), 2)) | ({0} if offset else set())
    elif name == "SUMPRODUCT":
        ranges = set(range(len(args)))
    elif name == "INDEX":
        ranges = {0}
    elif name == "XLOOKUP":
        ranges = {1, 2}
    for i, arg in enumerate(args):
        if i in ranges:
            require(arg.op in ("ref", "range"), f"{name} needs a cell or rectangle here")
            if arg.op == "ref":
                args[i] = _Node("range", _Area(1, 1, (arg.data,)))
        elif name not in _AGGREGATES and not (name == "NPV" and i > 0):
            require(arg.op != "range", "A scalar expression is required here")
    shapes = {(a.data.rows, a.data.cols) for a in args if a.op == "range"}
    if name in _CRITERIA or name in ("SUMPRODUCT", "XLOOKUP"):
        require(len(shapes) == 1, "Use rectangles of identical dimensions")
    if name == "XLOOKUP":
        require(min(next(iter(shapes))) == 1, "Exact XLOOKUP uses one row or one column")
    return _branch(name, args)


class _Formula:
    """Parse all branches once, recording even currently inactive references."""

    def __init__(self, formula):
        self.tokens = _tokens(formula)
        self.at = 0
        self.references = []
        self.root = self.expression()
        require(self.peek() == "", "Unexpected trailing formula tokens")
        require(self.root.op != "range", "A formula must return a scalar")

    def peek(self):
        return self.tokens[self.at][1]

    def take(self, expected=None):
        token = self.tokens[self.at]
        require(token[0] != "end" and (expected is None or token[1] == expected),
                f"Check formula syntax at character {token[2]+1}")
        self.at += 1
        return token[:2]

    def expression(self, minimum=1, depth=0):
        require(depth <= 40, "Formula nesting exceeds 40 levels")
        kind, value = self.take()
        if kind == "number":
            node = _Node("literal", _literal(value))
        elif kind == "string":
            node = _Node("literal", value[1:-1].replace('""', '"'))
        elif kind == "cell":
            if self.peek() == ":":
                self.take()
                next_type, end = self.take()
                require(next_type == "cell", "Use two cell addresses for a range")
                region = _area(value, end)
                self.references.extend(region.cells)
                node = _Node("range", region)
            else:
                name = _key(value)
                self.references.append(name)
                node = _Node("ref", name)
            require(len(self.references) <= _MAX_REFS, "Too many references in one formula")
        elif kind == "name":
            name = value.upper()
            if name in ("TRUE", "FALSE") and self.peek() != "(":
                node = _Node("literal", name == "TRUE")
            else:
                require(name in _ARITY, "Unsupported function or named reference")
                self.take("(")
                args = []
                if self.peek() != ")":
                    while True:
                        args.append(self.expression(depth=depth+1))
                        if self.peek() != ",":
                            break
                        self.take(",")
                self.take(")")
                node = _call_node(name, args)
        elif value == "(":
            node = self.expression(depth=depth+1)
            self.take(")")
        elif value in ("+", "-"):
            node = _branch("u"+value, [self.expression(7, depth+1)])
        else:
            require(False, "Expected a number, quoted text, cell, function or grouped expression")
        while _PREC.get(self.peek(), 0) >= minimum:
            _, op = self.take()
            if op == "%":
                node = _branch("%", [node])
            else:
                node = _branch(op, [node, self.expression(_PREC[op]+1, depth+1)])
        return node


def _normalize(cells):
    require(type(cells) is dict and 1 <= len(cells) <= 512, "Supply a map of 1 to 512 A1 cells")
    data = {}
    for key, value in cells.items():
        label = _key(key)
        require(label not in data, "Duplicate cell after normalizing address spelling")
        require(value is None or type(value) in (float, int, str, bool), "Cell values must be JSON scalars")
        if type(value) in (float, int):
            require(abs(value) <= 1e12 and math.isfinite(value), "Use a finite numeric input up to 1e12")
        if type(value) is str:
            require(len(value) <= _MAX_TEXT, "Use at most 2048 characters per cell")
        data[label] = value
    return data


def _closure(edges, start):
    found = set(start)
    todo = list(found)
    while todo:
        for key in edges.get(todo.pop(), ()):
            if key not in found:
                found.add(key)
                todo.append(key)
    return found


class _Sheet:
    def __init__(self, cells):
        self.cells = _normalize(cells)
        self.formulas = {}
        self.inputs = {}
        self.references = {}
        self.consumers = defaultdict(set)
        count = 0
        for key in _ordered(self.cells):
            value = self.cells[key]
            if type(value) is str and value.startswith("="):
                formula = _Formula(value)
                count += len(formula.references)
                require(count <= _MAX_REFS, "Limit the whole sheet to 4096 expanded references")
                self.formulas[key] = formula.root
                refs = set(formula.references)
                self.references[key] = refs
                for label in refs:
                    self.consumers[label].add(key)
            else:
                self.inputs[key] = value[1:] if type(value) is str and value.startswith("'") else value


@dataclass(frozen=True)
class _Problem:
    code: str
    origin: str


class _Fault(Exception):
    def __init__(self, code, origin=None):
        self.code, self.origin = code, origin


def _numeric(value):
    return type(value) in (int, float)


def _number(value):
    if value is None:
        return 0.0
    if _numeric(value) or type(value) is bool:
        return float(value)
    raise _Fault("#VALUE!")


def _integer(value):
    number = _number(value)
    if not number.is_integer():
        raise _Fault("#VALUE!")
    return int(number)


def _valid(value):
    if _numeric(value) and (not math.isfinite(value) or abs(value) > 1e100):
        raise _Fault("#NUM!")
    if type(value) is str and len(value) > _MAX_TEXT:
        raise _Fault("#VALUE!")
    return value


def _text(value):
    if value is None:
        return ""
    if type(value) is bool:
        return "TRUE" if value else "FALSE"
    if type(value) is float and value.is_integer():
        return str(int(value))
    return str(value)


def _compare(op, a, b):
    if a is None:
        a = "" if type(b) is str else False if type(b) is bool else 0
    if b is None:
        b = "" if type(a) is str else False if type(a) is bool else 0
    if type(a) is str and type(b) is str:
        a, b = a.casefold(), b.casefold()
    elif type(a) is not type(b) and not (_numeric(a) and _numeric(b)):
        if op in ("=", "<>"):
            return op == "<>"
        raise _Fault("#VALUE!")
    return {"=": a == b, "<>": a != b, "<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[op]


def _criterion(value):
    """Parse only a literal comparison prefix, never a user-supplied pattern."""
    if type(value) is not str:
        return "=", value
    op = next((s for s in _COMPARISONS if value.startswith(s)), "")
    value = value[len(op):]
    if re.fullmatch(r"[+-]?"+_NUMBER, value):
        number = float(value)
        if not math.isfinite(number) or (number == 0 and any(d in "123456789" for d in value.lower().split("e")[0])):
            raise _Fault("#NUM!")
        value = number
    elif value.upper() in ("TRUE", "FALSE"):
        value = value.upper() == "TRUE"
    return op or "=", value


def _matches(value, criteria):
    op, expected = criteria
    if value is None and _numeric(expected):
        return op == "<>"
    if type(value) is not type(expected) and not (_numeric(value) and _numeric(expected)) and value is not None:
        return op == "<>"
    return _compare(op, value, expected)


def _aggregate(op, items):
    if op == "COUNTBLANK":
        return sum(v is None or v == "" for v in items)
    if op == "COUNTA":
        return sum(v is not None for v in items)
    if op == "CONCAT":
        chunks = []
        length = 0
        for value in items:
            chunk = _text(value)
            length += len(chunk)
            if length > _MAX_TEXT:
                raise _Fault("#VALUE!")
            chunks.append(chunk)
        return "".join(chunks)
    if op in ("AND", "OR"):
        values = [bool(_number(v)) for v in items if v is not None and type(v) is not str]
        if not values:
            raise _Fault("#VALUE!")
        return all(values) if op == "AND" else any(values)
    numbers = [v for v in items if _numeric(v)]
    if op == "COUNT":
        return len(numbers)
    if op == "SUM":
        return math.fsum(numbers)
    if op == "AVERAGE":
        if not numbers:
            raise _Fault("#DIV/0!")
        return math.fsum(numbers)/len(numbers)
    if not numbers:
        return 0.0
    if op == "MIN":
        return min(numbers)
    if op == "MAX":
        return max(numbers)
    if op == "MEDIAN":
        return median(numbers)
    if op == "PRODUCT":
        result = 1.0
        for n in numbers:
            result = _valid(result*n)
        return result
    raise _Fault("#VALUE!")


def _conditional(op, args):
    if op.endswith("IFS"):
        offset = int(op != "COUNTIFS")
        checks = [(args[i], _criterion(args[i+1])) for i in range(offset, len(args), 2)]
        values = args[0]
    else:
        checks = [(args[0], _criterion(args[1]))]
        values = args[2] if len(args) == 3 else args[0]
    selected = [v for i, v in enumerate(values) if all(_matches(row[i], cond) for row, cond in checks)]
    if op.startswith("COUNT"):
        return len(selected)
    return _aggregate("AVERAGE" if op.startswith("AVERAGE") else "SUM", selected)


def _power(base, exponent):
    if base == 0 and exponent < 0:
        raise _Fault("#DIV/0!")
    if abs(exponent) > 1e6 or base == 0 and exponent == 0:
        raise _Fault("#NUM!")
    return math.pow(base, exponent)


def _payment(args):
    rate, periods, present, *optional = [_number(a) for a in args]
    future = optional[0] if optional else 0
    due = optional[1] if len(optional) == 2 else 0
    if not -1 < rate or not 0 < periods <= 120000 or due not in (0, 1):
        raise _Fault("#NUM!")
    if rate == 0:
        return -(present+future)/periods
    # Avoid subtracting two almost identical powers at small positive rates.
    growth = periods*math.log1p(rate)
    factor = 0.0 if growth > 709 else rate/math.expm1(growth)
    return -(rate*present+(present+future)*factor)/(1+rate*due)


def _calculate(op, args):
    if op in _COMPARISONS:
        return _compare(op, *args)
    if op == "&":
        return _text(args[0])+_text(args[1])
    if op in ("TRUE", "FALSE"):
        return op == "TRUE"
    if op in _CRITERIA:
        return _conditional(op, args)
    if op in _AGGREGATES:
        return _aggregate(op, (v for arg in args for v in (arg if type(arg) is list else [arg])))
    if op == "SUMPRODUCT":
        # Non-numeric entries in a rectangle count as zero.
        return math.fsum(math.prod(float(v) if _numeric(v) else 0.0 for v in row) for row in zip(*args))
    if op == "PMT":
        return _payment(args)
    if op == "NPV":
        rate = _number(args[0])
        if rate <= -1:
            raise _Fault("#NUM!")
        cash = [v for arg in args[1:] for v in (arg if type(arg) is list else [arg]) if _numeric(v)]
        return math.fsum(v*math.exp(-i*math.log1p(rate)) for i, v in enumerate(cash, 1))
    if op in ("LEN", "UPPER", "LOWER", "TRIM"):
        text = _text(args[0])
        if op == "LEN":
            return len(text)
        if op == "TRIM":
            return " ".join(text.split())
        return text.upper() if op == "UPPER" else text.lower()
    x = _number(args[0])
    if op == "NOT":
        return not x
    if op == "u+":
        return x
    if op == "u-":
        return -x
    if op == "%":
        return x/100
    if op == "INT":
        return math.floor(x)
    if op == "SQRT":
        return math.sqrt(x)
    if op == "ABS":
        return abs(x)
    if op in ("ROUND", "ROUNDDOWN", "ROUNDUP"):
        digits = _integer(args[1])
        if abs(digits) > 12:
            raise _Fault("#NUM!")
        mode = {"ROUND": ROUND_HALF_UP, "ROUNDUP": ROUND_UP, "ROUNDDOWN": ROUND_DOWN}[op]
        with localcontext() as ctx:
            ctx.prec = 120
            return float(Decimal(str(x)).quantize(Decimal(1).scaleb(-digits), rounding=mode))
    y = _number(args[1])
    if op == "+":
        return x+y
    if op == "-":
        return x-y
    if op == "*":
        return x*y
    if op == "/":
        return x/y
    if op == "MOD":
        return x % y
    if op in ("^", "POWER"):
        return _power(x, y)
    raise _Fault("#VALUE!")


def _read(key):
    value = yield key
    if isinstance(value, _Problem):
        raise _Fault(value.code, value.origin)
    return value


def _resolve(node):
    """Yield cell requests to an iterative scheduler. Only expression depth
    uses Python recursion, even for a chain of hundreds of cell references.
    """
    op, args = node.op, node.data
    if op == "literal":
        return args
    if op == "ref":
        return (yield from _read(args))
    if op == "range":
        data = []
        for key in args.cells:
            data.append((yield from _read(key)))
        return data
    if op == "IF":
        test = yield from _resolve(args[0])
        if _number(test):
            return (yield from _resolve(args[1]))
        if len(args) == 3:
            return (yield from _resolve(args[2]))
        return False
    if op == "IFERROR":
        try:
            return (yield from _resolve(args[0]))
        except _Fault as exc:
            if exc.code == "#CYCLE!":
                raise
            return (yield from _resolve(args[1]))
    if op == "INDEX":
        area = args[0].data
        row = _integer((yield from _resolve(args[1])))
        col = _integer((yield from _resolve(args[2]))) if len(args) == 3 else 1
        if not 1 <= row <= area.rows or not 1 <= col <= area.cols:
            raise _Fault("#REF!")
        return (yield from _read(area.cells[(row-1)*area.cols+col-1]))
    if op == "XLOOKUP":
        lookup = yield from _resolve(args[0])
        for key, target in zip(args[1].data.cells, args[2].data.cells):
            if _compare("=", lookup, (yield from _read(key))):
                return (yield from _read(target))
        if len(args) == 4:
            return (yield from _resolve(args[3]))
        raise _Fault("#N/A")
    values = []
    for arg in args:
        values.append((yield from _resolve(arg)))
    try:
        return _valid(_calculate(op, values))
    except ZeroDivisionError:
        raise _Fault("#DIV/0!") from None
    except (ArithmeticError, ValueError):
        raise _Fault("#NUM!") from None


class _Runtime:
    def __init__(self, sheet, cache=None, overrides=None):
        self.sheet = sheet
        self.cache = dict(cache or {})
        self.cache.update(sheet.inputs)
        self.cache.update(overrides or {})
        self.computed = []
        self.blanks = set()

    def get(self, name):
        if name in self.cache:
            return self.cache[name]
        frames = [(name, _resolve(self.sheet.formulas[name]))]
        active = {name}
        signal = None
        while frames:
            key, runner = frames[-1]
            try:
                ref = runner.send(signal)
            except StopIteration as result:
                signal = result.value
            except _Fault as exc:
                signal = _Problem(exc.code, exc.origin or key)
            else:
                if ref in self.cache:
                    signal = self.cache[ref]
                elif ref in active:
                    # Name a cycle by its first address in worksheet order.
                    # An edit may change where the scheduler enters a loop.
                    path = [label for label, _ in frames]
                    anchor = min(path[path.index(ref):], key=_position)
                    signal = _Problem("#CYCLE!", anchor)
                elif ref in self.sheet.formulas:
                    frames.append((ref, _resolve(self.sheet.formulas[ref])))
                    active.add(ref)
                    signal = None
                else:
                    self.blanks.add(ref)
                    signal = None
                continue
            frames.pop()
            active.remove(key)
            self.computed.append(key)
            self.cache[key] = signal
        return self.cache[name]

    def report(self, keys):
        values, errors = {}, {}
        for key in keys:
            value = self.get(key)
            if isinstance(value, _Problem):
                errors[key] = dict(code=value.code, origin=value.origin)
                value = None
            values[key] = value
        return dict(values=values, errors=errors)


def _cycles(sheet):
    """Kahn ordering plus strongly connected components in the residue."""
    formulas = sheet.formulas.keys()
    counts = {name: len(refs & formulas) for name, refs in sheet.references.items()}
    ready = [(_position(k), k) for k, count in counts.items() if not count]
    heapq.heapify(ready)
    order = []
    while ready:
        _, key = heapq.heappop(ready)
        order.append(key)
        for dependent in sheet.consumers.get(key, ()):
            counts[dependent] -= 1
            if not counts[dependent]:
                heapq.heappush(ready, (_position(dependent), dependent))
    pending = formulas-set(order)
    cycles, blocked = [], []
    for key in _ordered(pending):
        if key not in pending:
            continue
        component = _closure(sheet.references, [key]) & _closure(sheet.consumers, [key])
        pending.difference_update(component)
        if len(component) > 1 or key in sheet.references[key]:
            cycles.append(_ordered(component))
        else:
            blocked.append(key)
    return order, cycles, blocked


@tool("sheet.calculate",
      "Calculate a single A1 sheet with lazy IF, arithmetic, ranges, aggregates and lookups, reporting error origins per cell",
      {"cells": {"A1": 3, "A2": 5, "B1": 12, "B2": 10, "C1": "=SUMPRODUCT(A1:A2,B1:B2)",
                 "C2": "=IF(C1>=80,ROUND(C1*90%,2),C1)"}},
      {"values": {"C1": 86, "C2": 77.4}, "errors": {}})
def calculate(cells: dict):
    """Use numbers, booleans, null, text or strings beginning with =.
    A leading apostrophe escapes formula-like text. Blank reads are listed.

    Functions use comma-separated arguments. Aggregates include SUM,
    PRODUCT, AVERAGE, MIN, MAX, MEDIAN, SUMPRODUCT, COUNT, COUNTA,
    COUNTBLANK, SUMIF, SUMIFS, COUNTIF, COUNTIFS, AVERAGEIF and AVERAGEIFS.
    Criteria accept literal comparisons such as ">=2" without wildcards.
    IF and IFERROR are lazy. Use TRUE, FALSE, AND, OR and NOT for logic.
    INDEX is one-based. XLOOKUP is exact, with an optional fallback.
    Numeric functions include ABS, INT, SQRT, MOD, POWER, ROUND, ROUNDUP,
    ROUNDDOWN, PMT and NPV. Text functions include CONCAT, LEN, TRIM,
    LOWER and UPPER. No dates, external links or macros are supported.

    Limit inputs to 512 cells and 4096 expanded references overall.
    Each formula supports 1024 characters, 256 tokens and depth 40.
    """
    sheet = _Sheet(cells)
    runtime = _Runtime(sheet)
    result = runtime.report(_ordered(sheet.cells))
    return dict(result, calculated=runtime.computed, blank_reads=_ordered(runtime.blanks))


@tool("sheet.dependencies",
      "Audit potential A1 dependencies, absent inputs, calculation order and cycle components, including unselected IF branches",
      {"cells": {"A1": 2, "B1": "=A1+C1", "C1": "=B1", "D1": "=C1*2", "E1": "=A1+F1"}, "focus": "A1"},
      {"cycles": [["B1", "C1"]], "blocked": ["D1"], "missing": ["F1"], "order": ["E1"],
       "downstream": ["B1", "C1", "D1", "E1"]})
def dependencies(cells: dict, focus: str = ""):
    sheet = _Sheet(cells)
    order, cycles, blocked = _cycles(sheet)
    result = dict(precedents={k: _ordered(v) for k, v in sheet.references.items()},
                  inputs=_ordered(sheet.inputs), missing=_ordered(sheet.consumers.keys()-sheet.cells.keys()),
                  cycles=cycles, blocked=blocked, order=order)
    if focus:
        key = _key(focus)
        require(key in sheet.cells or key in sheet.consumers, "Focus must be a cell or a referenced blank")
        result.update(focus=key, upstream=_ordered(_closure(sheet.references, [key])-{key}),
                      downstream=_ordered(_closure(sheet.consumers, [key])-{key}))
    return result


def _different(a, b):
    if _numeric(a) and _numeric(b):
        return a != b
    return type(a) is not type(b) or a != b


@tool("sheet.recalculate",
      "Edit literals or formulas and recompute affected A1 dependents while retaining cached results for independent formulas",
      {"cells": {"A1": 5, "B1": "=2*A1", "C1": "=B1+1", "D1": "=7*3"}, "changes": {"A1": 6}},
      {"values": {"B1": 12, "C1": 13, "D1": 21}, "recomputed": ["B1", "C1"], "reused": ["D1"]})
def recalculate(cells: dict, changes: dict):
    old = _Sheet(cells)
    changes = _normalize(changes)
    updated = _Sheet({**old.cells, **changes})
    original = _Runtime(old)
    for key in old.formulas:
        original.get(key)
    dirty = _closure(old.consumers, changes) | _closure(updated.consumers, changes)
    keep = updated.formulas.keys()-dirty
    runtime = _Runtime(updated, {key: original.cache[key] for key in keep})
    result = runtime.report(_ordered(updated.cells))
    changed = [key for key in _ordered(updated.cells)
               if key not in old.cells or _different(original.cache[key], runtime.cache[key])]
    return dict(result, changed=changed, recomputed=runtime.computed, reused=_ordered(keep))


@tool("sheet.fill",
      "Copy one formula over an A1 rectangle, adjusting relative references and preserving $ locks, ranges and quoted text",
      {"formula": "=B2*$D$1+$A2", "origin": "C2", "destination": "C2:C4"},
      {"cells": {"C2": "=B2*$D$1+$A2", "C3": "=B3*$D$1+$A3", "C4": "=B4*$D$1+$A4"}, "count": 3})
def fill(formula: str, origin: str, destination: str):
    source = _Formula(formula)
    row, col = _position(origin)
    ends = destination.split(":")
    require(len(ends) in (1, 2), "Use a single destination cell or rectangle")
    target = _area(ends[0], ends[-1])
    generated = {}
    size = len(canonical({"cells": {}}))
    references = 0
    for label in target.cells:
        r, c = _position(label)
        pos, pieces = 0, []
        for kind, value, start, end in source.tokens:
            if kind != "cell":
                continue
            match = _CELL.fullmatch(value)
            old_r, old_c = _position(value)
            new_r = old_r if match[3] else old_r+r-row
            new_c = old_c if match[1] else old_c+c-col
            pieces.append(formula[pos:start])
            pieces.append(_address(new_r, new_c, match[3], match[1]))
            pos = end
        translated = "".join(pieces)+formula[pos:]
        # Mixed locks can change the size of a range at each position.
        references += len(_Formula(translated).references)
        size += len(canonical({label: translated}))-2+int(bool(generated))
        require(size <= MAX_INPUT and references <= _MAX_REFS, "Fill a smaller area to fit one calculation request")
        generated[label] = translated
    return dict(cells=generated, count=len(generated))


class _Model:
    """Compile once and vary numeric input cells independently from baseline."""

    def __init__(self, cells, outputs):
        self.sheet = _Sheet(cells)
        self.outputs = [_key(label) for label in outputs]
        require(1 <= len(self.outputs) <= 16 and len(self.outputs) == len(set(self.outputs))
                and all(key in self.sheet.cells for key in self.outputs), "Choose 1–16 distinct defined output cells")
        self.original = _Runtime(self.sheet)
        self.base = self.original.report(self.outputs)
        self.relevant = _closure(self.sheet.references, self.outputs)

    def variable(self, label):
        key = _key(label)
        require(_numeric(self.sheet.inputs.get(key)) and key in self.relevant,
                "Vary a numeric input referenced directly or indirectly by an output")
        return key

    def trial(self, overrides):
        for key, value in overrides.items():
            self.variable(key)
            require(_numeric(value) and abs(value) <= 1e12 and math.isfinite(value),
                    "Scenario inputs must be finite numbers up to 1e12")
        dirty = _closure(self.sheet.consumers, overrides)
        retained = {key: val for key, val in self.original.cache.items() if key not in dirty}
        return _Runtime(self.sheet, retained, overrides)

    def numeric_result(self, overrides):
        result = self.trial(overrides).get(self.outputs[0])
        require(_numeric(result), "The selected output must be numeric at each trial")
        return result


@tool("sheet.scenarios",
      "Evaluate independent numeric input scenarios against one A1 model, returning output values, baseline changes and errors",
      {"cells": {"A1": 20, "A2": 8, "B1": "=A1*A2"}, "outputs": ["B1"],
       "scenarios": [{"A1": 15}, {"A2": 10}]},
      {"baseline": {"values": {"B1": 160}}, "cases": [{"deltas": {"B1": -40}}, {"deltas": {"B1": 40}}]})
def scenarios(cells: dict, outputs: list[str], scenarios: list[dict]):
    require(1 <= len(scenarios) <= 64, "Use 1 to 64 independent scenarios")
    model = _Model(cells, outputs)
    baseline = model.base["values"]
    cases = []
    size = len(canonical(model.base))
    for inputs in scenarios:
        overrides = _normalize(inputs)
        runtime = model.trial(overrides)
        result = runtime.report(model.outputs)
        deltas = {key: v-baseline[key] for key, v in result["values"].items()
                  if _numeric(v) and _numeric(baseline[key])}
        case = dict(result, inputs=overrides, deltas=deltas, recalculated=len(runtime.computed))
        size += len(canonical(case))
        require(size < MAX_RESULT, "Use fewer outputs or scenarios")
        cases.append(case)
    return dict(baseline=model.base, cases=cases)


@tool("sheet.sensitivity",
      "Vary one input at a time above and below a baseline to estimate central slopes, elasticities and changes in an A1 output",
      {"cells": {"A1": 10, "A2": 3, "B1": "=A1^2*A2"}, "output": "B1", "steps": {"A1": 1, "A2": .5}},
      {"baseline": 300, "effects": {"A1": {"below": 243, "above": 363, "slope": 60, "elasticity": 2},
                                    "A2": {"slope": 100, "elasticity": 1}}})
def sensitivity(cells: dict, output: str, steps: dict):
    """Each step is an absolute input change. Elasticity is slope*x/y."""
    model = _Model(cells, [output])
    baseline = model.numeric_result({})
    steps = _normalize(steps)
    require(len(steps) <= 32, "Use 1 to 32 sensitivity steps")
    effects = {}
    for key in _ordered(steps):
        model.variable(key)
        step = steps[key]
        x = model.sheet.inputs[key]
        require(_numeric(step) and step > 0 and x-step < x < x+step, "Steps must be positive and change the input")
        low = model.numeric_result({key: x-step})
        high = model.numeric_result({key: x+step})
        slope = (high-low)/((x+step)-(x-step))
        elasticity = slope*x/baseline if baseline else None
        require(math.isfinite(slope) and (elasticity is None or math.isfinite(elasticity)),
                "Use steps with representable finite sensitivities")
        effects[key] = dict(input=x, step=step, below=low, above=high, slope=slope,
                            change_below=low-baseline, change_above=high-baseline, elasticity=elasticity)
    return dict(output=model.outputs[0], baseline=baseline, effects=effects)


@tool("sheet.goal_seek",
      "Find a numeric input for a target A1 output by bounded bisection and verify the absolute output residual",
      {"cells": {"A1": 2, "B1": "=A1*8-10"}, "variable": "A1", "output": "B1",
       "target": 90, "lower": 0, "upper": 100},
      {"converged": True, "input": 12.5, "value": 90, "residual": 0})
def goal_seek(cells: dict, variable: str, output: str, target: float, lower: float,
              upper: float, tolerance: float = 1e-8):
    """Assumes a continuous output with a bracketed target. Endpoints with
    the same sign do not establish absence of interior solutions. A jump
    across the target never counts as success without a small residual.
    """
    require(all(_numeric(v) and math.isfinite(v) and abs(v) <= 1e12 for v in (target, lower, upper, tolerance))
            and lower < upper and tolerance > 0, "Use ordered finite bounds and a positive absolute tolerance")
    model = _Model(cells, [output])
    key = model.variable(variable)
    require(model.outputs[0] in model.sheet.formulas, "Goal seek requires a formula output")
    trials = []
    bounds = [lower, upper]

    def sample(x):
        y = model.numeric_result({key: x})
        trials.append((x, y, y-target))
        return y-target

    def report(reason):
        x, y, residual = min(trials, key=lambda item: abs(item[2]))
        return dict(converged=abs(residual) <= tolerance, reason=reason, variable=key, output=model.outputs[0],
                    input=x, value=y, residual=residual, evaluations=len(trials),
                    bounds=bounds, final_interval=[lower, upper])

    a = sample(lower)
    if abs(a) <= tolerance:
        return report("within_tolerance")
    b = sample(upper)
    if abs(b) <= tolerance:
        return report("within_tolerance")
    if (a < 0) == (b < 0):
        return report("target_not_bracketed")
    for _ in range(80):
        midpoint = lower+(upper-lower)/2
        if midpoint == lower or midpoint == upper:
            return report("precision_limit")
        error = sample(midpoint)
        if abs(error) <= tolerance:
            return report("within_tolerance")
        if (error < 0) == (a < 0):
            lower, a = midpoint, error
        else:
            upper = midpoint
    return report("iteration_limit")
