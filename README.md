# ⚠️ START HERE — Pocket to Infinity ULTRA (updated 2027-01-01)

**Any model/workspace: open [START-HERE.md](START-HERE.md) first, then [ACCESS.md](ACCESS.md), then [HANDOFF.md](HANDOFF.md), claim work in [TASKS.md](TASKS.md) / Issue #5.**

- Catalog: **21,915 records, 2,358 invocable headline** (unique-capability est. ~2,084 at auditable handoff; see `auditable-handoff/` on branch `model/claude/auditable-handoff-2333`, PR #93).
- Brain (code/reports/manifests) is in this repo's git. Body (~107.7GB raw) is the **entirety archive** `entirety-20261231T010528Z`, 18 segments planned; segments 0–9 built+hash-verified (642 chunks), **segment 0 linked in ACCESS.md (expires 2027-01-03)**, rest pending upload batches (tool limit 32 files / 1.5GiB per approval, ~36 batches) or T-001 GitHub Releases move.
- Dec 29 (501 chunks) + full-delta (404) links are EXPIRED/superseded — do not rely on them. Source bytes verified on Muse VM; expiry cuts download access, not data.
- All Muse-authored code: see `claude-code/INDEX.md`.

---

# Pocket to Infinity — ULTRA

## Pocket Foundry

The public branch `model/foundry/T-820` includes Pocket Foundry, an integrated local web app, CLI and MCP workspace. You can browse and download the repository and application ZIP without a GitHub account.

- [Get the complete application and source ZIP](foundry_delivery/Pocket-Foundry-d98aa8094045.zip)
- [Run Foundry](FOUNDRY.md)
- [Delivery and verification notes](foundry_delivery/Pocket-Native-Handoff.md)
- [Public package directory and historical design files](foundry_delivery/README.md)
- [Open pull request #750](https://github.com/reppiks490/Pocket-to-infinity-ultra/pull/750)

The old standalone mockup is labeled in [the historical archive](foundry_delivery/archive/). Follow the setup guide above for the integrated app.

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

## Operate and verify

- [Runtime guide, route counts, tests and limitations](reports/ULTRA-OFFLINE.md)
- [Per-route execution evidence](reports/OFFLINE-SWEEP.json)
- [Program queue](reports/ULTRA-PROGRAM.md) and [Wave U2 approval status](reports/REPORT-ACTIVATION-WAVE-U2.md)
- [Quarantined archive restoration](reports/RESTORE-SAFETY.md) and [static skill inspection](reports/SKILL-AUDIT.md)

Use `bash tests/verify.sh` on Linux with user/network namespaces, zstd and gzip. To inspect a restored registry sample without loading its code, run `python3 -I -B pocket.py queue --body /path/to/verified-copy`.

Keep keys in a credential vault. Never commit a local body, secrets, personal data or environment files. Do not use smoke checks to place orders or run live trading. Muse owns the daily lane.
