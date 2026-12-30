# Pocket to Infinity Ultra · Signal Lab

Analyze one recording or compare two synchronized sensors. This first-party pack runs locally from a single HTML file, a Node CLI, or an MCP stdio server. It does not activate connectors or modify the shared Pocket registry.

## Start on a phone

1. Extract the ZIP and look in `signal_lab/` for **Pocket-Signal.html**. The page includes its styles, plots and computation worker. No CDN, package download or account is needed.
2. Open it in a JavaScript-capable browser that supports Web Workers and Web Crypto in a secure context. On iPhone, Files or Quick Look may only preview the HTML. If this happens, open the file through an existing trusted HTTPS or localhost static server. This handoff does not publish a site or install an app. Offline Chromium was tested with local page delivery. Physical iOS Safari and Quick Look remain unverified.
3. Tap **Try a sample** and select **Two sensors** to inspect a five-sample lag. Scrub the chart, select Spectrum or Spectrogram, then use the download arrow to save a script-free HTML report, CSV, JSON or a chart image. CSV and JSON files include measurements. Store them accordingly.
4. **Import CSV** accepts pasted data or a text file up to 1 MB. Choose a one-based measurement column, a column of seconds or an explicit rate in Hz, and optionally a second synchronized column in the same units. JSON tools use zero-based columns. Decimal point numbers, quoted cells, doubled quotes, commas, tabs and semicolons are supported. Blank records, inconsistent widths and missing selected values are refused.
5. Use **40 tools** to find a calculation, inspect its input and output schemas, run its example or edit JSON. **Use trace** loads the current analysis. Review example settings. Supply any required reference waveform or tachometer pulses yourself.

No microphone, contacts, remote requests, stored accounts or device sensors are needed. Closing the page releases its session. The browser and OS may independently retain form state and downloaded files.

## What runs

| Group | Callable IDs | Purpose |
| --- | ---: | --- |
| sensor | 9 | CSV and timing checks, levels, Allan deviation, rainflow counts, signed energy, three-axis magnitudes, saturation and CUSUM alarms |
| signal | 16 | Filtering, resampling, integration, calibration, pulse detection, lag, template matching and dynamic time warping |
| spectrum | 14 | Periodograms, Welch density, spectrograms, coherence, bands, shape, peaks, irregular observations, pitch, echoes, analytic signals, harmonics, rotational order and wavelets |
| lab | 1 | A report workflow composing the other operations |

There are **39 computation and data operations plus one workflow**. The browser, CLI, MCP, report editor and repeated tests are alternate surfaces for the same IDs. No global route-count increase is claimed. See [manifest.json](manifest.json) for exact contracts and examples, [coverage.md](evidence/coverage.md) for test scope, [TEMPORAL.md](TEMPORAL.md) and [SPECTRAL.md](SPECTRAL.md) for algorithms.

## Local execution

Use a trusted Node runtime with Web Crypto and worker threads. Tested with Node 24.22.3. No npm install or package manifest is needed. Run these commands from this directory in a clean, isolated environment following the repository handoff.

```sh
node pocket-signal.mjs list
node pocket-signal.mjs describe sensor.energy
node pocket-signal.mjs example sensor.energy | node pocket-signal.mjs plan sensor.energy
node pocket-signal.mjs example sensor.energy | node pocket-signal.mjs run sensor.energy
node pocket-signal.mjs example lab.report | node pocket-signal.mjs run lab.report
node pocket-signal.mjs example lab.report | python3 -I -B report.py > signal-report.html
```

The final command creates a local file. Choose a new name to keep previous outputs. It sends a literal document specification to the existing pinned `portable_unified` gateway and checks the content hash, title, heading levels and every parsed table cell. Missing or changed dependencies cause refusal. It produces a text and table report. The phone export includes charts. To obtain just the structured input for Pocket's `html.report_create`, use `node pocket-signal.mjs document` with a lab.report request on stdin.

### Chaining

```sh
node pocket-signal.mjs chain <<'JSON'
[
  {"id":"sensor.read","args":{"csv":"1\n2\n3\n99\n3\n2\n1","channel":0,"separator":"comma","header":false,"sampleRate":10}},
  {"id":"signal.hampel","args":{"values":{"from":0,"field":"values"},"radius":2,"threshold":4}},
  {"id":"sensor.levels","args":{"values":{"from":1,"field":"values"}}}
]
JSON
```

Only direct fields from earlier numbered results can be linked. The compiler checks all step IDs, argument names, literals, references and structural types before executing. Resolved values and outputs are checked against the full contracts at execution. Known clocks follow linked measurement values. Raw arrays supplied directly have no external timing provenance. The caller is responsible for units, alignment and anti-aliasing. A plan checks schema only. Domain conditions can still refuse execution.

Each chain permits 1–12 steps with an 8 MB cumulative serialized result limit and returns the last result plus all step receipts. Repeated identical requests inside one chain reuse a local result. No cross-request cache persists. A refusal aborts the chain. Deterministic errors need corrected input. A busy MCP caller can retry after a slot opens. No external writes or automatic remote retries occur.

### MCP stdio

Configure an authorized local MCP host with an absolute path to the trusted Node executable and two arguments, the absolute path to `pocket-signal.mjs` and `mcp`. Use a scrubbed environment and disable network access at the host. No local service or port is needed. The server supports initialization, initialized notification, ping, tools/list, tools/call and cancellation. It negotiates versions 2024-11-05, 2025-03-26, 2025-06-18 and 2025-11-25. Newer versions receive structured and text results. The shared registry remains unchanged.

Newline-delimited requests have a 4 MiB cap. The parser rejects duplicate keys and nesting over 32 levels. Unknown names, routing fields, extra arguments and nonfinite numeric inputs are refused. Each computation uses a fresh worker with an empty environment and a ten-second deadline. Three active calls per server are permitted. Cancellation terminates the worker. Duplicate outstanding IDs are refused. Worker isolation limits computation, it is not an OS security boundary. Only first-party fixed kernels are executed. No shell, plugin discovery or user program evaluation occurs inside the dispatcher.

### Interpretation and limits

- Regular plots require 16–8,192 rows. Some direct spectrum tools accept up to 16,384 samples. Tool-specific limits and units appear in the manifest.
- Timestamps are strictly increasing seconds. The report accepts a clock as uniform when each interval is within 0.1% of the mean. Irregular clocks require an explicit maximum gap before linear interpolation to the mean-rate grid. Exceeding that gap aborts. For untouched irregular times use `spectrum.lomb_scargle` with explicit trial limits.
- Energy integrates watts over seconds, splitting at linear zero crossings. Intervals over the maximum gap are excluded. Small floating-point tolerances apply to interval boundaries. Rebase large absolute timestamps when sample resolution is insufficient.
- Spike repair is opt-in. The Hampel filter can suppress genuine impulses. Keep the source CSV. The exported before-repair trace already includes any authorized interpolation.
- For paired channels the same resampling and repair policy applies to both. Lag maximizes overlap correlation within ±min(256, floor(samples/4)). Positive lag means the measurement trails the reference. A constant channel has no lag estimate. Periodicity and unrelated timing offsets can mislead. Inspect the coherence validity mask before using a bin.
- SHA-256 receipts hash recursively key-sorted JSON serialized by JavaScript with arrays in input order. They establish replay consistency on a matching runtime. They are unsigned. Last-bit differences in math libraries can change an exact digest. The reviewed example environment is recorded in [verified.log](evidence/verified.log).

## Reproduce the checks

Run from `signal_lab/` with trusted tools on PATH. The full tier uses only existing test dependencies. No software installation step is included.

```sh
python3 -I -B build.py --check
sha256sum -c SHA256SUMS
env -i HOME="$HOME" PATH="$PATH" LANG=C.UTF-8 unshare --user --map-root-user --net sh verify.sh --full
node tests/proof.mjs --exact
```

Use a disposable HOME for isolated tests. The `--full` tier includes [reference comparisons](REFERENCE.md) with NumPy and SciPy and an offline Playwright Chromium smoke. Omit it to run the built-in numerical, transport, manifest, benchmark and Pocket HTML gate with just Node and Python. To regenerate the HTML in a working copy, run `python3 -I -B build.py`. Unshare is Linux-specific. On other systems run in an equivalently isolated environment.

## Dependencies and rights

The algorithms, interface, build script, fixtures and tests are first-party project source. No downloaded package code, third-party binaries, private recordings, weights, fonts or other third-party assets were added. Repository ownership and licensing terms apply. No new redistribution license is granted. Node and modern browser APIs are runtime prerequisites. The optional Python report uses the standard library and the existing pinned Pocket HTML implementation. Playwright (Apache-2.0), Chromium (BSD and component licenses), NumPy and SciPy (BSD and component licenses) were used only for optional verification and are not distributed in this pack.

## Shared Pocket gateway

T-114 adds the 40 existing calculation and analysis IDs to
`portable_unified/unified.py`, which also exposes 226 base routes and 115 Maker operations.
The updated endpoint lists 382 exact names from one stdio process.
No route adds a provider or changes the global catalog.

The 41st Signal Lab entry is `lab.document`. It accepts the same closed input
schema as `lab.report`, performs the validated analysis, then sends its
bounded document fields through Pocket's existing `html.report_create`
operation. It returns a complete inert HTML string and its SHA-256. The
report includes a levels table, spectral peaks, timing and repair notes,
provenance hashes and optional synchronized-channel comparison. It includes
no scripts, embedded images or remote assets. Use the phone UI for a report
with charts.

The adapter and all imported calculation modules are pinned in the
`portable_unified` startup inventory. The shared endpoint limits each
serialized call to 516,096 bytes and Signal Lab's gateway adapter to 500,000
bytes. The standalone browser import can accept a larger file, but the unified
MCP route refuses a call that exceeds its shared transport limit.

Run from the repository root to verify every original signal result against
its direct adapter, run the composite document route, and read its HTML tables
back through existing Pocket routes.

```sh
python3 -I -B portable_unified/verify_signal.py
python3 -I -B portable_unified/verify_unified.py
```
