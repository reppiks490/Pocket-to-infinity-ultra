# Infisical solo retry (Lane 4) — quarantined

Downloaded 2026-12-30 CST under Dà standing approve-all. Prior deferred
wave clone exceeded ~15min index-pack under shared CPU (partial ~595MB
removed). Solo retry, method **tarball_codeload_main**, clone timeout 3600s,
LFS smudge skipped, to `references/installed/frontier/Infisical-infisical/`.
**Nothing executed/installed/imported.**

- Result: **success**, idx **16401**, records 16400 -> 16401
  (max idx re-checked inside BEGIN IMMEDIATE; backup
  `ultra/catalog-pre-infisical-retry-backup.sqlite`; dedupe by URL+name,
  composio:infisical idx 10589 is a different record; existing rows
  untouched, invocable_now 1273 -> 1273).
- Size: **1.511 GB** (1,511,323,150 bytes incl .git if clone),
  19,233 files. Disk free 69.2 -> 64.9 GiB.
- Head: `df67841ad3fd9031e1ac5359d9e3cb6171b0fb7a`
- License: **MIT (from LICENSE file)** (file `LICENSE`); STUDY-ONLY — license parts verify (EE excluded).
  Extra license files (depth<=2): none.
- Vet (regex hits, not findings): shell/eval/net/cred =
  30/166/137/369,
  files scanned 12,316.
- Manifest `ultra/infisical-retry-manifest.json`, script
  `ultra/infisical_retry.py`, log `ultra/infisical-retry.log`.
- Clone error before fallback: tarball_first: prior clone disk-quota failed.

## Completion note (2026-12-30 ~16:21 CST)

Completed under Dà's explicit 15:16 CT authorization to continue the
Infisical clone after the export lane committed. The 67MB partial was
deleted; a fresh shallow clone then failed at 643MiB/65% with
`fatal: write error: Disk quota exceeded` (parallel-lane pressure; git
cleaned the partial, registry untouched at 16,400). Retry used the
script's own codeload-tarball fallback first
(`INFISICAL_TARBALL_FIRST=1`, added to `infisical_retry.py`): tarball
1,165,801,221 bytes extracted to 1,511,323,150 bytes / 19,233 files,
tarball deleted after extraction. Static license/vet scan only;
nothing executed, installed, or imported. Registered idx **16401**,
invoke_status `downloaded_quarantined_pending_vet_activation`
(verified in records/invoke_registry/ref_install; invocable_now
unchanged 1,273). License MIT per root LICENSE, STUDY-ONLY pending
EE-parts verification. Disk free 64.9 GiB at registration, 65G after.
Repo not pushed.
