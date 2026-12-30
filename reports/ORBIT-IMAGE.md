# T-013 · Mobile Atlas image and CSV studios

## Starting point and scope

T-013 starts from task claim / main revision
`e77b4367debfe9e74f179493744c58be5353979a`. T-012 is preserved as the second
parent of merge commit `ed97a514938854158c6f22f3e911a46f0f9159bf`. Latest main
`77c4ba44d5de3d51e726cb699d94aca207732b96` is preserved by merge commit
`8ddca2bd2683413c24957eaefdd7074a0e74de26`. Newer main
`60d09f5ad59f1548ddcb401873dfd6b202424eb4` is preserved by merge commit
`f5fddc21b4cabf247b24de689221faef9ac5c5d7`; its six table transformations and
later T-007 completion remain intact. The image work makes the six existing
PNG operations reachable and composable in Pocket's mobile Atlas; it does not
claim six new image operations. The newer main commit separately adds six
typed table operations, now registered and composable in Pocket; see
[`ORBIT-TRANSFORMS.md`](ORBIT-TRANSFORMS.md).
The later main expansion `12a33ddc1a96006a7be014119be87cb2808cc6d8` is
preserved by merge `d9293aee20e083cbd6214a42b4d679548d7aa02a`; it includes
the latest frontier and new-horizons plans.
Main commits `8da2f3fd07b24852f0c2942a1bc7bf7628835725` and
`5f0e336e35ce6bbea93e28cd1be1a4faa79de5ef` add six abstract graph and seven
text/math workers. Merge `545bf3b8d91518e56d32da07c62e6f4384a77b41` preserves
both, and all 13 are now discoverable through Pocket's typed Orbit catalog.
The later main update `5c3ebff399bf69f8fad0b439e8e16c3019e25694` adds current
T-016/T-017 ownership claims and is preserved by merge
`1de75277e21cef14cca8129cc0e3c04440b02156`.
Main commit `b20c80b2362b9631f9455399e16c12b3b61a8a38` separately adds four
read-only public metadata provider operations, preserved by merge
`a698d71197e37dce8c1c44f3965c053755bbd52c`. The connector stays outside the
offline Orbit count and 226-worker gateway; see
[`ORBIT-PUBLIC-METADATA.md`](ORBIT-PUBLIC-METADATA.md).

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
- Bounded local CSV import in the mobile Atlas. Users choose types and fields,
  then build the same six typed table operations over the embedded data;
  filenames stay out and the browser only drafts JSON. Details and mobile
  execution evidence are in [`ORBIT-TABLE-STUDIO.md`](ORBIT-TABLE-STUDIO.md).
- Text and graph quickstarts compose the utility and diagram routes. The graph
  flow verifies its adjacency-matrix round-trip before it reports degrees,
  components and cycle structure.
- Graceful dependency handling: Pillow is optional and fixed image routes are
  listed as unavailable when the child runtime cannot import it. Pocket does
  not install dependencies. Detection probes the same isolated child Python
  (`-I -B`) the native worker launches, including when the catalog itself runs
  with `-S`; a dedicated regression prevents false "provider missing" results.

Only synthetic PNG swatches and CSV rows are checked in. No phone photos,
provider calls, accounts, live services, credentials, trades or remote compute
were used.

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
| Current native source pack | 226 worker operations | `portable_unified/manifest.json` and the unified verification receipt |
| Atlas / Orbit catalog | 264 IDs, including one study | [264-ID receipt](receipts/orbit-image-inventory.json) |
| Optional W08 bridge | 1,089 distinct local routes added; four shared routes | [W08 replay](receipts/orbit-image-w08.json) |
| Combined with W08 | 1,353 local IDs | same reconciliation receipt; public-read planning routes remain excluded |

The six image IDs were already in the source pack before T-013. Atlas and
transport wrappers add zero operation IDs. The merged table worker commit adds
six actual operations; latest main adds seven utilities and six diagram
operations. `orbit/native_examples.json` now has 150 witnessed examples,
including the PNG, table, text/math and diagram routes.
Each sample key records fields observed in one checked result; typed contracts
are separately pinned in the catalog.

## Verification receipts

- [Python regression suite](receipts/qa-t013.log): 241 tests passed.
  The first scrubbed run caught a false Pillow-unavailable report because its
  catalog ran with `-S` while the exact worker child could still import Pillow;
  the original failure is retained in
  [the regression receipt](receipts/image-runtime-regression-before-fix.log).
- [Native planner sweep](receipts/orbit-image-native.json): 150 sample routes
  executed and replayed; zero external calls.
- [Local MCP run](receipts/orbit-image-inventory.json): 264 IDs, 114 calculation
  examples, 8 recipe examples and 6 composed examples; its receipt records the
  full replay/refusal/tool-call counts and zero external calls.
- [PNG native worker](receipts/image-native.json): all 6 entry points, 13
  positive cases and 26 refusals.
- [PNG unified worker](receipts/image-unified.json): the same six entry points
  passed through Pocket's unified worker path, with 13 positive cases and 26
  refusals.
- [PNG transport and readback](receipts/image-transport.json): 8 distinct
  routes, 8 positive calls, 8 refusals across direct and unified transport,
  and 5 independent PNG readbacks.
- [W08 integration](receipts/orbit-image-w08.json): 1,353 catalog entries,
  1,089 admitted W08 examples and a local execution; zero external calls.
- [Mobile Atlas browser check](receipts/atlas-image.json): existing Chromium,
  390×844 CSS pixels at 3× device scale, both quickstarts, four selected PNGs,
  two real Pocket image runs, verified PNG download, hash-tamper refusal, a
  six-step CSV workflow executed through Pocket, explicit numeric conversions,
  missing/zero-denominator checks, malformed CSV and bad-number refusals,
  exact 40/41-column boundary checks, zero remote requests and zero script
  errors, and both knowledge quickstarts, including verified graph round-trip.
  This is a headless viewport check, not a physical handset.
- [Unified source-pack check](receipts/unified-226.json): all 226 worker
  operations and gateway boundary controls passed. Earlier 207- and
  213-operation receipts remain available as historical checkpoints.
- [Utilities and diagram suites](ORBIT-UTILITIES-DIAGRAMS.md): 150 sample
  routes pass Pocket planning/replay; the new workers have separate exact
  output, refusal and workbook-readback evidence.

The prior T-012 benchmark table measures local retrieval on fixed prompts. It
does not prove general model accuracy. This image task was verified against
known pixel operations, not a blind ordinary-model study; no accuracy or time
improvement claim is made for general prompts.

## T-013-owned changed files

`README.md`, `HANDOFF.md`, `TASKS.md`, `reports/ULTRA-PROGRAM.md`,
`reports/ORBIT-IMAGE.md`, `reports/ORBIT-TRANSFORMS.md`,
`reports/ORBIT-TABLE-STUDIO.md`, `reports/ORBIT-UTILITIES-DIAGRAMS.md`,
`orbit/atlas.html`,
`orbit/catalog.py`, `orbit/native_examples.json`, `orbit/recipes.py`,
`examples/orbit-image.json`, `examples/orbit-transform.json`,
`examples/orbit-inputs.json`,
`portable_image/requirements.txt`, `portable_transforms/requirements-qa.txt`,
`tests/check_orbit_native.py`, `tests/check_orbit_portable.py`,
`tests/test_orbit.py`, `tests/test_orbit_images.py`,
`tests/test_orbit_transform.py`, `tests/verify_atlas_mobile.py`,
`portable_utilities/`, `portable_diagram/`, the table/text/diagram examples,
and the verification receipts linked above.
The full integration ZIP includes every tracked source
file from the branch, the complete diff file list, source revision metadata,
and the independently pinned W08 handoff. It excludes `.git`, local databases,
keys, environment files, and installed environments.

## Merge instructions

The branch is `model/orbit/T-013`. The source includes main commit
`5c3ebff399bf69f8fad0b439e8e16c3019e25694`, the T-012 merge above, and
preserves the T-007/T-215 completion and T-016/T-017 ownership claims. When
main advances, merge its new changes while retaining these commits; do not
overlay T-012 a second time.
Run:

```sh
git diff --name-status 5c3ebff399bf69f8fad0b439e8e16c3019e25694 model/orbit/T-013
python3 -IBS pocket.py pilot counts
python3 -IBS -m unittest discover -s tests -v
```

Then merge the branch into the integration branch after resolving any newer
main conflicts. The ZIP's `CHANGED-FILES.txt`, `BASELINE.json` and full source
tree provide the independent merge record.
