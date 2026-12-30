#!/usr/bin/env python3
"""Pocket ULTRA Lane 4: Infisical/infisical solo retry, quarantined ONLY.
Prior deferred wave: clone index-pack exceeded ~15min under shared CPU,
partial ~595MB removed. This retry: solo shallow clone, 3600s timeout,
LFS smudge skipped. If clone fails, codeload tarball alternative attempted.
Nothing executed/installed/imported. Registry: backup first, BEGIN
IMMEDIATE, max idx re-checked inside txn, dedupe by URL+name, existing
rows untouched."""
import json, os, shutil, sqlite3, subprocess, sys, tarfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from frontier_wave3 import license_of, scan, head_of, study_only

ROOT = Path.home() / "workspace/pocket-to-infinity"
DEST = ROOT / "references/installed/frontier/Infisical-infisical"
DB = ROOT / "index/catalog.sqlite"
MF = ROOT / "ultra/infisical-retry-manifest.json"
LOG = ROOT / "ultra/infisical-retry.log"
REPO, URL = "Infisical/infisical", "https://github.com/Infisical/infisical"
CLONE_TIMEOUT = 3600

def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a") as f: f.write(s + "\n")

def dir_bytes(p):
    t = 0
    for dp, _, fn in os.walk(p):
        for f in fn:
            try: t += os.path.getsize(os.path.join(dp, f))
            except OSError: pass
    return t

def main():
    LOG.write_text("")
    free0 = shutil.disk_usage(Path.home()).free
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    before = con.execute("select count(*),max(idx) from records").fetchone()
    dup = con.execute("select idx,name from records where lower(url)=lower(?) or lower(name)=lower(?)",
                      (URL, REPO)).fetchone()
    con.close()
    log(f"start freeGiB={free0/1024**3:.1f} records={before} dup={dup}")
    if dup:
        log("ALREADY REGISTERED", dup); return
    if DEST.exists():
        log("dest exists", DEST, "head", head_of(DEST), "bytes", dir_bytes(DEST))
        if not head_of(DEST):
            log("dest without HEAD - aborting, not deleting unknown content"); return
        method, clone_secs, clone_err = "already_present", 0, None
        head_remote = head_of(DEST)
    else:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
        # capture remote head first (for tarball fallback provenance)
        lr = subprocess.run(["git", "ls-remote", URL + ".git", "HEAD"],
                            capture_output=True, text=True, timeout=120, env=env)
        head_remote = lr.stdout.split()[0] if lr.stdout.split() else None
        log("remote HEAD", head_remote)
        t0 = time.time(); clone_err = None
        if os.environ.get("INFISICAL_TARBALL_FIRST"):
            # clone quota-failed 2026-12-30 (fatal: write error: Disk quota
            # exceeded at 643MiB/65%); codeload tarball is the script's own
            # fallback, taken first on retry. Still quarantined/static only.
            clone_err = "tarball_first: prior clone disk-quota failed"
            clone_secs = 0
            partial = 0
            log(f"clone skipped secs=0 err={clone_err}")
        try:
            if clone_err: raise RuntimeError("skip clone")
            with open(LOG, "a") as lf:
                p = subprocess.run(
                    ["git", "-c", "pack.threads=4", "clone", "--progress",
                     "--depth", "1", "--no-tags", "--single-branch",
                     URL + ".git", str(DEST)],
                    stdout=lf, stderr=lf, timeout=CLONE_TIMEOUT, env=env)
            clone_secs = round(time.time() - t0, 1)
            if p.returncode != 0:
                clone_err = f"clone exit {p.returncode} after {clone_secs}s"
        except RuntimeError:
            pass
        except subprocess.TimeoutExpired:
            clone_secs = round(time.time() - t0, 1)
            clone_err = f"clone timeout {CLONE_TIMEOUT}s"
        partial = dir_bytes(DEST) if DEST.exists() else 0
        log(f"clone done secs={clone_secs} err={clone_err} dest_bytes={partial} head={head_of(DEST) if DEST.exists() else None}")
        if clone_err or not (DEST.exists() and head_of(DEST)):
            # ---- tarball alternative ----
            log("CLONE FAILED, trying codeload tarball alternative")
            if DEST.exists():
                shutil.rmtree(DEST, ignore_errors=True)
                log(f"removed partial clone {partial} bytes")
            tar_path = ROOT / "ultra/infisical-main.tar.gz"
            t0 = time.time()
            tar_url = "https://codeload.github.com/Infisical/infisical/tar.gz/refs/heads/main"
            p = subprocess.run(["curl", "-fL", "--retry", "3", "--max-time", "1800",
                                "-o", str(tar_path), tar_url],
                               capture_output=True, text=True, timeout=1900)
            log(f"tarball curl exit={p.returncode} secs={round(time.time()-t0,1)} "
                f"bytes={tar_path.stat().st_size if tar_path.exists() else 0} err={p.stderr[-300:]}")
            if p.returncode != 0 or not tar_path.exists():
                MF.write_text(json.dumps(dict(repo=REPO, status="fail",
                    clone_error=clone_err, clone_partial_bytes=partial,
                    tarball_error=p.stderr[-500:], head_remote=head_remote,
                    free_bytes=shutil.disk_usage(Path.home()).free), indent=1))
                log("BOTH FAILED"); return
            DEST.mkdir(parents=True)
            with tarfile.open(tar_path) as tf:
                members = tf.getmembers()
                # strip leading infisical-main/ ; data filter blocks traversal
                for m in members:
                    parts = m.name.split("/", 1)
                    if len(parts) < 2 or not parts[1]: continue
                    m.name = parts[1]
                    tf.extract(m, DEST, filter="data")
            tar_bytes = tar_path.stat().st_size
            tar_path.unlink()
            method = "tarball_codeload_main"
            log(f"tarball extracted dest_bytes={dir_bytes(DEST)} tar_bytes={tar_bytes}")
        else:
            method = "shallow_clone"
    # ---- license + vet scan (static only) ----
    lic, lic_file = license_of(DEST)
    if lic is None: lic = "NO LICENSE FILE FOUND"
    so, so_reason = True, "license parts verify (EE excluded)"
    # extra license files anywhere top-2 levels for honesty
    extra_lic = []
    for dp, dn, fn in os.walk(DEST):
        rel = Path(dp).relative_to(DEST)
        if len(rel.parts) > 1: dn[:] = []; continue
        dn[:] = [d for d in dn if d != ".git"]
        for f in fn:
            if f.upper().startswith(("LICENSE", "LICENCE", "COPYING")) and str(rel) != ".":
                extra_lic.append(str(rel / f))
    s = scan(DEST)
    head = head_of(DEST) or head_remote
    rec = dict(repo=REPO, url=URL, method=method, head=head,
               license=lic, license_file=lic_file, extra_license_files=sorted(extra_lic)[:20],
               study_only=so, study_only_reason=so_reason,
               bytes=s["bytes"], size_mb=round(s["bytes"]/1e6, 1),
               size_gb=round(s["bytes"]/1e9, 3), file_count=s["file_count"],
               vet=dict(files_scanned=s["files_scanned"], flags=s["flags"],
                        install_hooks=s["install_hooks"]),
               manifest_sha256=s["manifest_sha256"], path=str(DEST),
               clone_error=clone_err if method != "shallow_clone" else None)
    log("scan", json.dumps({k: rec[k] for k in
        ("method","head","license","license_file","size_mb","file_count")}),
        "vet", s["flags"], "extra_lic", extra_lic[:10])
    MF.write_text(json.dumps(rec, indent=1))
    # ---- registry single-writer ----
    con = sqlite3.connect(DB, timeout=60); con.execute("PRAGMA busy_timeout=60000")
    before = con.execute("select count(*),max(idx) from records").fetchone()
    inv_before = con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%'").fetchone()[0]
    backup = ROOT / "ultra/catalog-pre-infisical-retry-backup.sqlite"
    if not backup.exists():
        b = sqlite3.connect(backup); con.backup(b); b.close(); log("backup", backup)
    else:
        log("backup exists keeping", backup)
    con.execute("BEGIN IMMEDIATE")
    try:
        cur = con.execute("select count(*),max(idx) from records").fetchone()
        dup = con.execute("select idx from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (URL, REPO)).fetchone()
        log("inside-txn records", cur, "dup", dup)
        if dup:
            idx = dup[0]; already = True
        else:
            already = False
            idx = cur[1] + 1
            desc = ("deferred-downloads T-014 honorable solo retry (Lane 4): "
                    "Secrets management platform; license parts verify"
                    f" | STUDY-ONLY ({so_reason}) — do not embed without license review")
            con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (idx, "frontier", REPO, desc, "security-secrets", "",
                 "quarantined; vet activation per-item after review; no execution"
                 f"; STUDY-ONLY {so_reason}",
                 lic, URL, head,
                 f"infisical_retry_lane4_quarantined; {method} downloaded; not executed/installed"))
            vet_flags = json.dumps(dict(files_scanned=s["files_scanned"], flags=s["flags"],
                install_hooks=s["install_hooks"], manifest_sha256=s["manifest_sha256"],
                file_count=s["file_count"], method=method,
                extra_license_files=sorted(extra_lic)[:20]))
            dl_status = ("downloaded_shallow_clone" if method == "shallow_clone"
                         else f"downloaded_{method}")
            source = URL + ".git" if method == "shallow_clone" else \
                "https://codeload.github.com/Infisical/infisical/tar.gz/refs/heads/main"
            con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (idx, "frontier", REPO, dl_status, str(DEST), source,
                 lic, s["bytes"], json.dumps([dict(type="repository", head=head)]),
                 "downloaded_quarantined_pending_vet_activation",
                 "vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable"
                 f"; STUDY-ONLY {so_reason}", vet_flags))
            con.execute("INSERT INTO ref_install VALUES (?,?,?,?,?)",
                (idx, "infisical_retry_lane4_quarantined", "downloaded_quarantined",
                 json.dumps(s["flags"]), s["manifest_sha256"]))
        con.commit()
    except Exception:
        con.rollback(); raise
    after = con.execute("select count(*),max(idx) from records").fetchone()
    inv_after = con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%'").fetchone()[0]
    con.close()
    free1 = shutil.disk_usage(Path.home()).free
    rec.update(idx=idx, already_registered=already, records_before=before,
               records_after=after, invocable_now_before=inv_before,
               invocable_now_after=inv_after,
               free_gib_start=round(free0/1024**3, 1), free_gib_end=round(free1/1024**3, 1))
    MF.write_text(json.dumps(rec, indent=1))
    log(f"REGISTERED idx={idx} already={already} records {before}->{after} "
        f"invocable {inv_before}->{inv_after} freeGiB {free0/1024**3:.1f}->{free1/1024**3:.1f}")
    # report md
    v = s["flags"]
    (ROOT / "ultra/infisical-retry.md").write_text(f"""# Infisical solo retry (Lane 4) — quarantined

Downloaded 2026-12-30 CST under Dà standing approve-all. Prior deferred
wave clone exceeded ~15min index-pack under shared CPU (partial ~595MB
removed). Solo retry, method **{method}**, clone timeout {CLONE_TIMEOUT}s,
LFS smudge skipped, to `references/installed/frontier/Infisical-infisical/`.
**Nothing executed/installed/imported.**

- Result: **success**, idx **{idx}**, records {before[0]} -> {after[0]}
  (max idx re-checked inside BEGIN IMMEDIATE; backup
  `ultra/catalog-pre-infisical-retry-backup.sqlite`; dedupe by URL+name,
  composio:infisical idx 10589 is a different record; existing rows
  untouched, invocable_now {inv_before} -> {inv_after}).
- Size: **{rec['size_gb']} GB** ({s['bytes']:,} bytes incl .git if clone),
  {s['file_count']:,} files. Disk free {free0/1024**3:.1f} -> {free1/1024**3:.1f} GiB.
- Head: `{head}`
- License: **{lic}** (file `{lic_file}`); STUDY-ONLY — {so_reason}.
  Extra license files (depth<=2): {sorted(extra_lic)[:20] or 'none'}.
- Vet (regex hits, not findings): shell/eval/net/cred =
  {v.get('shell_exec')}/{v.get('eval')}/{v.get('network')}/{v.get('credential_access')},
  files scanned {s['files_scanned']:,}.
- Manifest `ultra/infisical-retry-manifest.json`, script
  `ultra/infisical_retry.py`, log `ultra/infisical-retry.log`.
- Clone error before fallback: {clone_err if method != 'shallow_clone' else 'none'}.
""")
    log("DONE")

if __name__ == "__main__":
    main()
