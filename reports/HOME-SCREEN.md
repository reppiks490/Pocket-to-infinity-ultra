# T-216 · Pocket Home verification

This edition unifies the offline workbench and astronomical Field Atlas with the original Galaxy and Star Atlas inside one browser entry point. All four application payloads are local. The Home source and integration tests are in home_screen.

| Inventory | Number | Evidence |
|---|---:|---|
| Python local contracts | 1,211 | reports/home/browser.json and reports/home/forward/portable.json |
| Field Atlas contracts | 53 | reports/home/browser.json and reports/field/browser.json |
| Composed workflow names | 34 | Ordered step hashes in reports/home/browser.json |
| Provider plans | 236 | All refused in the offline API, zero provider calls |
| Downloadable Python tools | 715 | Already included in the Python inventory |
| Bundled source archives | 35 | Downloadable software with separate licenses |
| Home project templates | 3 | reports/home/composition.json |

The 1,298 example dispatches are 1,264 operation names plus 34 workflows. They all matched the reviewed examples. This is a regression measure, not proof that every possible input is correct. Seven browser and desktop numerical comparisons in the earlier workbench use tolerance tests. Hosted providers, site deployment, account activation and physical phone tests remain outside this release.

## Reproducible usage

```js
const a = window.PocketHome
a.search("daylight", 5, "ready")
await a.describe("math.summary")
const calculation = await a.run("math.summary", {values:[2,4,9]})
const job = a.recipe("trip", {from:"Tokyo",to:"Seattle",depart:"2026-06-21T08:00Z",speedKph:880})
const plan = await a.flow(job)
// After reviewing the exact inputs, bindings and offline permissions
const checked = await a.flow(job, plan.review)
const archive = await a.bundle(checked)
```

The archive contains map SVG, dateline-aware GeoJSON, a local arrival workbook and journey data with checked metadata. Studio requires a separate review bound to the current content and actions. Repeat identical pending requests share work. A changed review is refused. Stop terminates local worker work and prevents stale output acceptance. The integrated browser API receives structured inputs only. No MCP server is enabled by opening the page.

Initial screenshots and execution checks used Chromium at 320, 390, 768 and 1,392 CSS pixels. The initial Home snapshot has a mobile chip row that scrolls horizontally. Full touch, navigation and optional installation checks remain in progress. Do not infer support on a physical iPhone. Updated captures and results belong to the next verified checkpoint.

Next integration owner is Dà or the designated Pocket maintainer. Use the current source by path and preserve newer work from other sessions.
