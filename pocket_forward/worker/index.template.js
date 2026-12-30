const REGISTRY_GZIP_BASE64 = "__REGISTRY_GZIP_BASE64__";
const SERVER_INFO = { name: "pocket-to-infinity", version: "0.22.0" };

let registryPromise;
const GROUP_CACHE = new WeakMap();
// Registry rows are immutable within an isolate. Cache only normalized row text,
// never a caller's query or response. Charge UTF-16 upper-bound bytes plus a
// conservative per-entry allowance, and stop caching at the fixed budget.
const SEARCH_TEXT_CACHE = new WeakMap();
const SEARCH_TEXT_BUDGET = 12 * 1024 * 1024;
// Exact catalog lookups use an immutable bounded index of source row references.
// Never cache user queries/results; preserve group order and exact-vs-substring fallback.
const EXACT_RECORD_CACHE = new WeakMap();
function exactRecords(data,groups,kind,q,selected){
  if(!EXACT_RECORD_CACHE.has(data)){
    let map=new Map(),size=0,rows=0,enabled=true;
    outer: for(const [group,items] of Object.entries(groups))for(const row of items){
      if(++rows>12000){enabled=false;break outer;}
      const name=String(row.name||row.repository||row.id||"").toLowerCase(),id=String(row.id||"").toLowerCase();
      for(const key of new Set([name,id])){
        if(!key)continue;
        size+=2*key.length+160;
        if(size>4*1024*1024){enabled=false;break outer;}
        let bucket=map.get(key);if(!bucket){bucket=[];map.set(key,bucket);}
        bucket.push([group,row]);
      }
    }
    EXACT_RECORD_CACHE.set(data,enabled?map:null);
  }
  const map=EXACT_RECORD_CACHE.get(data);
  if(!map)return selected.filter(row=>String(row.name||row.repository||row.id||"").toLowerCase()===q||String(row.id||"").toLowerCase()===q);
  return (map.get(q)||[]).filter(([group])=>kind==="any"||group===kind).map(([,row])=>row);
}
function normalizedRecord(data,row) {
  let cache=SEARCH_TEXT_CACHE.get(data);
  if(!cache){cache={rows:new WeakMap(),bytes:0};SEARCH_TEXT_CACHE.set(data,cache);}
  const found=cache.rows.get(row);
  if(found!==undefined)return found;
  const value=JSON.stringify(row).toLowerCase();
  const size=2*value.length+96;
  if(cache.bytes+size<=SEARCH_TEXT_BUDGET){cache.rows.set(row,value);cache.bytes+=size;}
  return value;
}

function decodeBase64(value) {
  const raw = atob(value);
  const bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i += 1) bytes[i] = raw.charCodeAt(i);
  return bytes;
}

async function loadRegistry() {
  if (!registryPromise) {
    registryPromise = (async () => {
      const input = new Blob([decodeBase64(REGISTRY_GZIP_BASE64)]).stream();
      const decompressed = input.pipeThrough(new DecompressionStream("gzip"));
      return JSON.parse(await new Response(decompressed).text());
    })();
  }
  return registryPromise;
}

function makeGroups(data) {
  const cached = GROUP_CACHE.get(data);
  if (cached) return cached;
  const actions = (data.actions || []).map((row) => ({ ...row, kind: "tool" }));
  const skills = [
    ...(data.skills?.current || []).map((row) => ({ ...row, kind: "skill", status: "current snapshot" })),
    ...(data.skills?.archived || []).map((row) => ({ ...row, kind: "skill", status: "archived snapshot" })),
    ...(data.skills?.owned || []).map((row) => ({ ...row, name: row.skill || row.name, kind: "skill", status: "owned plugin metadata" })),
    ...(data.skills?.bundled || []).map((row) => ({ ...row, kind: "bundled_skill", status: "bundled and readable" })),
  ];
  const readmes = new Map((data.repository_readmes || []).map((row) => [String(row.repo || "").toLowerCase(), row]));
  const repositories = (data.repositories?.repositories || []).map((row) => ({
    ...row,
    kind: "repository",
    readme_summary: readmes.get(String(row.repository || "").toLowerCase()) || {},
  }));
  const plugins = (data.plugins?.manifests || []).map((row) => ({ ...row, kind: "plugin_manifest" }));
  const mcp = (data.mcp_servers || []).map((row) => ({ ...row, kind: "mcp_server_reference" }));
  const gh = (data.public_ecosystem?.github || []).map((row) => ({ ...row, kind: "ecosystem_repository" }));
  const hf = data.public_ecosystem?.hugging_face || {};
  const groups = {
    tool: actions,
    skill: skills,
    repository: repositories,
    plugin: plugins,
    mcp,
    ecosystem: gh,
    model: (hf.models || []).map((row) => ({ ...row, kind: "huggingface_model" })),
    space: (hf.spaces || []).map((row) => ({ ...row, kind: "huggingface_space" })),
    dataset: (hf.datasets || []).map((row) => ({ ...row, kind: "huggingface_dataset" })),
    workflow: (data.workflows?.workflows || []).map((row) => ({ ...row, kind: "workflow" })),
    adapter: (data.adapters?.adapters || []).map((row) => ({ ...row, kind: "adapter" })),
    recipe: data.recipes || [],
    frontier: (data.frontier_capabilities?.capabilities || []).map((row) => ({ ...row, kind: "frontier_capability" })),
    plugin_lead: (data.plugin_directory_leads?.entries || []).map((row) => ({ ...row, kind: "plugin_directory_lead" })),
  };
  GROUP_CACHE.set(data, groups);
  return groups;
}

function compact(value, maxChars) {
  const copy = { ...value };
  for (const key of ["description", "overview", "content"]) {
    if (typeof copy[key] === "string" && copy[key].length > maxChars) {
      copy[key] = `${copy[key].slice(0, maxChars)}… [truncated; use operation=get for the full local record]`;
    }
  }
  return copy;
}

function normalizeKind(raw) {
  const aliases = {
    actions: "tool", tools: "tool", skills: "skill", repositories: "repository",
    plugins: "plugin", servers: "mcp", mcp_servers: "mcp", all: "any",
  };
  const value = String(raw || "any").toLowerCase();
  return aliases[value] || value;
}

function overview(data, groups) {
  return {
    name: data.name,
    version: data.version,
    captured_at: data.captured_at,
    counts: Object.fromEntries(Object.entries(groups).map(([key, rows]) => [key, rows.length])),
    access_note: "The registry searches packaged catalog and bundled skills. The separate pocket_execution MCP tool has bounded public-read/local-compute routes; original provider actions still require reviewed host bindings.",
    endpoint: "/mcp",
    tool_name: "pocket_to_infinity",
  };
}

function toolResult(args, data) {
  const op = String(args.operation || "overview").toLowerCase();
  const groups = makeGroups(data);
  if (op === "overview") return overview(data, groups);
  if (op === "guide") {
    const key = String(args.query || "start").toLowerCase().trim();
    const alias = { account: "account-access", login: "account-access", connect: "account-access", access: "account-access", "nvidia noca": "noca" };
    const guideKey = alias[key] || key;
    const guide = data.guides?.[guideKey];
    return guide || { error: `Guide ${guideKey} not found.`, available_guides: Object.keys(data.guides || {}) };
  }
  if (!["search", "get", "list"].includes(op)) throw new Error("operation must be overview, search, get, list, or guide");
  const kind = normalizeKind(args.kind);
  if (kind !== "any" && !Object.hasOwn(groups,kind)) throw new Error(`Unknown kind ${kind}; use tool, skill, repository, plugin, mcp, ecosystem, model, space, dataset, workflow, adapter, frontier, or any.`);
  const selected = kind === "any" ? Object.values(groups).flat() : groups[kind];
  const offset = Math.max(0, Math.min(50000, Number.parseInt(args.offset,10)||0));
  const limit = Math.max(1, Math.min(Number.parseInt(args.limit ?? 20, 10) || 20, 100));
  const query = String(args.query || "").trim();
  if (op === "list" && !query) return { kind, count: selected.length, results: selected.slice(offset, offset+limit).map((row) => compact(row, 1600)) };
  if (!query) throw new Error(`${op} requires a non-empty query unless operation=list`);
  if (op === "get") {
    const q = query.toLowerCase();
    const exact = exactRecords(data,groups,kind,q,selected);
    const matches = exact.length ? exact : selected.filter((row) => normalizedRecord(data,row).includes(q));
    return { query, kind, count: matches.length, results: matches.slice(offset, offset+limit).map((row) => compact(row, 100000)) };
  }
  const terms = (query.toLowerCase().match(/[\p{L}\p{N}_.-]+/gu) || []).filter(term=>term.length>1);
  // A one-character/punctuation-only query intentionally matched all rows in v14.
  const matches = !terms.length ? selected : selected.filter((row) => {
    const text = normalizedRecord(data,row);
    return terms.every((term) => text.includes(term));
  });
  return { query, kind, count: matches.length, results: matches.slice(offset, offset+limit).map((row) => compact(row, 1600)) };
}

const TOOL = {
  name: "pocket_to_infinity",
  description: "Universal Pocket to Infinity entry point. Search bundled skills, 3,484 tool actions, curated capability systems, 82 GitHub projects, 16 Hugging Face models, 654 plugin-directory discovery leads, workflow mappings and adapters. The tool returns source-backed routes and does not execute third-party providers.",
  inputSchema: {
    type: "object",
    properties: {
      operation: { type: "string", enum: ["overview", "search", "get", "list", "guide"], default: "overview" },
      query: { type: "string", description: "Search terms, exact capability name or guide key." },
      kind: { type: "string", enum: ["any", "tool", "skill", "repository", "plugin", "mcp", "ecosystem", "model", "space", "dataset", "workflow", "adapter", "frontier", "recipe", "plugin_lead", "actions", "repositories", "plugins", "servers"], default: "any" },
      offset: { type:"integer", minimum:0, maximum:50000 },
      limit: { type: "integer", minimum: 1, maximum: 100, default: 20 },
    },
    additionalProperties: false,
  },
};

__EXECUTION_MODULE__

const TASK_TOOL = __TASK_CONTRACT__;
function taskAdapter(data, request, env) {
  const call = arguments_ => execTool(arguments_, data, request, env);
  return {
    listRoutes: () => call({operation:"list"}),
    normalize: (route,args) => execValidate(route,args),
    planRoute: (route,args) => call({operation:"plan",route,arguments:args}),
    executeRoute: (route,args) => call({operation:"execute",route,arguments:args}),
    planWorkflow: steps => call({operation:"workflow_plan",steps}),
    executeWorkflow: steps => call({operation:"workflow_execute",steps}),
    recommend: (query,options) => call({operation:"recommend",query,arguments:options}),
    skillInventory: makeGroups(data).skill
  };
}

function rpcError(id, code, message) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}

async function dispatch(message, data, request, env) {
  const method = message?.method;
  const id = message?.id;
  const params = message?.params && typeof message.params === "object" ? message.params : {};
  if (!Object.hasOwn(message,"id") || typeof method === "string" && method.startsWith("notifications/")) return null;
  if (method === "server/discover") {
    return { jsonrpc: "2.0", id, result: { supportedVersions: ["2026-07-28"], capabilities: { tools: {} }, serverInfo: SERVER_INFO } };
  }
  if (method === "initialize") {
    return { jsonrpc: "2.0", id, result: { protocolVersion: "2026-07-28", capabilities: { tools: {} }, serverInfo: SERVER_INFO } };
  }
  if (method === "ping") return { jsonrpc: "2.0", id, result: {} };
  if (method === "tools/list") return { jsonrpc: "2.0", id, result: { tools: [TOOL, EXEC_TOOL, TASK_TOOL] } };
  if (method === "tools/call") {
    if (params.name === TASK_TOOL.name) {
      const a=params.arguments;
      if (!a || typeof a !== "object" || Array.isArray(a) || Object.keys(a).some(k=>!["request","mode"].includes(k)))
        return rpcError(id,-32602,"Invalid Pocket task arguments.");
      const r=await runTask(a.request,a.mode ?? "plan",taskAdapter(data,request,env));
      return {jsonrpc:"2.0",id,result:{content:[{type:"text",text:JSON.stringify(r)}],isError:["REFUSED","TASK_BLOCKED","OUT_OF_SCOPE"].includes(r.status)}};
    }
    if (params.name === EXEC_TOOL.name) {
      const r = await execTool(params.arguments, data, request, env);
      return {jsonrpc:"2.0", id, result:{content:[{type:"text",text:JSON.stringify(r)}],isError:(["REFUSED","UNBOUND","PROVIDER_FAILED","WORKFLOW_PARTIAL"].includes(r.status)||r.output_status==="OUTPUTS_UNAVAILABLE")}};
    }
    if (params.name !== TOOL.name) return rpcError(id, -32602, "Unknown Pocket to Infinity tool name.");
    try {
      const result = toolResult(params.arguments && typeof params.arguments === "object" ? params.arguments : {}, data);
      return { jsonrpc: "2.0", id, result: { content: [{ type: "text", text: JSON.stringify(result) }], isError: Boolean(result?.error) } };
    } catch (error) {
      return { jsonrpc: "2.0", id, result: { content: [{ type: "text", text: "Invalid lookup request" }], isError: true } };
    }
  }
  return rpcError(id, -32601, "Method not found");
}

__GALAXY_SITE__
const classic = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Pocket to Infinity: a public, name-first AI capability mesh for tools, workflows, science, security, software and creative work.">
<title>Pocket to Infinity</title>
<style>
:root{color-scheme:dark;--bg:#050713;--panel:#10182b;--line:#273454;--ink:#f4f7ff;--muted:#9aacca;--cyan:#84eff2;--violet:#b4a4ff;--pink:#efa5ff;--green:#a7f0c7;font:16px/1.5 ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;min-height:100vh;background:var(--bg);color:var(--ink);overflow-x:hidden;isolation:isolate}a{color:var(--cyan)}button,input,select{font:inherit}button{cursor:pointer}#multiverse{position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;opacity:.72}.ambient{position:fixed;inset:0;z-index:-1;pointer-events:none;background:radial-gradient(ellipse at 72% 18%,#5a43b525,transparent 42%),radial-gradient(ellipse at 12% 58%,#147ca421,transparent 40%),linear-gradient(180deg,#060815e8,#070a16f2 62%,#080b17)}header{max-width:1220px;margin:0 auto;padding:24px 26px 8px;display:flex;align-items:center;justify-content:space-between;gap:16px;position:relative;z-index:2}.brand{display:flex;align-items:center;gap:13px}.brand-mark{width:48px;height:48px;border-radius:15px;position:relative;background:linear-gradient(145deg,#7df1f0 0%,#7776ff 51%,#dc91ff 100%);box-shadow:0 0 28px #7c8aff55,inset 0 1px 1px #ffffffa0}.brand-mark:before,.brand-mark:after{content:"";position:absolute;border:1.5px solid #07111d;border-radius:50%;width:27px;height:13px;left:10px;top:16px;transform:rotate(32deg)}.brand-mark:after{transform:rotate(-32deg)}.brand h1{font-size:1.34rem;margin:0;letter-spacing:.02em}.brand p{margin:0;color:var(--muted);font-size:.86rem}.status-pill{border:1px solid #6ad9e477;border-radius:999px;padding:7px 13px;color:var(--cyan);font-size:.82rem;white-space:nowrap;background:#0a1224c9;box-shadow:0 0 20px #68d9e41c}main{max-width:1220px;margin:0 auto;padding:24px 26px;position:relative;z-index:1}.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(310px,470px);gap:28px;align-items:center;padding:22px 0 18px}.hero-copy{padding:16px 0}.eyebrow{display:flex;align-items:center;gap:9px;color:var(--cyan);text-transform:uppercase;letter-spacing:.16em;font-size:.75rem;font-weight:760}.eyebrow i{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 14px var(--green);display:inline-block}.hero h2{font-size:clamp(2.65rem,6.7vw,5.35rem);line-height:.97;max-width:780px;margin:16px 0 20px;letter-spacing:-.058em}.hero h2 span{background:linear-gradient(108deg,#fff 0%,#9cebf0 38%,#b6a7ff 76%,#eda2f3 100%);color:transparent;background-clip:text}.hero-copy>p{max-width:680px;color:#b2c0d9;font-size:1.12rem;margin:0}.hero-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:24px}.action-link,.copy-button{display:inline-flex;align-items:center;gap:9px;text-decoration:none;border:1px solid #7be5e566;border-radius:12px;padding:10px 15px;color:#dcfaff;background:linear-gradient(140deg,#13273ad9,#16132edb);font-size:.92rem;font-weight:650}.copy-button{background:#10172a;color:#d4def0;border-color:#2e3b59}.action-link:hover,.copy-button:hover{border-color:var(--cyan);box-shadow:0 0 24px #60dce52d}.portal{width:min(100%,455px);aspect-ratio:1;justify-self:center;position:relative;isolation:isolate;filter:drop-shadow(0 25px 70px #4e4bff26)}.portal-aura{position:absolute;inset:10%;border-radius:50%;background:radial-gradient(circle,#75e5f02c 0,#845bff1e 35%,transparent 70%);filter:blur(10px)}.portal-ring{position:absolute;inset:5%;border:1px solid #9bc8ff40;border-radius:50%;box-shadow:inset 0 0 48px #7b8bff12,0 0 44px #6bd5ff10;transform:rotate(-22deg) scaleY(.72);animation:ringOrbit 32s linear infinite}.portal-ring:before,.portal-ring:after{content:"";position:absolute;border-radius:50%;inset:8%;border:1px dashed #9bf4f04e;transform:rotate(70deg) scaleY(.76)}.portal-ring:after{inset:19%;border-style:solid;border-color:#caa2ff4b;transform:rotate(-48deg) scaleY(.6)}.portal-ring.r2{inset:15%;transform:rotate(57deg) scaleY(.48);animation:ringOrbitReverse 23s linear infinite}.portal-ring.r3{inset:0;border-color:#a69fff3d;transform:rotate(20deg) scaleY(.34);animation:ringOrbit 40s linear infinite}.portal-svg{position:absolute;inset:6%;width:88%;height:88%;overflow:visible}.portal-core{animation:coreBreathe 5.5s ease-in-out infinite;transform-origin:50% 50%}.cap-node{position:absolute;display:flex;align-items:center;gap:7px;color:#dce7fb;font-size:.7rem;letter-spacing:.09em;text-transform:uppercase;border:1px solid #9ebcff42;padding:5px 9px;border-radius:999px;background:#091224d9;backdrop-filter:blur(12px);box-shadow:0 6px 18px #0005}.cap-node:before{content:"";width:6px;height:6px;border-radius:50%;background:var(--node-color,#81eff2);box-shadow:0 0 10px var(--node-color,#81eff2)}.cap-node.n1{top:8%;left:2%;--node-color:#84eff2;animation:nodeFloat 6s ease-in-out infinite}.cap-node.n2{top:22%;right:-1%;--node-color:#c19aff;animation:nodeFloat 7s ease-in-out -2s infinite}.cap-node.n3{bottom:23%;right:2%;--node-color:#ffaeed;animation:nodeFloat 8s ease-in-out -3s infinite}.cap-node.n4{bottom:7%;left:14%;--node-color:#a5f0c0;animation:nodeFloat 6.5s ease-in-out -1s infinite}.domain-rail{display:flex;flex-wrap:wrap;gap:8px;margin-top:24px}.domain-chip{border:1px solid #334261;border-radius:999px;padding:5px 10px;font-size:.77rem;color:#c1cde2;background:#0a1021b5}.stats{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin:18px 0 30px}.stat,.search-panel,.card{background:linear-gradient(145deg,#111a2eeb,#0b1222eb);border:1px solid var(--line);border-radius:17px;box-shadow:0 12px 34px #0002}.stat{padding:15px 17px}.stat b{display:block;font-size:1.48rem;color:var(--cyan);letter-spacing:-.03em}.stat span{color:var(--muted);font-size:.83rem}.search-panel{padding:16px;display:grid;grid-template-columns:minmax(0,1fr) 220px auto;gap:10px}.search-panel input,.search-panel select{background:#070d1a;border:1px solid #344361;border-radius:11px;color:var(--ink);min-height:48px;padding:0 14px}.search-panel input:focus,.search-panel select:focus{outline:2px solid #77e2f1;outline-offset:2px}.search-panel button{border:0;border-radius:11px;padding:0 20px;color:#08111d;background:linear-gradient(120deg,#78e5ed,#a7a0ff);font-weight:760;min-height:48px}.search-panel button:hover{filter:brightness(1.07)}.toolbar{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:16px 0;color:var(--muted);font-size:.9rem}.endpoint{background:#080e1b;border:1px solid var(--line);padding:7px 10px;border-radius:10px;color:#c9d8ef;font-family:ui-monospace,monospace;font-size:.78rem;overflow-wrap:anywhere}.results{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.card{padding:17px;transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease}.card:hover{transform:translateY(-3px);border-color:#7f91d9;box-shadow:0 16px 36px #0004}.card h3{margin:0 0 6px;font-size:1.02rem}.card p{margin:8px 0;color:#c3cee1;white-space:pre-wrap;overflow-wrap:anywhere}.meta{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}.tag{border:1px solid #35435f;background:#0a1120;color:#c5d5ee;border-radius:999px;padding:2px 9px;font-size:.75rem}.empty{grid-column:1/-1;color:var(--muted);padding:32px;text-align:center;border:1px dashed var(--line);border-radius:16px;background:#0b112099}.foot{margin-top:34px;color:var(--muted);font-size:.86rem;border-top:1px solid var(--line);padding:20px 0 36px}.foot strong{color:var(--ink)}.error{color:#ffb5b5}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}@keyframes ringOrbit{to{transform:rotate(338deg) scaleY(.72)}}@keyframes ringOrbitReverse{to{transform:rotate(-303deg) scaleY(.48)}}@keyframes coreBreathe{0%,100%{filter:drop-shadow(0 0 8px #a4edff77);transform:scale(.97)}50%{filter:drop-shadow(0 0 28px #b196ffb0);transform:scale(1.03)}}@keyframes nodeFloat{0%,100%{translate:0 0}50%{translate:0 -7px}}@media(max-width:850px){.hero{grid-template-columns:1fr;gap:4px}.hero-copy{padding-bottom:0}.portal{width:min(80vw,390px)}.hero h2{font-size:clamp(2.55rem,10vw,4.8rem)}}@media(max-width:760px){header{align-items:flex-start;flex-direction:column}.status-pill{align-self:flex-start}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.search-panel{grid-template-columns:1fr}.search-panel button{min-height:46px}.results{grid-template-columns:1fr}.toolbar{align-items:flex-start;flex-direction:column}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.portal-ring,.portal-core,.cap-node,.card{animation:none!important;transition:none!important}}
</style></head><body><canvas id="multiverse" aria-hidden="true"></canvas><div class="ambient" aria-hidden="true"></div><header><div class="brand"><div class="brand-mark" aria-hidden="true"></div><div><h1>Pocket to Infinity</h1><p>A dimensional doorway into higher-capability AI</p></div></div><div class="status-pill" id="status">Opening the capability mesh…</div></header>
<main><section class="hero"><div class="hero-copy"><div class="eyebrow"><i></i> HIGH-SIGNAL CAPABILITY MESH</div><h2>More ways through <span>the impossible.</span></h2><p>One name-first doorway to the tools, workflows, scientific systems, creative engines, secure runtimes, models, and methods that help AI tackle work beyond a single subscription.</p><div class="hero-actions"><a class="action-link" href="/openapi.json">Explore the AI API <span aria-hidden="true">↗</span></a><button class="copy-button" id="copy-endpoint" type="button">Copy MCP address</button></div><div class="domain-rail" aria-label="Capability domains"><span class="domain-chip">Math + science</span><span class="domain-chip">Security</span><span class="domain-chip">Intelligence</span><span class="domain-chip">Code</span><span class="domain-chip">Media</span><span class="domain-chip">Agents</span><span class="domain-chip">Open models</span></div></div><div class="portal" aria-hidden="true"><div class="portal-aura"></div><div class="portal-ring"></div><div class="portal-ring r2"></div><div class="portal-ring r3"></div><svg class="portal-svg" viewBox="0 0 520 520" fill="none"><defs><radialGradient id="core-glow"><stop stop-color="#c8f9ff" stop-opacity=".85"/><stop offset=".32" stop-color="#9b93ff" stop-opacity=".35"/><stop offset="1" stop-color="#8d6fff" stop-opacity="0"/></radialGradient><linearGradient id="edge" x1="84" y1="100" x2="420" y2="430" gradientUnits="userSpaceOnUse"><stop stop-color="#9af6f2"/><stop offset=".48" stop-color="#8c91ff"/><stop offset="1" stop-color="#efb0ff"/></linearGradient></defs><circle cx="260" cy="260" r="190" fill="url(#core-glow)"/><g class="portal-core"><path d="M260 123 369 185v150L260 397 151 335V185l109-62Z" fill="#111a2eaa" stroke="url(#edge)" stroke-width="2"/><path d="m260 123 0 126 109-64M260 249 151 185M260 249v148M151 185v150l109-86 109 86V185" stroke="url(#edge)" stroke-opacity=".7" stroke-width="1.5"/><path d="M199 260c0-18 15-33 33-33 13 0 23 7 28 17 5-10 15-17 28-17 18 0 33 15 33 33s-15 33-33 33c-13 0-23-7-28-17-5 10-15 17-28 17-18 0-33-15-33-33Z" stroke="#f4fbff" stroke-width="3" stroke-linecap="round"/><circle cx="260" cy="260" r="117" stroke="#9ef1f0" stroke-opacity=".32" stroke-dasharray="2 12"/></g><circle cx="260" cy="70" r="4" fill="#a1f7f4"/><circle cx="438" cy="355" r="4" fill="#d5a3ff"/><circle cx="102" cy="365" r="3.5" fill="#9df1c3"/></svg><span class="cap-node n1">Reason</span><span class="cap-node n2">Create</span><span class="cap-node n3">Prove</span><span class="cap-node n4">Execute</span></div></section>
<section class="stats" id="stats" aria-label="Capability counts"></section>
<section class="search-panel" aria-label="Search capabilities"><label class="sr-only" for="query">Search query</label><input id="query" autocomplete="off" placeholder="Try: theorem proving, video editing, Serena, NOCA…"><label class="sr-only" for="kind">Capability group</label><select id="kind"><option value="any">All capability groups</option><option value="frontier">Featured systems</option><option value="plugin_lead">Plugin directory leads</option><option value="adapter">Adapters and launch routes</option><option value="workflow">Workflows</option><option value="ecosystem">GitHub projects</option><option value="model">Hugging Face models</option><option value="tool">Host actions</option><option value="skill">Skills</option><option value="mcp">MCP references</option><option value="repository">Pocket repositories</option></select><button id="search" type="button">Search the box</button></section>
<div class="toolbar"><span id="result-count">Exploring the high-signal frontier.</span><div class="endpoint" id="endpoint"></div></div><section class="results" id="results" aria-live="polite"></section>
<footer class="foot"><strong>Call it by name:</strong> <code>pocket_to_infinity</code> in ChatGPT/Codex; use the public HTTP API for other AI models with HTTP tools. The registry returns real access routes and source evidence; it does not pretend third-party providers are already running. <br><br>Public source records carry licenses and prerequisites. Model weights and provider account credentials are never bundled.</footer></main>
<script>
const stats=document.querySelector('#stats'),results=document.querySelector('#results'),query=document.querySelector('#query'),kind=document.querySelector('#kind'),status=document.querySelector('#status'),count=document.querySelector('#result-count');
const endpoint=location.origin+'/mcp';document.querySelector('#endpoint').textContent=endpoint;
document.querySelector('#copy-endpoint').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(endpoint);document.querySelector('#copy-endpoint').textContent='Copied';setTimeout(()=>document.querySelector('#copy-endpoint').textContent='Copy MCP address',1800)}catch{document.querySelector('#copy-endpoint').textContent='Open the AI API above'}});
async function overview(){try{const r=await fetch('/api/overview');if(!r.ok)throw new Error('HTTP '+r.status);const d=await r.json();status.textContent='PORTAL OPEN · '+d.version;const labels=[['tool','host actions'],['skill','skill records'],['plugin_lead','plugin leads'],['frontier','featured systems'],['model','open model cards']];stats.innerHTML='';for(const [key,label] of labels){const card=document.createElement('div');card.className='stat';const b=document.createElement('b');b.textContent=Number(d.counts[key]||0).toLocaleString();const s=document.createElement('span');s.textContent=label;card.append(b,s);stats.append(card)}await searchNow('frontier','')}catch(e){status.textContent='Registry unavailable';status.classList.add('error');count.textContent=String(e)}}
function safeLink(url){try{const u=new URL(url);return u.protocol==='https:'?u.href:null}catch{return null}}
function cardFor(row){const el=document.createElement('article');el.className='card';const h=document.createElement('h3');h.textContent=row.name||row.repository||row.id||'Capability';el.append(h);const tags=document.createElement('div');tags.className='meta';for(const value of [row.kind,row.license||row.license_spdx,row.version||row.release||row.default_branch,row.status]){if(value){const t=document.createElement('span');t.className='tag';t.textContent=String(value);tags.append(t)}}el.append(tags);const desc=row.description||row.capability||row.access_route||row.overview;if(desc){const p=document.createElement('p');p.textContent=String(desc);el.append(p)}const route=row.access_route||row.command||row.url;if(route){const p=document.createElement('p');p.textContent=String(route);el.append(p)}const url=safeLink(row.url||row.source_url);if(url){const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Open upstream source';el.append(a)}return el}
async function searchNow(group,q){results.innerHTML='';try{const url=new URL('/api/search',location.origin);url.searchParams.set('kind',group||'any');url.searchParams.set('q',q||'');url.searchParams.set('limit','20');const r=await fetch(url);const d=await r.json();if(!r.ok)throw new Error(d.error||r.status);count.textContent=Number(d.count||0).toLocaleString()+' matches · showing '+(d.results||[]).length;for(const row of d.results||[])results.append(cardFor(row));if(!(d.results||[]).length){const empty=document.createElement('div');empty.className='empty';empty.textContent='No match. Try a different capability name or source group.';results.append(empty)}}catch(e){count.textContent='Search failed';const empty=document.createElement('div');empty.className='empty error';empty.textContent=String(e);results.append(empty)}}
document.querySelector('#search').addEventListener('click',()=>searchNow(kind.value,query.value));query.addEventListener('keydown',e=>{if(e.key==='Enter')searchNow(kind.value,query.value)});kind.addEventListener('change',()=>{if(query.value)searchNow(kind.value,query.value)});
const canvas=document.querySelector('#multiverse'),ctx=canvas?.getContext('2d'),reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;let stars=[],width=0,height=0,scale=1;
function resizeField(){if(!canvas||!ctx)return;scale=Math.min(window.devicePixelRatio||1,2);width=window.innerWidth;height=window.innerHeight;canvas.width=Math.floor(width*scale);canvas.height=Math.floor(height*scale);ctx.setTransform(scale,0,0,scale,0,0);stars=Array.from({length:Math.min(180,Math.floor(width*height/8500))},()=>({x:Math.random()*width,y:Math.random()*height,r:.45+Math.random()*1.3,v:.08+Math.random()*.3,t:Math.random()*6.28,h:Math.random()>.6?190:255}))}
function paintField(time){if(!ctx)return;ctx.clearRect(0,0,width,height);const glow=ctx.createRadialGradient(width*.72,height*.35,0,width*.72,height*.35,Math.max(width,height)*.52);glow.addColorStop(0,'rgba(113,102,255,.13)');glow.addColorStop(.45,'rgba(58,111,180,.06)');glow.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=glow;ctx.fillRect(0,0,width,height);for(let i=0;i<stars.length;i++){const p=stars[i];p.y+=reduced?0:p.v;p.x+=reduced?0:Math.sin(time*.0002+p.t)*.06;if(p.y>height+2)p.y=-2;if(p.x>width+2)p.x=-2;const alpha=.25+.45*(.5+.5*Math.sin(time*.001+p.t));ctx.fillStyle='hsla('+p.h+',95%,82%,'+alpha+')';ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fill();if(i%4===0){for(let j=i+1;j<Math.min(i+5,stars.length);j++){const q=stars[j],dx=p.x-q.x,dy=p.y-q.y,dist=Math.hypot(dx,dy);if(dist<76){ctx.strokeStyle='rgba(126,176,255,'+((1-dist/76)*.11)+')';ctx.lineWidth=.7;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.stroke()}}}}if(!reduced)requestAnimationFrame(paintField)}
if(ctx){resizeField();requestAnimationFrame(paintField);window.addEventListener('resize',resizeField,{passive:true})}overview();
</script></body></html>`;

function corsHeaders() {
  return {
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, POST, OPTIONS",
    "access-control-allow-headers": "content-type, accept, mcp-protocol-version",
    "access-control-max-age": "86400",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
  };
}

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { ...corsHeaders(), "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=60" } });
}

function privateJsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {status,headers:{...corsHeaders(),"content-type":"application/json; charset=utf-8","cache-control":"private, no-store","pragma":"no-cache"}});
}

// Parse only valid, uniquely keyed JSON. JSON.parse alone silently accepts
// duplicate members and converts overflowing numeric literals to Infinity.
function strictIngressJSON(text, maxNodes=32768) {
  const value = JSON.parse(text);
  const token = /"(?:[^"\\]|\\[\s\S])*"|[{}\[\]:,]|[^\s{}\[\]:,"]+/g;
  const stack = [];
  let previous = "";
  let match;
  while ((match = token.exec(text))) {
    const part = match[0];
    if (part === "{" || part === "[") {
      stack.push(part === "{" ? new Set() : null);
      if (stack.length > 64) throw new Error("JSON structure exceeds bound");
    } else if (part === "}" || part === "]") {
      stack.pop();
    } else if (part === ":") {
      const keys = stack.at(-1), key = JSON.parse(previous);
      if (keys.has(key)) throw new Error("Duplicate JSON member");
      keys.add(key);
    }
    previous = part;
  }
  const pending = [[value,0]];
  let nodes = 0;
  while (pending.length) {
    const [v,depth] = pending.pop();
    if (++nodes > maxNodes || depth > 64) throw new Error("JSON structure exceeds bound");
    if (typeof v === "number" && !Number.isFinite(v)) throw new Error("Nonfinite JSON number");
    if (typeof v === "string" && /[\uD800-\uDFFF]/u.test(v)) throw new Error("Invalid Unicode string");
    if (v !== null && typeof v === "object") {
      const keys=Object.keys(v);
      if(nodes+pending.length+keys.length>maxNodes)throw new Error("JSON structure exceeds bound");
      for (const k of keys) {
       if (/[\uD800-\uDFFF]/u.test(k)) throw new Error("Invalid Unicode key");
       pending.push([v[k],depth+1]);
      }
    }
  }
  return value;
}
function strictProviderJSON(text) {return strictIngressJSON(text,262144)}
function validRpcIngress(value) {
  if (!value || typeof value !== "object" || Array.isArray(value) ||
      value.jsonrpc !== "2.0" || typeof value.method !== "string" ||
      value.method.length < 1 || value.method.length > 128) return false;
  if (Object.hasOwn(value,"params") && (!value.params || typeof value.params !== "object" || Array.isArray(value.params))) return false;
  const id = value.id;
  return id === undefined || id === null || (typeof id === "string" && id.length <= 256) ||
    (typeof id === "number" && Number.isFinite(id) && Math.abs(id) <= Number.MAX_SAFE_INTEGER);
}
async function readJsonBounded(request, maxBytes = 65536) {
  const lengthHeader = request.headers.get("content-length");
  if (lengthHeader !== null && !/^[0-9]{1,9}$/.test(lengthHeader)) throw new Error("Invalid body length");
  const headerLength = Number(lengthHeader || 0);
  if (headerLength > maxBytes) throw new Error("Request body is too large");
  if (!request.body) throw new Error("JSON body is required");
  const reader = request.body.getReader();
  const chunks = [];
  let total = 0;
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > maxBytes) {
      await reader.cancel("Request body is too large").catch(() => {});
      throw new Error("Request body is too large");
    }
    chunks.push(value);
  }
  if (lengthHeader !== null && total !== headerLength) throw new Error("Body length mismatch");
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  return strictIngressJSON(new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes));
}

function aiCatalog() {
  return { name: "Pocket to Infinity", description: "Name-first AI capability registry and source-backed routing tool.", tool_name: "pocket_to_infinity", mcp_endpoint: "/mcp", http_api: "/openapi.json", invoke_endpoint: "/api/invoke", read_only: true, execution_tool: "pocket_execution", task_tool:"pocket_task", atlas: "/atlas", studio: "/atlas#studio", galaxy: "/api/galaxy", offline: "/offline.html", portable_plugin:"/pocket.zip", execution_scope: "Hosted MCP requires enabled owner access. The public HTTP API is read-only. The desktop package executes locally.",
  instructions:"Use the execution tool with operation list, then plan, then execute on an available host. Provider grants do not transfer. The local MCP has pocket_execution_routes and pocket_execute. The browser exposes local calculations with pocket_galaxy_compute where WebMCP is supported.",
  example:{operation:"execute",route:"forecast.holt",arguments:EXAMPLES["forecast.holt"]} };
}

function openApiDocument() {
  return {
    openapi: "3.1.0",
    info: { title: "Pocket to Infinity public registry API", version: "0.22.0", description: "Read-only API for the curated Pocket to Infinity capability registry." },
    servers: [{ url: "https://pocket-to-infinity.orange-cake-1541.chatgpt.site" }],
    paths: {
      "/api/galaxy": { get: { operationId: "pocketGalaxy", summary: "Download the complete numbered public index. Row 1 is PTI-00001. Local and remote rows include sample inputs.", responses: { "200": { description: "Fields, counts and compact rows" } } } },
      "/api/overview": { get: { operationId: "pocketOverview", summary: "Read registry counts and endpoint details", responses: { "200": { description: "Registry overview" } } } },
      "/api/search": { get: { operationId: "pocketSearch", summary: "Search capability records", parameters: [{name:"offset",in:"query",schema:{type:"integer",minimum:0,maximum:50000}},{ name: "q", in: "query", schema: { type: "string" } }, { name: "kind", in: "query", schema: { type: "string" } }, { name: "limit", in: "query", schema: { type: "integer", maximum: 100 } }], responses: { "200": { description: "Matching records" } } } },
      "/api/invoke": { post: { operationId: "pocketToInfinity", summary: "Invoke the read-only Pocket to Infinity lookup tool", requestBody: { required: true, content: { "application/json": { schema: { type: "object", properties: { operation: { type: "string", enum: ["overview", "search", "get", "list", "guide"] }, query: { type: "string" }, kind: { type: "string" }, offset:{type:"integer",minimum:0,maximum:50000}, limit: { type: "integer", maximum: 100 } }, additionalProperties: false } } } }, responses: { "200": { description: "Tool result" } } } },
    },
  };
}

async function handleRequest(request, env) {
  const url = new URL(request.url);
  const data = await loadRegistry();
  const groups = makeGroups(data);
  if(url.pathname==='/atlas'||url.pathname==='/atlas.html'){
    return atlasResponse(data,groups,url.pathname.endsWith('.html'));
  }
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders() });
  if (url.pathname === "/api/galaxy") return new Response(galaxySerializedBytes(data,groups),{headers:{...corsHeaders(),"content-type":"application/json; charset=utf-8","cache-control":"public, max-age=60"}});
  if (url.pathname === "/offline.html") return new Response(galaxyOffline(data,groups), {headers:{"content-type":"text/html; charset=utf-8","content-disposition":'attachment; filename="Pocket-Galaxy.html"',"x-content-type-options":"nosniff"}});
  if (url.pathname === "/pocket.zip") return pocketZipResponse(request,data,groups);
  if (url.pathname === "/" || url.pathname === "/classic") return new Response(url.pathname==="/"?page:classic, { headers: { ...corsHeaders(), "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300", "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:; base-uri 'none'; frame-ancestors 'none'" } });
  if (url.pathname === "/health" || url.pathname === "/api/overview") return jsonResponse(overview(data, groups));
  if (url.pathname === "/.well-known/ai-catalog.json") return jsonResponse(aiCatalog());
  if (url.pathname === "/openapi.json") return jsonResponse(openApiDocument());
  if (url.pathname === "/api/search" && request.method === "GET") {
    if (url.search.length > 2048 || (url.searchParams.get("q") || "").length > 512) return privateJsonResponse({ error: "Search query is too long" }, 400);
    const query = url.searchParams.get("q") || "";
    try { return privateJsonResponse(toolResult({ operation: query ? "search" : "list", query, kind: url.searchParams.get("kind") || "any", offset:url.searchParams.get("offset"), limit: url.searchParams.get("limit") || 20 }, data)); }
    catch (error) { return privateJsonResponse({ error: "Invalid lookup request" }, 400); }
  }
  if (url.pathname === "/api/invoke" && request.method === "POST") {
    try {
      const args = await readJsonBounded(request);
      if (!args || typeof args !== "object" || Array.isArray(args)) return privateJsonResponse({error:"Expected lookup object"},400);
      if (typeof args.query === "string" && args.query.length > 512) return privateJsonResponse({ error: "Search query is too long" }, 400);
      return privateJsonResponse({ tool_name: TOOL.name, result: toolResult(args, data) });
    } catch (error) {
      const detail = error?.message === "Request body is too large" ? "Request body is too large" : "Invalid lookup request";
      return privateJsonResponse({ error: detail }, 400);
    }
  }
  if (url.pathname === "/mcp") {
    if (request.method !== "POST") return privateJsonResponse({ error: "POST required" }, 405);
    let message;
    try { message = await readJsonBounded(request); }
    catch (error) { return privateJsonResponse({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Invalid or oversized JSON" } }, 400); }
    if (!validRpcIngress(message)) return privateJsonResponse(rpcError(null,-32600,"Invalid Request"),400);
    if (typeof message?.params?.arguments?.query === "string" && message.params.arguments.query.length > 512) return privateJsonResponse({ jsonrpc: "2.0", id: message.id ?? null, error: { code: -32602, message: "Search query is too long" } }, 400);
    const response = await dispatch(message, data, request, env);
    if (response === null) return new Response(null, { status: 202, headers: {...corsHeaders(),"cache-control":"private, no-store","pragma":"no-cache"} });
    return privateJsonResponse(response);
  }
  return new Response("Not found", { status: 404, headers: { ...corsHeaders(), "content-type": "text/plain; charset=utf-8" } });
}

export default {
  async fetch(request, env, ctx) {
    void ctx;
    try { return await handleRequest(request, env); }
    catch (error) { return privateJsonResponse({ error: "Internal registry error" }, 500); }
  },
};
