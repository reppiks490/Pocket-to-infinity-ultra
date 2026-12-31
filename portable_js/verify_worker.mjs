// Worker/browser adapter tests: complete task flows through the fetch
// handler (the same code path a Cloudflare Worker and a mobile browser run).
// Run: node portable_js/verify_worker.mjs
import assert from "node:assert/strict";
import worker, { handlePortableRequest, callTool, TOOL_NAMES } from "./worker.mjs";
import { runExamples } from "./examples/examples.mjs";

let good = 0, bad = 0;
const base = "https://pocket.example";
async function post(path, body) {
  const res = await handlePortableRequest(new Request(base + path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: typeof body === "string" ? body : JSON.stringify(body),
  }));
  return { status: res.status, body: await res.json() };
}
function take(cond) { assert.ok(cond); good += 1; }
function reject(cond) { assert.ok(cond); bad += 1; }

// Tool listing: exactly the 12 ported tools.
{
  const res = await handlePortableRequest(new Request(base + "/tools"));
  const body = await res.json();
  take(res.status === 200 && body.tools.length === 12);
  take(JSON.stringify(body.tools) === JSON.stringify([...TOOL_NAMES].sort()));
}

// Complete browser/Worker task: parse-shaped table -> filter -> derive -> quality.
{
  const table = { headers: ["sku", "month", "units"], rows: [["001", "Jan", 2], ["002", "Jan", 0], ["001", "Feb", null], ["003", "Feb", 4]] };
  const filtered = await post("/tools/table.filter_conditions", {
    table, combine: "all",
    conditions: [{ field: "month", op: "eq", value: "Jan" }, { field: "units", op: "gt", value: 0 }],
  });
  take(filtered.status === 200 && JSON.stringify(filtered.body.source_indices) === "[0]");
  const quality = await post("/tools/call", {
    name: "table.key_quality",
    arguments: { table, key_columns: ["sku", "month"], required_columns: ["units"] },
  });
  take(quality.status === 200 && quality.body.valid === false && quality.body.missing_counts.units === 1);
}

// Complete diagram task: components -> matrix -> round-trip.
{
  const diagram = { nodes: ["Shelf", "Bracket", "Bolt", "Panel", "Spare", "Trim"], edges: [["Bracket", "Shelf"], ["Shelf", "Bolt"], ["Bolt", "Bracket"], ["Panel", "Trim"]] };
  const comps = await post("/tools/diagram.components", { diagram });
  take(comps.status === 200 && comps.body.component_count === 3 && comps.body.connected === false);
  const matrix = callTool("diagram.adjacency_matrix", { diagram });
  const back = callTool("diagram.from_adjacency", { nodes: matrix.nodes, matrix: matrix.matrix });
  take(back.edge_count === 4 && back.diagram.edges.length === 4);
}

// Examples all run and cover all 12 tools.
{
  const examples = runExamples();
  take(Object.keys(examples).length === 12);
  take(examples["diagram.degree_summary"].degree_sum === 8);
}

// Refusals fail closed with HTTP 400 and the Python refusal messages.
{
  const r1 = await post("/tools/table.filter_conditions", { extra: true });
  reject(r1.status === 400 && r1.body.error === "invalid bounded table operation");
  const r2 = await post("/tools/diagram.components", { diagram: { nodes: ["A", "A"], edges: [] } });
  reject(r2.status === 400 && r2.body.error === "invalid bounded diagram");
  const r3 = await post("/tools/nope", {});
  reject(r3.status === 404);
  const r4 = await post("/tools/table.key_quality", "{not json");
  reject(r4.status === 400);
  assert.throws(() => callTool("unknown", {}), /unknown tool/); bad += 1;
}

// Fall-through: unrelated paths return null so existing Galaxy routes keep working.
{
  const res = await handlePortableRequest(new Request(base + "/api/catalog/search?q=x"));
  take(res === null);
  const res2 = await worker.fetch(new Request(base + "/nope"));
  take(res2.status === 404);
}

console.log(JSON.stringify({
  scope: "Cloudflare Worker + mobile-browser adapter task tests",
  tools: TOOL_NAMES.length, positive_calls: good, refusals: bad,
}, null, 2));
