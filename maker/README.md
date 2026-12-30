# Pocket Maker

Design a part, inspect a mesh or lay out a cutting job. Start in [Pocket-Maker.html](Pocket-Maker.html) in a browser with local workers and Web Crypto, or open the [Home Screen candidate](launch/index.html) on a trusted local or HTTPS origin. All designs and calculations run on the device. The HTML includes its computation worker, fonts, symbol library and scientific data. Nothing needs an account or a package download.

[Integration and verification](HANDOFF.md) · [10 editable projects](examples/README.md) · [Cutting benchmark](BENCHMARK.md)

<img src="evidence/home.png" width="240" alt="Search or pin an offline Pocket tool"> <img src="evidence/symbol-picker.png" width="240" alt="Choose a Feather symbol for a panel or engraving">

## Try a project

- **Gear.** Change the tooth count to 24 and tap **Build**. Rotate the part by dragging horizontally. Switch to **Plan** for the profile. Tap **Inspect** to check the surface. Use **Undo** to return to the model before exporting it.
- **Switch panel.** Under **Symbols and lettering**, tap **Switch panel**. Pick one of six positions and search for headphones. Change the column count to two, check the other three labels and build. Download the station table as CSV or open **Print sheet** for a standalone HTML document. The DXF separates the closed cuts from the engraving strokes.
- **Shelf.** Choose **Starter projects** and open **Desk shelf**. Select the first step, change a dimension and rebuild. The later edge and cutting calculations receive the new panel sizes automatically. The history buttons let you inspect a shorter version. Undo restores the previous successful project.
- **Reference.** Find **Physical constants** under **Tools**. Change the query to *vacuum electric permittivity*. The job sheet lists the published value, uncertainty, unit and NIST source line. The original numeric text is preserved.

**Save project ZIP** keeps the plan, final result, checksums, step receipts and available exports together. Where supported, **Share ZIP** opens the system share sheet only on a tap. **Open** can replay an original ZIP and checks the entire regenerated archive. A changed entry, different software build or cross-browser rounding may prevent an exact replay. You can separately open a trusted project.json to recalculate. The hashes detect differences and do not authenticate the author.

**Saved on this device** keeps editable input snapshots in browser storage only when requested. Every save creates a new record, including saves with the same name. The shelf holds up to 24 copies or 12 MB of plans, subject to device storage. Imported data can be part of a plan. Only use a trusted, isolated origin. Clearing site data can remove stored projects and offline files. Export important work to Files.

## What runs

| Area | Operations | Work |
| --- | ---: | --- |
| [Sketches](SKETCH.md) | 34 | Profiles, offsets, splines, cams and gear geometry |
| [Solids](SOLID.md) | 27 | Extrusion, lofts, rotation, topology, volume, interference and sections |
| [Workshop](SHOP.md) | 30 | Sheet and bar planning, kerf, folding patterns, panels and fixtures |
| [Engineering](REFERENCE.md) | 9 | CODATA lookup and scientific or electrical calculations |
| [Lettering](LETTER.md) | 5 | Stroke text, tags, series, arcs and dial scales |
| [Symbols](MARKS.md) | 3 | Mirrored and rotated engravings, signs and control panels |
| File exchange | 8 | Triangle OBJ input, binary STL input and output, Maker DXF input and output, 3MF, SVG and tiled PDF |
| Projects | 2 | Bored gear with independent volume check and bookcase layout with stock and cost checks |

The 118 Maker operations include two compositions. Templates, the four font faces, the 266 symbols and 355 constants add no route counts. [Signal Lab](../signal_lab/README.md) contributes 40 other browser operations to the launcher. Its Python-backed document route is available on the [385-operation gateway](../portable_unified/README.md).

## Local commands

Use Node 22+ from the source root. Choose a fresh output filename for each export.

```sh
node maker/cli.mjs search cabinet
node maker/cli.mjs describe mark.panel
node maker/cli.mjs chain < maker/examples/desk-shelf.json
node maker/cli.mjs replay < maker/examples/photo-frame.replay
node maker/cli.mjs pack < maker/examples/fluted-knob.json > knob.zip
node maker/cli.mjs call ref.constants <<'JSON'
{"query":"Planck constant","offset":0,"limit":5}
JSON
node maker/cli.mjs mcp
```

A local stdio MCP host can run Node with the absolute path of `maker/cli.mjs` and argument `mcp`. The client grants execution. It can discover all contracts with `tools/list`. The Maker CLI and browser worker share the calculation code. The unified Python gateway exposes the same 118 schemas along with the other reviewed adapters. Its stricter frame limit applies.

A project has 1–12 ordered steps. Each step uses an exact `id`, literal `args` and optional `bind`. In the [photo frame plan](examples/photo-frame.json), `{"pieces":"0.pieces"}` maps the preceding cutting list to the optimizer. Bindings can address a complete prior result or one named field. Type validation runs after resolution and again on each output. Repeated calls reuse an identical input within the same plan. The receipt records operation, canonical input and output digests and reuse. The first invalid step stops the job. Deterministic input errors require corrected dimensions. Cancel, edit or retry without discarding the last completed design.

The standalone input envelope is 4 MiB with a 2.1 MB plan limit. Individual results are capped at 8 MB, combined results at 16 MB and ZIPs at 24 MB. The standalone Node worker has a ten-second deadline. The browser has a twelve-second build timeout. Costly plans may require simpler geometry on mobile. The shared gateway caps Maker arguments at 500,000 bytes inside a 516,096-byte request.

## Fabrication limits

Check physical fit, materials, tool clearances and units independently. Outputs are design geometry. No tool drives machinery, starts fabrication or submits orders. PDF tiles should be printed at 100% and checked against the 50 mm reference. Colors indicate drawing layers, and viewers can render them differently. Mesh closure alone cannot certify self-intersection freedom or printability. Stock plans report proof or heuristic limits where applicable. Review any skipped exports in the receipt. Formulas, source data, licenses and numerical conventions are documented in the linked guides.
