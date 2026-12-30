#!/usr/bin/env python3
"""ULTRA Phase3 frontier wave 2: shallow-clone queued top-50 repos, quarantine,
hash-manifest + static vet scan (occurrence counts), register in Pocket.
NOTHING downloaded is executed/installed/imported. No GitHub writes."""
import json, os, re, shutil, sqlite3, subprocess, hashlib, sys, time
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
FRONTIER = ROOT / "references/installed/frontier"
REG = ROOT / "ultra/phase3-frontier-registry.jsonl"
MANIFEST = ROOT / "ultra/phase3-frontier-wave2-manifest.json"
DB = ROOT / "index/catalog.sqlite"
MAX_CUMULATIVE = 20 * 1024**3  # stop well before +50GB guardrail
MIN_FREE = 45 * 1024**3        # stop before 40G-free hard review

VET = {
 'shell_exec': r'\b(os\.system|subprocess\.(run|Popen|call)|child_process|execSync|spawnSync)\b',
 'eval': r'\b(eval\(|exec\(|pickle\.load|yaml\.load\()',
 'network': r'\b(requests\.(get|post)|urllib\.request|fetch\(|axios\.|http\.request)\b',
 'credential_access': r'(os\.environ|process\.env|getenv|\.aws/credentials|\.ssh/)',
 'install_hook': r'"(preinstall|postinstall|prepare)"\s*:',
}
VET_RE = {k: re.compile(v) for k, v in VET.items()}
SCAN_EXT = ('.py','.js','.ts','.tsx','.jsx','.sh','.json','.toml','.rs','.go','.cpp','.c','.h','.java','.rb','.yml','.yaml')

def head_of(path):
    git = path / '.git'
    try:
        h = (git / 'HEAD').read_text().strip()
        if h.startswith('ref:'):
            ref = h[4:].strip()
            f = git / ref
            if f.exists(): return f.read_text().strip()
            pr = git / 'packed-refs'
            if pr.exists():
                for line in pr.read_text(errors='ignore').splitlines():
                    if line.endswith(' ' + ref): return line.split()[0]
            return None
        return h
    except OSError:
        return None

def license_of(path):
    cands = []
    for p in sorted(path.iterdir()):
        if p.is_file() and re.match(r'(?i)(LICENSE|LICENCE|COPYING)(\..*)?$', p.name):
            cands.append(p)
    for p in cands:
        t = p.read_text(errors='ignore')[:6000]
        checks = [
            (r'GNU AFFERO GENERAL PUBLIC LICENSE\s*\n?\s*Version 3', 'AGPL-3.0'),
            (r'GNU LESSER GENERAL PUBLIC LICENSE\s*\n?\s*Version 3', 'LGPL-3.0'),
            (r'GNU LESSER GENERAL PUBLIC LICENSE\s*\n?\s*Version 2\.1', 'LGPL-2.1'),
            (r'GNU GENERAL PUBLIC LICENSE\s*\n?\s*Version 3', 'GPL-3.0'),
            (r'GNU GENERAL PUBLIC LICENSE\s*\n?\s*Version 2', 'GPL-2.0'),
            (r'Apache License\s*\n?\s*Version 2\.0', 'Apache-2.0'),
            (r'Mozilla Public License Version 2\.0', 'MPL-2.0'),
            (r'BSD 3-Clause', 'BSD-3-Clause'),
            (r'BSD 2-Clause', 'BSD-2-Clause'),
            (r'\bMIT License\b', 'MIT'),
            (r'Business Source License', 'BSL-1.1'),
            (r'Elastic License 2\.0', 'Elastic-2.0'),
            (r'\bISC License\b', 'ISC'),
            (r'The Unlicense', 'Unlicense'),
            (r'Boost Software License', 'BSL-1.0-boost'),
            (r'Python Software Foundation License', 'PSF-2.0'),
            (r'Zope Public License', 'ZPL-2.1'),
            (r'Eclipse Public License', 'EPL'),
            (r'GNU AFFERO', 'AGPL'),
            (r'GNU GENERAL PUBLIC LICENSE', 'GPL'),
            (r'Apache License', 'Apache'),
        ]
        for pat, name in checks:
            if re.search(pat, t):
                return name + ' (from LICENSE file)', p.name
        # short custom license: first non-empty line as hint
        first = next((l.strip() for l in t.splitlines() if l.strip()), '')
        return f'present_unclassified: {first[:80]} (from {p.name})', p.name
    return None, None

def scan(path):
    flags = {k: 0 for k in VET}; scanned = 0; hooks = []
    total_bytes = 0; file_count = 0; manifest_lines = []
    for dp, dn, fn in os.walk(path):
        dn[:] = [d for d in dn if d not in ('.git', 'node_modules', '__pycache__')]
        for f in sorted(fn):
            fp = Path(dp) / f
            try:
                if fp.is_symlink():
                    rel = str(fp.relative_to(path)); target = os.readlink(fp)
                    manifest_lines.append(f"{rel}\0symlink\0{target}")
                    file_count += 1; continue
                size = fp.stat().st_size
            except OSError:
                continue
            total_bytes += size; file_count += 1
            rel = str(fp.relative_to(path))
            h = hashlib.sha256()
            try:
                with open(fp, 'rb') as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b''):
                        h.update(chunk)
            except OSError:
                continue
            manifest_lines.append(f"{rel}\0{size}\0{h.hexdigest()}")
            if f.endswith(('.sh',)) or f in ('package.json','setup.py','Dockerfile') or 'hooks' in rel.split('/'):
                if len(hooks) < 20: hooks.append(rel)
            if not f.endswith(SCAN_EXT) or size > 512_000:
                continue
            try: txt = fp.read_text(errors='ignore')
            except OSError: continue
            scanned += 1
            for k, rx in VET_RE.items():
                flags[k] += len(rx.findall(txt))
    manifest_sha = hashlib.sha256(('\n'.join(sorted(manifest_lines)) + '\n').encode()).hexdigest()
    # include .git size in bytes (on-disk footprint)
    git_bytes = 0
    for dp, dn, fn in os.walk(path / '.git'):
        for f in fn:
            try: git_bytes += os.path.getsize(os.path.join(dp, f))
            except OSError: pass
    return dict(files_scanned=scanned, flags=flags, install_hooks=hooks,
                bytes=total_bytes + git_bytes, worktree_bytes=total_bytes,
                file_count=file_count, manifest_sha256=manifest_sha)

def main():
    rows = [json.loads(l) for l in REG.read_text().splitlines() if l.strip()]
    queued = [r for r in rows if r['status'] == 'queued_not_downloaded']
    print(f"queued={len(queued)}", flush=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    existing_urls = {(r[0] or '').lower().rstrip('/').removesuffix('.git')
                     for r in con.execute("select url from records where url is not null")}
    existing_names = {(r[0] or '').lower() for r in con.execute("select name from records")}
    total_before = con.execute("select count(*) from records").fetchone()[0]
    max_idx = con.execute("select max(idx) from records").fetchone()[0]
    con.close()
    print(f"pocket_before={total_before} max_idx={max_idx}", flush=True)

    results = []; failures = []; cumulative = 0
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1')
    for r in queued:
        repo = r['repo']; url = r['url']
        if url.lower() in existing_urls or repo.lower() in existing_names:
            failures.append(dict(repo=repo, error='DUPLICATE vs Pocket registry — skipped'))
            print(f"SKIP-DUP {repo}", flush=True); continue
        dest = FRONTIER / repo.replace('/', '-')
        free = shutil.disk_usage(Path.home()).free
        if free < MIN_FREE or cumulative > MAX_CUMULATIVE:
            failures.append(dict(repo=repo, error=f'DISK GUARDRAIL free={free/1e9:.1f}GB cumulative={cumulative/1e9:.2f}GB — stopped'))
            print("DISK GUARDRAIL STOP", flush=True); break
        if not (dest / '.git').exists():
            if dest.exists():
                failures.append(dict(repo=repo, error='dest exists without .git — skipped'))
                print(f"SKIP-EXISTS {repo}", flush=True); continue
            t0 = time.time()
            p = subprocess.run(['git', 'clone', '--depth', '1', '--no-tags', '--single-branch',
                                url + '.git', str(dest)],
                               capture_output=True, text=True, timeout=900, env=env)
            if p.returncode != 0:
                err = (p.stderr or p.stdout)[-500:]
                failures.append(dict(repo=repo, error=err.strip()))
                print(f"FAIL {repo}: {err.strip()[-200:]}", flush=True)
                if '429' in err or 'rate limit' in err.lower():
                    print("429 HARD STOP", flush=True); break
                # clean partial clone dir created by git on failure (only if no .git HEAD)
                if dest.exists() and not head_of(dest):
                    shutil.rmtree(dest, ignore_errors=True)
                continue
            print(f"cloned {repo} in {time.time()-t0:.0f}s", flush=True)
        else:
            print(f"already cloned {repo} (resume)", flush=True)
        lic, lic_file = license_of(dest)
        if lic is None:
            lic = (r['license'] + ' (registry, no LICENSE file found)') if r.get('license') not in (None, 'unverified') else 'NO LICENSE FILE FOUND — all rights reserved by default; study-only'
        s = scan(dest)
        cumulative += s['bytes']
        copyleft = bool(re.search(r'\b(A?GPL|LGPL|MPL|EPL)\b', lic))
        rec = dict(rank=r['rank'], repo=repo, url=url, path=str(dest), head=head_of(dest),
                   license=lic, license_file=lic_file, copyleft_study_only=copyleft,
                   stars=r['stars'], category=r['category'], score=r['score'], why=r['why'],
                   vet=dict(files_scanned=s['files_scanned'], flags=s['flags'],
                            install_hooks=s['install_hooks'], bytes=s['bytes']),
                   manifest_sha256=s['manifest_sha256'], file_count=s['file_count'],
                   bytes=s['bytes'])
        results.append(rec)
        print(f"  {repo} lic={lic} copyleft={copyleft} MB={s['bytes']/1e6:.1f} files={s['file_count']} head={str(rec['head'])[:12]} cumGB={cumulative/1e9:.2f}", flush=True)
        MANIFEST.write_text(json.dumps(dict(results=results, failures=failures,
            cumulative_bytes=cumulative, pocket_before=total_before), indent=1))

    # --- register ---
    backup = ROOT / 'ultra/catalog-pre-frontier-wave2-backup.sqlite'
    if not backup.exists():
        shutil.copy2(DB, backup)
    con = sqlite3.connect(DB)
    cur_max = con.execute("select max(idx) from records").fetchone()[0]
    next_idx = cur_max + 1
    registered = []
    for rec in results:
        dup = con.execute("select idx from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (rec['url'], rec['repo'])).fetchone()
        if dup:
            rec['idx'] = dup[0]; rec['already_registered'] = True; registered.append(rec); continue
        idx = next_idx; next_idx += 1; rec['idx'] = idx
        desc = f"ULTRA Phase3 frontier wave2 score {rec['score']}: {rec['why']} | stars {rec['stars']} (2026-12-29 read)"
        if rec['copyleft_study_only']:
            desc += " | COPYLEFT — study/reference only, do not embed without license review"
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx, 'frontier', rec['repo'], desc, rec['category'], '',
             'quarantined; vet activation per-item after review; no execution in Phase3'
             + ('; COPYLEFT study-only' if rec['copyleft_study_only'] else ''),
             rec['license'], rec['url'], rec['head'],
             'frontier quarantined wave2; shallow clone downloaded; not executed/installed'))
        vet_flags = json.dumps(dict(files_scanned=rec['vet']['files_scanned'], flags=rec['vet']['flags'],
            install_hooks=rec['vet']['install_hooks'], manifest_sha256=rec['manifest_sha256'],
            file_count=rec['file_count']))
        con.execute("INSERT OR REPLACE INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx, 'frontier', rec['repo'], 'downloaded_shallow_clone', rec['path'],
             rec['url'] + '.git', rec['license'], rec['bytes'],
             json.dumps([dict(type='repository', head=rec['head'])]),
             'downloaded_quarantined_pending_vet_activation',
             'vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable'
             + ('; COPYLEFT study-only' if rec['copyleft_study_only'] else ''), vet_flags))
        con.execute("INSERT OR REPLACE INTO ref_install VALUES (?,?,?,?,?)",
            (idx, 'frontier_phase3_quarantined', 'downloaded_quarantined',
             json.dumps(rec['vet']['flags']), rec['manifest_sha256']))
        registered.append(rec)
    con.commit()
    total_after = con.execute("select count(*) from records").fetchone()[0]
    con.close()

    # update phase3 registry jsonl statuses
    by_repo = {r['repo']: r for r in registered}
    for r in rows:
        if r['repo'] in by_repo:
            rec = by_repo[r['repo']]
            r.update(status='downloaded_quarantined_pending_vet_activation',
                     installed_path=rec['path'], head=rec['head'], bytes=rec['bytes'],
                     manifest_sha256=rec['manifest_sha256'], vet_flags=rec['vet']['flags'],
                     license=rec['license'], pocket_idx=rec['idx'], wave=2,
                     copyleft_study_only=rec['copyleft_study_only'])
    REG.write_text('\n'.join(json.dumps(r) for r in rows) + '\n')
    MANIFEST.write_text(json.dumps(dict(results=registered, failures=failures,
        cumulative_bytes=cumulative, pocket_before=total_before, pocket_after=total_after,
        free_bytes_after=shutil.disk_usage(Path.home()).free), indent=1))
    print(f"DONE downloaded={len(registered)} failures={len(failures)} GB={cumulative/1e9:.2f} pocket {total_before}->{total_after}", flush=True)

if __name__ == '__main__':
    main()
