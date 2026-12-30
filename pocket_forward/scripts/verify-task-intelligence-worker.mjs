// All route and workflow operations go through the built Worker's actual MCP
// endpoint. Replace only outbound network I/O, never the validator or owner gate.
import assert from "node:assert/strict";
import {test} from "node:test";
import worker from "../dist/server/index.js";
import {runTask} from "../worker/task-intelligence.module.js";

const env = {POCKET_EXECUTION_ENABLED: "true", POCKET_EXECUTION_OWNER_EMAIL: "owner@example.test"};
let seq = 0;
async function invoke(name, args, owner = true) {
  const headers = {"content-type": "application/json"};
  if (owner) Object.assign(headers, {
    "oai-authenticated-user-id": "task-test",
    "oai-authenticated-user-email": "owner@example.test"
  });
  const body = JSON.stringify({jsonrpc: "2.0", id: ++seq, method: "tools/call", params: {name, arguments: args}});
  const response = await worker.fetch(new Request("https://pocket.test/mcp", {method: "POST", headers, body}), env, {});
  const message = await response.json();
  assert.ok(message.result, JSON.stringify(message.error));
  return JSON.parse(message.result.content[0].text);
}

function adapter(owner = true) {
  const call = args => invoke("pocket_execution", args, owner);
  return {
    listRoutes: () => call({operation: "list"}),
    planRoute: (route, args) => call({operation: "plan", route, arguments: args}),
    executeRoute: (route, args) => call({operation: "execute", route, arguments: args}),
    planWorkflow: steps => call({operation: "workflow_plan", steps}),
    executeWorkflow: steps => call({operation: "workflow_execute", steps}),
    recommend: (query, options) => call({operation: "recommend", query, arguments: options}),
    skillInventory: [{name: "csv-review", description: "inspect CSV data"}]
  };
}
const local = adapter();
const run = (goal, inputs, extra = {}) =>
  runTask({goal, inputs, execute_authorized: true, ...extra}, "execute", local);

test("planning CSV review exposes dependencies and skill names without disclosing inputs or dispatching", async () => {
  const result = await runTask({goal: "Analyze CSV data", inputs: {csv: "id,value\nA,confidential"}}, "plan", local);
  assert.equal(result.status, "TASK_PLANNED");
  assert.deepEqual(result.steps.map(s => s.route), ["data.csv_parse", "data.schema_infer"]);
  assert.deepEqual(result.steps[1].depends_on, ["csv_parse"]);
  assert.ok(result.skill_references.some(s => s.name === "csv-review" && s.availability === "REFERENCE_ONLY"));
  assert.deepEqual(result.skills, []);
  assert.equal(result.attempted, false);
  assert.deepEqual(result.receipts, []);
  assert.doesNotMatch(JSON.stringify(result), /confidential/);
});

test("unresolved inputs and explicit refusals block the whole plan", async () => {
  const task = {goal: "Analyze sample data", inputs: {values: [3, 6]}};
  for (const options of [
    {},
    {execute_authorized: true, permissions: {allow_local_compute: false}},
    {execute_authorized: true, permissions: {approved_routes: []}},
    {execute_authorized: true, inputs: {values: [true]}},
    {execute_authorized: true, inputs: {}}
  ]) {
    const result = await runTask({...task, ...options}, "execute", local);
    assert.equal(result.status, "TASK_BLOCKED");
    assert.ok(result.permission_gates.length + result.missing_inputs.length > 0);
    assert.equal(result.attempted, false);
    assert.deepEqual(result.receipts, []);
  }
});

test("catalog entries and unsupported operations cannot be executed", async () => {
  const reference = await run("catalog:skill:csv", {values: [1]});
  assert.equal(reference.status, "REFERENCE_ONLY");
  const prohibited = await run("Send an email with a report", {text: "hello"});
  assert.equal(prohibited.status, "OUT_OF_SCOPE");
  const unknown = await run("route:unknown.write", {});
  assert.equal(unknown.attempted, false);
  assert.equal(unknown.steps.length, 0);
});

test("bad requests cannot smuggle credentials, references or permission flags into a task", async () => {
  for (const invalid of [
    {goal: "  "}, {goal: "x".repeat(513)}, {inputs: {values: [1], settings: {api_key: "secret"}}},
    {inputs: {rows: [{$ref: "summary", path: ""}]}}, {execute_authorized: "true"},
    {inputs: {checks: [{step: "summary", path: "mean", equals: 3}]}},
    {permissions: {allow_public_reads: 1}}, {permissions: {approved_routes: "math.summary"}},
    {allow_public_reads: true}
  ]) {
    const r = await run("Analyze data", {values: [1]}, invalid);
    assert.equal(r.status, "REFUSED");
    assert.equal(r.attempted, false);
    assert.doesNotMatch(JSON.stringify(r), /secret/);
  }
});

test("owner authentication is still required on both local routes and workflows", async () => {
  for (const inputs of [{values: [1, 2]}, {csv: "city\nRome"}]) {
    const denied = await runTask({goal: "Analyze data", inputs, execute_authorized: true}, "execute", adapter(false));
    assert.ok(["TASK_BLOCKED", "REFUSED"].includes(denied.status));
    assert.equal(denied.attempted, false);
    assert.equal(denied.evidence.length, 0);
  }
});

test("real local computations preserve evidence and produce a bounded draft", async () => {
  const result = await run("Find mean and median", {values: [3, 4, 5], checks: [{step: "summary", path: "/mean", equals: 4}]});
  assert.equal(result.status, "TASK_EXECUTED");
  assert.equal(result.receipts[0].result.mean, 4);
  assert.match(result.receipts[0].result_sha256, /^[a-f0-9]{64}$/);
  assert.equal(result.evidence[0].step, "summary");
  assert.equal(result.evidence[0].grade, "bundled_or_local_compute");
  assert.equal(result.artifact.state, "DRAFT");
  assert.match(result.artifact.draft, /4/);
  const mismatch = await run("Analyze data", {values: [3, 4], checks: [{step: "summary", path: "/mean", equals: 5}]});
  assert.equal(mismatch.status, "TASK_PARTIAL");
  assert.ok(mismatch.contradictions.length && mismatch.recovery.length);
  assert.equal(mismatch.receipts[0].result.mean, 3.5);
});

test("diff parsing feeds local patch and verification, preserving mismatch evidence", async () => {
  const result = await run("Verify a software patch", {
    source: ["a"], diff: ["@@ -1 +1 @@", "-a", "+b"], expected: ["c"]
  });
  assert.equal(result.status, "TASK_PARTIAL");
  assert.deepEqual(result.receipts.find(r => r.id === "patch_lines").result.lines, ["b"]);
  assert.equal(result.receipts.find(r => r.id === "patch_verify").result.matches, false);
  assert.ok(result.contradictions.length);
});

test("each domain selects bound routes, including compound tasks", async () => {
  for (const [goal, inputs, expected] of [
    ["Debug a failing build", {log: "fail\nline 2"}, ["text.metrics", "text.lines"]],
    ["Edit document", {text: "old", old: "old", new: "new"}, ["text.replace", "text.metrics", "math.sha256"]],
    ["Plan project", {durations: [3, 5], edges: [[0, 1]]}, ["graph.critical_path"]],
    ["Review data and project", {data: {values: [2]}, project: {nodes: ["a", "b"], edges: [["a", "b"]]}}, ["math.summary", "graph.toposort"]],
    ["route:math.cumulative", {values: [1, 2]}, ["math.cumulative"]],
    ["Summarize moving average", {values: [5, 6, 7], window: 2}, ["math.moving_average", "math.summary"]]
  ]) {
    const r = await run(goal, inputs);
    assert.equal(r.status, "TASK_EXECUTED", goal);
    assert.deepEqual(r.receipts.map(x => x.route).sort(), [...expected].sort(), goal);
    if (goal === "Edit document") assert.equal(r.receipts.find(x => x.route === "text.replace").result.text, "new");
  }
});

test("metadata conflicts are reported without treating supplied records as live reads", async () => {
  const result = await run("Reconcile research", {results: [
    {source_provider: "api.crossref.org", source_url: "https://api.crossref.org/works", records: [{DOI: "10.1111/a", title: ["Alpha"]}], returned_count: 1},
    {source_provider: "www.ebi.ac.uk", source_url: "https://www.ebi.ac.uk/europepmc/webservices/rest/search", records: [{doi: "10.1111/a", title: "Beta"}], returned_count: 1}
  ]});
  assert.equal(result.status, "TASK_PARTIAL");
  assert.ok(result.contradictions.some(x => x.includes("title")));
  assert.equal(result.evidence[0].grade, "bundled_or_local_compute");
});

test("public reads require opt-in on every route and dispatch at most once after a provider failure", async (t) => {
  const calls = [];
  t.mock.method(globalThis, "fetch", async url => {
    const host = new URL(url).hostname;
    calls.push(host);
    if (host === "api.crossref.org") return Response.json({message: {items: [{DOI: "10.1111/a", title: ["Alpha"]}]}});
    return new Response("", {status: 503});
  });
  const research = permissions => run("Search research papers", {query: "energy storage"}, {permissions});
  for (const permissions of [{}, {allow_public_reads: true, approved_routes: ["crossref.search", "research.reconcile"]}]) {
    assert.equal((await research(permissions)).status, "TASK_BLOCKED");
    assert.equal(calls.length, 0);
  }
  assert.equal((await research({allow_public_reads:true})).status,"TASK_BLOCKED");
  assert.equal(calls.length,0);
  const request={goal:"Search research papers",inputs:{query:"energy storage"},permissions:{allow_public_reads:true}};
  const plan=await runTask(request,"plan",local);assert.equal(plan.status,"TASK_PLANNED");assert.equal(calls.length,0);
  request.permissions.approved_routes=plan.steps.map(s=>s.route);
  request.reviewed_workflow_sha256=plan.workflow_sha256;request.execute_authorized=true;
  const changed=await runTask({...request,inputs:{query:"changed subject"}},"execute",local);
  assert.equal(changed.status,"TASK_BLOCKED");assert.equal(calls.length,0);
  const wrong=await runTask({...request,reviewed_workflow_sha256:"0".repeat(64)},"execute",local);
  assert.equal(wrong.status,"TASK_BLOCKED");assert.equal(calls.length,0);
  const result=await runTask(request,"execute",local);
  assert.equal(result.status, "TASK_PARTIAL");
  assert.deepEqual(calls.sort(), ["api.crossref.org", "www.ebi.ac.uk"]);
  assert.equal(result.receipts.find(r => r.id === "crossref").status, "EXECUTED");
  assert.equal(result.receipts.find(r => r.id === "reconcile").status, "DEPENDENCY_FAILED");
  assert.ok(result.recovery.length);
  assert.deepEqual(result.evidence.map(e => e.step), ["crossref"]);
  assert.match(result.artifact.draft, /Unreconciled[\s\S]*Alpha/);
});

test("hosted task builds offline software with inert data and an exact digest", async () => {
  for (const [goal, inputs] of [["Build a task tracker app", {tasks:["alpha"]}],
    ["Create a dashboard", {csv:"id,name\n2,alpha\n3,zeta\n2,alpha",deduplicate:true}]]) {
    const request = {goal, inputs:{...inputs,title:"</script><img src=x>"}, execute_authorized:true};
    const out = await invoke("pocket_task", {request, mode:"execute"});
    assert.equal(out.status, "TASK_EXECUTED", JSON.stringify(out));
    assert.doesNotMatch(out.artifact.html, /<\/script><img src=x>/);
    assert.equal(out.artifact.html.match(/"alpha"/g).length, 1);
    assert.equal(out.artifact.html_sha256, (await import("node:crypto")).createHash("sha256").update(out.artifact.html).digest("hex"));
    assert.ok(out.receipts.every(r => r.hash_verified));
    assert.equal((await invoke("pocket_task", {request, mode:"execute"}, false)).attempted, false);
  }
});

test("goal-derived aggregation, diagnostic window and external actions", async () => {
  const out = await run("Total sales by region", {csv:"Region,Sales\nNE,10\nSE,20\nNE,5"});
  assert.match(out.artifact.draft, /total 15/);
  assert.match((await run("Debug this", {log:"line\n".repeat(90)+"TypeError: bad index"})).artifact.draft, /TypeError/);
  assert.equal((await run("Create a PDF", {text:"Hello"})).status, "TASK_PARTIAL");
});

test("artifacts contain verified output and a digest tied to the exact draft", async () => {
  const document = await run("Draft a document", {title: "Readiness", sections: [{heading: "Scope", body: "Two checks."}]});
  assert.equal(document.status, "TASK_EXECUTED");
  assert.match(document.artifact.draft, /## Scope/);
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(document.artifact.draft));
  assert.equal(document.artifact.sha256, Buffer.from(digest).toString("hex"));
  const csv = await run("Export data to CSV", {rows: [{name: "A,B"}], columns: ["name"]});
  assert.equal(csv.artifact.csv, 'name\n"A,B"\n');
  const patch = await run("Verify software patch", {source: ["old"], hunks: [{start: 0, remove: ["old"], insert: ["new"]}], expected: ["new"]});
  assert.deepEqual(patch.artifact.patched_lines, ["new"]);
});

test("hosted pocket_task tool enforces owner and mode independently of the raw adapter", async () => {
  const request = {goal: "Analyze data", inputs: {values: [2, 4]}, execute_authorized: true};
  const plan = await invoke("pocket_task", {request, mode: "plan"}, false);
  assert.equal(plan.status, "TASK_PLANNED");
  assert.equal(plan.attempted, false);
  const refused = await invoke("pocket_task", {request, mode: "execute"}, false);
  assert.equal(refused.attempted, false);
  assert.ok(["TASK_BLOCKED", "REFUSED"].includes(refused.status));
  const executed = await invoke("pocket_task", {request, mode: "execute"});
  assert.equal(executed.status, "TASK_EXECUTED");
  assert.equal(executed.receipts[0].result.mean, 3);
});

test("typed CSV export follows deduplication, casting and group aggregation", async () => {
  const result = await run("Clean data and export CSV", {
    csv: "n,group\n1,a\n3,b\n1,a\n", deduplicate: true, types: {n: "integer"}, group: "group", value: "n"
  });
  assert.equal(result.status, "TASK_EXECUTED");
  assert.equal(result.artifact.csv, "n,group\n1,a\n3,b\n");
  assert.equal(result.receipts.find(r => r.id === "aggregate").result.groups[1].sum, 3);
});

test("a caller's skill declaration stays distinct from catalog references", async () => {
  const r = await run("Debug Python crash", {log: "ValueError"}, {skills: [
    {name: "python-debugger", description: "Debug Python"}, {name: "pdf", description: "Convert documents"}
  ]});
  assert.deepEqual(r.skills.map(s => s.name), ["python-debugger"]);
  assert.equal(r.skills[0].availability, "HOST_DECLARED");
  assert.match(r.artifact.draft, /ValueError/);
});

test("negative instructions cannot turn a near match into authorized execution", async () => {
  const result = await run("Compute mean without median", {values: [1]});
  assert.equal(result.status, "TASK_BLOCKED");
  assert.equal(result.attempted, false);
});

test("mixed selectors, unsupported commands and ambiguous public context fail closed", async t => {
  const calls = [];
  t.mock.method(globalThis, "fetch", async url => { calls.push(url); return new Response("", {status: 404}); });
  for (const [goal, inputs] of [
    ["Use math.summary or math.quantile", {values: [2]}],
    ["Delete files after checking document", {text: "x"}],
    ["Execute arbitrary code", {values: [4]}],
    ["Choose a tool for this", {query: "local heading"}],
    ["What is this?", {repo: "x/y"}],
    ["Verify the patch", {source: ["a"], hunks: [{start: 0, remove: ["a"], insert: ["b"]}]}],
    ["Research papers", {query: "https://a:password@example.test/path"}]
  ]) {
    const result = await run(goal, inputs, {permissions: {allow_public_reads: true}});
    assert.equal(result.attempted, false, goal);
  }
  assert.deepEqual(calls, []);
});

test("typed step references include producer paths and the planned dependency graph", async () => {
  const out = await runTask({goal: "Summarize a typed CSV column", inputs: {
    csv: "qty\n2\n6\n", types: {qty: "integer"}, column: "qty"
  }}, "plan", local);
  const summary = out.steps.find(s => s.route === "math.summary");
  assert.equal(summary?.inputs.values, "reference");
  assert.deepEqual(summary.references, [{$ref: "columnarize", path: "/columns/0/values"}]);
  assert.equal(summary.outputs["/mean"], "number");
  assert.match(out.workflow_sha256, /^[a-f0-9]{64}$/);
  assert.ok(out.levels.length > 2);
});

test("long outputs preserve hashes and stay below the task envelope limit", async () => {
  const r = await run("Review a software patch", {
    source: Array(48).fill("L".repeat(300)), hunks: [{start: 0, remove: [], insert: ["line"]}],
    checks: [{step: "patch_lines", path: "/inserted", equals: 1}]
  });
  assert.equal(r.status, "TASK_EXECUTED");
  assert.match(r.receipts[0].result_sha256, /^[a-f0-9]{64}$/);
  assert.ok(Buffer.byteLength(JSON.stringify(r)) <= 32768);
  assert.equal(r.checks[0].status, "PASS");
});

test("a missing research result is insufficient evidence for a complete task", async () => {
  const r = await run("Review research results", {results: [
    {source_provider: "api.crossref.org", source_url: "https://api.crossref.org/works", records: [], returned_count: 0}
  ]});
  assert.equal(r.status, "TASK_PARTIAL");
  assert.ok(r.recovery.length);
});

test("a supplied fact is compared across every source with line citations", async () => {
  const inputs = {field:"Opening date", sources:[{name:"Notice",text:"Memo\nOpening date: June 5"},
                                                {name:"Schedule",text:"Opening date: June 5"}]};
  const result = await run("Compare dates", inputs);
  assert.equal(result.status, "TASK_EXECUTED");
  assert.match(result.artifact.draft, /Notice, line 2/);
  assert.match(result.artifact.draft, /June 5/);
  inputs.sources[0].text += "\nOpening date: June 9";
  const conflict = await run("Research opening dates", inputs);
  assert.equal(conflict.status,"TASK_PARTIAL");
  assert.match(conflict.artifact.draft, /June 9/);
  assert.ok(conflict.contradictions.length);
  assert.equal((await run("Compare the sources",{...inputs,field:"Owner"})).status,"TASK_PARTIAL");
});

test("named schedule and specific stack trace guidance", async () => {
  const out = await run("Schedule this project", {durations:{move:5, close:1, train:4, setup:2},
    edges:[["setup","move"],["setup","train"],["move","close"],["train","close"]]});
  assert.equal(out.status,"TASK_EXECUTED");
  assert.match(out.artifact.draft,/setup → move → close/);
  assert.deepEqual(out.artifact.schedule.train,{start:2,finish:6});
  const debug = await run("Diagnose this crash", {log:"IndexError: list index out of range"});
  assert.match(debug.artifact.draft,/length/);
});

test("a valid receipt for another input is rejected", async () => {
  const swapped = {...local, executeRoute: route => local.executeRoute(route, {values:[999]})};
  const result = await runTask({goal:"Summarize data", inputs:{values:[1,2,3]}, execute_authorized:true}, "execute", swapped);
  assert.equal(result.status, "TASK_PARTIAL");
  assert.deepEqual(result.evidence, []);
  assert.ok(result.contradictions.length);
  assert.ok(!result.artifact.draft);
});

test("tampered results cannot become evidence or drafts", async () => {
  const altered = {...local, async executeRoute(route, args) {
    const r = await local.executeRoute(route, args);
    r.result.mean = 0;
    return r;
  }};
  const result = await runTask({goal: "Summarize data", inputs: {values: [1, 2, 3]}, execute_authorized: true}, "execute", altered);
  assert.equal(result.status, "TASK_PARTIAL");
  assert.deepEqual(result.evidence, []);
  assert.ok(result.contradictions.length);
  assert.ok(!result.receipts[0].result && !result.artifact.draft);
});

test("cross-step checks compare scalar observations and distinguish absent values", async () => {
  const result = await run("Analyze data and schedule project", {
    data: {values: [2, 4]}, project: {durations: [1, 2], edges: [[0, 1]]},
    checks: [
      {step: "summary", path: "/mean", other_step: "critical_path", other_path: "/duration"},
      {step: "summary", path: "/count", other_step: "critical_path", other_path: "/duration"},
      {step: "summary", path: "/minimum", other_step: "critical_path", other_path: "/unknown"}
    ]
  });
  assert.equal(result.status, "TASK_PARTIAL");
  assert.deepEqual(result.checks.map(c => c.status), ["PASS", "MISMATCH", "UNAVAILABLE"]);
});

test("named build prerequisites select a dependency order", async () => {
  const result = await run("Put build stages in an order that respects prerequisites", {nodes: ["ship","test","build"], edges: [["test","ship"],["build","test"]]});
  assert.equal(result.status, "TASK_EXECUTED");
  assert.deepEqual(result.receipts[0].result.order, ["build", "test", "ship"]);
});

test("finding a path defect completes an audit, but defeats a portability assertion", async () => {
  const paths = ["lib/Sample.js", "lib/sample.js", "CON.txt"];
  const audit = await run("Which bundle paths are unsafe or collide by case?", {paths});
  assert.equal(audit.status, "TASK_EXECUTED");
  assert.ok(audit.findings.length);
  assert.equal(audit.receipts[0].result.portable, false);
  const verify = await run("Verify all paths are safe on Windows", {paths});
  assert.equal(verify.status, "TASK_PARTIAL");
  assert.ok(verify.contradictions.length);
  const dependencies = await run("Identify unsatisfied dependencies", {
    installed: [["cli", "2.6.1"]], requirements: [["cli", "theme", ">=1.0.0"]]
  });
  assert.equal(dependencies.status, "TASK_EXECUTED");
  assert.ok(dependencies.findings.length);
});

test("combined artifacts stay inside the task response budget", async () => {
  const r = await run("Review software patch and draft a document", {
    software: {source: Array(46).fill("L".repeat(325)), hunks: [{start: 0, remove: [], insert: ["line"]}]},
    document: {text: "T".repeat(15000)}
  });
  assert.ok(Buffer.byteLength(JSON.stringify(r)) <= 32768);
  assert.equal(r.receipts.length, 3);
  assert.ok(r.receipts.every(x => x.result_sha256));
});
