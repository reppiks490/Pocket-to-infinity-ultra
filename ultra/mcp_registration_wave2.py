#!/usr/bin/env python3
"""Pocket ULTRA Lane 2: MCP manifest spam-filtered registration wave 2.
Filter: corr==2 AND (curated awesome-list overlap [non-bulk-scraper] OR
smithery/glama+official), real GitHub repo, no exact/basename dup, no x402
pay-per-call. Bulk scrapers TensorBlock/MobinX mirroring official registry
do NOT count as independent corroboration. Download top-30 scored quarantined
shallow; nothing executed/installed/imported. Single-writer registration:
backup, BEGIN IMMEDIATE, dedupe inside txn, idx from current max."""
import collections, json, os, re, shutil, sqlite3, subprocess, sys
from pathlib import Path
ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
DL = ROOT / "references/downloads"
BULK = {'awesome:TensorBlock/awesome-mcp-servers', 'awesome:MobinX/awesome-mcp-list'}
GENERIC_BASE = {'harbor', 'core', 'skill'}
MAX_TOTAL_DL = 2_500_000_000
MAX_REPO = 300_000_000

def srcs(x): return [s for s in str(x.get('source', '')).split(';') if s]
def curated(x): return [a for a in srcs(x) if a.startswith('awesome:') and a not in BULK]

man = json.load(open(ROOT / 'ultra/discovery-mcp-awesome-manifest.json'))
stats = collections.Counter()
stats['manifest_total'] = len(man)
corr = collections.Counter(len(srcs(x)) for x in man)
stats['corr_ge3_wave1'] = sum(v for k, v in corr.items() if k >= 3)
stats['corr1_single_source_held'] = corr[1]
corr2 = [x for x in man if len(srcs(x)) == 2]
stats['corr2_reviewed'] = len(corr2)
sel = [x for x in corr2 if curated(x) or
       (set(srcs(x)) & {'smithery:public-listing', 'glama:public-listing'}
        and 'official-mcp-registry' in srcs(x))]
stats['bulk_only_corroboration_held'] = len(corr2) - len(sel)
stats['curated_slice'] = len(sel)

con0 = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
names0 = {r[0].lower() for r in con0.execute("select name from records") if r[0]}
urls0 = {r[0].lower().rstrip('/').removesuffix('.git')
         for r in con0.execute("select url from records where url is not null and url<>''")}
inv_before = con0.execute(
    "select count(*) from invoke_registry where invoke_status like 'invocable_now%' "
    "or invoke_status='public_api_no_key'").fetchone()[0] + 1000
rec_before = con0.execute("select count(*),max(idx) from records").fetchone()
con0.close()

keep = []
for x in sel:
    base = x['name'].split('/')[-1].lower()
    if x['name'].lower() in names0 or str(x.get('url', '')).lower().rstrip('/').removesuffix('.git') in urls0:
        stats['filtered_exact_dup'] += 1; continue
    if base in names0 and base not in GENERIC_BASE:
        stats['filtered_basename_dup'] += 1; continue
    if 'github.com' not in str(x.get('url', '')):
        stats['filtered_no_real_repo'] += 1; continue
    if 'x402' in str(x.get('description', '')).lower():
        stats['filtered_x402_pay_per_call'] += 1; continue
    keep.append(x)
stats['keep_after_spam_filter'] = len(keep)
print(dict(stats), 'records_before', rec_before, 'invocable_before', inv_before, flush=True)

KW = {'finance':5,'stock':5,'market':4,'trading':5,'fred':5,'sec':4,'edgar':5,'search':3,
      'browser':3,'memory':3,'database':3,'data':2,'quant':5,'crypto':2,'news':3,
      'research':3,'pdf':2,'excel':2,'postgres':3,'sql':3}
def score(x):
    s = 0; txt = (x['name'] + ' ' + x['category'] + ' ' + str(x['description'])).lower()
    for k, v in KW.items():
        if k in txt: s += v
    if 'official-mcp-registry' in srcs(x): s += 4
    if len(curated(x)) >= 2: s += 3
    if x['category'] in ('quant', 'data', 'apis'): s += 4
    if re.search(r'superset|juicefs|manticore|jitsu|librechat|transformers|llama|posthog', txt): s -= 20
    return s

top = sorted(keep, key=score, reverse=True)[:30]
downloads = {}  # name -> (path, bytes, note)
total_dl = 0
env = dict(os.environ, GIT_LFS_SKIP_SMUDGE='1', GIT_TERMINAL_PROMPT='0')
for x in top:
    dest = DL / x['name'].replace('/', '-')
    if dest.exists() and any(dest.iterdir()):
        sz = sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())
        downloads[x['name']] = (str(dest), sz, 'already_present')
        print('DL exists', x['name'], sz, flush=True); continue
    if total_dl > MAX_TOTAL_DL:
        downloads[x['name']] = (None, 0, 'deferred_total_cap'); continue
    try:
        r = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', 'clone', '--depth', '1',
                            '--no-tags', '--single-branch', x['url'], str(dest)],
                           capture_output=True, text=True, timeout=120, env=env)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        downloads[x['name']] = (None, 0, 'clone_timeout_120s_removed')
        print('DL timeout', x['name'], flush=True); continue
    if r.returncode != 0 or not dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
        downloads[x['name']] = (None, 0, 'clone_failed: ' + r.stderr.strip()[-200:])
        print('DL fail', x['name'], r.stderr.strip()[-200:], flush=True); continue
    sz = sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())
    if sz > MAX_REPO:
        shutil.rmtree(dest, ignore_errors=True)
        downloads[x['name']] = (None, 0, f'deferred_size_{sz}_removed')
        print('DL oversize removed', x['name'], sz, flush=True); continue
    total_dl += sz
    downloads[x['name']] = (str(dest), sz, 'cloned_quarantined')
    print('DL ok', x['name'], sz, 'total', total_dl, flush=True)

# --- registration, single-writer ---
con = sqlite3.connect(DB, timeout=120)
con.execute("PRAGMA busy_timeout=120000")
backup = ROOT / "ultra/catalog-pre-mcp-wave2-backup.sqlite"
if backup.exists():
    backup = ROOT / "ultra/catalog-pre-mcp-wave2-backup-2.sqlite"
b = sqlite3.connect(backup); con.backup(b); b.close()
print('backup', backup, flush=True)
con.execute("BEGIN IMMEDIATE")
nxt = con.execute("select max(idx) from records").fetchone()[0] + 1
start_idx = nxt
added = dup_txn = dl_added = 0
try:
    for x in keep:
        name, url = x['name'], str(x.get('url') or '')
        if con.execute("select 1 from records where lower(name)=lower(?) or "
                       "(lower(url)=lower(?) and url<>'')", (name, url)).fetchone():
            dup_txn += 1; continue
        kind = 'mcp' if (x['category'].startswith('mcp')
                         or 'official-mcp-registry' in srcs(x)) else 'frontier'
        dl_path, dl_bytes, dl_note = downloads.get(name, (None, 0, 'not_in_top_batch'))
        if dl_path:
            blocker = ("quarantined download; activation vet + LICENSE verification pending; "
                       "not keyless-verified - provider API key/OAuth may be required if it "
                       "wraps a third-party service")
            status = 'downloaded_quarantined_pending_vet_activation'
            dl_added += 1
        else:
            blocker = ("catalog only; quarantined download + activation vet + LICENSE "
                       "verification pending; not keyless-verified - provider API key/OAuth "
                       "may be required if it wraps a third-party service")
            if dl_note not in ('not_in_top_batch',):
                blocker += f"; download note: {dl_note}"
            status = 'known_oss_package_or_mcp_server_downloadable'
        desc = f"mcp-wave2: {x.get('description', '')}"[:900]
        lic = str(x.get('license') or 'unknown')
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (nxt, kind, name, desc, x['category'], '', blocker[:500], lic, url, '',
                     f"mcp registration wave2 2026-12-30; corroborated curated "
                     f"({x['source']}); {'downloaded quarantined' if dl_path else 'catalog only'}; "
                     f"not executed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (nxt, kind, name,
                     'downloaded_quarantined' if dl_path else 'metadata_only_catalog',
                     dl_path or '', url, lic, int(dl_bytes or 0),
                     json.dumps([dict(type='mcp-wave2', source=x['source'],
                                      category=x['category'],
                                      popularity=str(x.get('popularity'))[:200],
                                      download_note=dl_note)]),
                     status, blocker[:600],
                     json.dumps(dict(source='mcp-registration-wave2',
                                     corroboration=srcs(x),
                                     spam_filter='curated_overlap+real_repo+no_dup+no_x402'))))
        nxt += 1; added += 1
    con.commit()
except Exception:
    con.rollback(); raise
after = con.execute("select count(*),max(idx) from records").fetchone()
inv_after = con.execute(
    "select count(*) from invoke_registry where invoke_status like 'invocable_now%' "
    "or invoke_status='public_api_no_key'").fetchone()[0] + 1000
con.close()
result = dict(stats=stats, records_before=rec_before, records_after=after,
              idx_range=[start_idx, nxt - 1], added=added, dup_in_txn=dup_txn,
              downloaded_registered=dl_added, downloaded_bytes_new=total_dl,
              invocable_before=inv_before, invocable_after=inv_after,
              downloads={k: v for k, v in downloads.items()},
              top30=[x['name'] for x in top], backup=str(backup))
json.dump(result, open(ROOT / 'ultra/mcp-registration-wave2-manifest.json', 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in result.items() if k != 'downloads'}, indent=1, default=str))
