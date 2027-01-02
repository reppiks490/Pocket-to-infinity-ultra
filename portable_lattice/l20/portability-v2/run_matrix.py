"""L20-G literal offline direct-runtime matrix. Only exact reviewed archives run."""
import hashlib
import io
import json
import os
from pathlib import Path,PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parent
RUNTIMES=(("py312","/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12","3.12.16"),
          ("py313","/usr/bin/python3.13","3.13.5"))
LOCALES=(("c","C"),("utf8","C.UTF-8"))
ZONES=(("utc","UTC"),("chicago","America/Chicago"))
MAX_MEMBER=2*1024*1024
MAX_EXPANDED=8*1024*1024
sha=lambda raw:hashlib.sha256(raw).hexdigest()
PROBE="""import datetime,json,locale,os,platform,sys,time
initial=locale.setlocale(locale.LC_CTYPE,None)
configured=locale.setlocale(locale.LC_ALL,'')
time.tzset()
print(json.dumps({'version':platform.python_version(),'implementation':platform.python_implementation(),'system':platform.system(),'release':platform.release(),'machine':platform.machine(),'distribution':platform.freedesktop_os_release().get('PRETTY_NAME'),'ctype_initial':initial,'locale_configured':configured,'utf8_mode':sys.flags.utf8_mode,'filesystem_encoding':sys.getfilesystemencoding(),'stdout_encoding':sys.stdout.encoding,'tzname':list(time.tzname),'january_local':datetime.datetime.fromtimestamp(1735689600).isoformat(),'july_local':datetime.datetime.fromtimestamp(1751328000).isoformat(),'environment':{k:os.environ.get(k) for k in ('LC_ALL','LANG','TZ','PATH')}},sort_keys=True))
"""

def source_index():
    raw=(ROOT/'SOURCE_INDEX.json').read_bytes()
    if sha(raw)!=INDEX_PIN:raise ValueError('Source index digest mismatch.')
    return json.loads(raw)['archives']

def verified(raw,pin):
    if len(raw)!=pin['bytes'] or sha(raw)!=pin['sha256']:raise ValueError('Source archive SHA/size mismatch.')
    files={};paths={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)!=len(pin['members']) or sum(i.file_size for i in infos)>MAX_EXPANDED:
            raise ValueError('Source inventory size mismatch.')
        for i in infos:
            n=i.filename
            if (i.orig_filename!=n or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',n) or
                any(p in ('.','..') for p in n.split('/')) or len(n)>240 or
                stat.S_IFMT(i.external_attr>>16)!=stat.S_IFREG or i.flag_bits&1 or
                i.compress_type not in (0,8) or i.file_size>MAX_MEMBER):
                raise ValueError('Unsafe archive member.')
            parts=n.split('/')
            for j in range(1,len(parts)+1):
                p='/'.join(parts[:j]);key=p.casefold();kind='file' if j==len(parts) else 'dir'
                old=paths.get(key)
                if old and (old!=(p,kind) or kind=='file'):raise ValueError('Archive collision.')
                paths[key]=(p,kind)
            data=z.read(i)
            if len(data)!=i.file_size:raise ValueError('Expanded member mismatch.')
            files[n]=data
    if {n:{'bytes':len(d),'sha256':sha(d)} for n,d in files.items()}!=pin['members']:
        raise ValueError('Exact member inventory mismatch.')
    return files

def input_bytes(directory):
    if directory.is_symlink() or not directory.is_dir():raise ValueError('Invalid source directory.')
    out=[]
    for pin in source_index():
        p=directory/pin['name']
        if p.is_symlink() or not p.is_file() or p.stat().st_size!=pin['bytes']:
            raise ValueError('Source absent or nonregular.')
        with p.open('rb') as f:raw=f.read(pin['bytes']+1)
        verified(raw,pin)
        out.append((pin,raw))
    return out

def invoke(exe,args,dest,env,data=None):
    try:
        p=subprocess.run([exe,'-B','-E','-s',*args],cwd=dest,env=env,input=data,capture_output=True,timeout=180)
        return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as e:
        return 124,e.stdout or b'',e.stderr or b'TIMEOUT'

def sanitized(raw,root):
    return raw.decode('utf-8','replace').replace(str(root),'<fresh-cell>')

def cell(spec,pins):
    (rid,exe,version),(lid,lang),(zid,zone)=spec
    ident=f'{rid}-{lid}-{zid}'
    env={'LC_ALL':lang,'LANG':lang,'TZ':zone,'PATH':os.defpath}
    with tempfile.TemporaryDirectory(prefix='l20-g-'+ident+'-') as tmp:
        root=Path(tmp)
        rc,out,err=invoke(exe,['-c',PROBE],root,env)
        if rc or err:raise ValueError('Runtime environment probe failed.')
        probe=json.loads(out)
        if probe['version']!=version or probe['system']!='Linux' or probe['environment']!=env:
            raise ValueError('Runtime probe mismatch.')
        results=[]
        for pin,raw in pins:
            ident_pack=pin['id'];spec=next(x for x in FIXED if x['id']==ident_pack)
            dest=root/ident_pack;dest.mkdir()
            files=verified(raw,pin)
            for n,d in files.items():
                file=dest.joinpath(*PurePosixPath(n).parts);file.parent.mkdir(parents=True,exist_ok=True)
                with file.open('xb') as f:f.write(d)
                if file.read_bytes()!=d:raise ValueError('Fresh extraction readback mismatch.')
            rc,stdout,stderr=invoke(exe,['-m','unittest','-v',*spec['tests']],dest,env)
            combined=stdout+stderr;m=re.findall(rb'^Ran (\d+) tests? in ',combined,re.MULTILINE)
            count=int(m[0]) if len(m)==1 else None
            passed=rc==0 and count==spec['methods'] and combined.rstrip().endswith(b'OK')
            test={'exit_code':rc,'observed_methods':count,'expected_methods':spec['methods'],'passed':passed,
                  'stdout_sha256':sha(stdout),'stderr_sha256':sha(stderr),'transcript':sanitized(combined,root)}
            fixtures=[]
            for src,expected in spec['fixtures']:
                rc,out,err=invoke(exe,['-m',spec['module']],dest,env,files[src])
                exact=rc==0 and not err and out==files[expected]
                fixtures.append({'input':src,'expected':expected,'input_sha256':sha(files[src]),
                   'expected_stdout_sha256':sha(files[expected]),'actual_stdout_sha256':sha(out),'stderr_sha256':sha(err),
                   'exit_code':rc,'exact_match':exact,'stderr':sanitized(err,root),'stdout_bytes':len(out)})
            results.append({'id':ident_pack,'source_sha256':pin['sha256'],'tests':test,'fixtures':fixtures})
        return {'cell':ident,'runtime_probe':probe,'packs':results}

def main():
    if len(sys.argv)!=3:raise SystemExit('usage: run_matrix.py EXACT_L20_E_ARCHIVES_DIRECTORY NEW_MATRIX_JSON')
    directory,out=map(Path,sys.argv[1:])
    if out.exists():raise ValueError('Refuse overwriting evidence.')
    pins=input_bytes(directory)
    specs=[(r,l,z) for r in RUNTIMES for l in LOCALES for z in ZONES]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(cell,s,pins) for s in specs];cells=[]
        for f in futures:
            c=f.result();cells.append(c)
            print(c['cell'],sum(p['tests']['passed'] for p in c['packs']),sum(f['exact_match'] for p in c['packs'] for f in p['fixtures']),flush=True)
    tests=[p['tests'] for c in cells for p in c['packs']]
    fixtures=[f for c in cells for p in c['packs'] for f in p['fixtures']]
    counts={'cells':len(cells),'successful_suite_executions':sum(t['passed'] for t in tests),
            'successful_repeated_method_executions':sum(t['observed_methods'] for t in tests if t['passed']),
            'successful_exact_fixture_comparisons':sum(f['exact_match'] for f in fixtures),
            'distinct_existing_methods':sum(x['methods'] for x in FIXED),'distinct_cli_fixtures':sum(len(x['fixtures']) for x in FIXED),
            'failed_suite_executions':sum(not t['passed'] for t in tests),'failed_fixture_comparisons':sum(not f['exact_match'] for f in fixtures)}
    report={'schema':'lattice-l20-g-matrix-v1','claim_comment':8245042016,'starting_main':'a95d82db1019157b0c17f49c13caba6b03be8b21',
            'source_index_sha256':INDEX_PIN,'scope':'direct Linux Python 3.12.16/3.13.5 × C/C.UTF-8 × UTC/America/Chicago; exact reviewed synthetic source ZIPs',
            'counts':counts,'cells':cells}
    with out.open('x',encoding='utf-8') as file:json.dump(report,file,sort_keys=True,indent=2);file.write('\n')
    print(json.dumps(counts,sort_keys=True))
    return 0 if counts['successful_repeated_method_executions']==1544 and counts['successful_exact_fixture_comparisons']==176 and counts['successful_suite_executions']==152 else 2

INDEX_PIN='74790944192487a649f6039900652e280cdad027bbf102b193e18e080aae445e'
FIXED=({'id': 'L01-B', 'module': 'portable_lattice.l01.chunks.schema_chunks', 'tests': ['portable_lattice.l01.chunks.test_chunks'], 'methods': 6, 'fixtures': [('portable_lattice/l01/chunks/example.produce.json', 'portable_lattice/l01/chunks/example.produce.expected.json'), ('portable_lattice/l01/chunks/example.merge.json', 'portable_lattice/l01/chunks/example.merge.expected.json')]}, {'id': 'L02-B', 'module': 'portable_lattice.l02.replay.replay_delta', 'tests': ['portable_lattice.l02.replay.test_replay_delta'], 'methods': 11, 'fixtures': [('portable_lattice/l02/replay/example.json', 'portable_lattice/l02/replay/example.expected.json')]}, {'id': 'L03-B', 'module': 'portable_lattice.l03.multi.multi_coverage', 'tests': ['portable_lattice.l03.multi.test_multi'], 'methods': 9, 'fixtures': [('portable_lattice/l03/multi/example.json', 'portable_lattice/l03/multi/example.expected.json')]}, {'id': 'L04-B', 'module': 'portable_lattice.l04.timeline.visibility_timeline', 'tests': ['portable_lattice.l04.timeline.test_visibility_timeline'], 'methods': 16, 'fixtures': [('portable_lattice/l04/timeline/example.json', 'portable_lattice/l04/timeline/example.expected.json')]}, {'id': 'L05-B', 'module': 'portable_lattice.l05.continuity.continuity', 'tests': ['portable_lattice.l05.continuity.test_continuity'], 'methods': 11, 'fixtures': [('portable_lattice/l05/continuity/example.json', 'portable_lattice/l05/continuity/example.expected.json')]}, {'id': 'L06-B', 'module': 'portable_lattice.l06.strata.stratum_audit', 'tests': ['portable_lattice.l06.strata.test_stratum_audit'], 'methods': 6, 'fixtures': [('portable_lattice/l06/strata/example.json', 'portable_lattice/l06/strata/example.expected.json')]}, {'id': 'L07-B', 'module': 'portable_lattice.l07.impact.impact_audit', 'tests': ['portable_lattice.l07.impact.test_impact'], 'methods': 10, 'fixtures': [('portable_lattice/l07/impact/example.json', 'portable_lattice/l07/impact/example.expected.json')]}, {'id': 'L08-B', 'module': 'portable_lattice.l08.compose.crosswalk_compose', 'tests': ['portable_lattice.l08.compose.test_crosswalk_compose'], 'methods': 15, 'fixtures': [('portable_lattice/l08/compose/example.json', 'portable_lattice/l08/compose/example.expected.json')]}, {'id': 'L09-B', 'module': 'portable_lattice.l09.capacity.capacity_audit', 'tests': ['portable_lattice.l09.capacity.test_capacity_audit'], 'methods': 11, 'fixtures': [('portable_lattice/l09/capacity/example.json', 'portable_lattice/l09/capacity/example.expected.json')]}, {'id': 'L10-B', 'module': 'portable_lattice.l10.bounds.eligibility_bounds', 'tests': ['portable_lattice.l10.bounds.test_eligibility_bounds'], 'methods': 5, 'fixtures': [('portable_lattice/l10/bounds/example.json', 'portable_lattice/l10/bounds/example.expected.json')]}, {'id': 'L11-B', 'module': 'portable_lattice.l11.stability.stability_audit', 'tests': ['portable_lattice.l11.stability.test_stability'], 'methods': 9, 'fixtures': [('portable_lattice/l11/stability/example.json', 'portable_lattice/l11/stability/example.expected.json')]}, {'id': 'L12-B', 'module': 'portable_lattice.l12.balanced.balanced_panel', 'tests': ['portable_lattice.l12.balanced.test_balanced_panel'], 'methods': 16, 'fixtures': [('portable_lattice/l12/balanced/example.json', 'portable_lattice/l12/balanced/example.expected.json')]}, {'id': 'L13-B', 'module': 'portable_lattice.l13.delta.dictionary_delta', 'tests': ['portable_lattice.l13.delta.test_dictionary_delta'], 'methods': 6, 'fixtures': [('portable_lattice/l13/delta/example.json', 'portable_lattice/l13/delta/example.expected.json')]}, {'id': 'L14-B', 'module': 'portable_lattice.l14.chunks.chunk_transport', 'tests': ['portable_lattice.l14.chunks.test_chunk_transport'], 'methods': 12, 'fixtures': [('portable_lattice/l14/chunks/example.split.json', 'portable_lattice/l14/chunks/example.split.expected.json'), ('portable_lattice/l14/chunks/example.assemble.json', 'portable_lattice/l14/chunks/example.assemble.expected.json')]}, {'id': 'L15-C', 'module': 'portable_lattice.l15.wildcard.wildcard_shape', 'tests': ['portable_lattice.l15.wildcard.test_wildcard_shape'], 'methods': 16, 'fixtures': [('portable_lattice/l15/wildcard/example.json', 'portable_lattice/l15/wildcard/example.expected.json')]}, {'id': 'L16-B', 'module': 'portable_lattice.l16.custody.custody', 'tests': ['portable_lattice.l16.custody.test_custody'], 'methods': 9, 'fixtures': [('portable_lattice/l16/custody/example.split.json', 'portable_lattice/l16/custody/example.split.expected.json'), ('portable_lattice/l16/custody/example.restore.json', 'portable_lattice/l16/custody/example.restore.expected.json')]}, {'id': 'L17-B', 'module': 'portable_lattice.l17.impact.lineage_impact', 'tests': ['portable_lattice.l17.impact.test_lineage_impact'], 'methods': 6, 'fixtures': [('portable_lattice/l17/impact/example.json', 'portable_lattice/l17/impact/example.expected.json')]}, {'id': 'L18-B', 'module': 'portable_lattice.l18.intervals.bounds_audit', 'tests': ['portable_lattice.l18.intervals.test_bounds_audit'], 'methods': 12, 'fixtures': [('portable_lattice/l18/intervals/example.json', 'portable_lattice/l18/intervals/example.expected.json')]}, {'id': 'L19-B', 'module': 'portable_lattice.l19.comparative.dashboard', 'tests': ['portable_lattice.l19.comparative.test_dashboard'], 'methods': 7, 'fixtures': [('portable_lattice/l19/comparative/example.json', 'portable_lattice/l19/comparative/example.expected.json')]})

if __name__=="__main__":raise SystemExit(main())
