# Maker projects

In Maker, tap **Starter projects** or tap **Open** and choose a project JSON or original Maker ZIP. Change the last step’s fields and tap **Build**. Select any earlier step, edit its dimensions and tap **Build** to recompute the whole chain. Tap a step in the history to inspect that stage, then **Undo** to restore the full sequence. **Save project ZIP** preserves the calculation, editable inputs, receipt and available exports.

| Open this file | What to try |
|---|---|
| [desk-shelf.json](desk-shelf.json) | Fit five panels to a 600 × 600 mm sheet. Edit the shelf count, front tape thickness, margins or kerf. Check actual cut order in the result. |
| [photo-frame.json](photo-frame.json) | Fit four mitered rails on one bar. The 150 × 100 mm opening leaves 55 mm after trim and kerf. |
| [coin-tray.json](coin-tray.json) | Print a folded tray on thin card. Print at 100% and check the 50 mm line. |
| [luggage-tag.json](luggage-tag.json) | Fit an inscription next to a hanging hole. Use printable ASCII and change the typeface. |
| [cable-labels.json](cable-labels.json) | Make twelve engraved tags numbered PATCH-11 through PATCH-22. Change the prefix or starting number. |
| [camera-pad.json](camera-pad.json) | Estimate the mass of a solid chamfered pad at 1.18 g/cm³. Select the extrusion step to export its model. |
| [leather-seam.json](leather-seam.json) | Space punches on a seam inset 3 mm from a rounded edge. The final drawing contains the holes only. |
| [fluted-knob.json](fluted-knob.json) | Loft a tapered knob blank. Edit the lobe count and top scale. Orbit the model or export STL and 3MF. |
| [wheel-clearance.json](wheel-clearance.json) | Check two polygonal solids. Change the translation from `[0.1,0,0]` to `[0.4,0,0]` to see an interference. |
| [warm-trace.json](warm-trace.json) | Feed an estimated surface temperature into a copper trace calculation. This assumes a uniform temperature and excludes feedback from trace heating. |

## Local CLI

From the repository root with Node 22 or newer, use a fresh output filename for the ZIP.

```sh
node maker/cli.mjs chain < maker/examples/photo-frame.json
node maker/cli.mjs pack < maker/examples/fluted-knob.json > knob.zip
node maker/cli.mjs replay < maker/examples/photo-frame.replay
node maker/examples/smoke.mjs
```

`args` supplies values directly. `bind` takes outputs from earlier steps, counting from zero. For example, `"pieces":"0.pieces"` passes the frame rails to the stock planner, and `"mesh":"1"` passes the entire second result to the mass calculation.

The saved replay pairs the original frame plan with hashes from a successful run. Editing the plan invalidates that receipt. Run `chain` for a fresh calculation. The smoke check exercises all ten projects, the saved replay, a rejected edit, and the shifted shaft.
