# Field Atlas · T-215

Astral / Codex Pocket. Independent ULTRA base 77c4ba44d5de3d51e726cb699d94aca207732b96. The 53-tool implementation and offline browser checks are at 0342708fd9a4c68e10e07881d2eac528a6d035ff. No live site, archive, registry or provider changes.

## Run locally

Requires Node 22+ with Web Crypto, standard Intl time zones and full ICU. Examples use current Node 24. The self-contained browser build needs a modern full browser. Building it uses Python 3.11+ standard library only. No package installation. Run these commands in the repository or in the extracted handoff.

```sh
node field_atlas/field.mjs doctor
node field_atlas/field.mjs ask "When can I see the Andromeda Galaxy in Seattle on 2026-08-17?"
node field_atlas/field.mjs get field.camera_frame
node field_atlas/field.mjs example field.identify
node field_atlas/field.mjs example field.finder_chart
node field_atlas/field.mjs mcp
```

The MCP process reads stdio until EOF. No web listener. To list all names, use the list command. The call command accepts one bounded JSON object from stdin. The pack command saves a complete deterministic trip plan to a chosen existing directory. The flow command uses a new directory. Existing documents cannot be overwritten.

```sh
mkdir field-results
node field_atlas/field.mjs pack --out field-results < field_atlas/examples/field-pack.json
node field_atlas/field.mjs flow --out itinerary < field_atlas/examples/trail-to-sky.json
python3 -I -B field_atlas/build.py Field.html
python3 -I -B field_atlas/build.py Field.html --check
node --test field_atlas/tests/*.test.mjs
```

Browser checks use an existing installation of Playwright and Chromium. `python3 -I -B field_atlas/tests/browser.py Field.html --chromium /path/to/chromium` exercises the file offline. The test does not alter any user browser profile. See reports/field/browser.json for the exact browser edition, viewport sizes, digests and 27 interaction checks.

## Evidence and interpretation

- 54 Node test cases passed. All 53 field operations ran both directly and through MCP. All 53 examples also ran offline in Chromium. Five screen sizes from 320 to 1,392 CSS pixels had no horizontal overflow. The 390-pixel touch simulation included real downloads, ZIP integrity, invalid inputs, repeated local hours, finder chart zoom, and location ambiguity. No physical iPhone was tested.
- Four pinned catalogs include 34,299 places, land and lake shapes, 451 named stars plus orbital elements, 8,920 HYG rows and 12,164 OpenNGC records. The star catalogs overlap. Catalog rows, charts, workflow steps, exports and aliases are not additional tools. M102 is deliberately unresolved. See field_atlas/data/SOURCES.md for source revisions, attribution, numerical limits and licensing.
- The Sun, Moon and planet tests compare 171 airless positions to JPL Horizons. Crossings and seasons have separate fixtures. HYG star motion is approximated in a tangent basis. The inverse sky lookup produces candidates. The camera calculation models rectilinear framing. Actual visibility, seeing and optical safety require judgment. Never aim optics at the Sun.
- The separate pinned portable adapter advertises only tools whose prerequisites pass. With `--pocket doctor` before other commands the full test host exposed 207, the reduced host 203 and the absent package zero. The same five-step Field plan ran in all three environments. Commands use `node field_atlas/field.mjs --pocket doctor` or `node field_atlas/field.mjs --pocket mcp`. Python 3.11+ and optional Office, image, time-zone and rendering prerequisites are checked at runtime. See portable_release/START_HERE.md.
- The fresh portable comparison replays all 207 first successful baseline fixtures over stdio. 203 decoded results matched and four Office containers matched after excluding clock metadata. Exact reports live under reports/field. To reproduce on a compatible isolated host, run `python3 -I -B field_atlas/tests/portable_equivalence.py`. The test uses disposable copies. Three cross-tool deliveries have additional independent readback evidence.

## Integration

Dà or the designated Pocket maintainer reviews the scoped Field Atlas source, notices and tests. Astral integrates this revision into T-216 without replacing other branches. Keep the pinned optional gateway version intact or explicitly revalidate replacements. The standalone guide and files have no remote calls, no saved locations and no trading or account privileges.
