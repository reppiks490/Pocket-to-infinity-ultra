// Exact known outputs and fail-closed controls for typed table transforms.
// Replicates every positive and refusal fixture from the Python verifier,
// then adds independent edge cases.
import assert from "node:assert/strict";
import { OPERATIONS } from "./transform_ops.mjs";

const NAMES = [
  "table.filter_conditions",
  "table.sort_stable",
  "table.derive_numeric",
  "table.group_running_sum",
  "table.group_rolling_summary",
  "table.key_quality",
];
const MESSAGE = "invalid bounded table operation";

let positiveCalls = 0;
let refusals = 0;
let edgeCases = 0;
const used = new Set();

function call(name, args) {
  if (!Object.prototype.hasOwnProperty.call(OPERATIONS, name)) {
    throw new Error(MESSAGE);
  }
  return OPERATIONS[name](args);
}

function take(name, args) {
  const result = call(name, args);
  assert.notStrictEqual(result, null);
  assert.strictEqual(typeof result, "object");
  used.add(name);
  positiveCalls += 1;
  return result;
}

function assertRefusal(name, args) {
  assert.throws(
    () => call(name, args),
    (error) => error instanceof Error && error.message === MESSAGE,
  );
}

function reject(name, args) {
  assertRefusal(name, args);
  refusals += 1;
}

function edgeCase(run) {
  run();
  edgeCases += 1;
}

function lastColumn(result) {
  return result.table.rows.map((row) => row[row.length - 1]);
}

function main() {
  assert.deepStrictEqual(Object.keys(OPERATIONS), NAMES);

  const T = {
    headers: ["id", "group", "value", "denom"],
    rows: [
      [1, "A", 4, 2],
      [2, "B", 9, 3],
      [3, "A", null, 2],
      [4, "A", 6, 0],
      [5, "B", 3, 1],
      [6, "A", 4, 2],
    ],
  };
  const F = "table.filter_conditions";
  const S = "table.sort_stable";
  const D = "table.derive_numeric";
  const R = "table.group_running_sum";
  const W = "table.group_rolling_summary";
  const Q = "table.key_quality";

  const f = (conditions, combine = "all", table = T) => ({
    table,
    conditions,
    combine,
  });
  const test = (field, op, value) => ({ field, op, value });

  assert.deepStrictEqual(
    take(F, f([test("group", "eq", "A"), test("value", "ge", 4)]))
      .source_indices,
    [0, 3, 5],
  );
  assert.deepStrictEqual(
    take(
      F,
      f(
        [test("group", "eq", "B"), { field: "value", op: "is_null" }],
        "any",
      ),
    ).source_indices,
    [1, 2, 4],
  );
  const mixed = { headers: ["v"], rows: [[1], [true], ["1"], [null], [0]] };
  assert.deepStrictEqual(
    take(F, f([test("v", "in", [true, null])], "all", mixed)).source_indices,
    [1, 3],
  );
  assert.deepStrictEqual(
    take(F, f([test("v", "eq", 1)], "all", mixed)).source_indices,
    [0],
  );
  assert.deepStrictEqual(
    take(F, f([test("v", "lt", 2)], "all", mixed)).source_indices,
    [0, 4],
  );

  const key = (field, kind = "number", direction = "asc", nulls = "last") => ({
    field,
    type: kind,
    direction,
    nulls,
  });
  assert.deepStrictEqual(
    take(S, {
      table: T,
      keys: [key("group", "text"), key("value", "number", "desc")],
    }).source_indices,
    [3, 0, 5, 2, 1, 4],
  );
  assert.deepStrictEqual(
    take(S, { table: T, keys: [key("value", "number", "desc", "first")] })
      .source_indices,
    [2, 1, 3, 0, 5, 4],
  );
  assert.deepStrictEqual(
    take(S, {
      table: { headers: ["v"], rows: [[null], [true], [false], [true]] },
      keys: [key("v", "bool")],
    }).source_indices,
    [2, 1, 3, 0],
  );

  const derive = (op = "divide", zero = "null", table = T) => ({
    table,
    left: "value",
    right: "denom",
    op,
    output: "derived",
    zero_division: zero,
  });
  const divided = take(D, derive());
  assert.deepStrictEqual(lastColumn(divided), [2, 3, null, null, 3, 2]);
  assert.strictEqual(divided.missing_inputs, 1);
  assert.strictEqual(divided.zero_denominators, 1);
  for (const [op, expected] of [
    ["add", [6, 12, null, 6, 4, 6]],
    ["subtract", [2, 6, null, 6, 2, 2]],
    ["multiply", [8, 27, null, 0, 3, 8]],
  ]) {
    assert.deepStrictEqual(lastColumn(take(D, derive(op))), expected);
  }

  const group = (missing = "skip", table = T) => ({
    table,
    group_by: ["group"],
    measure: "value",
    output: "total",
    missing,
  });
  assert.deepStrictEqual(lastColumn(take(R, group())), [4, 9, 4, 10, 12, 14]);
  assert.deepStrictEqual(
    lastColumn(take(R, group("propagate"))),
    [4, 9, null, null, 12, null],
  );

  const roll = (stat = "sum", missing = "skip", window = 2, periods = 1) => ({
    ...group(missing),
    window,
    min_periods: periods,
    statistic: stat,
  });
  assert.deepStrictEqual(lastColumn(take(W, roll())), [4, 9, 4, 6, 12, 10]);
  assert.deepStrictEqual(
    lastColumn(take(W, roll("mean"))),
    [4, 9, 4, 6, 6, 5],
  );
  assert.deepStrictEqual(
    lastColumn(take(W, roll("min", "propagate"))),
    [4, 9, null, null, 3, 4],
  );
  assert.deepStrictEqual(
    lastColumn(take(W, roll("max", "skip", 2, 2))),
    [null, null, null, null, 9, 6],
  );

  const u = {
    headers: ["v", "x"],
    rows: [
      [1, 0],
      [true, 1],
      [1, null],
      [null, 3],
      ["1", null],
      [true, 2],
    ],
  };
  const quality = take(Q, {
    table: u,
    key_columns: ["v"],
    required_columns: ["x"],
  });
  assert.deepStrictEqual(quality, {
    rows: 6,
    distinct_complete_keys: 3,
    missing_key_indices: [3],
    duplicate_groups: [
      { key: [1], indices: [0, 2] },
      { key: [true], indices: [1, 5] },
    ],
    missing_required: [
      { index: 2, columns: ["x"] },
      { index: 4, columns: ["x"] },
    ],
    missing_counts: { x: 2 },
    valid: false,
  });
  assert.strictEqual(
    take(Q, { table: T, key_columns: ["id"], required_columns: ["id"] }).valid,
    true,
  );
  assert.strictEqual(
    take(Q, {
      table: { headers: ["v"], rows: [] },
      key_columns: ["v"],
      required_columns: [],
    }).valid,
    true,
  );
  assert.deepStrictEqual([...used].sort(), [...NAMES].sort());
  assert.strictEqual(positiveCalls, 21);

  for (const name of NAMES) reject(name, { extra: true });
  const refusalFixtures = [
    [F, f([])],
    [F, f([test("no", "eq", 0)])],
    [F, f([test("value", "lt", true)])],
    [F, f([test("value", "is_null", null)])],
    [F, f([test("value", "in", [])])],
    [
      F,
      f([test("value", "eq", 0)], "all", {
        headers: ["value", "value"],
        rows: [],
      }),
    ],
    [
      F,
      f([test("value", "eq", 1)], "all", {
        headers: ["value"],
        rows: [[1, 2]],
      }),
    ],
    [S, { table: mixed, keys: [key("v")] }],
    [S, { table: T, keys: [key("value"), key("value")] }],
    [S, { table: T, keys: [key("value", "number", "asc", "random")] }],
    [D, derive("divide", "refuse")],
    [D, derive("power")],
    [D, { ...derive(), output: "id" }],
    [
      D,
      derive("multiply", "null", {
        headers: ["value", "denom"],
        rows: [[1e12, 1e12]],
      }),
    ],
    [
      D,
      derive("divide", "null", {
        headers: ["value", "denom"],
        rows: [[true, 2]],
      }),
    ],
    [R, { ...group(), group_by: ["group", "group"] }],
    [R, { ...group(), missing: "maybe" }],
    [
      R,
      group("skip", {
        headers: ["group", "value"],
        rows: [
          ["A", 1e12],
          ["A", 1e12],
        ],
      }),
    ],
    [W, roll("sum", "skip", 0)],
    [W, roll("sum", "skip", 2, 3)],
    [W, roll("median")],
    [W, roll("sum", "skip", true)],
    [Q, { table: T, key_columns: [], required_columns: [] }],
    [Q, { table: T, key_columns: ["id"], required_columns: ["unknown"] }],
    [
      Q,
      {
        table: { headers: ["prototype"], rows: [] },
        key_columns: ["prototype"],
        required_columns: [],
      },
    ],
    ["unknown", {}],
  ];
  for (const [name, args] of refusalFixtures) reject(name, args);
  assert.strictEqual(refusals, 32);

  // Independent edge cases.

  // -0 equals 0; bool is distinct from number.
  edgeCase(() => {
    const table = { headers: ["v"], rows: [[-0], [0], [false], [true], [1]] };
    assert.deepStrictEqual(
      call(F, f([test("v", "eq", 0)], "all", table)).source_indices,
      [0, 1],
    );
    assert.deepStrictEqual(
      call(F, f([test("v", "eq", false)], "all", table)).source_indices,
      [2],
    );
    assert.deepStrictEqual(
      call(F, f([test("v", "eq", true)], "all", table)).source_indices,
      [3],
    );
  });

  // Duplicate keys unify -0 with 0 (first value kept) but not false with 0.
  edgeCase(() => {
    const result = call(Q, {
      table: { headers: ["v"], rows: [[-0], [0], [false], [false]] },
      key_columns: ["v"],
      required_columns: [],
    });
    assert.strictEqual(result.distinct_complete_keys, 2);
    assert.deepStrictEqual(result.duplicate_groups, [
      { key: [-0], indices: [0, 1] },
      { key: [false], indices: [2, 3] },
    ]);
  });

  // Group keys are typed, and null is a group of its own.
  edgeCase(() => {
    const table = {
      headers: ["g", "x"],
      rows: [
        [true, 1],
        [1, 10],
        [null, 100],
        [true, 2],
        [1, 20],
        [null, 200],
        ["null", 1000],
        [false, 10000],
        [0, 100000],
      ],
    };
    const result = call(R, {
      table,
      group_by: ["g"],
      measure: "x",
      output: "total",
      missing: "skip",
    });
    assert.deepStrictEqual(
      lastColumn(result),
      [1, 10, 100, 3, 30, 300, 1000, 10000, 100000],
    );
    assert.strictEqual(result.group_count, 6);
  });

  // Text orders by code point: U+E000 sorts before U+10000 even though the
  // latter's first UTF-16 unit (0xD800) is smaller.
  edgeCase(() => {
    const table = {
      headers: ["v"],
      rows: [["\u{10000}"], ["\uE000"], ["a"], ["\u{10000}a"]],
    };
    assert.deepStrictEqual(
      call(S, { table, keys: [key("v", "text")] }).source_indices,
      [2, 1, 0, 3],
    );
    assert.deepStrictEqual(
      call(F, f([test("v", "lt", "\u{10000}")], "all", table)).source_indices,
      [1, 2],
    );
  });

  // Exact summation: 0.00006 is below half an ulp of 1e12, so a naive running
  // total would lose it; the exact sum recovers it after cancellation.
  edgeCase(() => {
    const table = {
      headers: ["g", "v"],
      rows: [
        ["A", 1e12],
        ["A", 0.00006],
        ["A", -1e12],
      ],
    };
    const result = call(R, {
      table,
      group_by: ["g"],
      measure: "v",
      output: "total",
      missing: "skip",
    });
    assert.deepStrictEqual(lastColumn(result), [1e12, 1e12, 0.00006]);
  });

  // Every operation accepts an empty table.
  edgeCase(() => {
    const empty = { headers: ["id", "v"], rows: [] };
    assert.deepStrictEqual(
      call(F, f([test("v", "eq", 1)], "all", empty)).source_indices,
      [],
    );
    assert.deepStrictEqual(
      call(S, { table: empty, keys: [key("v")] }).source_indices,
      [],
    );
    const derived = call(D, {
      table: empty,
      left: "id",
      right: "v",
      op: "add",
      output: "sum",
      zero_division: "refuse",
    });
    assert.deepStrictEqual(derived.table, {
      headers: ["id", "v", "sum"],
      rows: [],
    });
    assert.strictEqual(derived.missing_inputs, 0);
    assert.strictEqual(derived.zero_denominators, 0);
    const running = call(R, {
      table: empty,
      group_by: ["id"],
      measure: "v",
      output: "total",
      missing: "propagate",
    });
    assert.strictEqual(running.group_count, 0);
    assert.deepStrictEqual(running.table.rows, []);
    const rolling = call(W, {
      table: empty,
      group_by: [],
      measure: "v",
      output: "total",
      missing: "skip",
      window: 1,
      min_periods: 1,
      statistic: "mean",
    });
    assert.strictEqual(rolling.group_count, 0);
    const audited = call(Q, {
      table: empty,
      key_columns: ["id"],
      required_columns: ["v"],
    });
    assert.deepStrictEqual(audited, {
      rows: 0,
      distinct_complete_keys: 0,
      missing_key_indices: [],
      duplicate_groups: [],
      missing_required: [],
      missing_counts: { v: 0 },
      valid: true,
    });
  });

  // Window eviction: a propagated null stops poisoning once it leaves the
  // window, and min_periods counts only observed values in the window.
  edgeCase(() => {
    const propagateTable = {
      headers: ["g", "v"],
      rows: [
        ["A", 1],
        ["A", null],
        ["A", 3],
        ["A", 4],
      ],
    };
    const propagated = call(W, {
      table: propagateTable,
      group_by: ["g"],
      measure: "v",
      output: "total",
      missing: "propagate",
      window: 2,
      min_periods: 1,
      statistic: "sum",
    });
    assert.deepStrictEqual(lastColumn(propagated), [1, null, null, 7]);
    const sparseTable = {
      headers: ["g", "v"],
      rows: [
        ["A", 5],
        ["A", null],
        ["A", 7],
        ["A", 9],
      ],
    };
    const sparse = call(W, {
      table: sparseTable,
      group_by: ["g"],
      measure: "v",
      output: "total",
      missing: "skip",
      window: 2,
      min_periods: 2,
      statistic: "sum",
    });
    assert.deepStrictEqual(lastColumn(sparse), [null, null, null, 16]);
  });

  // Derive overflow refuses; a missing input takes precedence over a zero
  // denominator, and -0 counts as a zero denominator.
  edgeCase(() => {
    const big = {
      headers: ["value", "denom"],
      rows: [[1e12, 1e12]],
    };
    assertRefusal(D, derive("add", "null", big));
    assertRefusal(
      D,
      derive("divide", "null", {
        headers: ["value", "denom"],
        rows: [[1e12, 1e-12]],
      }),
    );
    assertRefusal(
      D,
      derive("divide", "refuse", {
        headers: ["value", "denom"],
        rows: [[1, -0]],
      }),
    );
    const result = call(
      D,
      derive("divide", "refuse", {
        headers: ["value", "denom"],
        rows: [
          [null, 0],
          [1, 2],
        ],
      }),
    );
    assert.deepStrictEqual(lastColumn(result), [null, 0.5]);
    assert.strictEqual(result.missing_inputs, 1);
    assert.strictEqual(result.zero_denominators, 0);
  });

  // Names are trimmed, bounded in code points, and never prototype keys;
  // scalar text is bounded in code points too.
  edgeCase(() => {
    assertRefusal(D, { ...derive(), output: " derived" });
    assertRefusal(D, { ...derive(), output: "derived " });
    assertRefusal(D, { ...derive(), output: "__proto__" });
    assertRefusal(D, { ...derive(), output: "a".repeat(401) });
    assertRefusal(
      Q,
      {
        table: { headers: ["constructor"], rows: [] },
        key_columns: ["constructor"],
        required_columns: [],
      },
    );
    const widest = "\u{1F600}".repeat(400);
    const table = { headers: ["v"], rows: [[widest]] };
    assert.deepStrictEqual(
      call(F, f([test("v", "eq", widest)], "all", table)).source_indices,
      [0],
    );
    assertRefusal(
      F,
      f([test("v", "eq", 1)], "all", {
        headers: ["v"],
        rows: [["\u{1F600}".repeat(401)]],
      }),
    );
  });

  // Exact field sets at every level: arrays and null are not objects, nested
  // extras refuse, and an explicit undefined value still counts as present.
  edgeCase(() => {
    assertRefusal(F, []);
    assertRefusal(F, null);
    assertRefusal(F, { table: null, conditions: [], combine: "all" });
    assertRefusal(
      F,
      f([{ field: "value", op: "eq", value: 1, extra: true }]),
    );
    assertRefusal(
      F,
      f([{ field: "value", op: "is_null", value: undefined }]),
    );
    assertRefusal(R, { ...group(), window: 2 });
    const missingField = derive();
    delete missingField.zero_division;
    assertRefusal(D, missingField);
  });

  // Null placement ignores direction, and equal keys (including -0 and 0)
  // keep their original order.
  edgeCase(() => {
    const table = {
      headers: ["k", "id"],
      rows: [
        [1, "a"],
        [null, "b"],
        [0, "c"],
        [-0, "d"],
        [1, "e"],
        [null, "f"],
      ],
    };
    assert.deepStrictEqual(
      call(S, { table, keys: [key("k", "number", "desc", "first")] })
        .source_indices,
      [1, 5, 0, 4, 2, 3],
    );
    assert.deepStrictEqual(
      call(S, { table, keys: [key("k", "number", "desc", "last")] })
        .source_indices,
      [0, 4, 2, 3, 1, 5],
    );
    assert.deepStrictEqual(
      call(S, { table, keys: [key("k", "number", "asc", "last")] })
        .source_indices,
      [2, 3, 0, 4, 1, 5],
    );
  });

  // At most 200 groups.
  edgeCase(() => {
    const make = (count) => ({
      headers: ["g", "v"],
      rows: Array.from({ length: count }, (unused, i) => [i, 1]),
    });
    const args = (table) => ({
      table,
      group_by: ["g"],
      measure: "v",
      output: "total",
      missing: "skip",
    });
    assert.strictEqual(call(R, args(make(200))).group_count, 200);
    assertRefusal(R, args(make(201)));
  });

  // Window and min_periods must be integers, not bools or fractions.
  edgeCase(() => {
    assertRefusal(W, roll("sum", "skip", 1.5));
    assertRefusal(W, roll("sum", "skip", "2"));
    assertRefusal(W, roll("sum", "skip", 2, true));
    assertRefusal(W, roll("sum", "skip", 2, 0));
  });

  // Duplicate groups follow first-occurrence order.
  edgeCase(() => {
    const result = call(Q, {
      table: {
        headers: ["k", "x"],
        rows: [
          ["b", 1],
          ["a", null],
          ["c", 1],
          ["a", 2],
          ["b", null],
          ["c", 3],
        ],
      },
      key_columns: ["k"],
      required_columns: ["x"],
    });
    assert.deepStrictEqual(result.duplicate_groups, [
      { key: ["b"], indices: [0, 4] },
      { key: ["a"], indices: [1, 3] },
      { key: ["c"], indices: [2, 5] },
    ]);
    assert.deepStrictEqual(result.missing_required, [
      { index: 1, columns: ["x"] },
      { index: 4, columns: ["x"] },
    ]);
    assert.deepStrictEqual(result.missing_counts, { x: 2 });
    assert.strictEqual(result.distinct_complete_keys, 3);
    assert.strictEqual(result.valid, false);
  });

  // Scalar bounds: 1e12 is allowed, anything beyond or non-finite is not.
  edgeCase(() => {
    const table = { headers: ["v"], rows: [[1e12], [-1e12]] };
    assert.deepStrictEqual(
      call(F, f([test("v", "ge", 0)], "all", table)).source_indices,
      [0],
    );
    for (const bad of [1e12 + 0.0001220703125, NaN, Infinity, -Infinity, 1n, undefined]) {
      assertRefusal(
        F,
        f([test("v", "eq", 1)], "all", { headers: ["v"], rows: [[bad]] }),
      );
    }
  });

  // Rolling min/max keep the first extremum, including its zero sign.
  edgeCase(() => {
    const rollingArgs = (rows, statistic) => ({
      table: { headers: ["g", "v"], rows },
      group_by: ["g"],
      measure: "v",
      output: "total",
      missing: "skip",
      window: 2,
      min_periods: 1,
      statistic,
    });
    const minResult = call(
      W,
      rollingArgs(
        [
          ["A", 0],
          ["A", -0],
        ],
        "min",
      ),
    );
    assert.ok(Object.is(lastColumn(minResult)[1], 0));
    const maxResult = call(
      W,
      rollingArgs(
        [
          ["A", -0],
          ["A", 0],
        ],
        "max",
      ),
    );
    assert.ok(Object.is(lastColumn(maxResult)[1], -0));
  });

  // Ordered comparisons across types never match; ne is typed inequality.
  edgeCase(() => {
    const table = {
      headers: ["v"],
      rows: [[1], ["2"], [true], [null], [2]],
    };
    assert.deepStrictEqual(
      call(F, f([test("v", "lt", 2)], "all", table)).source_indices,
      [0],
    );
    assert.deepStrictEqual(
      call(F, f([test("v", "lt", "2")], "all", table)).source_indices,
      [],
    );
    assert.deepStrictEqual(
      call(F, f([test("v", "ne", 1)], "all", table)).source_indices,
      [1, 2, 3, 4],
    );
  });

  assert.ok(edgeCases >= 8);
  return {
    entrypoints: NAMES.length,
    positive_calls: positiveCalls,
    refusals,
    edge_cases: edgeCases,
  };
}

try {
  console.log(JSON.stringify(main()));
} catch (error) {
  console.error(error);
  process.exit(1);
}
