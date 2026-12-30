// Pocket portable JS tools — Cloudflare Worker + mobile-browser adapter.
// Pure ES module: no Node APIs, no imports beyond the two operation packs,
// no network/file/credential access. Safe to bundle into the existing
// Galaxy Home Screen Worker without changing its URL or existing routes:
// mount `handlePortableRequest` ahead of (or beside) the current router and
// fall through to the existing handler when it returns null.
import { OPERATIONS as TABLE_OPS } from "../portable_transforms/transform_ops.mjs";
import { OPERATIONS as DIAGRAM_OPS } from "../portable_diagram/diagram_ops.mjs";

export const OPERATIONS = { ...TABLE_OPS, ...DIAGRAM_OPS };
export const TOOL_NAMES = Object.keys(OPERATIONS).sort();

const JSON_HEADERS = { "content-type": "application/json; charset=utf-8" };

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: JSON_HEADERS });
}

// Direct in-process call (browser UI, tests, other Worker code).
// Throws Error with the Python packs' refusal message on invalid input.
export function callTool(name, args) {
  const op = OPERATIONS[name];
  if (!op) throw new Error("unknown tool");
  return op(args);
}

// Routes handled here (everything else returns null -> existing router):
//   GET  /tools            -> { tools: [names...] }
//   POST /tools/<name>     -> JSON args in, JSON result out
//   POST /tools/call       -> { name, arguments } in, JSON result out
// Refusals return HTTP 400 { error: "<refusal message>" } — fail closed,
// matching the Python packs' nonzero-exit refusal behavior.
export async function handlePortableRequest(request) {
  const url = new URL(request.url);
  const path = url.pathname.replace(/\/+$/, "") || "/";
  if (request.method === "GET" && path === "/tools") {
    return jsonResponse({ tools: TOOL_NAMES });
  }
  if (request.method !== "POST") return null;
  let name = null;
  let args;
  if (path === "/tools/call") {
    let body;
    try { body = await request.json(); } catch { return jsonResponse({ error: "invalid JSON" }, 400); }
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      return jsonResponse({ error: "invalid JSON" }, 400);
    }
    name = body.name;
    args = body.arguments;
  } else if (path.startsWith("/tools/")) {
    name = decodeURIComponent(path.slice("/tools/".length));
    try { args = await request.json(); } catch { return jsonResponse({ error: "invalid JSON" }, 400); }
  } else {
    return null;
  }
  if (typeof name !== "string" || !OPERATIONS[name]) {
    return jsonResponse({ error: "unknown tool" }, 404);
  }
  try {
    return jsonResponse(OPERATIONS[name](args));
  } catch (err) {
    return jsonResponse({ error: String(err && err.message ? err.message : err) }, 400);
  }
}

// Standalone Worker entry (only used if deployed on its own; the Galaxy
// integration should import handlePortableRequest instead).
export default {
  async fetch(request) {
    const handled = await handlePortableRequest(request);
    return handled ?? jsonResponse({ error: "not found" }, 404);
  },
};
