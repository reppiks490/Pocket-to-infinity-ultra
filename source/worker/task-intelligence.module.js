// The task layer chooses from the current route inventory. Only the adapter can
// authorize, validate, execute, or resolve references against provider results.
const taskObject = x => x !== null && typeof x === "object" && !Array.isArray(x);
const taskFields = (x, keys) => taskObject(x) && Object.keys(x).every(k => keys.includes(k));
const taskText = (x, n) => typeof x === "string" && x.trim() && [...x].length <= n;
const taskBytes = x => new TextEncoder().encode(JSON.stringify(x)).byteLength;
const taskDomains = {
  software: /\b(?:software|code|coding|app|application|website|build|scaffold|release|semver|python|api|manifest|lockfile|patch(?:es)?|diff|hunks?|dependencies|dependency|package|repository|repo|github|portability)\b/i,
  debugging: /\b(?:debug(?:ging)?|logs?|diagnose|crash|bug|fix|failed|ci|traceback|exception|failure|failing|errors?)\b/i,
  research: /\b(?:research|scholarly|studies|sources|papers?|doi|literature|citations?|crossref|europepmc|bibliography)\b/i,
  data: /\b(?:data|analysis|analyze|analyse|analytics|percentile|table|dataset|csv|measurements?|sample|numbers|values|statistics|outliers?|mean|median|quantile|regression|correlation|schema)\b/i,
  document: /\b(?:documents?|report|memo|brief|article|proposal|revise|edit|docx|pdf|draft|markdown|text|words?|replace|rewrite|sections?)\b/i,
  project: /\b(?:project|timeline|tasks|precedence|schedule|scheduling|milestones?|critical path|topological|dependency order)\b/i
};

const taskSkillName = s => typeof s === "string" && /^[\p{L}\p{N}_][\p{L}\p{N}_ .:/+\-]{0,119}$/u.test(s);
const taskSensitive = /(?:\bbearer\s+\S+|-----BEGIN [^-]*PRIVATE KEY|(?:api[_ -]?key|password|cookie|token|secret|credential|authorization)[\s"']*[:=]|\b(?:sk-|gh[pousr]_|github_pat_)\S{10,}|AKIA[A-Z0-9]{16}|https?:\/\/[^/\s]+@[^/\s]+)/i;

function taskValid(request) {
  if (!taskFields(request, ["goal", "inputs", "permissions", "skills", "execute_authorized","reviewed_workflow_sha256"]) ||
      !taskText(request.goal, 512) || taskBytes(request) > 32768) return false;
  if(Object.hasOwn(request,"reviewed_workflow_sha256")&&(typeof request.reviewed_workflow_sha256!=="string"||!(/^[0-9a-f]{64}$/).test(request.reviewed_workflow_sha256)))return false;
  const {inputs = {}, permissions = {}, skills = [], execute_authorized = false} = request;
  if (!taskObject(inputs) || typeof execute_authorized !== "boolean" ||
      !taskFields(permissions, ["allow_public_reads", "allow_local_compute", "approved_routes"]) ||
      !["allow_public_reads", "allow_local_compute"].every(k => !Object.hasOwn(permissions, k) || typeof permissions[k] === "boolean")) return false;
  const {approved_routes: allowed = []} = permissions;
  if (!Array.isArray(allowed) || allowed.length > 128 || !allowed.every(id => typeof id === "string" && /^[a-z][a-z0-9_.-]{2,80}$/.test(id)) ||
      !Array.isArray(skills) || skills.length > 64 ||
      !skills.every(s => taskFields(s, ["name", "description"]) && taskSkillName(s.name) &&
        (typeof s.description === "string" && s.description.length <= 1024))) return false;
  const identifier = id => typeof id === "string" && /^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(id);
  const pointer = path => typeof path === "string" && path.length <= 160 && path.startsWith("/") && !/~(?![01])/.test(path);
  const {checks = []} = inputs;
  if (!Array.isArray(checks) || checks.length > 16 || !checks.every(c =>
    taskObject(c) && identifier(c.step) && pointer(c.path) && (
      taskFields(c, ["step", "path", "equals"]) && taskScalar(c.equals) ||
      taskFields(c, ["step", "path", "other_step", "other_path"]) && identifier(c.other_step) && pointer(c.other_path)
    ))) return false;
  return taskSafe(request);
}

function taskSafe(value, depth = 0, allowRef = false) {
  if (depth > 24) return false;
  if (typeof value === "string")
    return !taskSensitive.test(value);
  if (typeof value === "number") return Number.isFinite(value);
  if (!value || typeof value !== "object") return value === null || typeof value === "boolean";
  return Object.entries(value).every(([k, v]) =>
    (allowRef && k === "$ref" || !/^(?:\$ref|__proto__|prototype|constructor)$|(?:password|authorization|cookie|api[_-]?key|token|secret|credential|private[_-]?key)/i.test(k)) &&
    taskSafe(v, depth + 1, allowRef));
}


function taskSkills(goal, domains, inventory, availability) {
  // Names are advisory only. Never copy a skill body into the plan or interpret
  // instructions in metadata as route arguments.
  const tokens = s => (s.toLowerCase().match(/[a-z0-9]{3,}/g) || [])
    .filter(t => !["the", "and", "for", "with", "from", "this", "these", "use", "that", "your", "into"].includes(t));
  const terms = new Set(tokens([goal, ...domains].join(" ")));
  const ranked = new Map();
  for (const skill of inventory.slice(0, 5000)) {
    if (!taskSkillName(skill?.name) || taskSensitive.test(skill.name) || ranked.has(skill.name)) continue;
    const name = new Set(tokens(skill.name));
    const words = new Set(tokens(String(skill.description || "").slice(0, 384)));
    const hits = [...terms].filter(w => name.has(w) || words.has(w));
    if (hits.length) ranked.set(skill.name, {
      name: skill.name, reason: "Relevant to " + hits.slice(0, 3).join(", ") + " (advisory only)",
      score: hits.reduce((sum, w) => sum + (name.has(w) ? 4 : 1), 0)
    });
  }
  return [...ranked.values()].sort((a, b) => b.score - a.score)
    .slice(0, 3).map(({name, reason}) => ({name, reason, availability}));
}

function taskRecipes(goal, inputs, missing) {
  const steps = [], domains = [];
  let app;
  const ref = (id, path = "") => ({$ref: id, path});
  function add(route, args, outputs, id = route.split(".").at(-1)) {
    if (steps.some(s => s.id === id)) id += "_" + steps.length;
    if (steps.length >= 16) throw new Error("Task step bound");
    const required = Object.keys(args).filter(k => args[k] === undefined);
    if (required.length) {
      missing.push(...required);
      return;
    }
    steps.push({id, route, arguments: args, outputs});
    return ref(id, "/" + outputs[0]);
  }
  const has = (v, ...keys) => keys.some(k => Object.hasOwn(v, k));
  function domain(name, keys, build) {
    if (has(inputs, name) && !taskObject(inputs[name])) throw new Error("Expected an input group");
    const v = inputs[name] || inputs;
    if (has(inputs, name) || has(v, ...keys)) {
      domains.push(name);
      const prior = steps.length;
      build(v);
      if (steps.length === prior && !missing.length) missing.push("Supply inputs for " + name);
    }
  }
  if (/\b(?:build|create|generate|make|develop|write|implement)\b/i.test(goal)) {
    const tracker = /\b(?:task tracker|to[ -]?do (?:list|app)|checklist app)\b/i.test(goal);
    const dashboard = /\b(?:dashboard|searchable table|data explorer|table app)\b/i.test(goal);
    if (tracker && dashboard) missing.push("one application per request");
    if (tracker || dashboard) {
      const {title = tracker ? "Task tracker" : "Data explorer", tasks = []} = inputs;
      if (!taskText(title, 160)) throw new Error("Invalid title");
      app = {title, tracker};
      if (tracker) {
        if (!taskFields(inputs, ["title", "tasks"])) missing.push("only title and tasks for the tracker");
        if (!Array.isArray(tasks) || tasks.length > 100 || !tasks.every(t => taskText(t,240))) throw new Error("Invalid tasks");
        add("data.schema_infer", {rows: tasks.map(Task => ({Done:false, Task}))}, ["columns", "row_count"]);
        return {steps, domains: ["software"], app};
      }
      if (!has(inputs.data || inputs, "csv", "rows")) missing.push("csv or rows for the dashboard");
    }
  }
  domain("software", ["source", "hunks", "diff", "installed", "requirements", "paths", "observed", "before", "after", "versions",
    ...(taskDomains.software.test(goal) || taskDomains.debugging.test(goal) ? ["repo"] : [])], v => {
    if (has(v, "source", "hunks", "diff")) {
      if (!has(v, "source")) missing.push("software.source");
      if (!has(v, "hunks", "diff")) missing.push("software.hunks or software.diff");
      if (has(v, "hunks") && has(v, "diff")) missing.push("Choose one patch format");
      const hunks = has(v, "diff") ? add("dev.unified_hunk_parse", {lines: v.diff}, ["hunks"]) : v.hunks;
      add("dev.patch_lines", {source: v.source, hunks}, ["lines", "removed", "inserted"]);
      if (has(v, "expected") || /\bverify\b/i.test(goal)) add("dev.patch_verify", {source: v.source, hunks, expected: v.expected}, ["matches", "first_mismatch"]);
    }
    if (has(v, "installed", "requirements"))
      add("dev.dependency_audit", {installed: v.installed, requirements: v.requirements}, ["findings"]);
    if (has(v, "paths")) add("dev.path_portability_audit", {paths: v.paths}, ["portable"]);
    if (has(v, "observed")) add("dev.manifest_verify", {expected: v.expected, observed: v.observed}, ["valid"]);
    if (has(v, "versions")) add("dev.semver_select", {versions: v.versions, constraints: v.constraints, include_prerelease: v.include_prerelease ?? false}, ["selected"]);
    if (has(v, "before", "after")) {
      const diff = /\bapi\b/i.test(goal) ? "dev.api_contract_diff" : /\bdeclarations\b/i.test(goal) ? "dev.declaration_diff" : "dev.lock_diff";
      add(diff, {before: v.before, after: v.after}, ["changed", "added", "removed"]);
    }
    if (has(v, "repo")) {
      add("github.repository", {repo: v.repo}, ["full_name"]);
      if (has(v, "ref")) add("github.check_runs", {repo: v.repo, ref: v.ref, limit: v.limit ?? 10}, ["check_runs"]);
      if (has(v, "number")) add(/\bissue\b/i.test(goal) ? "github.issue" : "github.pull_request", {repo: v.repo, number: v.number}, ["state"]);
    }
  });
  domain("debugging", ["log", "traceback", ...(taskDomains.debugging.test(goal) ? ["text"] : [])], v => {
    const log = v.log ?? v.traceback ?? v.text;
    add("text.metrics", {text: log}, ["lines", "words", "bytes"]);
    const last = log?.split(/\r\n?|\n/).findLastIndex(s => /error|fatal|exception|failed|traceback|panic|denied|timeout/i.test(s));
    add("text.lines", {text: log, start: v.start ?? (v.limit || !last ? 1 : Math.max(1,last-16)), limit: v.limit ?? 20}, ["lines", "total"]);
  });
  domain("research", ["results", "terms", "bibliography", "observations", "sources",
    ...(taskDomains.research.test(goal) ? ["query", "doi"] : [])], v => {
    const limit = v.limit ?? 3;
    if (has(v, "sources")) {
      if (!taskText(v.field,100) || /[:\r\n]/.test(v.field))
        return missing.push("field matching a label in the supplied sources");
      if (has(v,"doi","query","results","observations","terms","bibliography"))
        return missing.push("choose local sources or one metadata research input");
      if (!Array.isArray(v.sources) || !v.sources.length || v.sources.length > 8) throw new Error("Invalid source list");
      const names = new Set();
      for (const [i, source] of v.sources.entries()) {
        if (!taskFields(source,["name","text"]) || !taskText(source.name,100) || /[\r\n]/.test(source.name) ||
            !taskText(source.text,16000)) throw new Error("Invalid source");
        if (names.has(source.name.trim().toLowerCase())) return missing.push("distinct source names");
        names.add(source.name.trim().toLowerCase());
        if (source.text.split(/\r\n?|\n/).length > 100) return missing.push("source extracts of at most 100 lines each");
        add("text.lines", {text:source.text,start:1,limit:100}, ["lines","total"], "source_" + (i+1));
        steps.at(-1).citation = {name:source.name.trim(), field:v.field.trim()};
      }
      return;
    }
    let results = v.results;
    if (!has(v, "results")) {
      if (has(v, "doi")) {
        add("crossref.work", {doi: v.doi}, ["records"]);
        results = [ref("work")];
      } else if (has(v, "query")) {
        for (const source of ["crossref", "europepmc"])
          add(source + ".search", {query: v.query, limit}, ["records"], source);
        results = [ref("crossref"), ref("europepmc")];
      } else if (has(v, "terms")) return add("research.query_plan", {terms: v.terms, limit}, ["steps"]);
      else if (has(v, "bibliography")) return add("research.citation_coverage", {bibliography: v.bibliography, known: v.known}, ["unresolved"]);
      else if (has(v, "observations")) return add("research.source_agreement", {observations: v.observations, cutoff: v.cutoff}, ["works"]);
    }
    add("research.reconcile", {results}, ["works"]);
    if (/\bcollisions?\b/i.test(goal)) add("research.bibliography_collision", {results}, ["collisions"]);
  });
  domain("data", ["values", "csv", "rows", "schema", ...(/\bcsv\b/i.test(goal) ? ["text"] : []),
    ...(taskDomains.data.test(goal) ? ["x", "y", "left", "right"] : [])], v => {
    let values = v.values;
    if (has(v, "csv", "rows", "schema") || /\bcsv\b/i.test(goal) && has(v, "text")) {
      if (has(v, "rows") && has(v, "csv")) missing.push("Choose either data.rows or data.csv");
      const parse = !has(v, "rows");
      const pair = goal.match(/\b(?:total|sum|average|mean)(?: of)? ([\w.-]+) by ([\w-]+)\b/i);
      if (pair && !has(v, "group", "value")) {
        const header = v.csv?.split(/\r?\n/,1)[0];
        const keys = !parse ? Object.keys(v.rows[0] || {}) : header && !header.includes('"') ? header.split(",") : [];
        const [value, group] = pair.slice(1).map(s => keys.filter(k => k.toLowerCase() === s.toLowerCase()));
        if (value.length !== 1 || group.length !== 1 || value[0] === group[0]) missing.push("exact group and value column names");
        else {
          v = {...v, group:group[0], value:value[0]};
          if (parse) v.types = {[value[0]]:"number", ...v.types};
        }
      }
      let rows = parse ? add("data.csv_parse", {text: v.csv ?? v.text}, ["rows", "columns"]) : v.rows;
      if (has(v, "types")) rows = add("data.cast_columns", {rows, types: v.types}, ["rows", "cast_count"]);
      if (has(v, "deduplicate") && typeof v.deduplicate !== "boolean") throw new Error("Invalid deduplication option");
      if (v.deduplicate ?? /\b(?:dedup|deduplicate)\b/i.test(goal)) rows = add("data.deduplicate", {items: rows}, ["items", "removed"]);
      add("data.schema_infer", {rows}, ["columns", "row_count"]);
      if (has(v, "schema")) add("data.schema_validate", {rows, schema: v.schema, allow_extra: v.allow_extra ?? false}, ["valid", "errors"]);
      if (has(v, "keys")) add("data.composite_unique", {rows, keys: v.keys}, ["unique"]);
      if (has(v, "group")) add("data.aggregate", {rows, group: v.group, value: v.value}, ["groups"]);
      if (has(v, "column")) {
        add("data.columnarize", {rows, columns: [v.column]}, ["columns"]);
        values = ref("columnarize", "/columns/0/values");
      }
      if (v.export_csv === true || /\b(?:export|render)\b/i.test(goal))
        add("data.csv_render", {rows, columns: v.columns ?? (parse ? ref("csv_parse", "/columns") : undefined)}, ["text"]);
    }
    if (values !== undefined) {
      if (/\bnormalize\b/i.test(goal)) values = add("math.normalize", {values}, ["values"]);
      if (has(v, "window")) values = add("math.moving_average", {values, window: v.window}, ["values"]);
      add("math.summary", {values}, ["mean", "median", "minimum", "maximum", "count", "population_stddev"]);
      if (/\boutliers?\b/i.test(goal)) add("stats.outliers", {values}, ["indices"]);
      if (has(v, "q") || /\b(?:quantile|percentile)\b/i.test(goal)) add("math.quantile", {values, q: v.q}, ["quantile"]);
    }
    if (has(v, "x", "y") || /\b(?:regression|correlation)\b/i.test(goal)) {
      add("math.correlation", {x: v.x, y: v.y}, ["correlation"]);
      add("math.linear_fit", {x: v.x, y: v.y}, ["slope", "intercept", "r_squared"]);
    }
    if (has(v, "left", "right")) add("data.reconcile_keys", {left: v.left, right: v.right, key: v.key}, ["changed"]);
  });
  domain("document", ["sections", "old", "new", ...(!domains.includes("debugging") && !domains.includes("data") ? ["text"] : [])], v => {
    let text = v.text;
    if (has(v, "sections")) {
      if (has(v, "text") || !Array.isArray(v.sections) || !v.sections.length || v.sections.length > 32 ||
          !v.sections.every(s => taskFields(s, ["heading", "body"]) && taskText(s.heading, 160) && taskText(s.body, 16000)) ||
          has(v, "title") && (!taskText(v.title, 160) || /[\r\n]/.test(v.title))) {
        missing.push("document.sections with heading and body");
        return;
      }
      text = ["# " + (v.title || "Report"), ...v.sections.map(s => "## " + s.heading + "\n\n" + s.body)].join("\n\n");
    }
    if (has(v, "old", "new") || /\breplace\b/i.test(goal)) text = add("text.replace", {text, old: v.old, new: v.new, limit: v.limit ?? 1000}, ["text", "replaced"]);
    add("text.metrics", {text}, ["words", "lines", "bytes", "characters"]);
    add("math.sha256", {text}, ["sha256"]);
  });
  domain("project", ["nodes", "durations", "edges"], v => {
    if (taskObject(v.durations)) {
      const names = Object.keys(v.durations).sort(), indices = new Map(names.map((n,i) => [n,i]));
      if (!names.length || !Array.isArray(v.edges) || !v.edges.every(e => Array.isArray(e) && e.length === 2 && e.every(k => indices.has(k))) ||
          has(v,"nodes") && (!Array.isArray(v.nodes) || JSON.stringify([...v.nodes].sort()) !== JSON.stringify(names)))
        return missing.push("durations by stage name and edges between those exact names");
      add("graph.toposort", {nodes:names, edges:v.edges}, ["order"]);
      add("graph.critical_path", {durations:names.map(n => v.durations[n]),
          edges:v.edges.map(e => e.map(k => indices.get(k)))}, ["duration", "path"]);
      steps.at(-1).stages = names;
    }
    else if (has(v, "durations")) add("graph.critical_path", {durations: v.durations, edges: v.edges}, ["duration", "path"]);
    else add("graph.toposort", {nodes: v.nodes, edges: v.edges}, ["order"]);
  });
  if (steps.length && /\b(?:research|literature|citation|citations)\b/i.test(goal) && !domains.includes("research"))
    missing.push("research results, doi, query, or terms");
  if (app && !domains.includes("software")) domains.unshift("software");
  return {steps, domains, app};
}

function taskReferences(args) {
  const references = [];
  function visit(x) {
    if (x && typeof x === "object") {
      if (Object.hasOwn(x, "$ref")) references.push(x);
      else Object.values(x).forEach(visit);
    }
  }
  visit(args);
  return references;
}

const taskScalar = x => x === null || typeof x === "boolean" || typeof x === "string" ||
  typeof x === "number" && Number.isFinite(x) && Math.abs(x) <= 1e100;
function taskInputType(x) {
  if (Array.isArray(x)) return "array";
  if (x === null) return "null";
  if (Number.isInteger(x)) return "integer";
  if (taskObject(x) && Object.hasOwn(x, "$ref")) return "reference";
  return typeof x;
}
function taskOutputs(route, fields) {
  // Known handoff types are descriptive only. The existing workflow validator
  // remains authoritative for literals and resolved runtime values.
  const shapes = {
    "math.summary": {count: "integer", mean: "number", median: "number", minimum: "number", maximum: "number", population_stddev: "number"},
    "math.sha256": {sha256: "string", bytes: "integer"},
    "text.replace": {text: "string", replaced: "integer"},
    "data.columnarize": {"columns/0/values": "array"},
    "dev.patch_lines": {lines: "string_array"}, "dev.patch_verify": {matches: "boolean"},
    "dev.unified_hunk_parse": {hunks: "array"}, "research.reconcile": {works: "array"},
    "data.csv_parse": {rows: "array", columns: "string_array"},
    "data.csv_render": {text: "string"}, "data.cast_columns": {rows: "array"},
    "graph.critical_path": {duration: "number", path: "integer_array"}
  };
  if (Object.hasOwn(shapes, route)) return Object.fromEntries(Object.entries(shapes[route]).map(([k, type]) => ["/" + k, type]));
  return Object.fromEntries(fields.map(k => [k === "result" ? "" : "/" + k, "json"]));
}

function taskPointer(value, path) {
  for (const key of path.split("/").slice(1)) {
    const name = key.replace(/~1/g, "/").replace(/~0/g, "~");
    if (Array.isArray(value) && !/^(0|[1-9][0-9]*)$/.test(name)) return;
    if (!value || typeof value !== "object" || !Object.hasOwn(value, name)) return;
    value = value[name];
  }
  return value;
}

function taskCheckResults(out, results, checks, goal) {
  const discovery = /\b(?:which|find|identify|audit)\b/i.test(goal) && !/\b(?:verify|confirm|ensure)\b/i.test(goal);
  const observations = discovery ? out.findings : out.contradictions;
  for (const check of checks) {
    const actual = taskPointer(results.get(check.step), check.path);
    const expected = Object.hasOwn(check, "equals") ? check.equals : taskPointer(results.get(check.other_step), check.other_path);
    const status = !taskScalar(actual) || !taskScalar(expected) ? "UNAVAILABLE" : actual === expected ? "PASS" : "MISMATCH";
    out.checks.push({step: check.step, status});
    if (status !== "PASS") out.contradictions.push(check.step + " check " + out.checks.length + " is " + status.toLowerCase());
  }
  for (const {id, route} of out.steps) {
    const result = results.get(id);
    if (!result) continue;
    if (route === "research.reconcile") {
      if (!result.works?.length) out.recovery.push("No works were observed. Refine the query before another search.");
      for (const work of result.works || []) {
        if (work.conflicts?.length && out.contradictions.length < 32)
          out.contradictions.push("Conflicting " + work.conflicts.join(", ") + " for " + taskDisplay(work.doi));
      }
    } else if (route === "research.citation_coverage" && result.unresolved?.length)
      out.contradictions.push("Unresolved citations need source identifiers");
    else if (route === "research.bibliography_collision" && result.collisions?.length)
      out.contradictions.push("Similar titles have distinct DOIs");
    else if (route === "research.source_agreement" && result.works.some(w => w.status === "conflicting_latest_observations"))
      out.contradictions.push("Source observations disagree");
    else if (route === "dev.api_contract_diff" && result.compatibility === "REVIEW_REQUIRED")
      out.contradictions.push("Public API signatures changed");
    else if (route === "dev.lock_diff" && result.same_version_integrity_changed?.length)
      out.contradictions.push("Package integrity changed without a version change");
    else if (route === "data.reconcile_keys" && [result.changed, result.left_only, result.right_only].some(a => a?.length))
      out.contradictions.push("Tables disagree by key or field");
    else if (route === "dev.patch_verify" && !result.matches)
      out.contradictions.push("Patched lines differ from the expected output at index " + result.first_mismatch);
    else if (route === "data.schema_validate" && !result.valid)
      out.contradictions.push(result.error_count + " schema violations");
    else if (result.valid === false)
      out.contradictions.push(id + " failed validation");
    else if (route === "dev.dependency_audit" && result.findings?.length)
      observations.push(result.findings.length + " dependency requirements are unmet");
    else if (route === "dev.path_portability_audit" && !result.portable)
      observations.push("The supplied paths have portability conflicts");
    else if (route === "text.replace" && !result.replaced)
      out.contradictions.push("The supplied text contained no match for the replacement");
  }
}

// Match the Worker's sorted-key JSON encoding, including integer-like keys.
function taskCanonical(value) {
  if (Array.isArray(value)) return "[" + value.map(taskCanonical).join(",") + "]";
  if (!taskObject(value)) return JSON.stringify(value);
  return "{" + Object.keys(value).sort().map(k => JSON.stringify(k) + ":" + taskCanonical(value[k])).join(",") + "}";
}
async function taskHash(text) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2, "0")).join("");
}
function taskDisplay(x) {
  return String(x).replace(/\s+/g, " ").slice(0, 256).replace(/[<>&]/g, c => ({"<":"&lt;", ">":"&gt;", "&":"&amp;"})[c])
    .replace(/([\\\[\]*_])/g, "\\$1");
}
function taskCompareSources(out, results, citations) {
  const field = citations[0].citation.field, values = new Set(), excerpts = [];
  let truncated = false;
  for (const {id,citation} of citations) {
    let matches = 0;
    for (const [i,line] of (results.get(id)?.lines || []).entries()) {
      const split = line.indexOf(":"), value = line.slice(split+1).trim();
      if (split < 0 || !value || line.slice(0,split).trim().toLowerCase() !== field.toLowerCase()) continue;
      matches++;
      values.add(value);
      if (excerpts.length >= 24 || value.length > 256) truncated = true;
      if (excerpts.length < 24) excerpts.push("- " + taskDisplay(value) + " (" + taskDisplay(citation.name) + ", line " + (i+1) + ", " + id + ")");
    }
    if (!matches) out.recovery.push("Missing labelled value in " + id + ". Check the label and supplied extract.");
  }
  if (truncated) out.recovery.push("Narrow the excerpts for a complete citation list.");
  if (values.size > 1) {
    out.contradictions.push("Supplied sources contain conflicting values for this field.");
    out.recovery.push("Check source dates and authority before choosing between the reported values.");
  }
  return "## " + taskDisplay(field) + "\n\nExact labelled values from supplied excerpts. Source authenticity and independence are unverified.\n\n" +
    (excerpts.join("\n") || "No labelled values found.");
}

async function taskArtifact(out, results, steps, app) {
  const artifact = out.artifact;
  const sections = [], extra = {};
  const citations = steps.filter(s => s.citation);
  if (citations.length) sections.push(taskCompareSources(out, results, citations));
  if (app && !out.contradictions.length && !out.recovery.length) {
    const step = steps.find(s => s.route === "data.schema_infer");
    const schema = results.get(step.id), source = step.arguments.rows;
    const rows = Array.isArray(source) ? source : taskPointer(results.get(source.$ref), source.path);
    const columns = app.tracker ? ["Done", "Task"] : [...new Set(rows.flatMap(row => Object.keys(row)))];
    const template = "__TASK_TEMPLATE__";
    if (!template.includes("__POCKET_MODEL__") || !columns.length || schema.row_count !== rows.length ||
        rows.length && (schema.columns.length !== columns.length || !schema.columns.every(c => columns.includes(c.name)))) {
      out.recovery.push("Verify the app bundle and supply a nonempty table with named columns.");
    } else {
      const model = taskCanonical({...app, rows, columns}).replaceAll("<", "\\u003c");
      artifact.html = template.replace("__POCKET_MODEL__", () => model);
      artifact.html_sha256 = await taskHash(artifact.html);
      sections.push("Save the HTML as index.html and open it offline. Task tracker edits can be saved in this browser after you opt in; Export all JSON keeps a portable copy.");
    }
  }
  for (const {id, route, arguments: args} of steps) {
    if (!results.has(id) || citations.some(s => s.id === id)) continue;
    const r = results.get(id);
    if (route === "text.replace") {
      sections.push(r.text);
    } else if (route === "text.metrics" && out.domains.includes("document")) {
      if (typeof args.text === "string" && (id !== "metrics" || !out.domains.includes("debugging"))) sections.unshift(args.text);
    } else if (route === "math.sha256" && out.domains.includes("document")) {
      // The final digest below covers the whole draft, including mixed-domain findings.
    } else if (route === "text.lines") {
      const diagnostics = r.lines.filter(line => /error|fatal|exception|failed|traceback|panic|denied|timeout/i.test(line));
      sections.push("## Supplied log excerpt\n\n" + (diagnostics.length ? diagnostics : r.lines).slice(-12).map(line => "> " + taskDisplay(line)).join("\n"));
      if (diagnostics.some(t => /ModuleNotFoundError|Cannot find module/i.test(t))) sections.push("Compare the missing import with the active environment and lockfile.");
      if (diagnostics.some(t => /TypeError|ValueError/i.test(t))) sections.push("Compare failing arguments with the function contract.");
      if (diagnostics.some(t => /IndexError/i.test(t))) sections.push("The index is outside the sequence bounds. Check its length before indexing and handle empty inputs. For iteration, use the elements directly or enumerate them.");
      if (diagnostics.some(t => /KeyError/i.test(t))) sections.push("Check available mapping keys and validate required keys before access.");
      if (diagnostics.some(t => /FileNotFoundError/i.test(t))) sections.push("Check the working directory and resolved input path.");
      if (diagnostics.some(t => /ZeroDivisionError/i.test(t))) sections.push("Check for a zero denominator and define how a zero total should be handled.");
    } else if (["crossref.search", "europepmc.search"].includes(route) && !results.has("reconcile")) {
      const items = r.records.slice(0,8).map(record => {
        const title = Array.isArray(record.title) ? record.title[0] : record.title;
        return "- " + taskDisplay(title || "Untitled") + " (" + taskDisplay(record.DOI || record.doi || "No DOI") + ")";
      });
      sections.push("## Unreconciled metadata\n\nCross-check unavailable. Metadata does not establish study conclusions.\n\nSource " +
        taskDisplay(r.source_url) + "\n\n" + items.join("\n"));
    } else if (route === "research.reconcile") {
      const scope = taskReferences(args).length ? "Observed metadata" : "Caller-supplied metadata";
      const works = r.works.slice(0, 10).map(work => {
        const sources = [...new Set(work.observations.map(o => o.source_url))];
        return "- " + taskDisplay(work.observations[0]?.title || "Untitled") + " (" + taskDisplay(work.doi || "unlinked") + ") " + sources.slice(0, 3).map(taskDisplay).join(" ");
      });
      sections.push("## " + scope + "\n\n" + (works.join("\n") || "No matching records were observed.") +
        "\n\nMetadata alone cannot establish a paper's conclusions.");
    } else if (route === "dev.patch_lines") {
      if (!out.contradictions.length && (!steps.some(s => s.route === "dev.patch_verify") || results.get("patch_verify")?.matches))
        extra.patched_lines = r.lines;
      sections.push("## Patch review\n\n" + r.inserted + " inserted, " + r.removed + " removed. No files were written.");
    } else if (route === "dev.patch_verify") {
      sections.push(r.matches ? "The supplied expected lines match the patch." : "The expected lines differ from the patch.");
    } else if (route === "dev.dependency_audit") {
      const issues = r.findings.slice(0, 8).map(x => "- " + taskDisplay(x.dependency) + " " + taskDisplay(x.constraint) + " " + x.status);
      sections.push("## Dependencies\n\n" + r.satisfied + " of " + r.checked + " requirements satisfied.\n" + issues.join("\n"));
    } else if (route === "dev.path_portability_audit") {
      const issues = ["invalid_indices", "case_or_duplicate_groups", "directory_case_conflicts", "file_directory_conflicts"]
        .filter(k => r[k].length).map(k => "- " + k + " " + JSON.stringify(r[k].slice(0, 8)));
      sections.push("## Path portability\n\n" + (issues.join("\n") || "No portability conflicts were observed."));
    } else if (route === "data.aggregate") {
      const groups = r.groups.slice(0, 10).map(x => "- " + taskDisplay(x.key) + " had " + x.count + " rows, total " + x.sum + ", mean " + x.mean + ".");
      sections.push("## Group totals\n\n" + groups.join("\n"));
    } else if (route === "stats.outliers") {
      sections.push("## Outliers\n\nTukey fences flagged " + r.indices.length + " observations. Indices " + r.indices.slice(0, 10).join(", ") + ".");
    } else if (route === "data.csv_render") {
      extra.csv = r.text;
      sections.push("## CSV export\n\nRendered the requested columns.");
    } else if (route === "math.summary") {
      sections.push("## Sample statistics\n\nCount " + r.count + ", mean " + r.mean + ", median " + r.median +
        ", range " + r.minimum + "–" + r.maximum + ", population standard deviation " + r.population_stddev + ".");
    } else if (route === "graph.critical_path") {
      const names = steps.find(s => s.id === id).stages;
      let path = r.path;
      if (names && results.has("toposort")) {
        path = r.path.map(i => taskDisplay(names[i]));
        extra.schedule = Object.fromEntries(names.map((name,i) => [name,{start:r.start[i],finish:r.finish[i]}]));
      }
      sections.push("## Schedule\n\nDuration " + r.duration + ". Critical path " + path.join(" → ") + ". Assumes unlimited parallel capacity.");
    } else if (route === "graph.toposort") {
      sections.push("## Dependency order\n\n" + r.order.map(taskDisplay).join(" → "));
    } else if (route === "data.csv_parse" || route === "data.cast_columns" || route === "data.deduplicate") {
      sections.push("## " + id + "\n\n" + (r.rows || r.items).length + " rows.");
    } else {
      const facts = Object.entries(r).filter(([, v]) => taskScalar(v)).slice(0, 5)
        .map(([k, v]) => taskDisplay(k) + " = " + taskDisplay(v));
      sections.push("## " + id + "\n\n" + (facts.join(", ") || "See the evidence for this step."));
    }
  }
  if (out.findings.length) sections.push("## Findings\n\n" + out.findings.join("\n"));
  if (out.contradictions.length) sections.push("## Unresolved discrepancies\n\n" + out.contradictions.join("\n"));
  if (!sections.length) return;
  const draft = sections.join("\n\n");
  if (taskBytes(draft) > 16384) out.recovery.push("The draft exceeds the inline limit. Narrow the request before rendering.");
  else {
    const sha256 = await taskHash(draft);
    Object.assign(artifact, {state: "DRAFT", draft, sha256});
  }
  for (const [k, v] of Object.entries(extra)) {
    if (taskBytes(v) <= 16384) artifact[k] = v;
    else out.recovery.push("The output exceeds the inline limit. Narrow the input for " + k + ".");
  }
}

function taskArguments(value, results) {
  if (Array.isArray(value)) return value.map(v => taskArguments(v, results));
  if (!taskObject(value)) return value;
  if (Object.hasOwn(value, "$ref")) return taskPointer(results.get(value.$ref), value.path);
  return Object.fromEntries(Object.entries(value).map(([k,v]) => [k, taskArguments(v, results)]));
}

async function taskCollect(out, steps, run, checks, goal, app, adapter, plan) {
  out.workflow_status = run.status;
  out.attempted = run.attempted === true;
  if (run.status === "REFUSED" && !out.attempted) {
    out.permission_gates.push("Worker execution requires operator enablement and an authenticated owner");
    out.status = "REFUSED";
    out.next_action = "Review the Worker execution authorization.";
    return taskBound(out);
  }
  if (steps.length > 1 && (run.workflow_sha256 !== plan.workflow_sha256 ||
      run.input_sha256 !== plan.workflow_sha256 || !Array.isArray(run.steps) ||
      JSON.stringify(run.steps.map(s => s.id)) !== JSON.stringify(plan.levels.flat()) ||
      run.result_sha256 !== await taskHash(taskCanonical(run.steps)))) {
    out.contradictions.push("Workflow identity, receipt order or digest differs from the reviewed plan.");
    out.status = "TASK_PARTIAL";
    out.next_action = "Inspect the dispatch record. Do not retry automatically.";
    out.recovery.push(out.next_action);
    return taskBound(out);
  }
  const results = new Map(), receipts = new Map((run.steps || []).map(s => [s.id, s.receipt]));
  let budget = 12288;
  for (const {id, route, arguments: args} of steps) {
    const raw = receipts.get(id);
    const receipt = {id, route, status: raw?.status || "NO_RECEIPT", attempted: raw?.attempted === true};
    out.attempted ||= receipt.attempted;
    for (const field of ["request_id", "input_sha256", "result_sha256", "evidence_grade"]) {
      if (typeof raw?.[field] === "string") receipt[field] = raw[field];
    }
    const dependencies = out.steps.find(s => s.id === id).depends_on;
    if (raw?.status === "EXECUTED" && dependencies.some(d => !results.has(d))) {
      receipt.result_omitted = "unverified_dependency";
      out.recovery.push(id + " needs verified upstream receipts.");
      out.receipts.push(receipt);
      continue;
    }
    if (raw?.status === "EXECUTED" && raw.attempted === true && Object.hasOwn(raw, "result") && raw.route === route) {
      if (raw.result_sha256 !== await taskHash(taskCanonical(raw.result))) {
        receipt.result_omitted = "digest_mismatch";
        out.contradictions.push(id + " receipt hash mismatch");
        out.recovery.push("Check the source receipt before relying on " + id + ".");
        out.receipts.push(receipt);
        continue;
      }
      const resolved = taskArguments(args, results);
      // The hosted adapter uses the execution engine's pure input validator.
      // External adapters can supply only the existing non-dispatch plan operation.
      const expected = steps.length === 1 ? plan.input_sha256 :
        adapter.normalize ? await taskHash(taskCanonical(adapter.normalize(route, resolved))) :
        (await adapter.planRoute(route, resolved)).input_sha256;
      if (!expected || raw.input_sha256 !== expected) {
        receipt.result_omitted = "input_mismatch";
        out.contradictions.push(id + " receipt belongs to a different input.");
        out.receipts.push(receipt);
        continue;
      }
      receipt.hash_verified = true;
      if (!taskSafe(raw.result, 0, route === "research.query_plan")) {
        receipt.result_omitted = "sensitive_content";
        out.recovery.push("Sensitive or unsupported output withheld for " + id + ".");
        out.receipts.push(receipt);
        continue;
      }
      if (route === "crossref.work" && String(raw.result?.records?.DOI).toLowerCase() !== steps.find(s => s.id === id).arguments.doi.toLowerCase())
        out.contradictions.push("Crossref did not establish the requested DOI identity");
      const size = taskBytes(raw.result);
      if (size <= Math.min(4096, budget)) {
        receipt.result = raw.result;
        budget -= size;
      } else receipt.result_omitted = "size";
      results.set(id, raw.result);
      out.evidence.push({step: id, grade: raw.evidence_grade || "execution_receipt", source: String(raw.result?.source_provider || route).slice(0, 160)});
    } else {
      out.recovery.push(id + " returned " + receipt.status + ". Inspect its inputs and dependencies before any manual retry.");
    }
    out.receipts.push(receipt);
  }
  taskCheckResults(out, results, checks, goal);
  if (out.contradictions.length) out.recovery.push("Resolve the reported discrepancies against the source before accepting the output.");
  if (results.size) await taskArtifact(out, results, steps, app);
  out.recovery.push(...out.host_actions);
  const complete = run.status === "WORKFLOW_EXECUTED" && results.size === steps.length && !out.contradictions.length && !out.recovery.length;
  out.status = complete ? "TASK_EXECUTED" : "TASK_PARTIAL";
  out.next_action = complete ? "Review the output and its supporting receipts." : "Review the recovery steps. No automatic retry was made.";
  return taskBound(out);
}

// Prefer compact receipts over previews when totals exceed the response budget.
function taskBound(out) {
  if (taskBytes(out) <= 32768) return out;
  for (const r of out.receipts) {
    if (Object.hasOwn(r, "result")) {
      delete r.result;
      r.result_omitted = "size";
    }
  }
  for (const key of ["patched_lines", "csv", "schedule", "html", "draft"]) {
    if (taskBytes(out) <= 32768) return out;
    if (!Object.hasOwn(out.artifact, key)) continue;
    delete out.artifact[key];
    if (key === "html") delete out.artifact.html_sha256;
    if (key === "draft") {
      delete out.artifact.sha256;
      out.artifact.state = "GUIDANCE";
    }
    out.status = "TASK_PARTIAL";
    out.recovery.push(key + " omitted due to size");
    out.next_action = "Review the receipts and request a smaller output.";
  }
  if (taskBytes(out) > 32768) {
    out.steps = out.steps.map(({id, route, kind, depends_on}) => ({id, route, kind, depends_on}));
    out.contradictions = out.contradictions.slice(0, 16);
    out.skill_references = [];
  }
  return out;
}

export async function runTask(request, mode, adapter) {
  const out = {
    mode: ["plan", "execute"].includes(mode) ? mode : null, checks: [], attempted: false, domains: [], steps: [], skills: [], skill_references: [],
    missing_inputs: [], permission_gates: [], receipts: [], evidence: [], findings: [], contradictions: [], recovery: [], host_actions: [],
    artifact: {state: "GUIDANCE", format: "markdown", sections: []}
  };
  const finish = (status, next_action) => taskBound({...out, status, next_action});
  let executing = false;
  try {
    if (!["plan", "execute"].includes(mode) || !taskValid(request))
      return finish("REFUSED", "Check the task fields, size, and permissions and remove sensitive information.");
    // Snapshot the validated task before any asynchronous callbacks.
    request = JSON.parse(JSON.stringify(request));
    const {permissions = {}, inputs = {}, skills = []} = request;
    const goal = request.goal.trim();
    const {checks = [], ...args} = inputs;
    if (/^catalog\s*:/i.test(goal)) return finish("REFERENCE_ONLY", "Search this record with pocket_to_infinity.");
    if (/\b(?:private|password|credential|secret|execute (?:arbitrary )?(?:code|script)|transfer funds|paid (?:api|call|service)|place (?:a )?(?:live )?orders?|deploy|publish|push|install|delete|trade|purchase|payment|shell|terminal|send|email|upload|production|merge (?:the |a )?(?:pull request|branch))\b/i.test(goal))
      return finish("OUT_OF_SCOPE", "Use a separately authorized host for that action.");
    if (/\b(?:not|never|avoid|exclude|without|don.t|except|rather than|instead of)\b/i.test(goal)) {
      out.missing_inputs.push("Clarify the exact operation and any exclusions.");
      return finish("TASK_BLOCKED", out.missing_inputs[0]);
    }
    const listed = await adapter.listRoutes();
    const routes = new Map((listed.routes || listed).map(r => [r.id, r]));
    const namespaces = new Set([...routes.keys()].map(r => r.split(".")[0]));
    const mentions = new Set((goal.toLowerCase().match(/\b[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+\b/g) || [])
      .filter(id => namespaces.has(id.split(".")[0]) && !/\.(com|org|net|io|gov|edu)$/.test(id)));
    if (mentions.size > 1) {
      out.missing_inputs.push("Choose one bound route or provide an explicit task.");
      return finish("TASK_BLOCKED", out.missing_inputs[0]);
    }
    const explicit = goal.match(/^route\s*:\s*(.*)$/i) || (mentions.size ? [goal, ...mentions] : null);
    const selection = explicit ? {domains: [], steps: []} : taskRecipes(goal, args, out.missing_inputs);
    const {steps, domains, app} = selection;
    if (app && /\b(?:login|accounts|sync|database|backend|storage|persistent|authentication|android|ios|react|charts?|graph)\b/i.test(goal))
      out.host_actions.push("The offline HTML covers local interactions only. Implement remaining features in a coding host.");
    if (!app && /\b(?:build|generate|implement|create|develop|scaffold|write|make)\b.{0,64}\b(?:app|application|website|service|program|software system|package from scratch)\b/i.test(goal))
      out.host_actions.push("Create the requested software in a connected coding host and verify its behavior.");
    if (/\b(?:run|execute) (?:the |all |my )?(?:unit |integration |regression )?(?:tests?|test suite|build)\b/i.test(goal))
      out.host_actions.push("Run the build or tests in the target environment and inspect the actual exit status.");
    if (/\b(?:pdf|docx|pptx|xlsx)\b/i.test(goal))
      out.host_actions.push("Render the requested file format in a document host and review the exported file.");
    if (steps.some(s => s.route === "research.query_plan") && !/\b(?:plan|queries|strategy)\b/i.test(goal))
      out.host_actions.push("Review terms and authorize a new public query to obtain metadata.");
    // Fall back to the existing curated ranker only for an unambiguous native
    // route. Never convert free text in the goal into network arguments.
    const specialized = !explicit && steps.length === 1 && steps[0].route === "math.summary" && Object.keys(args).length > 1;
    let selected = explicit?.[1].trim().toLowerCase();
    if (!explicit && (!steps.length || specialized) && adapter.recommend) {
      const recommendation = await adapter.recommend(goal, {route_arguments: args, allow_public: true});
      if (recommendation.status === "OUT_OF_SCOPE") return finish("OUT_OF_SCOPE", "Use a separately authorized host.");
      if (recommendation.status === "MATCH_READY") selected = recommendation.selected;
      if (!steps.length && recommendation.status === "NEEDS_INPUT")
        out.missing_inputs.push(...(recommendation.candidates?.[0]?.argument_hints?.missing_required || []));
    }
    if (explicit || selected) {
      if (!routes.has(selected)) return finish("REFERENCE_ONLY", "Choose an exact route from the bound inventory.");
      steps.splice(0, steps.length, {id: selected.split(".").at(-1), route: selected, arguments: args, outputs: ["result"]});
      const family = selected.split(".")[0];
      domains.splice(0, domains.length, ({dev: "software", github: "software", research: "research", crossref: "research",
        europepmc: "research", text: "document", graph: "project"})[family] || "data");
    }
    if (!domains.length) domains.push(...Object.keys(taskDomains).filter(name => taskDomains[name].test(goal)));
    out.domains = domains;
    out.skills = taskSkills(goal, domains, skills, "HOST_DECLARED");
    out.skill_references = taskSkills(goal, domains, adapter.skillInventory || [], "REFERENCE_ONLY");
    if (!steps.length) {
      const prompts = {
        software: "Supply source lines with diff or hunks, installed packages with requirements, paths, or a public repo.",
        debugging: "Supply a log excerpt.", data: "Supply values, paired x and y samples, rows or CSV.",
        document: "Supply text or titled sections with heading and body.", project: "Supply edges and nodes or durations.",
        research: "Supply research results, terms, a query or a DOI."
      };
      out.missing_inputs.push(...domains.map(name => prompts[name]));
      if (!out.missing_inputs.length) out.missing_inputs.push("Select a bound operation or provide a more specific goal.");
    }
    const workflow = [];
    for (const {id, route, arguments: supplied, outputs} of steps) {
      const descriptor = routes.get(route);
      if (!descriptor || !["bundled_or_local", "public_https_read", "direct_public_mcp", "direct_public_rest"].includes(descriptor.execution_binding)) {
        out.permission_gates.push("Unbound route " + route);
        continue;
      }
      const local = descriptor.execution_binding === "bundled_or_local";
      const references = taskReferences(supplied);
      const depends_on = [...new Set(references.map(r => r.$ref))].sort();
      if (!local && depends_on.length) out.permission_gates.push("Derived public input refused for " + route);
      if (local && permissions.allow_local_compute === false) out.permission_gates.push("allow_local_compute");
      if (!local && permissions.allow_public_reads !== true) out.permission_gates.push("allow_public_reads");
      if (permissions.approved_routes && !permissions.approved_routes.includes(route))
        out.permission_gates.push("approved_routes." + route);
      const fields = Object.fromEntries(Object.entries(supplied).map(([k, v]) => [k, taskInputType(v)]));
      out.steps.push({id, route, kind: local ? "local_compute" : "public_read", depends_on, references,
        inputs: fields, outputs: taskOutputs(route, outputs)});
      workflow.push({id, route, arguments: supplied});
    }
    for (const check of checks) {
      for (const step of [check.step, check.other_step]) if (step && !steps.some(s => s.id === step)) out.missing_inputs.push("Unknown check step " + step);
    }
    out.permission_gates = [...new Set(out.permission_gates)];
    out.missing_inputs = [...new Set(out.missing_inputs)];
    if (mode === "execute" && request.execute_authorized !== true) out.permission_gates.push("execute_authorized");
    out.artifact.sections = out.steps.map(s => s.id);
    if (out.missing_inputs.length || out.permission_gates.length)
      return finish("TASK_BLOCKED", "Resolve the missing inputs and permission gates, then review the plan.");
    const publicTask=out.steps.some(s=>s.kind==="public_read");
    const single = workflow.length === 1&&!publicTask;
    if (!single && (!adapter.planWorkflow || mode === "execute" && !adapter.executeWorkflow)) {
      out.permission_gates.push("Workflow support required");
      return finish("TASK_BLOCKED", "Use a host with workflow support.");
    }
    const first = workflow[0];
    const plan = single ? await adapter.planRoute(first.route, first.arguments) : await adapter.planWorkflow(workflow);
    if (plan.status !== (single ? "READY_TO_TEST" : "WORKFLOW_PLANNED") || plan.attempted !== false) {
      out.missing_inputs.push("Correct the route inputs for " + workflow.map(s => s.id).join(", "));
      return finish("TASK_BLOCKED", "Review the bound route schemas and correct the inputs.");
    }
    if (!single) Object.assign(out, {
      levels: plan.levels, validation: plan.reference_preflight, workflow_sha256: plan.workflow_sha256
    });
    if(mode==="execute"&&publicTask){
      if(!Array.isArray(permissions.approved_routes)||workflow.some(s=>!permissions.approved_routes.includes(s.route)))out.permission_gates.push("explicit_approved_routes");
      if(typeof plan.workflow_sha256!=="string"||request.reviewed_workflow_sha256!==plan.workflow_sha256)out.permission_gates.push("reviewed_workflow_sha256");
      if(out.permission_gates.length)return finish("TASK_BLOCKED","Review the exact same-runtime workflow hash and every selected route before authorizing public reads.");
    }
    if (mode === "plan") return finish("TASK_PLANNED", "Review the steps and provide explicit authorization to execute.");
    executing = true;
    const run = single ? await adapter.executeRoute(first.route, first.arguments) : await adapter.executeWorkflow(workflow);
    if (!single) return await taskCollect(out, steps, run, checks, goal, app, adapter, plan);
    return await taskCollect(out, steps, {
      status: run.status === "EXECUTED" ? "WORKFLOW_EXECUTED" : run.status,
      attempted: run.attempted, steps: [{id: first.id, receipt: run}]
    }, checks, goal, app, adapter, plan);
  } catch {
    if (!executing) return finish("REFUSED", "Review the request and route inventory before planning.");
    out.attempted = true;
    out.recovery.push("Execution returned incomplete evidence. Check existing receipts before any manual retry.");
    return finish("TASK_PARTIAL", "Verify the outcome. No automatic retry was made.");
  }
}
