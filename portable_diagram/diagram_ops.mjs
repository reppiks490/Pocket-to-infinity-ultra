// Bounded simple undirected diagrams of abstract educational/component labels.
// Port of portable_diagram/diagram_ops.py. ES module, no imports, no Node APIs:
// compatible with Cloudflare Workers and mobile browsers.
//
// Parity note: Python rejects a float matrix entry such as 0.0 because
// `type(v) is int` fails for floats. JSON transport (and JS itself) cannot
// distinguish 0.0 from 0 -- both parse to the same number -- so this port
// accepts the numbers 0 and 1 (including spellings like 0.0 / 1.0 / -0) and
// rejects everything else: booleans, strings, null, non-integers, 2, NaN, etc.

const MAX_NODES = 128;
const MAX_EDGES = 512;
const LABEL = /^[A-Za-z][A-Za-z0-9_-]{0,47}$/;
const MESSAGE = 'invalid bounded diagram';

function need(condition) {
  if (!condition) throw new Error(MESSAGE);
}

function isPlainObject(value) {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return false;
  const proto = Object.getPrototypeOf(value);
  return proto === Object.prototype || proto === null;
}

function fields(value, keys) {
  need(isPlainObject(value));
  const own = Reflect.ownKeys(value);
  need(own.length === keys.length);
  for (const key of keys) {
    need(Object.prototype.hasOwnProperty.call(value, key));
  }
}

// A genuine dense array with no extra own properties (mirrors a Python list
// arriving via JSON; rejects holes and ad-hoc properties like arr.extra).
function isList(value) {
  return Array.isArray(value) && Object.keys(value).length === value.length;
}

function nodeIds(value) {
  need(isList(value) && value.length <= MAX_NODES);
  const seen = new Set();
  for (const x of value) {
    need(
      typeof x === 'string' &&
        x.length <= 48 &&
        LABEL.test(x) &&
        x !== 'constructor' &&
        x !== 'prototype' &&
        !seen.has(x),
    );
    seen.add(x);
  }
  return value.slice();
}

// Returns { nodes, edges, adj } where edges are [i, j] index pairs with
// i < j, sorted by (i, j), and adj[i] is the sorted list of neighbour indices.
function graph(g) {
  fields(g, ['nodes', 'edges']);
  const nodes = nodeIds(g.nodes);
  const edges = g.edges;
  need(isList(edges) && edges.length <= MAX_EDGES);
  const where = new Map(nodes.map((x, i) => [x, i]));
  const seen = new Set();
  const ordered = [];
  for (const e of edges) {
    need(
      isList(e) &&
        e.length === 2 &&
        typeof e[0] === 'string' &&
        typeof e[1] === 'string' &&
        where.has(e[0]) &&
        where.has(e[1]) &&
        e[0] !== e[1],
    );
    const i = where.get(e[0]);
    const j = where.get(e[1]);
    const lo = Math.min(i, j);
    const hi = Math.max(i, j);
    const key = lo * MAX_NODES + hi;
    need(!seen.has(key));
    seen.add(key);
    ordered.push([lo, hi]);
  }
  ordered.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const adj = nodes.map(() => []);
  for (const [i, j] of ordered) {
    adj[i].push(j);
    adj[j].push(i);
  }
  for (const neighbours of adj) neighbours.sort((a, b) => a - b);
  return { nodes, edges: ordered, adj };
}

function make(nodes, edges) {
  return { nodes: nodes.slice(), edges: edges.map(([i, j]) => [nodes[i], nodes[j]]) };
}

function get(a) {
  fields(a, ['diagram']);
  return graph(a.diagram);
}

// Components in first-input-order: scanning nodes in input order, each new
// component starts at the earliest unseen node; members are sorted by input
// index (not alphabetically).
function partitions(adj) {
  const groups = [];
  const seen = new Set();
  for (let i = 0; i < adj.length; i++) {
    if (seen.has(i)) continue;
    const queue = [i];
    seen.add(i);
    const group = [];
    for (let head = 0; head < queue.length; head++) {
      const x = queue[head];
      group.push(x);
      for (const j of adj[x]) {
        if (!seen.has(j)) {
          seen.add(j);
          queue.push(j);
        }
      }
    }
    group.sort((a, b) => a - b);
    groups.push(group);
  }
  return groups;
}

function degrees(a) {
  const { nodes, edges, adj } = get(a);
  return {
    node_count: nodes.length,
    edge_count: edges.length,
    degrees: nodes.map((node, i) => ({ node, degree: adj[i].length })),
    isolates: nodes.filter((_, i) => adj[i].length === 0),
    degree_sum: adj.reduce((sum, neighbours) => sum + neighbours.length, 0),
  };
}

function components(a) {
  const { nodes, adj } = get(a);
  const groups = partitions(adj);
  return {
    component_count: groups.length,
    components: groups.map((g) => g.map((i) => nodes[i])),
    connected: nodes.length > 0 && groups.length === 1,
  };
}

function forest(a) {
  const { nodes, edges, adj } = get(a);
  const groups = partitions(adj);
  const rows = groups.map((g) => {
    const m = g.reduce((sum, i) => sum + adj[i].length, 0) / 2;
    return {
      nodes: g.map((i) => nodes[i]),
      edges: m,
      cycle_rank: m - g.length + 1,
      tree: m === g.length - 1,
    };
  });
  return {
    node_count: nodes.length,
    edge_count: edges.length,
    component_count: groups.length,
    components: rows,
    cycle_rank: edges.length - nodes.length + groups.length,
    // Vacuously true for the empty diagram; is_tree is false when empty.
    is_forest: rows.every((row) => row.tree),
    is_tree: nodes.length > 0 && groups.length === 1 && rows[0].tree,
  };
}

function adjacency(a) {
  const { nodes, edges } = get(a);
  const rows = nodes.map(() => new Array(nodes.length).fill(0));
  for (const [i, j] of edges) {
    rows[i][j] = 1;
    rows[j][i] = 1;
  }
  return { nodes: nodes.slice(), matrix: rows, edge_count: edges.length };
}

function decode(a) {
  fields(a, ['nodes', 'matrix']);
  const nodes = nodeIds(a.nodes);
  const m = a.matrix;
  const size = nodes.length;
  need(isList(m) && m.length === size);
  for (const row of m) {
    need(isList(row) && row.length === size);
    for (const v of row) {
      // Numbers 0/1 only. typeof rejects booleans; Number.isInteger rejects
      // 0.5/NaN/Infinity. See the 0.0 parity note at the top of this file.
      need(typeof v === 'number' && Number.isInteger(v) && (v === 0 || v === 1));
    }
  }
  const edges = [];
  for (let i = 0; i < size; i++) {
    need(m[i][i] === 0);
    for (let j = i + 1; j < size; j++) {
      need(m[i][j] === m[j][i]);
      if (m[i][j] === 1) edges.push([i, j]);
    }
  }
  need(edges.length <= MAX_EDGES);
  return { diagram: make(nodes, edges), edge_count: edges.length };
}

// Labels are ASCII, so code-unit order matches Python's codepoint order.
function compareStrings(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

function compare(a) {
  fields(a, ['before', 'after']);
  const before = graph(a.before);
  const after = graph(a.after);
  const ns = new Set(before.nodes);
  const ns2 = new Set(after.nodes);
  const edgeKey = ([x, y]) => `${x}\u0000${y}`;
  const canonical = ({ nodes, edges }) =>
    new Map(
      edges.map(([i, j]) => {
        const pair = [nodes[i], nodes[j]].sort(compareStrings);
        return [edgeKey(pair), pair];
      }),
    );
  const s = canonical(before);
  const s2 = canonical(after);
  const sortedNodes = (from, minus) =>
    [...from].filter((x) => !minus.has(x)).sort(compareStrings);
  const sortedEdges = (from, minus) =>
    [...from.entries()]
      .filter(([key]) => !minus.has(key))
      .map(([, pair]) => pair)
      .sort((p, q) => compareStrings(p[0], q[0]) || compareStrings(p[1], q[1]));
  const out = {
    added_nodes: sortedNodes(ns2, ns),
    removed_nodes: sortedNodes(ns, ns2),
    added_edges: sortedEdges(s2, s),
    removed_edges: sortedEdges(s, s2),
    unchanged_nodes: [...ns].filter((x) => ns2.has(x)).length,
    unchanged_edges: [...s.keys()].filter((key) => s2.has(key)).length,
  };
  out.unchanged =
    out.added_nodes.length === 0 &&
    out.removed_nodes.length === 0 &&
    out.added_edges.length === 0 &&
    out.removed_edges.length === 0;
  return out;
}

// Fail closed: any refusal (including hostile getters/proxies) surfaces as
// exactly Error('invalid bounded diagram').
function wrap(fn) {
  return (args) => {
    try {
      return fn(args);
    } catch {
      throw new Error(MESSAGE);
    }
  };
}

export const OPERATIONS = Object.freeze({
  'diagram.degree_summary': wrap(degrees),
  'diagram.components': wrap(components),
  'diagram.forest_summary': wrap(forest),
  'diagram.adjacency_matrix': wrap(adjacency),
  'diagram.from_adjacency': wrap(decode),
  'diagram.compare_structure': wrap(compare),
});
