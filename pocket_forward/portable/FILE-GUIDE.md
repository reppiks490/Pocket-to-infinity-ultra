# Pocket field kit

Turn one small file into a ZIP of related outputs. These exports run locally. Try the synthetic files in [examples/field-kit](examples/field-kit/) before opening personal data.

| Example | Choose | What to check | Files in the pack |
| --- | --- | --- | --- |
| [visits.csv](examples/field-kit/visits.csv) | Analysis pack | Eight rows, two blank Visits cells and one repeated row | report.html, values.xlsx, profile.json, exceptions.json |
| [ridge.gpx](examples/field-kit/ridge.gpx) | Trip pack | Six points over 20 minutes, 105 m of ascent and one time gap | map.svg, track.geojson, summary.json, quality.json |
| [studio.ics](examples/field-kit/studio.ics) | Agenda pack | Two events overlap for 30 minutes. The suggested selection leaves the calendar unchanged. | agenda.html, conflicts.json, selection.json, workload.json |
| [checker.png](examples/field-kit/checker.png) | Image pack | A 2 × 2 black and white checkerboard | indexed.png, trace.svg, sampled-colors.json |

## Browser and mobile

1. Extract the portable ZIP. On desktop, run `python3 -I -B Launch.py` in that folder and open **Workbench** at `/workbench` on the printed address. On mobile, use the full handoff’s `builds/Pocket-Infinity.html` in a browser supporting JavaScript, WebAssembly, Blob workers and Web Crypto. A phone’s file preview may block scripts.
2. Select **Ask Pocket → Open file** and choose a sample. Tap the matching pack above. You can also try the built-in examples.
3. Tap **Review steps**. Check the tools and output names, then **Run locally**. Review again after any edits. The first browser run may take a moment to load the embedded engine.
4. Wait for **SHA-256 verified**. Tap **Save** with the ZIP name, then open the ZIP in Files to extract it. **Save receipt** keeps the evidence separately. **Share file…** appears on supported devices only.

## Command line

Use Python 3.10+ from the extracted folder. Inspect the first command’s `TASK_PLANNED` response before running the second. Keep inputs unchanged. The CLI plans again on execution. Compare the plan and receipt `review_sha256` values. Use fresh output paths outside the verified folder.

```sh
python3 -I -B Pocket.py --goal "Build an analysis pack" --format csv --input examples/field-kit/visits.csv --plan
python3 -I -B Pocket.py --goal "Build an analysis pack" --format csv --input examples/field-kit/visits.csv --out ../visits.zip --receipt ../visits.json
```

For each other example, replace the `--out` and `--receipt` options with `--plan` to preview it first.

```sh
python3 -I -B Pocket.py --goal "Build a trip pack" --format gpx --input examples/field-kit/ridge.gpx --out ../trip.zip --receipt ../trip.json
python3 -I -B Pocket.py --goal "Build an agenda pack" --format ics --input examples/field-kit/studio.ics --out ../agenda.zip --receipt ../agenda.json
python3 -I -B Pocket.py --goal "Build an image pack" --format png --input examples/field-kit/checker.png --out ../image.zip --receipt ../image.json
```

## MCP over stdio

In an authorized local host, start `python3 -I -B MCPLaunch.py` from the extracted folder. Call `pocket_execute` with these arguments.

```json
{"mode":"plan","local_file":{"format":"csv","output":"analysis_zip","text":"Site,Units\nWest,7\nEast,5\n"}}
```

- Send content in `text`. Use UTF-8 text for CSV, GPX and ICS, or standard base64 without a data URL for PNG, XLSX and ODS. Paths and URLs are unsupported. For workbooks, optionally set `local_file.sheet` to a sheet name.
- Use `analysis_zip` for CSV, XLSX or ODS, `trip_zip` for GPX, `agenda_zip` for ICS and `image_zip` for PNG. See `tools/list` for single exports.
- On `TASK_PLANNED`, review the steps and outputs. Repeat the same request with `mode` set to `execute` and add `local_file.review` equal to the returned `review_sha256`. If the request changes, plan again.
- On `TASK_EXECUTED`, decode `artifact.file.file.base64` to bytes. Verify the length and SHA-256 against `artifact.file.bytes` and `artifact.file.sha256` before saving.

## Check the result

Compare the ZIP’s SHA-256 with the CLI’s printed `sha256` or the saved receipt’s `artifact.file.sha256`. Check that every step in `receipts` has `hash_verified` set to true. Extract into a fresh folder. Inside it, run `sha256sum -c SHA256SUMS.txt` where available. The included `manifest.json` links each file to the step that produced it. Hashes detect changes. Check the results against your source too.

## Limits and privacy

- Keep UTF-8 inputs under 32 KiB with room for JSON encoding. ZIP output is limited to 135 KiB. If a step exceeds its own limit, use a smaller sample or a single export.
- For CSV, use unique headers and up to 24 columns, 500 data rows and 4,000 cells. Try fewer than 16,000 characters for a pack. Analysis uses one sheet’s stored values. Keep workbooks within 23 KiB. Supported XLSX templates up to 45 KiB must compact to fit.
- GPX needs at least two track points per segment, up to 64 segments and 512 total points. Trip exports expose coordinates. **Trim ends** filters points around the endpoints but the remaining route may still identify a person. The sample is fictional.
- ICS supports up to 128 events. Export expanded occurrences in UTC with a `Z` suffix or use all-day dates with exclusive end dates. The agenda can include titles and locations. **Busy times only** omits these while revealing occupied times.
- Use a static, non-interlaced PNG up to 22 KiB. The pack uses a white background for transparency and samples up to 2,400 pixels.
- Keep requests, plans, receipts and reports private. They can contain source data and complete output files. A connected host can see what you send it. Review each file before sharing.
