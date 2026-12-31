# Pocket to Infinity — ULTRA

**Start with [HANDOFF.md](HANDOFF.md).** Pocket combines a local tool registry, typed computations and an offline MCP server. The large artifact library and the catalog database are separate from this Git checkout. Their availability depends on the owner's current release snapshot.

## Use a fresh clone

The checkout includes **83 first-party offline tools**. Use a trusted Python 3.11+ and Node.js 22+ on PATH. No pip, npm, account, model or database setup is needed for the offline set.

```sh
python3 -I -B pocket.py doctor
python3 -I -B pocket.py suggest "compare forecast accuracy using RMSE"
python3 -I -B pocket.py get ultra.validation.point
python3 -I -B pocket.py invoke ultra.validation.point --run --args '{"actual":[10,12],"predicted":[9,13]}'
python3 -I -B pocket.py workflow - < examples/compare.json
python3 -I -B pocket.py workflow - --run < examples/compare.json
```

The example point forecast has mean absolute error 1, root mean squared error 1 and zero mean error. For host integration, launch `python3 -I -B /absolute/path/to/pocket.py mcp` over stdio. It exposes only the local computation gateways.

## Create a matched study

Run `python3 -I -B pocket.py study demo --lite` to generate a mobile report, a
review checklist, an editable diagram and a task timeline from a synthetic
release review. Omit `--lite` for editable Word and Excel files with the optional
Office packages. See [the study guide](portable_study/README.md) for input
examples, CI checks and the separate `study mcp` local server.

## Operate and verify

- [Runtime guide, route counts, tests and limitations](reports/ULTRA-OFFLINE.md)
- [Per-route execution evidence](reports/OFFLINE-SWEEP.json)
- [Program queue](reports/ULTRA-PROGRAM.md) and [Wave U2 approval status](reports/REPORT-ACTIVATION-WAVE-U2.md)
- [Quarantined archive restoration](reports/RESTORE-SAFETY.md) and [static skill inspection](reports/SKILL-AUDIT.md)

Use `bash tests/verify.sh` on Linux with user/network namespaces, zstd and gzip. To inspect a restored registry sample without loading its code, run `python3 -I -B pocket.py queue --body /path/to/verified-copy`.

Keep keys in a credential vault. Never commit a local body, secrets, personal data or environment files. Do not use smoke checks to place orders or run live trading. Muse owns the daily lane.
