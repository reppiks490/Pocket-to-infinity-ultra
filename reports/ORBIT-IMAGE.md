# T-013 · Mobile local image studio

## Starting point and scope

T-013 starts from task claim / main revision
`e77b4367debfe9e74f179493744c58be5353979a`. T-012 is preserved as the second
parent of merge commit `ed97a514938854158c6f22f3e911a46f0f9159bf`. Latest main
`77c4ba44d5de3d51e726cb699d94aca207732b96` is preserved by merge commit
`8ddca2bd2683413c24957eaefdd7074a0e74de26`; its T-007 and T-215 task claims
remain intact. It keeps the 207-operation native baseline and six existing PNG workers. This
work makes them reachable and composable in Pocket's mobile Atlas; it does not
claim six new executable operations.

The delivered changes add:

- Local PNG file selection for crop, nearest resize, pad, alpha composite,
  contact sheet, and histogram inputs. PNG bytes remain in browser memory and
  the editable JSON until the user exports it. Filenames are not copied.
- Two quickstarts: a 2–6 image contact sheet followed by an exact RGBA color
  count, and nearest-neighbor resize followed by the same color count.
- Explicit typed output contracts for the image workers, so the planner can
  check the `png_base64` connection before execution.
- Local result JSON import. The viewer bounds the file, rejects duplicate JSON
  keys, checks PNG framing/dimensions and the supplied SHA-256, decodes the
  image, then enables a PNG download. The hash is an integrity check against
  the JSON, not a producer signature.
- Graceful dependency handling: Pillow is optional and fixed image routes are
  listed as unavailable when the child runtime cannot import it. Pocket does
  not install dependencies. Detection probes the same isolated child Python
  (`-I -B`) the native worker launches, including when the catalog itself runs
  with `-S`; a dedicated regression prevents false "provider missing" results.

Only synthetic PNG swatches are checked in. No phone photos, provider calls,
accounts, live services, credentials, trades or remote compute were used.

## Run it

Use Python 3.11+ and a trusted checkout. Node 22+ is needed for the inherited
offline JavaScript workers. Pillow 13.0.0 is required only for image workers;
the optional pin is in `portable_image/requirements.txt` (Pillow uses the
MIT-CMU license). No dependency was installed for this work.

```sh
python3 -IBS pocket.py pilot counts
python3 -IBS pocket.py pilot atlas > Pocket-Atlas.html
```

Open `Pocket-Atlas.html`, choose **Build contact sheet flow** or **Build
resize audit flow**, select PNGs in step 1, inspect the workflow JSON, and save
it. Atlas performs no image transform. Review and execute that exact JSON
locally with Pocket:

```sh
python3 -IBS pocket.py pilot plan examples/orbit-image.json
# Copy the plan_sha256 from the reviewed plan.
python3 -IBS pocket.py pilot run examples/orbit-image.json --approve REVIEWED_SHA256 > result.json
```

Import the resulting `result.json` under **Inspect a Pocket result**. Atlas
previews each verified PNG and can save it to the device. `examples/orbit-image.json`
is a tiny synthetic contact-sheet flow that can be used without the browser.

## Reconciliation

| Source | Local IDs | Evidence |
|---|---:|---|
| Current native source pack | 207 worker operations | `portable_unified/manifest.json` and the unified verification receipt |
| Atlas / Orbit catalog | 245 IDs, including one study | [245-ID receipt](receipts/orbit-image-inventory.json) |
| Optional W08 bridge | 1,089 distinct local routes added; four shared routes | [W08 replay](receipts/orbit-image-w08.json) |
| Combined with W08 | 1,334 local IDs | same reconciliation receipt; public-read planning routes remain excluded |

The six image IDs were already in the source pack before T-013. The Atlas,
recipes and transport wrappers add zero operation IDs. `orbit/native_examples.json`
now has 131 witnessed examples including the six PNG routes. Each sample key
records a field observed in one checked result; it is not a universal output
contract.

## Verification receipts

- [Python regression suite](receipts/qa-t013.log): 236 tests passed.
  The first scrubbed run caught a false Pillow-unavailable report because its
  catalog ran with `-S` while the exact worker child could still import Pillow;
  the original failure is retained in
  [the regression receipt](receipts/image-runtime-regression-before-fix.log).
- [Native planner sweep](receipts/orbit-image-native.json): 131 sample routes
  executed and replayed; zero external calls.
- [Local MCP run](receipts/orbit-image-inventory.json): 245 IDs, 114 calculation
  examples, 5 recipes, 3 composed examples, 122 replay checks, 4 refusal
  checks, 491 MCP tool calls; zero external calls.
- [PNG native worker](receipts/image-native.json): all 6 entry points, 13
  positive cases and 26 refusals.
- [PNG unified worker](receipts/image-unified.json): the same six entry points
  passed through Pocket's unified worker path, with 13 positive cases and 26
  refusals.
- [PNG transport and readback](receipts/image-transport.json): 8 distinct
  routes, 8 positive calls, 8 refusals across direct and unified transport,
  and 5 independent PNG readbacks.
- [W08 integration](receipts/orbit-image-w08.json): 1,334 catalog entries,
  1,089 admitted W08 examples and a local execution; zero external calls.
- [Mobile Atlas browser check](receipts/atlas-image.json): existing Chromium,
  390×844 CSS pixels at 3× device scale, both quickstarts, four selected PNGs,
  two real Pocket runs, verified PNG download, hash-tamper refusal, zero remote
  requests and zero script errors. This is a headless viewport check, not a
  physical handset.
- [Unified source-pack check](receipts/unified-image.json): full result and
  group summaries when present. See its status in the handoff before using
  this branch.

The prior T-012 benchmark table measures local retrieval on fixed prompts. It
does not prove general model accuracy. This image task was verified against
known pixel operations, not a blind ordinary-model study; no accuracy or time
improvement claim is made for general prompts.

## T-013-owned changed files

`README.md`, `HANDOFF.md`, `TASKS.md`, `reports/ULTRA-PROGRAM.md`,
`reports/ORBIT-IMAGE.md`, `orbit/atlas.html`, `orbit/catalog.py`,
`orbit/native_examples.json`, `orbit/recipes.py`, `examples/orbit-image.json`,
`portable_image/requirements.txt`, `tests/check_orbit_native.py`,
`tests/check_orbit_portable.py`, `tests/test_orbit.py`,
`tests/test_orbit_images.py`, `tests/verify_atlas_mobile.py`, and the verification
receipts linked above. The full integration ZIP includes every tracked source
file from the branch, the complete diff file list, source revision metadata,
and the independently pinned W08 handoff. It excludes `.git`, local databases,
keys, environment files, and installed environments.

## Merge instructions

The branch is `model/orbit/T-013`. The source includes the latest known main
commit `77c4ba44d5de3d51e726cb699d94aca207732b96`, the T-012 merge above, and
preserves the separate T-007 and T-215 claims. When main advances, merge its
new changes while retaining these commits; do not overlay T-012 a second time.
Run:

```sh
git diff --name-status 77c4ba44d5de3d51e726cb699d94aca207732b96 model/orbit/T-013
python3 -IBS pocket.py pilot counts
python3 -IBS -m unittest discover -s tests -v
```

Then merge the branch into the integration branch after resolving any newer
main conflicts. The ZIP's `CHANGED-FILES.txt`, `BASELINE.json` and full source
tree provide the independent merge record.
