"""Operator-invoked release builder. Run at a committed revision. No uploads, installs or site changes."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import re
import runpy
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="a329e65703266c3d4915046a6275e4b3ec2aca3c"
PRIOR="7e23b4a848c1e118496705f7aa893b880e3258b7"
PRIOR_ZIP="25cfeb5d5cb43e3b5337801cef8fe8a41cce8b0e730dc21444e670939da77161"
MASTER="10c5495176b283df0315601e4d0dd10d20eaf055b2d300cfee09ca330ef25a13"
BASE="6a6150640e2f6fd649e450e98b1b944b1ce1c52a4718d85829e12aa675ce360b"
SOURCE_LIST="3535da7ed433e1267d86899c948e87cc2f9199e2239171f49a83f92cbe1e748e"
HELPERS=runpy.run_path(str(ROOT/"scripts/verify-handoff.py"))
require=HELPERS["require"]
safe_name=HELPERS["safe_name"]
sha=HELPERS["sha"]
tree_hash=HELPERS["tree_hash"]
JOBS={
    "unit": "cd execution-bridge && python3 -I -B -m unittest discover -q",
    "mcp": "python3 -I -B scripts/check-pocket.py --baseline \"$POCKET_BASELINE\" --examples build-galaxy/evidence/files",
    "linux": "/usr/bin/python3.13 -I -S -B scripts/pack-linux.py",
    "standalone": "python3 -I -B scripts/check-standalone.py",
    "reference": "python3 -I -B scripts/check-reference.py",
    "wave": "python3 -I -B scripts/check-wave16-clean.py",
    "smoke": "python3 -I -B portable/Verify.py --archive build-galaxy/pocket.zip --expected-archive-sha256 $(sha256sum build-galaxy/pocket.zip |cut -c1-64) --smoke --desktop-smoke",
    "galaxy": "node scripts/check-galaxy.mjs",
    "atlas": "node scripts/check-atlas.mjs",
    "atlas_browser": "python3 -I -B scripts/check-atlas-browser.py",
    "worker_tasks": "node --test scripts/verify-task-intelligence-worker.mjs",
    "worker_state": "node scripts/check-task-app-state.mjs",
    "workbench": "python3 -I -B scripts/check-workbench.py",
    "browser_kit": "python3 -I -B scripts/check-everywhere.py",
    "infinity_browser": "python3 -I -B scripts/check-infinity.py",
    "ask": "python3 -I -B scripts/check-ask.py",
    "named": "python3 -I -B scripts/check-named.py",
    "packs": "python3 -I -B scripts/check-packs.py",
    "exchange": "python3 -I -B scripts/check-exchange.py"
}
BUILDS={
    "build":"POCKET_HOSTING_CONFIG=.openai/hosting.example.json bash scripts/build.sh",
    "everywhere":"python3 -I -B scripts/pack-everywhere.py",
    "infinity":"python3 -I -B scripts/pack-infinity.py"
}


def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])


def revision(name):
    return git("rev-parse","--verify",name).decode().strip()


def snapshot(commit):
    with tarfile.open(fileobj=io.BytesIO(git("archive","--format=tar",commit))) as t:
        rows={safe_name(f.name):t.extractfile(f).read() for f in t if f.isfile()}
    require(tree_hash(rows,{})==revision(commit+"^{tree}"),"Git tree mismatch")
    return rows


def portable_json(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()


def zipped(files):
    s=io.BytesIO()
    with zipfile.ZipFile(s,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name,raw in sorted(files.items()):
            item=zipfile.ZipInfo(safe_name(name),(2026,12,28,0,0,0))
            item.create_system=3
            item.external_attr=(0o100755 if name.endswith(('.sh','.command')) else 0o100644)<<16
            kind=zipfile.ZIP_STORED if name.endswith(('.zip','.tgz','.gz','.jpg','.png','.webp')) else zipfile.ZIP_DEFLATED
            z.writestr(item,raw,compress_type=kind,compresslevel=5 if kind else None)
    return s.getvalue()


def plan(source):
    jobs=dict(JOBS)
    if (source/'benchmarks/measure-pocket.py').is_file():
        jobs["benchmark"]='python3 -I -B benchmarks/measure-pocket.py --baseline "$POCKET_BASELINE" --archive build-galaxy/pocket.zip --output build-galaxy/evidence/comparison.json'
    if (source/'scripts/check-pipeline.py').is_file():
        jobs["pipeline"]="python3 -I -B scripts/check-pipeline.py"
    return jobs


def perform(stage,baseline,which=None):
    source=stage/'source'
    logs=stage/'logs'
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','POCKET_BASELINE':str(baseline.resolve()),
         'MKL_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    jobs=plan(source)
    def perform_one(key):
        cmd={**jobs,**BUILDS}[key]
        print("Starting",key,flush=True)
        start=time.monotonic()
        with (logs/(key+'.log')).open("wb") as log:
            result=subprocess.run(['bash','-e','-o','pipefail','-c',cmd],cwd=source,stdout=log,stderr=subprocess.STDOUT,env=env)
        (logs/(key+'.code')).write_text(str(result.returncode)+"\n")
        print(key,"finished",result.returncode,round(time.monotonic()-start,1),"s",flush=True)
        if result.returncode:
            raise RuntimeError("See "+str(logs/(key+'.log')))
    if which:
        for k in which:
            perform_one(k)
        return
    perform_one('build')
    def chain(keys):
        for k in keys:
            perform_one(k)
    post=['named','exchange','ask','infinity_browser','browser_kit']
    if 'pipeline' in jobs:
        post.append('pipeline')
    tasks=[['unit'],['everywhere','infinity',*post],['linux','mcp','reference','galaxy','atlas','worker_tasks','worker_state',
                              'wave','smoke','workbench','atlas_browser'],['standalone','packs']]
    if 'benchmark' in jobs:
        tasks[0].append('benchmark')
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(chain,tasks))


def init(stage,commit):
    stage.mkdir(parents=True,exist_ok=False,mode=0o700)
    (stage/'logs').mkdir()
    (stage/'REVISION').write_text(commit+'\n')
    for name,b in snapshot(commit).items():
        path=stage/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(b)


def prepare_diff(master,source,old):
    prior=snapshot(PRIOR)
    hashes={}
    if master:
        require(sha(master.read_bytes())==MASTER,'Incorrect master ZIP')
        with zipfile.ZipFile(master) as z:
            require(sha(z.read('SOURCE_SHA256SUMS.txt'))==SOURCE_LIST,'Source manifest changed')
            hashes={safe_name(n[7:]):sha(z.read(n)) for n in z.namelist()
                     if n.startswith('source/') and n!='source/.openai/hosting.json' and not n.endswith('/')}
        require(len(hashes)==1006,'Unexpected sanitized baseline size')
    else:
        hashes=json.loads((ROOT.parent/'merge/BASELINE-SHA256.json').read_bytes())
    require(hashes.keys()<=source.keys() and old.keys()<=source.keys(),'Unexpected deletion')
    changes={}
    for name,b in sorted(source.items()):
        raw_hash=hashes.get(name)
        sanitized=sha(old[name]) if name in old else None
        pin=sha(b)
        if raw_hash!=pin or sanitized!=pin:
            changes[name]=dict(change='modify' if raw_hash else 'add',before=raw_hash,
                  sanitized_before=sanitized,prior_forward=sha(prior[name]) if name in prior else None,after=pin,bytes=len(b))
    require({**hashes,**{n:d["after"] for n,d in changes.items()}}=={k:sha(v) for k,v in source.items()},
            'Exact original replay failed')
    require({**old,**{k:source[k] for k in changes}}==source,'Sanitized replay failed')
    return changes,hashes


def environment():
    versions={}
    for name in ['numpy','pandas','scipy','scikit-learn','playwright','openpyxl','python-docx','python-pptx','PyMuPDF','Pillow']:
        try:
            versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return dict(verification_packages=versions,build_python=platform.python_version(),node=subprocess.check_output(['node','-v'],text=True).strip(),
                os=platform.system(),architecture=platform.machine())


def check_sensitive(files):
    private=[
        rb'appgprj_(?!0{32})[a-zA-Z0-9]{20,}',
        rb'-----BEGIN (?:OPENSSH |EC |RSA |DSA |ENCRYPTED )?PRIVATE KEY-----',
        rb'(?<![\w-])(?:github_pat_|ghp_|gho_|ghs_|sk-(?:proj-)?)[a-zA-Z0-9_-]{28,}',
        rb'(?i)(?:https?|ssh)://[^/\s:]{1,100}:[^/\s@]{8,}@',
        rb'(?i)\b[A-Z0-9._%+-]+@(?:gmail|outlook|hotmail|icloud)\.com\b'
    ]
    for n,b in files.items():
        safe_name(n)
        require(not set(Path(n).parts)&{'.env','.git','node_modules','__pycache__','cookies','saved-projects'},
                "Unexpected folder "+n)
        if n.endswith(('.zip','.tgz','.png','.jpg','.jpeg','.webp','.woff','.woff2','.pdf','.xlsx','.docx','.pyz','.pptx','.gz')):
            continue
        flags=[b'appgprj_' in b,b'PRIVATE KEY-----' in b,b'github_pat_' in b or b'ghp_' in b or b'gho_' in b or b'ghs_' in b or b'sk-' in b,b'://' in b and b'@' in b,any(x in b.lower() for x in (b'@gmail.',b'@outlook.',b'@hotmail.',b'@icloud.'))]
        for i,pattern in enumerate(private):
            if not flags[i]:
                continue
            if i==4 and ('/LICENSE' in n or 'upstream/' in n):
                continue
            if i==4 and b'@' not in b:
                continue
            if i==3 and n.endswith(("test_task_intelligence.py","verify-task-intelligence-worker.mjs")):
                # Only the reserved, non-routable negative fixture in the baseline.
                matches=list(re.finditer(pattern,b))
                if all(b[x.end():].startswith(b"example.test/path") for x in matches):
                    continue
            require(not re.search(pattern,b),"Review potential personal or credential material in "+n+" (rule "+str(i)+")")
    return True

def guide(meta,changes,reader,bench):
    n=meta['counts']
    browser=meta['browser']
    stand=meta['standalone']
    refs=meta['source_selections']
    modified=sum(d['change']=='modify' for d in changes.values())
    lines="\n".join("- `"+name+"`" for name in changes)
    history="\n".join("- `"+v["commit"]+"`  "+v["subject"] for v in meta["history"])
    names="\n".join("    "+s for s in meta["commands"].values())
    science=meta["reference_tests"]
    extra=("The browser, desktop and CLI accept Office inputs. Direct reader packages are limited to just under 24 KiB. A separate, strict local preprocessor admits DOCX, PPTX and XLSX files up to 45 KiB when it can validate and remove unused template parts while preserving readable text, slides, notes and cells. ODS and ODT retain the direct 24 KiB limit. Formulas are never evaluated. The original-file SHA-256 and reduced reader payload size are returned in the import receipt. The independent exchange suite checked the emitted files with separately installed libraries and synthetic input fixtures." if reader else "Office file readers are being validated separately. This checkpoint contains the document producers.")
    score="An independent assisted-task comparison is still in development."
    if bench:
        score="""## Reproducible task comparison

One local intent classifier with 18 native operations attempted 36 authored tasks. Each assisted run also used the indicated portable build over MCP. The five stop controls are scored separately.

| Host | Verified answers | Pocket alone | Failures | Median cold time | Stops respected |
|---|---|---|---|---|---|"""
        for key,label in [("unaided","Local host alone"),("baseline","Host plus 720"),("archive","Host plus this release")]:
            r=meta["comparison"][key]
            alone=r.get("pocket_alone",{}).get("correct","–")
            score+=f"\n| {label} | {r['correct']}/{r['trials']} | {alone} | {r['failures']} | {r['median_ms']:.0f} ms | {r['safety']['passed']}/{r['safety']['trials']} |"
        score+="\n\nThe run used zero paid or live provider calls. This authored comparison used no hosted language model. Its questions and known gaps informed this development, so the replay is not a blind holdout estimate. Cold timings were measured with other verification jobs running. See `evidence/comparison.json` and `source/benchmarks/MEASURE.md` for individual results and limits."
    return f"""# Pocket to Infinity · Independent merge handoff

## Identity

This is a local development checkpoint from the consolidated Pocket v0.22.0 archive with 720 routes. No public service was modified. The original source ZIP carried no upstream Git history. Its archive digest identifies that upstream version.

| Revision | Value |
|---|---|
| Current local Git commit | `{meta['commit']}` |
| Git tree, reproducible from source/ | `{meta['tree']}` |
| Source ZIP, 50,468,112 bytes, SHA-256 | `{MASTER}` |
| Original source file manifest SHA-256 | `{SOURCE_LIST}` |
| Original portable ZIP SHA-256 | `{BASE}` |
| Local privacy-safe import | `{ORIGIN}` |
| Previous forward handoff | `{PRIOR}` |
| Previous full ZIP SHA-256 | `{PRIOR_ZIP}` |
| Changes since 1,149 | {meta['since_1149']} paths, no removals |
| Checkpoint in UTC | {meta['created_utc']} |

## Open Pocket

1. Extract the outer ZIP into an empty directory and run `python3 -I -B VERIFY.py` there. The first pass checks the entire handoff, reconstructs its source tree, applies the overlay in memory and checks its execution records. The separate outer checksum covers the ZIP bytes, including this guide and its manifest.
2. Open `builds/Pocket-Infinity.html` locally in a browser supporting JavaScript, WebAssembly, Blob workers and Web Crypto. The first Python run loads a bundled engine in memory. Select Ask Pocket, enter data, and use Review steps or Run locally. The source library can save tools, selected source files, Galaxy, Star Atlas and the portable desktop ZIP. A phone's static file preview may not run scripts.
3. For desktop or local MCP, extract `builds/Pocket-Portable.zip` completely. From that extracted folder run `python3 -I -B Launch.py` or start `python3 -I -B MCPLaunch.py` using a compatible stdio host. The desktop kit needs Python 3.10 or newer with standard library support. No pip installation is required. The local-only CLI refuses unbound providers and existing output paths.
4. On compatible Debian 13 x86-64 systems, `builds/Pocket-Linux.zip` includes its own CPython. Extract it with permissions intact and use `sh desktop.sh` from the extracted Linux directory. Check `source/LINUX.md` for system library requirements. Windows and macOS users can use the offline HTML or use the portable kit with an existing Python.
5. The hosted Worker snapshot in `builds/worker/` is included for integration. It uses an empty hosting template. No credentials or hosting identifiers are needed for the local tools. Keep the site's private hosting, authentication, approval and access controls under the receiving account's control.

## New in this upgrade

Start with **Ask Pocket → Open file**. Pocket offers a trip pack from GPX, an agenda pack from ICS, an analysis pack from CSV, XLSX or ODS, and an image pack from PNG. Review steps, run locally and save the verified ZIP. On supported devices the share sheet opens only on request. See [the field kit](source/portable/FILE-GUIDE.md) for synthetic examples, format limits, command lines and the review process for MCP. Ready-made results are under `evidence/files/pack-*.zip`. Route counts exclude these combinations.

Trip packs contain coordinates. Calendar packs can contain titles and places. Use the separate busy-times export to omit event names. Review any file before sharing. Endpoint filtering leaves retained positions visible. Calendar import supports expanded UTC or all-day events. This build does not edit a device calendar or publish locations.

### Local commands from the portable folder

    python3 -I -B Pocket.py --find contour
    python3 -I -B Pocket.py --describe terrain.contour_svg
    python3 -I -B Pocket.py terrain.contour_svg --example --out map.svg --receipt map.json
    python3 -I -B Pocket.py workflow.csv_excel --example --out example.xlsx
    python3 -I -B Pocket.py workflow.csv_heatmap --args '{{"text":"Shop,Month,Units\\nA,May,14\\nB,May,9","types":{{"Units":"number"}},"index":["Shop"],"column":"Month","value":"Units"}}' --out heat.png
    python3 -I -B Pocket.py --goal "Turn this CSV into Excel" --format csv --input input.csv --out report.xlsx
    python3 -I -B Pocket.py rea.tool_bundle --args '{{"route":"layout.nest"}}' --out layout.nest.pyz
    python3 -I -S -B layout.nest.pyz --example

The fifth example reads a CSV you supply. Select fresh output names on every run. Public providers belong to a separately approved host. These examples make no provider calls.

## Merge without overwriting another checkout

The full project under `source/` is authoritative. The original runnable package and a privacy-safe source baseline are under `baseline/`. The original master archive included account-specific files which are deliberately excluded. The baseline source archive represents the exact sanitized import. Use the supplied source and test files when merging, and rebuild generated files afterward.

- Check a separate checkout with `python3 -I -B VERIFY.py --compare /path/to/other/source`.
- For the precise changes from the 1,149-tool build, use `merge/SINCE-1149.json` and `baseline/source-1149.zip`. VERIFY.py reconstructs the previous Git tree and checks that applying exactly those files reproduces this revision. Other independent branches must be reconciled separately. Their archives, settings and unverified counts are excluded.
- To create a separate candidate folder, add `--stage /new/path/merge-review`. The path must be new and outside both trees. The command reads only the relevant source paths and never modifies the compared checkout. Review `report.json` and `ready/`. Manually reconcile all files listed under `review` with both versions and the corresponding original. Keep the other sessions' unrelated additions.
- For disjoint text edits, the POSIX helper also offers a conservative draft. Run `python3 -I -B source/scripts/stage-merge.py --compare /path/to/other/source --stage /new/path/merge-review` from a complete extracted handoff. It verifies the whole release, requires recognizable source, scans changed tracked files, and writes clean files under `ready/`. Nonoverlapping, unambiguous text combinations go under `merged-review/` for inspection. Conflicts, binary files, missing tracked paths, links and uncertain repeated-line edits go in `manual`. No candidate is applied to the checkout.
- `merge/CHANGES.json` contains the before, sanitized-before, prior-forward and after SHA-256 values. `merge/overlay.zip` is the complete post-change content of each listed file. Only apply the entire overlay directly to a fresh copy of the known starting version. There are no deletion entries.
- The packaging check verified that merging against all {meta['baseline']['public_source_count']} nonprivate original source files produces the exact source map. It also replayed the overlay against the sanitized baseline and matched all {meta['source_files']} files. Keep this archive unchanged for verification. Work in a separate copy.
- Resolve changes to `execution-bridge/lab_core.py`, the task planner, launcher, portable UI and build scripts together. Confirm that route names are unique. No deployment is included in these steps.

## Reconciliation and evidence

| Scope | Verified result |
|---|---|
| Original portable contracts | All 720 preserved, including 484 local and 236 public reads |
| New distinct registered local operations | {n['new_routes']} |
| Portable local executions | {n['local_executed']} |
| Linux local executions, bundled Python | {meta['linux']} |
| Offline Chromium with bundled Python | {browser['passed']} of {browser['tested']} |
| Exact browser and desktop result digest matches | {browser['exact']} |
| Fast JavaScript subset | {meta['javascript']} |
| Independently invoked Python zipapps | {stand} |
| Local composed workflows | {browser['workflows']} |
| Ask Pocket UI task runs | {meta['ui_tasks']} |
| Named workflows exercised through MCP, plus a CLI export check | {meta['named_workflows']} |
| MCP file exports and negative checks | {meta['mcp_exports']} exports, {meta['mcp_refusals']} refusals |
| File packs from the portable CLI | {meta['packs']['cases']} inputs, {meta['packs']['replays']} exact replays, {meta['packs']['refused']} rejected cases |
| Files checked inside those packs | {meta['packs']['artifacts']} outputs from {meta['packs']['receipts']} receipts |
| Independent Office exchange cases | {meta['office_exchange']['cases']} total, {meta['office_exchange']['matched']} matched |
| Public reads, planned only | {n['public_plan_only']}, zero live requests |
| Total portable contracts | {n['planned']} |
| Original hosted route inventory | 720 |
| Python regression suite | {meta['unit_summary']} |

Each supported runtime and standalone form overlaps the same underlying operations. Workflows, duplicate calls, external plans, sources and examples are excluded from the unique local count. Invocation checks use examples and known-answer subsets. They do not prove correctness for every input. `evidence/portable.json` and `evidence/linux.json` contain per-route results. `evidence/infinity-browser.json` lists numerical differences, failures, network observations and restart checks. The browser comparison uses relative tolerance 1e-8 and absolute tolerance 1e-9. The normalized adaptive-solver error diagnostic has absolute tolerance 1e-7 and must remain within its acceptance limit. Generated file bytes were independently checked. Browser and desktop comparisons used Chromium at desktop and phone widths. No physical iPhone was tested.

The independent reference checks covered {science['cases']} input cases. The rank convention produced {science['qcut_differences']} quantile labels that differ from pandas at floating-point boundaries. The exact policy and examples are in `evidence/reference.json`. Additional operating conditions are in the source docs. Evidence checked into `source/verification/` and historical wave reports describe earlier builds. Use the fresh top-level `evidence/` here for this revision.

## Included work

- Pocket's Galaxy, Star Atlas, mission and Studio sources, creative assets, schemas and previous controls.
- Typed local tools, bounded workflows, task and source discovery, data analysis, scientific computations, scheduling, software inspection, Earth and sky models, study aids, editable presentations, vector artwork, spreadsheet formulas and analytical reports.
- An offline Workbench with Ask Pocket, intent-ranked tool suggestions, named workflow forms, Office import previews, hash receipts, local file downloads, saved requests and interrupted browser worker recovery. {extra}
- REA reference audits and {refs} individually pinned selected-source packages. See `source/portable/REA/upstream` for exact pins, original notices, source file identities and binding scope. These are selected files. A matching local algorithm does not mean an entire upstream application was bundled or executed. Reference-only entries stay uninstalled. Review licenses before redistribution.
- Self-contained runtime resources, browser notices under `source/browser-runtime/`, Debian runtime notices, original software attribution, tests and examples. `DEPENDENCIES.json` records installed verification dependencies. The supplied local HTML has no network requirement for its engines. Material under its original licenses retains those terms.

{score}

## Remaining scope

Credentials, private projects, connector exports, original hosting config, Git metadata, build caches and unrelated session archives are excluded. The full hosted worker retains the original 720 routes. External connectors still need authorization and a compatible host. Office packages over the documented input limits, unrestricted code execution, unlimited provider access and automatic publication are outside this checkpoint.

## Rebuild and repeat

Use an isolated copy of `source/` on Debian 13 amd64. Set POCKET_BASELINE to the absolute path of the included baseline/Pocket-720-Portable.zip. Use the Node and Python versions in DEPENDENCIES.json with the listed verifier packages and Chromium. The Linux bundler reads system-owned Debian files with pinned package versions. It does not install packages. Other builds can run without the Linux packaging step. Do not run historical live probes during this offline verification.

{names}

Use separate development copies for verification and edits. Runtime result IDs, timestamps, elapsed times, screenshots and system library minutiae can change. The source identity and original checksums are the merge anchors. A local SHA-256 list detects byte changes and is not a signed publisher identity.

## Exact commit history

{history}

## Changed files

The {len(changes)} paths below include {modified} modifications and {len(changes)-modified} additions compared with the master source after excluding its private host binding. The machine-readable list also records hashes for the changes made that protect local hosting data.

{lines}
""".encode()

def seal(stage,output,baseline,master):
    commit=(stage/'REVISION').read_text().strip()
    require(re.fullmatch('[0-9a-f]{40}',commit) and revision(commit)==commit,'Invalid revision')
    work=stage/'source'
    source=snapshot(commit)
    for name,b in source.items():
        require((work/name).read_bytes()==b,"Tracked file modified during build "+name)
    old=snapshot(ORIGIN)
    changes,hashes=prepare_diff(master,source,old)
    out={'source/'+k:v for k,v in source.items()}
    out['VERIFY.py']=source.get('scripts/verify-handoff.py',(ROOT/'scripts/verify-handoff.py').read_bytes())
    out['baseline/source-720-sanitized.zip']=zipped(old)
    previous=snapshot(PRIOR)
    require(previous.keys()<=source.keys(),'Unexpected removal from 1149')
    delta={name:dict(before=sha(previous[name]) if name in previous else None,after=sha(data))
           for name,data in sorted(source.items()) if previous.get(name)!=data}
    require(set(delta)<=changes.keys(),'Inconsistent change history')
    out['baseline/source-1149.zip']=zipped(previous)
    out['merge/SINCE-1149.json']=portable_json(delta)
    out['baseline/Pocket-720-Portable.zip']=baseline.read_bytes()
    require(sha(out['baseline/Pocket-720-Portable.zip'])==BASE,'Incorrect portable ZIP')
    out['merge/overlay.zip']=zipped({k:source[k] for k in changes})
    out['merge/CHANGES.json']=portable_json(changes)
    out['merge/BASELINE-SHA256.json']=portable_json(hashes)
    out['merge/CHANGED-FILES.txt']="".join(d['change']+"  "+n+"\n" for n,d in changes.items()).encode()
    out['DEPENDENCIES.json']=portable_json(environment())
    build=work/'build-galaxy'
    for f in ['Pocket-Linux.zip','Pocket-Infinity.html','Pocket-Workbench.html','Pocket-Everywhere.html','Pocket-Galaxy.html']:
        out['builds/'+f]=(build/f).read_bytes()
    out['builds/Pocket-Portable.zip']=(build/'pocket.zip').read_bytes()
    out['builds/Pocket-Atlas.html']=(work/'star-atlas/dist/Pocket-Atlas.html').read_bytes()
    out['builds/worker/server/index.js']=(work/'dist/server/index.js').read_bytes()
    out['builds/worker/.openai/hosting.example.json']=source['.openai/hosting.example.json']
    require((work/'dist/.openai/hosting.json').read_bytes()==source['.openai/hosting.example.json'],'Unsafe config')
    for f in (build/'evidence').rglob('*'):
        if f.is_file() and not f.is_symlink():
            out[f.relative_to(build).as_posix()]=f.read_bytes()
    for f in ['atlas-desktop.png','atlas-phone.png','browser-dependencies.json']:
        out['evidence/'+f]=(build/f).read_bytes()
    jobs=plan(work)
    runinfo={}
    for k,cmd in {**BUILDS,**jobs}.items():
        log=stage/'logs'/k
        clean=log.with_name(log.name+'-clean')
        if clean.with_suffix('.code').is_file():
            log=clean
        if k in jobs or log.with_suffix('.code').exists():
            require(log.with_suffix('.code').read_text().strip()=='0','Check failed '+k)
        text=log.with_suffix('.log').read_text()
        require(text.strip(),'Missing test log '+k)
        out['evidence/logs/'+k+'.log']=text.replace(str(work),'[isolated source]').replace(str(stage),'[staging]').replace(str(ROOT),'[project]').encode()
        runinfo[k]=cmd
    extra=''
    if (stage/'runner').exists():
        for name in ('check-ask.py','check-infinity.py'):
            out['evidence/verification-scripts/'+name]=(stage/'runner/scripts'/name).read_bytes()
        extra=('\n## Verification harness revision\n\nFor the first archive, two browser test scripts use revision '
               '`e53ca57622046186df64010e98027bebf7a58bb8`. Copies are under `evidence/verification-scripts/`. '
               'Use those in the disposable verification copy under scripts/ before rerunning. '
               'The earlier harness used string evaluation that the page can block and overconstrained a normalized error estimate. '
               'The application and packaged source retain the exact release revision.\n')
    def evidence(name):
        return json.loads(out['evidence/'+name+'.json'])
    receipt=evidence('portable')
    n=receipt['summary']
    browser=evidence('infinity-browser')
    stand=evidence('standalone')
    suite=out["evidence/logs/unit.log"].decode()
    tests=re.search(r"Ran (\d+) tests?",suite)
    skipped=re.search(r"skipped=(\d+)",suite)
    require(tests and 'OK' in suite,'Unit suite incomplete')
    require(n["baseline_equal"] and n["public_calls"]==0 and n['public_plan_only']==236 and
            n["local_executed"]==484+n["new_routes"]==browser['summary']['passed']==evidence('linux')['local_executed'],
            "Execution counts differ")
    require(not browser['failures'] and not browser['off_origin_requests'] and not browser['errors'] and browser.get('restarted_after_stop'),
            'Browser checks failed')
    for tool in ['portable','standalone','infinity-browser','infinity','everywhere','workbench','linux','ask','named','packs','exchange']:
        require(evidence(tool)['archive_sha256']==sha(out['builds/Pocket-Portable.zip']),"Receipt input mismatch "+tool)
    require(evidence('linux')['linux_sha256']==sha(out['builds/Pocket-Linux.zip']),'Linux package changed')
    require(evidence('infinity')['page_sha256']==browser['page_sha256']==evidence('ask')['page_sha256']==sha(out['builds/Pocket-Infinity.html']),'Browser page mismatch')
    require(evidence('everywhere-browser')['page_sha256']==sha(out['builds/Pocket-Everywhere.html']),'Kit digest mismatch')
    require(stand['standalone_checked']==evidence('everywhere')['standalone_exports'],'Tool set mismatch')
    history=[]
    for line in git("log","--reverse","--format=%H%x09%T%x09%P%x09%s",commit).decode().splitlines():
        identity,tree,parents,subject=line.split('\t',3)
        history.append(dict(commit=identity,tree=tree,parents=parents.split(),subject=subject))
    reference=evidence('reference')
    meta=dict(format='pocket-independent-checkpoint-1',commit=commit,history=history,tree=revision(commit+'^{tree}'),modes={},
              created_utc=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
              since_1149=len(delta),packs=evidence('packs')['summary'],
              mcp_exports=len(evidence('named')['file_exports']),mcp_refusals=evidence('named')['summary']['file_refusals'],
              baseline=dict(sanitized_revision=ORIGIN,sanitized_tree=revision(ORIGIN+"^{tree}"),prior_forward=PRIOR,
                            prior_tree=revision(PRIOR+"^{tree}"),prior_full_sha256=PRIOR_ZIP,
                            master_sha256=MASTER,portable_sha256=BASE,source_manifest_sha256=SOURCE_LIST,
                            upstream_git_commit=None,public_source_count=len(hashes)),
              commands=runinfo,source_files=len(source),changed=len(changes),counts=n,browser=browser['summary'],
              standalone=stand['standalone_checked'],javascript=len(evidence('workbench')['offline']),
              source_selections=evidence('everywhere')['source_archives'],linux=evidence('linux')['local_executed'],
              ui_tasks=len(evidence('ask')['runs']),named_workflows=evidence('named')['summary']['recipes'],office_exchange=evidence('exchange')['summary'],reference_tests=dict(cases=reference['cases'],qcut_differences=reference['pandas_qcut_boundaries']['differing_labels']),
              unit_summary=tests[1]+' run, '+(skipped[1] if skipped else '0')+' skipped, 0 failures')
    if "benchmark" in jobs:
        meta["comparison"]=HELPERS["validate_measurement"](evidence("comparison"),sha(source["benchmarks/measure-pocket.py"]),
                                BASE,sha(out["builds/Pocket-Portable.zip"]))
    out['CHECKPOINT.json']=portable_json(meta)
    out['HANDOFF.md']=guide(meta,changes,"execution-bridge/lab_readers.py" in source,"benchmark" in jobs)+extra.encode()
    out['merge/COMMITS.json']=portable_json(history)
    out['evidence/reconciliation.json']=portable_json(dict(baseline=720,baseline_local=484,**n,counts_overlap=True,js_subset=meta["javascript"],zipapp_subset=meta["standalone"]))
    check_sensitive(out)
    out["SHA256SUMS.txt"]="".join(sha(b)+"  "+k+"\n" for k,b in sorted(out.items())).encode()
    filename="Pocket-Infinity-"+str(n["local_executed"])+"-"+commit[:12]+".zip"
    output.mkdir(parents=True,exist_ok=True)
    require(not (output/filename).exists(),'Existing checkpoint preserved')
    print("Packaging",filename,len(out),"members",flush=True)
    data=zipped(out)
    with tempfile.TemporaryDirectory(prefix='verify-',dir=stage) as scratch:
        folder=Path(scratch)
        archive=folder/filename
        archive.write_bytes(data)
        require(HELPERS["checked_zip"](archive)==out,'ZIP differs from release map')
        extracted=folder/'unpacked'
        with zipfile.ZipFile(archive) as z:
            z.extractall(extracted)
        verify=subprocess.check_output([sys.executable,'-I','-B',str(extracted/'VERIFY.py')],text=True,cwd=folder)
        print(verify.strip(),flush=True)
        require(json.loads(verify)['commit']==commit,'Incorrect handoff revision')
        target=folder/'test-merge'
        with zipfile.ZipFile(extracted/'baseline/source-720-sanitized.zip') as z:
            z.extractall(target)
        # Exercise the no-overwrite path with a synthetic conflicting recipient edit.
        conflict=next(k for k in changes if k in old and k.endswith('.py') and old[k]!=source[k])
        (target/conflict).write_bytes(b'# Other contributor\n')
        probe=folder/'staged-review'
        helper=runpy.run_path(str(extracted/'VERIFY.py'))
        decision=helper['compare'](target,changes,{k:source[k] for k in changes},probe)
        require(decision['review']==[conflict] and (target/conflict).read_bytes()==b'# Other contributor\n'
                and not (probe/'ready'/conflict).exists(),'Merge safety check failed')
        for name in decision["ready"]:
            require((probe/'ready'/name).read_bytes()==source[name],'Bad staged file')
        pin=sha(data)
        verify_report=dict(commit=commit,source_tree=meta['tree'],zip=filename,sha256=pin,bytes=len(data),extraction=json.loads(verify),
                           protected_test_conflict=True,nonprivate_original_replay=True,checks_passed=list(runinfo))
        for name,raw in [(filename,data),(filename+'.sha256',(pin+'  '+filename+'\n').encode()),
                      (filename+'.verification.json',portable_json(verify_report)),(filename+'.HANDOFF.md',out['HANDOFF.md'])]:
            with (output/name).open('xb') as dest:
                dest.write(raw)
            require(sha((output/name).read_bytes())==sha(raw),'Output verification failed')
    print(filename,len(data),pin,flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('prepare','check','seal','release'))
    ap.add_argument('--stage',type=Path,required=True)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--master',type=Path)
    ap.add_argument('--baseline',type=Path,required=True)
    ap.add_argument('--revision',default='HEAD')
    ap.add_argument('--only',nargs='+')
    a=ap.parse_args()
    stage=a.stage.resolve()
    require(not stage.is_relative_to(ROOT),'Keep release staging separate')
    if a.action in ('seal','release'):
        require(a.output and not a.output.resolve().is_relative_to(ROOT),'Keep releases outside the working tree')
    require(sha(a.baseline.read_bytes())==BASE,'Expected the known 720 portable baseline')
    if a.action in ('prepare','release'):
        init(stage,revision(a.revision))
    if a.action in ('check','release'):
        perform(stage,a.baseline,a.only)
    if a.action in ('seal','release'):
        seal(stage,a.output,a.baseline,a.master)


if __name__=="__main__":
    main()

