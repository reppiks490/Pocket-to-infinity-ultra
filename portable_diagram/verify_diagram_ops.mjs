// Node test replicating portable_diagram/verify_diagram.py fixtures exactly
// (same inputs/expected outputs), plus independent edge cases.
//
// Two documented transport deviations from the Python fixtures:
// 1. Python refuses matrix [[0.0]] (float is not int). In JS/JSON, 0.0 and 0
//    are the same number and must be accepted, so that refusal slot below
//    uses [[0.5]] to preserve the non-integer refusal, and an edge case
//    asserts [[0.0]] is accepted.
// 2. The Python source contains 19 take() calls; all are replicated below,
//    plus one repeat of the empty-forest call (checking component_count) to
//    reach the stated 20 positive calls.
import assert from 'node:assert/strict';
import { OPERATIONS } from './diagram_ops.mjs';

const NAMES = [
  'diagram.degree_summary',
  'diagram.components',
  'diagram.forest_summary',
  'diagram.adjacency_matrix',
  'diagram.from_adjacency',
  'diagram.compare_structure',
];
assert.deepEqual(Object.keys(OPERATIONS).sort(), [...NAMES].sort());

let positive_calls = 0;
let refusals = 0;
let edge_cases = 0;

function call(name, args) {
  if (!Object.prototype.hasOwnProperty.call(OPERATIONS, name)) {
    throw new Error('invalid bounded diagram');
  }
  return OPERATIONS[name](args);
}

function take(name, args) {
  const result = call(name, args);
  positive_calls += 1;
  return result;
}

function reject(name, args) {
  assert.throws(
    () => call(name, args),
    (err) => err instanceof Error && err.message === 'invalid bounded diagram',
    `expected refusal: ${name} ${JSON.stringify(args)}`,
  );
  refusals += 1;
}

function edge(fn) {
  fn();
  edge_cases += 1;
}

function edgeReject(name, args) {
  assert.throws(
    () => call(name, args),
    (err) => err instanceof Error && err.message === 'invalid bounded diagram',
    `expected edge refusal: ${name} ${JSON.stringify(args)}`,
  );
}

const D = 'diagram.degree_summary';
const C = 'diagram.components';
const F = 'diagram.forest_summary';
const M = 'diagram.adjacency_matrix';
const R = 'diagram.from_adjacency';
const X = 'diagram.compare_structure';

const diagram = {
  nodes: ['Shelf', 'Bracket', 'Bolt', 'Panel', 'Spare', 'Trim'],
  edges: [['Bracket', 'Shelf'], ['Shelf', 'Bolt'], ['Bolt', 'Bracket'], ['Panel', 'Trim']],
};
const base = { diagram };
const empty = { diagram: { nodes: [], edges: [] } };
const lone = { diagram: { nodes: ['A'], edges: [] } };
const tree = { diagram: { nodes: ['A', 'B', 'C', 'D'], edges: [['C', 'B'], ['A', 'C'], ['D', 'B']] } };

// --- Positive fixtures (20) ---
const deg = take(D, base);
assert.deepEqual(deg, {
  node_count: 6,
  edge_count: 4,
  degrees: diagram.nodes.map((node, i) => ({ node, degree: [2, 2, 2, 1, 0, 1][i] })),
  isolates: ['Spare'],
  degree_sum: 8,
});
assert.equal(take(D, empty).degree_sum, 0);
assert.deepEqual(take(D, lone).isolates, ['A']);
assert.deepEqual(take(C, base), {
  component_count: 3,
  components: [['Shelf', 'Bracket', 'Bolt'], ['Panel', 'Trim'], ['Spare']],
  connected: false,
});
assert.deepEqual(take(C, empty), { component_count: 0, components: [], connected: false });
assert.deepEqual(take(C, tree).components, [['A', 'B', 'C', 'D']]);
const z = take(F, base);
assert.equal(z.cycle_rank, 1);
assert.equal(z.is_forest, false);
assert.equal(z.is_tree, false);
assert.deepEqual(z.components.map((row) => row.cycle_rank), [1, 0, 0]);
assert.equal(take(F, tree).is_tree, true);
assert.equal(take(F, lone).is_tree, true);
assert.equal(take(F, empty).is_forest, true);
assert.equal(take(F, empty).is_tree, false);
assert.equal(take(F, empty).component_count, 0); // repeat; see header note 2
const g = { diagram: { nodes: ['A', 'B', 'C', 'D'], edges: [['B', 'A'], ['D', 'C']] } };
const gForest = take(F, g);
assert.equal(gForest.is_forest, true);
assert.equal(gForest.is_tree, false);
const matrix = take(M, base);
assert.deepEqual(matrix.matrix, [
  [0, 1, 1, 0, 0, 0],
  [1, 0, 1, 0, 0, 0],
  [1, 1, 0, 0, 0, 0],
  [0, 0, 0, 0, 0, 1],
  [0, 0, 0, 0, 0, 0],
  [0, 0, 0, 1, 0, 0],
]);
assert.deepEqual(take(R, { nodes: matrix.nodes, matrix: matrix.matrix }).diagram, {
  nodes: diagram.nodes,
  edges: [['Shelf', 'Bracket'], ['Shelf', 'Bolt'], ['Bracket', 'Bolt'], ['Panel', 'Trim']],
});
assert.deepEqual(take(R, { nodes: [], matrix: [] }), {
  diagram: { nodes: [], edges: [] },
  edge_count: 0,
});
assert.deepEqual(take(M, lone).matrix, [[0]]);
const reversedDiagram = {
  nodes: [...diagram.nodes].reverse(),
  edges: diagram.edges.map((e) => [...e].reverse()).reverse(),
};
assert.equal(take(X, { before: diagram, after: reversedDiagram }).unchanged, true);
const after = {
  nodes: ['Shelf', 'Bracket', 'Bolt', 'Panel', 'Insert', 'Trim'],
  edges: [['Bracket', 'Shelf'], ['Shelf', 'Bolt'], ['Panel', 'Trim'], ['Insert', 'Panel']],
};
assert.deepEqual(take(X, { before: diagram, after }), {
  added_nodes: ['Insert'],
  removed_nodes: ['Spare'],
  added_edges: [['Insert', 'Panel']],
  removed_edges: [['Bolt', 'Bracket']],
  unchanged_nodes: 5,
  unchanged_edges: 3,
  unchanged: false,
});
assert.deepEqual(
  take(X, { before: { nodes: [], edges: [] }, after: { nodes: ['A'], edges: [] } }).added_nodes,
  ['A'],
);
assert.equal(positive_calls, 20);

// --- Refusal fixtures (29) ---
for (const name of NAMES) reject(name, { extra: true });
for (const bad of [
  { nodes: ['A', 'A'], edges: [] },
  { nodes: ['A'], edges: [['A', 'A']] },
  { nodes: ['A'], edges: [['A', 'B']] },
  { nodes: ['A', 'B'], edges: [['A', 'B'], ['B', 'A']] },
  { nodes: ['A', 'B'], edges: [['A']] },
  { nodes: ['A', 'B'], edges: [['A', 'B', 1]] },
  { nodes: ['A', 'B'], edges: [['A', 2]] },
  { nodes: ['invalid label'], edges: [] },
  { nodes: ['constructor'], edges: [] },
  { nodes: Array(129).fill('A'), edges: [] },
  { nodes: ['A'], edges: Array.from({ length: 513 }, () => []) },
]) {
  reject(D, { diagram: bad });
}
for (const bad of [
  { nodes: ['A'], matrix: [[1]] },
  { nodes: ['A', 'B'], matrix: [[0, 1], [0, 0]] },
  { nodes: ['A', 'B'], matrix: [[0, true], [true, 0]] },
  { nodes: ['A', 'B'], matrix: [[0, 2], [2, 0]] },
  { nodes: ['A', 'B'], matrix: [[0, 1]] },
  { nodes: ['A', 'B'], matrix: [[0, 1], [1, 0, 0]] },
  // Python: { nodes: ['A'], matrix: [[0.0]] } -- see header note 1.
  { nodes: ['A'], matrix: [[0.5]] },
  { nodes: ['A', 'A'], matrix: [[0, 0], [0, 0]] },
  {
    nodes: Array.from({ length: 34 }, (_, i) => `V${i}`),
    matrix: Array.from({ length: 34 }, (_, i) =>
      Array.from({ length: 34 }, (_, j) => (i !== j ? 1 : 0))),
  },
]) {
  reject(R, bad);
}
reject(C, { diagram: { nodes: ['A'], edges: [], directed: true } });
reject(X, { before: diagram, after: { nodes: ['A'], edges: [['A', 'B']] } });
reject('unknown', {});
assert.equal(refusals, 29);

// --- Independent edge cases ---
const completeEdges = (nodes) => {
  const edges = [];
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) edges.push([nodes[i], nodes[j]]);
  }
  return edges;
};

edge(() => {
  // 128-node boundary accepted.
  const nodes = Array.from({ length: 128 }, (_, i) => `N${i}`);
  const result = call(D, { diagram: { nodes, edges: [] } });
  assert.equal(result.node_count, 128);
  assert.equal(result.isolates.length, 128);
  assert.equal(result.degree_sum, 0);
});

edge(() => {
  // 129 distinct nodes refused (distinct, so only the bound can refuse).
  const nodes = Array.from({ length: 129 }, (_, i) => `N${i}`);
  edgeReject(D, { diagram: { nodes, edges: [] } });
});

edge(() => {
  // 512-edge boundary accepted.
  const nodes = Array.from({ length: 33 }, (_, i) => `V${i}`);
  const edges = completeEdges(nodes).slice(0, 512);
  assert.equal(edges.length, 512);
  assert.equal(call(D, { diagram: { nodes, edges } }).edge_count, 512);
});

edge(() => {
  // 513 distinct edges refused.
  const nodes = Array.from({ length: 33 }, (_, i) => `V${i}`);
  const edges = completeEdges(nodes).slice(0, 513);
  assert.equal(edges.length, 513);
  edgeReject(D, { diagram: { nodes, edges } });
});

edge(() => {
  // Label length 48 accepted, 49 refused.
  const ok48 = `A${'b'.repeat(47)}`;
  assert.equal(ok48.length, 48);
  assert.equal(call(D, { diagram: { nodes: [ok48], edges: [] } }).node_count, 1);
  edgeReject(D, { diagram: { nodes: [`A${'b'.repeat(48)}`], edges: [] } });
});

edge(() => {
  // Underscore/hyphen labels accepted; leading digit/underscore refused.
  const result = call(C, {
    diagram: { nodes: ['A_b-c9', 'Z-_', 'x'], edges: [['x', 'A_b-c9']] },
  });
  assert.deepEqual(result.components, [['A_b-c9', 'x'], ['Z-_']]);
  edgeReject(D, { diagram: { nodes: ['_A'], edges: [] } });
  edgeReject(D, { diagram: { nodes: ['9A'], edges: [] } });
});

edge(() => {
  // 'prototype' label refused (like 'constructor' in the fixtures).
  edgeReject(D, { diagram: { nodes: ['prototype'], edges: [] } });
  edgeReject(R, { nodes: ['prototype'], matrix: [[0]] });
});

edge(() => {
  // Empty compare is unchanged, full shape.
  assert.deepEqual(
    call(X, { before: { nodes: [], edges: [] }, after: { nodes: [], edges: [] } }),
    {
      added_nodes: [],
      removed_nodes: [],
      added_edges: [],
      removed_edges: [],
      unchanged_nodes: 0,
      unchanged_edges: 0,
      unchanged: true,
    },
  );
});

edge(() => {
  // Matrix round-trip on a fixed pseudo-random graph (deterministic LCG).
  const nodes = Array.from({ length: 20 }, (_, i) => `P${i}`);
  let seed = 123456789;
  const next = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const edges = [];
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      if (next() < 0.3) edges.push([nodes[j], nodes[i]]); // reversed on purpose
    }
  }
  assert.ok(edges.length > 20 && edges.length <= 512);
  const first = call(M, { diagram: { nodes, edges } });
  const decoded = call(R, { nodes: first.nodes, matrix: first.matrix });
  assert.equal(decoded.edge_count, edges.length);
  const second = call(M, { diagram: decoded.diagram });
  assert.deepEqual(second, first);
  // Decoded edges are canonical: input-index order, lower index first.
  const index = new Map(nodes.map((n, i) => [n, i]));
  const keys = decoded.diagram.edges.map(([a, b]) => [index.get(a), index.get(b)]);
  assert.deepEqual(keys, [...keys].sort((p, q) => p[0] - q[0] || p[1] - q[1]));
  for (const [i, j] of keys) assert.ok(i < j);
});

edge(() => {
  // Forest cycle rank across multiple components:
  // triangle (rank 1) + square with diagonal (rank 2) + isolate (rank 0).
  const result = call(F, {
    diagram: {
      nodes: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
      edges: [
        ['A', 'B'], ['B', 'C'], ['C', 'A'],
        ['D', 'E'], ['E', 'F'], ['F', 'G'], ['G', 'D'], ['D', 'F'],
      ],
    },
  });
  assert.deepEqual(result.components.map((row) => row.cycle_rank), [1, 2, 0]);
  assert.deepEqual(result.components.map((row) => row.tree), [false, false, true]);
  assert.equal(result.cycle_rank, 3);
  assert.equal(result.component_count, 3);
  assert.equal(result.is_forest, false);
  assert.equal(result.is_tree, false);
});

edge(() => {
  // Components follow first-input-order; members sorted by input index,
  // not alphabetically.
  const result = call(C, {
    diagram: { nodes: ['Zed', 'Alpha', 'Mid', 'Beta'], edges: [['Beta', 'Alpha']] },
  });
  assert.deepEqual(result, {
    component_count: 3,
    components: [['Zed'], ['Alpha', 'Beta'], ['Mid']],
    connected: false,
  });
});

edge(() => {
  // Compare output is lexicographically sorted regardless of input order.
  const result = call(X, {
    before: { nodes: ['M', 'B', 'Q'], edges: [['Q', 'M'], ['M', 'B']] },
    after: { nodes: ['Z', 'A', 'M'], edges: [['Z', 'M'], ['A', 'Z']] },
  });
  assert.deepEqual(result, {
    added_nodes: ['A', 'Z'],
    removed_nodes: ['B', 'Q'],
    added_edges: [['A', 'Z'], ['M', 'Z']],
    removed_edges: [['B', 'M'], ['M', 'Q']],
    unchanged_nodes: 1,
    unchanged_edges: 0,
    unchanged: false,
  });
});

edge(() => {
  // Documented deviation: 0.0 / 1.0 are indistinguishable from 0 / 1 in JS.
  assert.deepEqual(call(R, { nodes: ['A'], matrix: [[0.0]] }), {
    diagram: { nodes: ['A'], edges: [] },
    edge_count: 0,
  });
  assert.equal(
    call(R, { nodes: ['A', 'B'], matrix: [[0, 1.0], [1.0, 0]] }).edge_count,
    1,
  );
});

console.log(JSON.stringify({
  entrypoints: NAMES.length,
  positive_calls,
  refusals,
  edge_cases,
}));
