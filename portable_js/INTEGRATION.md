# Integration — portable table + diagram tools in JS

Real JavaScript implementations of the 12 verified Python tools from
PR #37 (`portable_transforms`, typed table transforms) and PR #38
(`portable_diagram`, abstract component diagrams), for Pocket's Cloudflare
Worker and mobile-browser runtime. The Python implementations are preserved
unchanged; these modules are additive.

## Files

| Path | What |
|---|---|
| `portable_transforms/transform_ops.mjs` | 6 `table.*` operations, pure ES module |
| `portable_diagram/diagram_ops.mjs` | 6 `diagram.*` operations, pure ES module |
| `portable_js/worker.mjs` | Worker/browser adapter: `callTool`, `handlePortableRequest`, default fetch |
| `portable_js/manifest.json` | Name/description/inputSchema (copied from the Python manifests) + JS module/route mapping for all 12 |
| `portable_js/examples/examples.mjs` | Runnable example for every tool |
| `portable_js/browser-test.html` | In-browser task test page |
| `portable_transforms/verify_transform_ops.mjs` | Parity fixtures (Python positives + refusals + edge cases) |
| `portable_diagram/verify_diagram_ops.mjs` | Parity fixtures (Python positives + refusals + edge cases) |
| `portable_js/verify_worker.mjs` | Worker fetch-handler task tests |

No Node APIs, no dependencies, no network/file/credential access in the
operation modules or adapter. Nothing here needs proprietary credentials.

## Galaxy Home Screen Worker integration (URL and 1,000 routes unchanged)

Import the adapter into the existing Worker and fall through to the current
router for everything it does not handle:

```js
import { handlePortableRequest } from "./portable_js/worker.mjs";

export default {
  async fetch(request, env, ctx) {
    const portable = await handlePortableRequest(request);
    if (portable) return portable;
    return existingGalaxyHandler(request, env, ctx); // current 1,000 routes
  },
};
```

New routes added (nothing removed or renamed):

- `GET /tools` → `{ "tools": [ ...12 names... ] }`
- `POST /tools/<name>` with JSON arguments → JSON result
- `POST /tools/call` with `{ "name": "...", "arguments": { ... } }`

Refusals fail closed: HTTP 400 `{ "error": "invalid bounded table operation" }`
or `"invalid bounded diagram"` — the same refusal messages as the Python
packs. Unknown tool → 404. Invalid JSON → 400.

## Mobile browser

```html
<script type="module">
import { callTool } from "./portable_js/worker.mjs";
const out = callTool("diagram.components", {
  diagram: { nodes: ["A", "B", "C"], edges: [["A", "B"]] },
});
</script>
```

`callTool` throws on refusal; catch and surface the message. See
`browser-test.html` for a complete in-browser task test.

## Parity

Input/output schemas match the Python manifests exactly (see
`manifest.json`). Behavioral parity is proven by the verify scripts, which
replay every positive and refusal fixture from `verify_transform.py` /
`verify_diagram.py` against the JS implementations, plus independent edge
cases. Run:

```sh
node portable_transforms/verify_transform_ops.mjs
node portable_diagram/verify_diagram_ops.mjs
node portable_js/verify_worker.mjs
```

Known transport note: JSON cannot distinguish Python `int` from `float`, so
adjacency-matrix entries accept JS integer `0`/`1` (Python additionally
refuses float `0.0` when called in-process; over JSON/MCP transport both
behave identically). Booleans remain distinct from numbers everywhere.
