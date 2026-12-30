// Bounded typed table transformations. Pure data, no I/O, no dependencies.
// Port of the Python transform_ops module with matching refusal behaviour:
// every refusal throws Error("invalid bounded table operation").

const LIMIT = 1e12;
const MAX_ROWS = 1000;
const MAX_COLS = 40;
const MESSAGE = "invalid bounded table operation";

function fail() {
  throw new Error(MESSAGE);
}

function need(test) {
  if (!test) fail();
}

// Exact field sets: plain objects only (arrays and null are not objects here),
// required keys present, no keys outside required + optional. Symbol keys and
// non-enumerable own keys count as extra fields.
function fields(value, required, optional) {
  need(
    value !== null &&
      typeof value === "object" &&
      !Array.isArray(value) &&
      (Object.getPrototypeOf(value) === Object.prototype ||
        Object.getPrototypeOf(value) === null),
  );
  const keys = Reflect.ownKeys(value);
  const allowed = new Set(required.concat(optional || []));
  need(keys.length >= required.length);
  for (const key of keys) {
    need(typeof key === "string" && allowed.has(key));
  }
  for (const key of required) {
    need(keys.includes(key));
  }
}

// Lists must be plain dense arrays: no extra own properties. Callers check the
// length bound first so this stays cheap. Holes are caught because every
// element is then validated by index (a hole reads back as undefined).
function checkListShape(list) {
  const keys = Reflect.ownKeys(list);
  need(keys.length <= list.length + 1);
  for (const key of keys) {
    if (key === "length") continue;
    need(
      typeof key === "string" &&
        /^(0|[1-9][0-9]*)$/.test(key) &&
        Number(key) < list.length,
    );
  }
}

function isNumber(value) {
  return (
    typeof value === "number" &&
    Number.isFinite(value) &&
    Math.abs(value) <= LIMIT
  );
}

// String length is measured in code points, as in Python. A string of at most
// `max` UTF-16 units is automatically within `max` code points, and one with
// more than 2*max units is automatically over, so spreading stays bounded.
function textWithin(value, max) {
  if (value.length <= max) return true;
  if (value.length > max * 2) return false;
  return [...value].length <= max;
}

function isScalar(value) {
  return (
    value === null ||
    typeof value === "boolean" ||
    isNumber(value) ||
    (typeof value === "string" && textWithin(value, 400))
  );
}

// Python str.strip() whitespace, which differs slightly from String trim:
// it includes U+001C..U+001F and U+0085, and excludes U+FEFF.
const PYTHON_WHITESPACE = new Set([
  0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0,
  0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007,
  0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f, 0x205f, 0x3000,
]);

function isName(value) {
  if (typeof value !== "string" || value.length === 0 || value.length > 800) {
    return false;
  }
  if (
    value === "__proto__" ||
    value === "constructor" ||
    value === "prototype"
  ) {
    return false;
  }
  const points = [...value];
  if (points.length > 400) return false;
  return (
    !PYTHON_WHITESPACE.has(points[0].codePointAt(0)) &&
    !PYTHON_WHITESPACE.has(points[points.length - 1].codePointAt(0))
  );
}

function parseTable(table) {
  fields(table, ["headers", "rows"]);
  const headers = table.headers;
  const rows = table.rows;
  need(
    Array.isArray(headers) && headers.length >= 1 && headers.length <= MAX_COLS,
  );
  checkListShape(headers);
  for (let i = 0; i < headers.length; i++) need(isName(headers[i]));
  need(new Set(headers).size === headers.length);
  need(Array.isArray(rows) && rows.length <= MAX_ROWS);
  checkListShape(rows);
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    need(Array.isArray(row) && row.length === headers.length);
    checkListShape(row);
    for (let j = 0; j < row.length; j++) need(isScalar(row[j]));
  }
  return { headers, rows };
}

function indices(headers, names, empty) {
  need(
    Array.isArray(names) &&
      (empty || names.length > 0) &&
      names.length <= headers.length,
  );
  checkListShape(names);
  for (let i = 0; i < names.length; i++) {
    need(isName(names[i]) && headers.includes(names[i]));
  }
  need(new Set(names).size === names.length);
  return names.map((name) => headers.indexOf(name));
}

// Typed identity: bool is distinct from number, integer and float are the
// same number, and -0 equals 0 (=== already gives the last two).
function tag(value) {
  if (value === null) return "null";
  if (typeof value === "boolean") return "bool";
  if (typeof value === "number") return "number";
  return "text";
}

function same(a, b) {
  return tag(a) === tag(b) && a === b;
}

// Text compares by code point, not by UTF-16 code unit.
function compareText(a, b) {
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    const x = a.codePointAt(i);
    const y = b.codePointAt(j);
    if (x !== y) return x < y ? -1 : 1;
    i += x > 0xffff ? 2 : 1;
    j += y > 0xffff ? 2 : 1;
  }
  if (i < a.length) return 1;
  if (j < b.length) return -1;
  return 0;
}

// Both values share a type (number, text, or bool) and neither is null.
function compareSameType(a, b) {
  if (typeof a === "string") return compareText(a, b);
  if (typeof a === "boolean") return a === b ? 0 : a ? 1 : -1;
  return a < b ? -1 : a > b ? 1 : 0;
}

function result(headers, rows, sourceIndices) {
  const outHeaders = headers.slice();
  const outRows = rows.map((row) => row.slice());
  parseTable({ headers: outHeaders, rows: outRows });
  const out = {
    table: { headers: outHeaders, rows: outRows },
    row_count: outRows.length,
  };
  if (sourceIndices !== undefined) out.source_indices = sourceIndices.slice();
  return out;
}

function fieldIndex(headers, value) {
  return indices(headers, [value], false)[0];
}

function newColumn(headers, value) {
  need(isName(value) && !headers.includes(value) && headers.length < MAX_COLS);
  return headers.concat([value]);
}

// Exact floating-point summation (Shewchuk expansion, as math.fsum): partials
// are non-overlapping and kept in increasing magnitude, then summed from the
// largest down with a half-even correction on the first rounding error.
function fsum(values) {
  const partials = [];
  for (let n = 0; n < values.length; n++) {
    let x = values[n];
    let i = 0;
    const count = partials.length;
    for (let j = 0; j < count; j++) {
      let y = partials[j];
      if (Math.abs(x) < Math.abs(y)) {
        const swap = x;
        x = y;
        y = swap;
      }
      const hi = x + y;
      const yr = y - (hi - x);
      if (yr !== 0) {
        partials[i] = yr;
        i += 1;
      }
      x = hi;
    }
    partials.length = i;
    partials.push(x);
  }
  let hi = 0;
  for (let j = partials.length - 1; j >= 0; j--) {
    const y = partials[j];
    const x = hi;
    hi = x + y;
    const yr = y - (hi - x);
    if (yr !== 0) {
      // Only adjust a halfway result if a still-unadded smaller
      // nonzero partial lies on the same side of that halfway point.
      if (j > 0 && ((yr < 0 && partials[j - 1] < 0) ||
                    (yr > 0 && partials[j - 1] > 0))) {
        const lo = yr * 2;
        const corrected = hi + lo;
        if (lo === corrected - hi) hi = corrected;
      }
      break;
    }
  }
  return hi;
}

function filterConditions(args) {
  fields(args, ["table", "conditions", "combine"]);
  const { headers, rows } = parseTable(args.table);
  const conditions = args.conditions;
  need(
    Array.isArray(conditions) &&
      conditions.length >= 1 &&
      conditions.length <= 20 &&
      (args.combine === "all" || args.combine === "any"),
  );
  checkListShape(conditions);
  const ops = ["eq", "ne", "lt", "le", "gt", "ge", "in", "is_null", "not_null"];
  const tests = [];
  for (let n = 0; n < conditions.length; n++) {
    const condition = conditions[n];
    fields(condition, ["field", "op"], ["value"]);
    const index = fieldIndex(headers, condition.field);
    const op = condition.op;
    need(ops.includes(op));
    const hasValue = Object.prototype.hasOwnProperty.call(condition, "value");
    if (op === "is_null" || op === "not_null") {
      need(!hasValue);
    } else {
      need(hasValue);
    }
    const value = hasValue ? condition.value : undefined;
    if (op === "in") {
      need(Array.isArray(value) && value.length >= 1 && value.length <= 100);
      checkListShape(value);
      for (let i = 0; i < value.length; i++) need(isScalar(value[i]));
    } else if (op !== "is_null" && op !== "not_null") {
      need(isScalar(value));
      if (op === "lt" || op === "le" || op === "gt" || op === "ge") {
        need(isNumber(value) || typeof value === "string");
      }
    }
    tests.push({ index, op, value });
  }
  function matches(cell, test) {
    const { op, value } = test;
    if (op === "is_null") return cell === null;
    if (op === "not_null") return cell !== null;
    if (op === "eq") return same(cell, value);
    if (op === "ne") return !same(cell, value);
    if (op === "in") return value.some((candidate) => same(cell, candidate));
    if (tag(cell) !== tag(value)) return false;
    const order = compareSameType(cell, value);
    if (op === "lt") return order < 0;
    if (op === "le") return order <= 0;
    if (op === "gt") return order > 0;
    return order >= 0;
  }
  const keptRows = [];
  const keptIndices = [];
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    const keep =
      args.combine === "all"
        ? tests.every((test) => matches(row[test.index], test))
        : tests.some((test) => matches(row[test.index], test));
    if (keep) {
      keptRows.push(row);
      keptIndices.push(i);
    }
  }
  return result(headers, keptRows, keptIndices);
}

function sortStable(args) {
  fields(args, ["table", "keys"]);
  const { headers, rows } = parseTable(args.table);
  const keys = args.keys;
  need(Array.isArray(keys) && keys.length >= 1 && keys.length <= 8);
  checkListShape(keys);
  const specs = [];
  for (let n = 0; n < keys.length; n++) {
    const key = keys[n];
    fields(key, ["field", "type", "direction", "nulls"]);
    const index = fieldIndex(headers, key.field);
    need(
      (key.type === "number" || key.type === "text" || key.type === "bool") &&
        (key.direction === "asc" || key.direction === "desc") &&
        (key.nulls === "first" || key.nulls === "last"),
    );
    for (let i = 0; i < rows.length; i++) {
      need(rows[i][index] === null || tag(rows[i][index]) === key.type);
    }
    specs.push({ index, direction: key.direction, nulls: key.nulls });
  }
  need(new Set(specs.map((spec) => spec.index)).size === specs.length);
  const order = rows.map((unused, i) => i);
  order.sort((a, b) => {
    for (const spec of specs) {
      const x = rows[a][spec.index];
      const y = rows[b][spec.index];
      if (x === null || y === null) {
        if (x === y) continue;
        // Null placement is independent of direction.
        return (x === null ? -1 : 1) * (spec.nulls === "first" ? 1 : -1);
      }
      const compared = compareSameType(x, y);
      if (compared !== 0) {
        return compared * (spec.direction === "asc" ? 1 : -1);
      }
    }
    return a - b;
  });
  return result(
    headers,
    order.map((i) => rows[i]),
    order,
  );
}

function deriveNumeric(args) {
  fields(args, ["table", "left", "right", "op", "output", "zero_division"]);
  const { headers, rows } = parseTable(args.table);
  const left = fieldIndex(headers, args.left);
  const right = fieldIndex(headers, args.right);
  const outHeaders = newColumn(headers, args.output);
  need(
    (args.op === "add" ||
      args.op === "subtract" ||
      args.op === "multiply" ||
      args.op === "divide") &&
      (args.zero_division === "refuse" || args.zero_division === "null"),
  );
  const outRows = [];
  let missing = 0;
  let zero = 0;
  for (const row of rows) {
    const x = row[left];
    const y = row[right];
    need((x === null || isNumber(x)) && (y === null || isNumber(y)));
    let value;
    if (x === null || y === null) {
      value = null;
      missing += 1;
    } else if (args.op === "divide" && y === 0) {
      need(args.zero_division === "null");
      value = null;
      zero += 1;
    } else {
      if (args.op === "add") value = x + y;
      else if (args.op === "subtract") value = x - y;
      else if (args.op === "multiply") value = x * y;
      else value = x / y;
      need(isNumber(value));
    }
    outRows.push(row.concat([value]));
  }
  const answer = result(outHeaders, outRows);
  answer.missing_inputs = missing;
  answer.zero_denominators = zero;
  return answer;
}

function groupedWindow(args, rolling) {
  fields(
    args,
    ["table", "group_by", "measure", "output", "missing"].concat(
      rolling ? ["window", "min_periods", "statistic"] : [],
    ),
  );
  const { headers, rows } = parseTable(args.table);
  const groupIndices = indices(headers, args.group_by, true);
  const measure = fieldIndex(headers, args.measure);
  const outHeaders = newColumn(headers, args.output);
  need(args.missing === "skip" || args.missing === "propagate");
  let windowSize = 1000;
  let minPeriods = 1;
  if (rolling) {
    windowSize = args.window;
    minPeriods = args.min_periods;
    need(
      typeof windowSize === "number" &&
        Number.isInteger(windowSize) &&
        typeof minPeriods === "number" &&
        Number.isInteger(minPeriods) &&
        minPeriods >= 1 &&
        minPeriods <= windowSize &&
        windowSize <= 1000 &&
        (args.statistic === "sum" ||
          args.statistic === "mean" ||
          args.statistic === "min" ||
          args.statistic === "max"),
    );
  }
  const groups = new Map();
  const outRows = [];
  for (const row of rows) {
    // Tagged typed key: JSON encoding keeps bool/number/text/null distinct
    // while -0 and 0 encode identically.
    const key = JSON.stringify(
      groupIndices.map((index) => [tag(row[index]), row[index]]),
    );
    const value = row[measure];
    need(value === null || isNumber(value));
    let queue = groups.get(key);
    if (queue === undefined) {
      need(groups.size < 200);
      queue = [];
      groups.set(key, queue);
    }
    queue.push(value);
    if (queue.length > windowSize) queue.shift();
    const values = queue.filter((entry) => entry !== null);
    let out;
    if (
      values.length < minPeriods ||
      (args.missing === "propagate" && values.length !== queue.length)
    ) {
      out = null;
    } else if (!rolling || args.statistic === "sum") {
      out = fsum(values);
    } else if (args.statistic === "mean") {
      out = fsum(values) / values.length;
    } else if (args.statistic === "min") {
      out = values[0];
      for (const entry of values) if (entry < out) out = entry;
    } else {
      out = values[0];
      for (const entry of values) if (entry > out) out = entry;
    }
    need(out === null || isNumber(out));
    outRows.push(row.concat([out]));
  }
  const answer = result(outHeaders, outRows);
  answer.group_count = groups.size;
  return answer;
}

function keyQuality(args) {
  fields(args, ["table", "key_columns", "required_columns"]);
  const { headers, rows } = parseTable(args.table);
  const keyIndices = indices(headers, args.key_columns, false);
  const requiredIndices = indices(headers, args.required_columns, true);
  const missingKeyIndices = [];
  const missingRequired = [];
  const counts = requiredIndices.map(() => 0);
  const keys = new Map();
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    const absent = [];
    for (let n = 0; n < requiredIndices.length; n++) {
      if (row[requiredIndices[n]] === null) {
        absent.push(headers[requiredIndices[n]]);
        counts[n] += 1;
      }
    }
    if (absent.length > 0) {
      missingRequired.push({ index: i, columns: absent });
    }
    if (keyIndices.some((index) => row[index] === null)) {
      missingKeyIndices.push(i);
      continue;
    }
    const key = JSON.stringify(
      keyIndices.map((index) => [tag(row[index]), row[index]]),
    );
    let entry = keys.get(key);
    if (entry === undefined) {
      entry = { first: i, indices: [] };
      keys.set(key, entry);
    }
    entry.indices.push(i);
  }
  // Duplicate groups keep first-occurrence (insertion) order.
  const duplicateGroups = [];
  for (const entry of keys.values()) {
    if (entry.indices.length > 1) {
      duplicateGroups.push({
        key: keyIndices.map((index) => rows[entry.first][index]),
        indices: entry.indices.slice(),
      });
    }
  }
  const missingCounts = {};
  for (let n = 0; n < args.required_columns.length; n++) {
    missingCounts[args.required_columns[n]] = counts[n];
  }
  return {
    rows: rows.length,
    distinct_complete_keys: keys.size,
    missing_key_indices: missingKeyIndices,
    duplicate_groups: duplicateGroups,
    missing_required: missingRequired,
    missing_counts: missingCounts,
    valid:
      missingKeyIndices.length === 0 &&
      duplicateGroups.length === 0 &&
      missingRequired.length === 0,
  };
}

// Any refusal, including malformed input shapes that raise incidental
// errors while being inspected, surfaces as the single refusal error.
function guarded(operation) {
  return function (args) {
    try {
      return operation(args);
    } catch (error) {
      throw new Error(MESSAGE);
    }
  };
}

export const OPERATIONS = {
  "table.filter_conditions": guarded(filterConditions),
  "table.sort_stable": guarded(sortStable),
  "table.derive_numeric": guarded(deriveNumeric),
  "table.group_running_sum": guarded((args) => groupedWindow(args, false)),
  "table.group_rolling_summary": guarded((args) => groupedWindow(args, true)),
  "table.key_quality": guarded(keyQuality),
};
