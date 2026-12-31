"""Fixed recursive Lattice cumulative-v2 acceptance; manifest commands never execute."""
import hashlib
import io
import json
import os
from pathlib import Path,PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent
MAX_ARCHIVE=2*1024*1024
MAX_MEMBER=2*1024*1024
MAX_EXPANDED=8*1024*1024
MAX_TOTAL_EXPANDED=32*1024*1024
MAX_MEMBERS=512
MAX_DEPTH=3
sha=lambda b:hashlib.sha256(b).hexdigest()

def inventory(raw,depth=0):
    if depth>MAX_DEPTH or len(raw)>MAX_ARCHIVE:raise ValueError('Archive nesting or byte limit.')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist();expanded=sum(i.file_size for i in infos)
            if len(infos)>MAX_MEMBERS or expanded>MAX_EXPANDED:raise ValueError('Archive expansion limit.')
            members={};nested={};paths={}
            for i in infos:
                n=i.filename
                if (i.orig_filename!=n or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',n)
                    or len(n)>240 or any(p in ('.','..') for p in n.split('/')) or i.flag_bits&1
                    or i.compress_type not in (0,8) or stat.S_IFMT(i.external_attr>>16)!=stat.S_IFREG):
                    raise ValueError('Unsafe archive member.')
                if i.file_size>MAX_MEMBER:raise ValueError('Member size limit.')
                parts=n.split('/')
                for j in range(1,len(parts)+1):
                    p='/'.join(parts[:j]);key=p.casefold();kind='file' if j==len(parts) else 'dir'
                    old=paths.get(key)
                    if old and (old!=(p,kind) or kind=='file'):raise ValueError('Member collision.')
                    paths[key]=(p,kind)
                b=z.read(i)
                if len(b)!=i.file_size:raise ValueError('Expanded size mismatch.')
                members[n]={'bytes':len(b),'sha256':sha(b)}
                if n.casefold().endswith('.zip'):nested[n]=inventory(b,depth+1)
            result={'members':members,'nested':nested,'expanded_bytes':expanded}
            if tree_bytes(result)>MAX_TOTAL_EXPANDED:raise ValueError('Recursive expanded byte limit.')
            return result
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,OverflowError,EOFError):raise ValueError('Invalid ZIP.') from None

def tree_count(tree):return 1+sum(tree_count(x) for x in tree['nested'].values())
def tree_bytes(tree):return tree['expanded_bytes']+sum(tree_bytes(x) for x in tree['nested'].values())
def check_archive(raw,pin):
    if len(raw)!=pin['bytes'] or sha(raw)!=pin['sha256']:raise ValueError('Archive SHA-256 or size mismatch.')
    if inventory(raw)!=pin['tree']:raise ValueError('Exact recursive archive inventory mismatch.')
def read_file(path,max_bytes):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>max_bytes:raise ValueError('Missing/nonregular/oversized file.')
    with path.open('rb') as f:raw=f.read(max_bytes+1)
    if len(raw)>max_bytes:raise ValueError('File byte bound.')
    return raw

def preflight(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError('Invalid capsule root.')
    raw=read_file(root/'SOURCE_MANIFEST.json',MAX_MEMBER)
    if sha(raw)!=MANIFEST_PIN:raise ValueError('Manifest digest mismatch.')
    pins=json.loads(raw)['archives'];folder=root/'archives'
    if folder.is_symlink() or not folder.is_dir():raise ValueError('Invalid archive directory.')
    if {p.name for p in folder.iterdir()}!={p['name'] for p in pins}:raise ValueError('Missing or extra archives.')
    records=[]
    for p in pins:
        b=read_file(folder/p['name'],MAX_ARCHIVE);check_archive(b,p);records.append((p,b))
    if sum(tree_count(p['tree']) for p,b in records)!=54 or sum(tree_bytes(p['tree']) for p,b in records)>MAX_TOTAL_EXPANDED:
        raise ValueError('Recursive inventory count/size mismatch.')
    return records

def extract(raw,pin,dest):
    check_archive(raw,pin)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for i in z.infolist():
            p=dest.joinpath(*PurePosixPath(i.filename).parts);p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(z.read(i))
            if sha(p.read_bytes())!=pin['tree']['members'][i.filename]['sha256']:raise ValueError('Extraction readback mismatch.')

def run(kind,args,cwd,node,stdin=None):
    # A fixed executable and fixed literal argument list; no shell or manifest command.
    env={'PATH':os.pathsep.join([str(Path(sys.executable).parent),str(Path(node).parent),os.defpath]),
         'LC_ALL':'C.UTF-8','LANG':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(cwd)}
    executable=sys.executable if kind=='python' else node
    try:p=subprocess.run([executable,*args],cwd=cwd,env=env,input=stdin,capture_output=True,timeout=240)
    except (OSError,subprocess.TimeoutExpired):raise ValueError('Fixed check failed or timed out.') from None
    if p.returncode:raise ValueError('Fixed check failed: '+args[-1]+'\n'+p.stderr.decode('utf-8','replace')[-2000:]+'\n'+p.stdout.decode('utf-8','replace')[-1000:])
    return p

def tests(kind,args,cwd,node,expected):
    p=run(kind,args,cwd,node);combined=p.stdout+p.stderr
    if kind=='python':
        m=re.findall(rb'^Ran ([0-9]+) tests? in ',combined,re.MULTILINE)
        if len(m)!=1 or not combined.rstrip().endswith(b'OK'):raise ValueError('Missing successful Python method count.')
        n=int(m[0])
    else:
        m=re.findall(rb'^# tests ([0-9]+)$',combined,re.MULTILINE)
        passed=re.findall(rb'^# pass ([0-9]+)$',combined,re.MULTILINE)
        failed=re.findall(rb'^# fail ([0-9]+)$',combined,re.MULTILINE)
        skipped=re.findall(rb'^# skipped ([0-9]+)$',combined,re.MULTILINE)
        if len(m)!=1 or passed!=m or failed!=[b'0'] or skipped!=[b'0']:
            raise ValueError('Missing successful Node method count.')
        n=int(m[0])
    if n!=expected:raise ValueError('Fixed test count mismatch.')
    return n

def replay(root=ROOT):
    records=preflight(root)
    node=shutil.which('node')
    if not node:raise ValueError('Preinstalled Node is required for fourth-cycle acceptance.')
    node_version=run('node',['--version'],root,node).stdout.decode('ascii').strip()
    receipts=[]
    for p,raw in records:
        ident=p['id'];r={'id':ident,'sha256':p['sha256'],'archive_nodes':tree_count(p['tree']),'members':len(p['tree']['members']),'methods':0,'fixtures':0}
        if ident in ('L20-F','L20-G','L20-H','L01-C'):
            r['status']='evidence_integrity_only'
            if ident=='L20-H':
                with zipfile.ZipFile(io.BytesIO(raw)) as z:blocked=json.loads(z.read('portable_lattice/l20/browser-proof/BLOCKER.json'))
                if blocked['status']!='BLOCKED' or blocked['browser_proof'] is not False:raise ValueError('Expected preserved browser blocker.')
                r['evidence_status']='BLOCKED_browser_proof_not_run'
            elif ident=='L20-G':r['evidence_status']='earlier_runtime_matrix_not_reexecuted'
            elif ident=='L01-C':r['evidence_status']='native_requires_authorized_exact_native_sources_not_reexecuted'
            else:r['evidence_status']='earlier_joined_tree_evidence_not_reexecuted'
        else:
            with tempfile.TemporaryDirectory(prefix='l20-i-'+ident+'-') as tmp:
                dest=Path(tmp);extract(raw,p,dest)
                if ident=='L20-E':
                    path=dest/'portable_lattice/l20/cumulative'
                    run_result=run('python',['-I','-B','portable_lattice/l20/cumulative/verify_cumulative.py'],dest,node)
                    if run_result.stderr or run_result.stdout!=(path/'replay.expected.json').read_bytes():raise ValueError('L20-E acceptance receipt mismatch.')
                    old=json.loads(run_result.stdout)
                    if old['existing_unique_methods_including_B_verifier']!=485 or old['exact_cli_fixtures']!=49:raise ValueError('Prior acceptance count mismatch.')
                    r['separate_prior_verifier_methods']=tests('python',['-B','-E','-s','-m','unittest','-v','test_cumulative'],path,node,7)
                    r['methods']=old['existing_unique_methods_including_B_verifier']+r['separate_prior_verifier_methods']
                    r['fixtures']=old['exact_cli_fixtures']
                    r['receipt_sha256']=sha(run_result.stdout)
                else:
                    spec=next(x for x in FIXED if x['id']==ident)
                    r['methods']=tests(spec['test_kind'],spec['test_args'],dest,node,spec['methods'])
                    outputs=[]
                    for kind,args,src,expected in spec['fixtures']:
                        q=run(kind,args,dest,node,(dest/src).read_bytes())
                        if q.stderr or q.stdout!=(dest/expected).read_bytes():raise ValueError('Fixed fixture byte mismatch.')
                        outputs.append({'fixture':src,'stdout_sha256':sha(q.stdout)})
                    r['fixtures']=len(outputs);r['fixture_receipts']=outputs
                    if 'parity' in spec:
                        script,expected,case_count=spec['parity']
                        q=run('python',['-I','-B',script],dest,node)
                        if q.stderr or q.stdout!=(dest/expected).read_bytes():raise ValueError('Parity receipt mismatch.')
                        parsed=json.loads(q.stdout)['counts']
                        if parsed['node_cli_invocations']!=case_count or parsed['passed']!=case_count or parsed['failed']!=0:raise ValueError('Parity case count mismatch.')
                        r['separate_parity']={'node_cli_invocations':case_count,'receipt_sha256':sha(q.stdout),'counts':parsed}
            r['status']='PASS'
        receipts.append(r)
    old=next(r for r in receipts if r['id']=='L20-E')
    new=[r for r in receipts if r['id'] not in ('L20-E','L20-F','L20-G','L20-H','L01-C')]
    totals=(old['methods'],old['fixtures'],sum(r['methods'] for r in new),sum(r['fixtures'] for r in new),
            sum(r.get('separate_parity',{}).get('node_cli_invocations',0) for r in new))
    if totals!=(492,49,147,21,331):raise ValueError('Cumulative count mismatch.')
    return {'schema':'lattice-l20-i-cumulative-v2-replay.v1','status':'PASS','source_manifest_sha256':MANIFEST_PIN,
       'runtime':{'python':sys.version.split()[0],'node':node_version},'outer_archives':25,'recursive_archive_nodes':54,
       'previous_existing_methods':492,'previous_fixtures':49,'fourth_cycle_existing_methods':147,'fourth_cycle_fixtures':21,
       'existing_methods_total':639,'exact_fixed_cli_fixtures_total':70,'separate_l11_l17_node_cli_parity_invocations':331,
       'evidence_only_outer_archives':4,'browser_proof_status':'BLOCKED_not_run','archives':receipts}

def main():
    if len(sys.argv)!=1:print('No runtime arguments accepted.',file=sys.stderr);return 2
    try:print(json.dumps(replay(),sort_keys=True,indent=2))
    except (ValueError,OSError,OverflowError,RecursionError) as e:
        print(str(e),file=sys.stderr);return 2
    return 0
MANIFEST_PIN='d57aecbc050b4484f1ea6dc2cf2e63d0eb20ffc4d43e74376af31ed14ffa5548'
FIXED=({'id': 'L03-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l03/js-coverage', '-p', 'test_parity.py', '-v'], 'methods': 6, 'fixtures': [('node', ['portable_lattice/l03/js-coverage/cli.mjs'], 'portable_lattice/l03/js-coverage/example.json', 'portable_lattice/l03/js-coverage/example.expected.json')]}, {'id': 'L09-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l09/js-capacity/test_capacity.mjs'], 'methods': 6, 'fixtures': [('node', ['portable_lattice/l09/js-capacity/cli.mjs'], 'portable_lattice/l09/js-capacity/example.json', 'portable_lattice/l09/js-capacity/example.expected.json')]}, {'id': 'L10-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l10/js-bounds', '-p', 'test_js_bounds.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l10/js-bounds/cli.mjs'], 'portable_lattice/l10/js-bounds/example.json', 'portable_lattice/l10/js-bounds/example.expected.json')]}, {'id': 'E07', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l02/e07', '-p', 'test_custody_replay.py', '-v'], 'methods': 6, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l02.e07.custody_replay'], 'portable_lattice/l02/e07/example.json', 'portable_lattice/l02/e07/example.expected.json'), ('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l02.e07.custody_replay'], 'portable_lattice/l02/e07/example.strict.json', 'portable_lattice/l02/e07/example.strict.expected.json')]}, {'id': 'L04-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l04/js-timeline/test_timeline.mjs'], 'methods': 7, 'fixtures': [('node', ['portable_lattice/l04/js-timeline/cli.mjs'], 'portable_lattice/l04/js-timeline/example.json', 'portable_lattice/l04/js-timeline/example.expected.json')]}, {'id': 'E08', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', '-v', 'portable_lattice.l05.e08.test_pipeline'], 'methods': 10, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l05.e08.pipeline'], 'portable_lattice/l05/e08/example.json', 'portable_lattice/l05/e08/example.expected.json')]}, {'id': 'L06-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l06/js-strata', '-p', 'test_js_strata.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l06/js-strata/cli.mjs'], 'portable_lattice/l06/js-strata/example.json', 'portable_lattice/l06/js-strata/example.expected.json')]}, {'id': 'E09', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', '-v', 'portable_lattice.l07.e09.test_crosswalk_impact'], 'methods': 16, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l07.e09.crosswalk_impact'], 'portable_lattice/l07/e09/example.json', 'portable_lattice/l07/e09/example.expected.json')]}, {'id': 'L09-D', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l09/variable-capacity/test_variable.py'], 'methods': 5, 'fixtures': [('python', ['-B', '-s', 'portable_lattice/l09/variable-capacity/variable.py'], 'portable_lattice/l09/variable-capacity/example.json', 'portable_lattice/l09/variable-capacity/example.expected.json')]}, {'id': 'E10', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l10/wave-bounds/test_wave_bounds.py'], 'methods': 9, 'fixtures': [('python', ['-B', '-s', 'portable_lattice/l10/wave-bounds/wave_bounds.py'], 'portable_lattice/l10/wave-bounds/example.json', 'portable_lattice/l10/wave-bounds/example.expected.json')]}, {'id': 'L08-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l08/js-compose/test_compose.mjs'], 'methods': 7, 'fixtures': [('node', ['portable_lattice/l08/js-compose/cli.mjs'], 'portable_lattice/l08/js-compose/example.json', 'portable_lattice/l08/js-compose/example.expected.json')]}, {'id': 'L11-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l11/js-stability/test_stability.mjs'], 'methods': 9, 'fixtures': [('node', ['portable_lattice/l11/js-stability/cli.mjs'], 'portable_lattice/l11/js-stability/example.json', 'portable_lattice/l11/js-stability/example.expected.json')], 'parity': ('portable_lattice/l11/js-stability/parity_witness.py', 'portable_lattice/l11/js-stability/parity.expected.json', 160)}, {'id': 'L12-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l12/js-balanced', '-p', 'test_js_balanced.py', '-v'], 'methods': 4, 'fixtures': [('node', ['portable_lattice/l12/js-balanced/cli.mjs'], 'portable_lattice/l12/js-balanced/example.json', 'portable_lattice/l12/js-balanced/example.expected.json')]}, {'id': 'E11', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', '-v', 'portable_lattice.l13.e11.test_chunk_dictionary'], 'methods': 17, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l13.e11.chunk_dictionary'], 'portable_lattice/l13/e11/example.json', 'portable_lattice/l13/e11/example.expected.json')]}, {'id': 'L14-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l14/js-recovery/test_recovery.mjs'], 'methods': 7, 'fixtures': [('node', ['portable_lattice/l14/js-recovery/cli.mjs'], 'portable_lattice/l14/js-recovery/example.json', 'portable_lattice/l14/js-recovery/example.expected.json')]}, {'id': 'L15-D', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l15/js-wildcard', '-p', 'test_parity.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l15/js-wildcard/cli.mjs'], 'portable_lattice/l15/js-wildcard/example.json', 'portable_lattice/l15/js-wildcard/example.expected.json')]}, {'id': 'L16-C', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l16/js-quarantine/test_js_quarantine.py'], 'methods': 4, 'fixtures': [('node', ['portable_lattice/l16/js-quarantine/cli.mjs'], 'portable_lattice/l16/js-quarantine/example.b64', 'portable_lattice/l16/js-quarantine/example.expected.json')]}, {'id': 'L18-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l18/js-intervals', '-p', 'test_parity.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l18/js-intervals/cli.mjs'], 'portable_lattice/l18/js-intervals/example.json', 'portable_lattice/l18/js-intervals/example.expected.json')]}, {'id': 'E12', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l19/variable-report/test_report.py'], 'methods': 5, 'fixtures': [('python', ['-B', '-s', 'portable_lattice/l19/variable-report/report.py'], 'portable_lattice/l19/variable-report/example.json', 'portable_lattice/l19/variable-report/example.expected.json')]}, {'id': 'L17-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l17/js-impact/test_impact.mjs'], 'methods': 9, 'fixtures': [('node', ['portable_lattice/l17/js-impact/cli.mjs'], 'portable_lattice/l17/js-impact/example.json', 'portable_lattice/l17/js-impact/example.expected.json')], 'parity': ('portable_lattice/l17/js-impact/parity_witness.py', 'portable_lattice/l17/js-impact/parity.expected.json', 171)})

if __name__=="__main__":raise SystemExit(main())
