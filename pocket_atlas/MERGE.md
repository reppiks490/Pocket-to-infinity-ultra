# Merge and run instructions

## Source identity

- Atlas base: `6a8bc7f3117edd573408cccb96d8a2d070b62cc4`.
- Pocket runtime commit from the supplied archive: `8d064d5afcaebd62bd6d395255eb833e6377b2ba` (declared Pocket v23, 549 routes).
- This Atlas implementation commit is recorded in `BUILD-METADATA.json` after the source commit is created.

The supplied Pocket archive is not the v24/604 route build described in the request. Keep the v23 runtime as the named baseline in this package. When the v24 archive is available, compare its route contracts and source commit, update `execution/SOURCE_PIN.json`, and rerun the adapter suite before merging route changes. Do not replace the canonical Pocket site with this private Atlas source.

## Build and verify

From the unpacked project root:

```sh
node src/assemble.mjs
python3 -I -B execution/run_examples.py
python3 -I -B -m unittest discover -s execution/tests -v
```

The MCP host configuration is `execution/mcp.json`. It exposes exact-name route invocation and four checked workflows. The adapter uses the bundled sanitized source archive and standard library only.

`deployment/hosting.sample.json` is the account-free static hosting template. Do not copy another Site's project ID into the export; the Sites setup flow assigns the correct ID for the target private Site.

## Merge

For the same Atlas source tree, create a branch from the recorded Atlas base and copy the source folders and files from the export. Preserve `.git` and the target workspace's own `.openai/hosting.json`:

```sh
git switch -c atlas-execution-arsenal 6a8bc7f3117edd573408cccb96d8a2d070b62cc4
# Copy README.md, MERGE.md, deployment/, dist/, execution/, rea/, and src/ from the unpacked export.
node src/assemble.mjs
python3 -I -B execution/run_examples.py
python3 -I -B -m unittest discover -s execution/tests -v
```

For a Pocket v24 integration, first resolve the actual v24 source archive and compare route contracts. Merge `execution/`, the Repo Lab status mapping/data, `rea/`, and the build metadata as a separate Atlas layer; do not assume the 55-route difference is additive or compatible. The private site deployment contains only the Atlas static build and keeps its existing custom owner-only access.
