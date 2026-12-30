# Orbit T-318 • Reproduction and licensing

This build adds first-party source. The repository owner retains the rights to that source subject to any existing project terms. No new third-party code or software installer is included. Existing component notices and the separately supplied W08 source remain with their respective owners. Do not infer a license to redistribute vendor binaries, downloaded archives, images, account material or third-party datasets from a successful test.

## Runtime

- CPython 3.12.14 (PSF license) and Node.js 24.22.3 (MIT plus bundled notices) were used on Linux. The local lab worker uses fixed JavaScript modules and no external dependencies. The default browser export embeds its calculations. The local worker is unavailable when Node is missing. Python-only features remain discoverable.
- See `portable_unified/README.md` for the optional native workers. The document and image test host had python-docx 1.2.0 and openpyxl 3.1.5 (MIT), XlsxWriter 3.2.9 (BSD-2-Clause), ReportLab 4.4.9 (BSD), and Pillow 13.0.0 (MIT-CMU). Inkscape, FFmpeg and pdftotext are separate, host-provided tools with their own distribution terms.
- Browser verification used Playwright 1.62.0 (Apache-2.0) and Chromium 156 (BSD-style license plus bundled notices). The full Linux isolation checks require Bubblewrap and unprivileged user and network namespaces. These dependencies stay under host control. The commands below install nothing.
- No credential, paid provider, remote database or trading service is required. Keep optional public metadata reads separate. The default verification uses no live provider.

## Verify from ULTRA/source

```sh
python3 -IBS pocket.py pilot counts
python3 -IBS scripts/freeze_labs.py --check
node --disable-proto=throw --disallow-code-generation-from-strings tests/lab_process.mjs
node --disable-proto=throw --disallow-code-generation-from-strings tests/lab_science.mjs
python3 -IBS tests/check_precision.py
python3 -IBS tests/test_labs.py
python3 -IBS tests/check_orbit.py
python3 -IBS tests/check_orbit_native.py
python3 -IB tests/check_device.py
python3 -IB tests/verify_atlas_mobile.py
bash tests/verify.sh
```

The private full distribution also includes the original W08 source and a byte-pinned runtime fixture. For a source-only Git checkout, supply this fixture independently if you want those additional checks.

```sh
python3 -IBS tests/check_orbit_portable.py ../../W08/Pocket-W08-portable.zip
env -i PATH="$PATH" LANG=C.UTF-8 TZ=UTC unshare --user --map-root-user --net python3 -IBS tests/check_portable_sweep.py ../../W08/Pocket-W08-portable.zip
```

The 1,093 W08 examples used by the sweep are present in the exact verified archive, SHA-256 `29773b9d9cbec7ec42325de763709a3693409d14d01c714ee460f609e6d85027`. The transport checks that each MCP response is local, authorized only for local computation, corresponds to its request and has an intact result digest. It excludes 293 public-read entries. No blanket accuracy or semantic uniqueness claim follows. Compare the [execution ledger](receipts/t318-w08-sweep.json), [native replay](receipts/t318-native.json), [stdio replay](receipts/t318-mcp.json) and [device QA](receipts/t318-device.json). Each receipt describes its own checkpoint.

The [measurement guide](ORBIT-MEASUREMENTS.md) and
[reference register](../orbit/reference/README.md) describe the numeric
extracts, their provenance and limitations. Only numerical facts and source
identifiers are included in the reference library. The contribution contains
no downloaded solver code.

## Rebuild the handoff

In a clean clone with the branch history and origin/main available, use `python3 -IBS scripts/orbit_handoff.py /absolute/output/directory`. Add `--revision FULL_SHA --main INTEGRATED_MAIN_SHA` to reproduce a specific revision and `--w08-source /path/to/Pocket-W08-complete-source.zip --w08-portable /path/to/Pocket-W08-portable.zip` for the full historical distribution. The build outputs a ZIP, SHA-256 sidecar and verification receipt. It refuses overwrites, checks exported bytes against Git blobs, omits credential and transfer files, extracts the finished ZIP, compares every member, regenerates Atlas and replays the event-log audit. The optional archive replay also retests the cross-pack workflow. Verify `SHA256SUMS` inside the extracted Pocket directory using `sha256sum -c SHA256SUMS`. Preserve the previous checkpoint and keep the output directory outside the repository.
