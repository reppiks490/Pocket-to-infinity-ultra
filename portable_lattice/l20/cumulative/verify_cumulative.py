"""Fixed replay for reviewed immutable Lattice packs; no input-selected commands."""
from pathlib import Path, PurePosixPath
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

MAX_MEMBER=2*1024*1024
MAX_EXPANDED=8*1024*1024
MAX_ARCHIVE=2*1024*1024
MAX_MEMBERS=256
sha=lambda b: hashlib.sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parent

def inventory(raw):
    if len(raw)>MAX_ARCHIVE: raise ValueError('Archive byte limit.')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            if len(infos)>MAX_MEMBERS or sum(i.file_size for i in infos)>MAX_EXPANDED:
                raise ValueError('Archive expansion limit.')
            kinds={}
            actual={}
            for i in infos:
                n=i.filename
                if i.orig_filename!=n or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',n) or any(p in ('.','..') for p in n.split('/')):
                    raise ValueError('Unsafe member path.')
                if len(n)>240 or i.flag_bits&1 or i.compress_type not in (0,8) or stat.S_IFMT(i.external_attr>>16)!=stat.S_IFREG:
                    raise ValueError('Unsafe archive member.')
                if i.file_size>MAX_MEMBER: raise ValueError('Member size limit.')
                parts=n.split('/')
                for j in range(1,len(parts)+1):
                    p='/'.join(parts[:j]); key=p.casefold(); kind='file' if j==len(parts) else 'dir'
                    old=kinds.get(key)
                    if old and (old!=(p,kind) or kind=='file'):
                        raise ValueError('Member collision.')
                    kinds[key]=(p,kind)
                # Read only after checking the declared bound; zipfile checks CRC.
                data=z.read(i)
                if len(data)!=i.file_size: raise ValueError('Member byte mismatch.')
                actual[n]={'bytes':len(data),'sha256':sha(data)}
            return actual
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,OverflowError,EOFError) as e:
        raise ValueError('Invalid archive.') from None

def check_archive(raw,pin):
    if len(raw)!=pin['bytes'] or sha(raw)!=pin['sha256']:
        raise ValueError('Archive SHA-256 or size mismatch.')
    if inventory(raw)!=pin['members']:
        raise ValueError('Archive inventory mismatch.')

def read_file(path,max_bytes):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>max_bytes:
        raise ValueError('Missing, nonregular, or oversized file.')
    with path.open('rb') as f: raw=f.read(max_bytes+1)
    if len(raw)>max_bytes: raise ValueError('File bound.')
    return raw

def preflight(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir(): raise ValueError('Invalid root.')
    raw=read_file(root/'SOURCE_MANIFEST.json',MAX_MEMBER)
    if sha(raw)!=MANIFEST_PIN: raise ValueError('Source manifest SHA mismatch.')
    records=json.loads(raw)['archives']
    archive_dir=root/'archives'
    if archive_dir.is_symlink() or not archive_dir.is_dir(): raise ValueError('Invalid archive directory.')
    if {p.name for p in archive_dir.iterdir()}!={x['name'] for x in records}:
        raise ValueError('Missing or extra archives.')
    result=[]
    for pin in records:
        content=read_file(archive_dir/pin['name'],MAX_ARCHIVE)
        check_archive(content,pin)
        # The supplemental bundle contains exactly six reviewed nested packs.
        if pin['id']=='L20-B':
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                for n in pin['members']:
                    if n.startswith('archives/') and n.endswith('.zip'):
                        inventory(z.read(n))
        result.append((pin,content))
    return result

def extract_checked(raw,pin,dest):
    check_archive(raw,pin)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for i in z.infolist():
            path=dest.joinpath(*PurePosixPath(i.filename).parts)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(z.read(i))

def run(args,cwd,stdin=None):
    p=subprocess.run([sys.executable,'-B','-E','-s',*args],cwd=cwd,input=stdin,capture_output=True,timeout=180,env={'PATH':os.defpath,'LC_ALL':'C.UTF-8','TZ':'UTC'})
    if p.returncode: raise ValueError('Fixed check failed: '+str(args[-1])+'\n'+p.stderr.decode('utf-8','replace')[-3000:])
    return p

def tests(spec,cwd):
    p=run(['-m','unittest','-v',*spec],cwd)
    m=re.findall(rb'Ran (\d+) tests? in ',p.stderr)
    if len(m)!=1 or not p.stderr.rstrip().endswith(b'OK'):
        raise ValueError('Unittest count unavailable.')
    return int(m[0])

def replay(root=ROOT):
    inputs=preflight(root)
    receipts=[]
    for pin,raw in inputs:
        identity=pin['id']
        result={'id':identity,'sha256':pin['sha256'],'members':len(pin['members']),'methods':0,'fixtures':0}
        if identity in ('L20-C','L20-D'):
            result['status']='evidence_integrity_only'
        else:
            with tempfile.TemporaryDirectory(prefix='lattice-replay-') as tmp:
                dest=Path(tmp)
                extract_checked(raw,pin,dest)
                if identity in ('L20','L20-B'):
                    original=identity=='L20'
                    verifier='portable_lattice/l20/verify.py' if original else 'verify_supplement.py'
                    expected='portable_lattice/l20/VERIFICATION.json' if original else 'replay.expected.json'
                    p=run(['-I',verifier],dest)
                    if p.stderr or p.stdout!=(dest/expected).read_bytes():
                        raise ValueError('Acceptance receipt mismatch.')
                    result['receipt_sha256']=sha(p.stdout)
                    result['methods']=230 if original else 58
                    result['fixtures']=21 if original else 6
                    if not original:
                        count=tests(['test_followup'],dest)
                        if count!=4:raise ValueError('B verifier method mismatch.')
                        result['separate_verifier_methods']=count
                else:
                    spec=next(x for x in FIXED if x['id']==identity)
                    result['methods']=tests(spec['tests'],dest)
                    if result['methods']!=spec['methods']:raise ValueError('Method count mismatch.')
                    outputs=[]
                    for src,expected in spec['fixtures']:
                        p=run(['-m',spec['module']],dest,(dest/src).read_bytes())
                        if p.stderr or p.stdout!=(dest/expected).read_bytes():raise ValueError('Fixture mismatch.')
                        outputs.append({'fixture':src,'stdout_sha256':sha(p.stdout)})
                    result['fixtures']=len(outputs)
                    result['fixture_receipts']=outputs
                result['status']='PASS'
        receipts.append(result)
    total=sum(x['methods'] for x in receipts); fixture_total=sum(x['fixtures'] for x in receipts)
    prior=sum(x.get('separate_verifier_methods',0) for x in receipts)
    if (total,prior,fixture_total)!=(481,4,49):raise ValueError('Cumulative totals mismatch.')
    return {'status':'PASS','archives':receipts,'existing_component_and_original_verifier_methods':total,'existing_unique_methods_including_B_verifier':total+prior,'exact_cli_fixtures':fixture_total,'prior_separate_verifier_methods':sum(x.get('separate_verifier_methods',0) for x in receipts),'evidence_only_archives':2,'source_manifest_sha256':MANIFEST_PIN}

def main():
    if len(sys.argv)!=1: print('No runtime arguments accepted.',file=sys.stderr);return 2
    try: print(json.dumps(replay(),sort_keys=True,indent=2))
    except (ValueError,OSError,subprocess.TimeoutExpired) as e:
        print(str(e),file=sys.stderr);return 2
    return 0

MANIFEST_PIN='d6725cac7d5691c542251d31f48d58426a72516495f61a670df48335052b648b'
FIXED=({'id': 'L01-B', 'module': 'portable_lattice.l01.chunks.schema_chunks', 'tests': ['portable_lattice.l01.chunks.test_chunks'], 'methods': 6, 'fixtures': [('portable_lattice/l01/chunks/example.produce.json', 'portable_lattice/l01/chunks/example.produce.expected.json'), ('portable_lattice/l01/chunks/example.merge.json', 'portable_lattice/l01/chunks/example.merge.expected.json')]}, {'id': 'L02-B', 'module': 'portable_lattice.l02.replay.replay_delta', 'tests': ['portable_lattice.l02.replay.test_replay_delta'], 'methods': 11, 'fixtures': [('portable_lattice/l02/replay/example.json', 'portable_lattice/l02/replay/example.expected.json')]}, {'id': 'L03-B', 'module': 'portable_lattice.l03.multi.multi_coverage', 'tests': ['portable_lattice.l03.multi.test_multi'], 'methods': 9, 'fixtures': [('portable_lattice/l03/multi/example.json', 'portable_lattice/l03/multi/example.expected.json')]}, {'id': 'L04-B', 'module': 'portable_lattice.l04.timeline.visibility_timeline', 'tests': ['portable_lattice.l04.timeline.test_visibility_timeline'], 'methods': 16, 'fixtures': [('portable_lattice/l04/timeline/example.json', 'portable_lattice/l04/timeline/example.expected.json')]}, {'id': 'L05-B', 'module': 'portable_lattice.l05.continuity.continuity', 'tests': ['portable_lattice.l05.continuity.test_continuity'], 'methods': 11, 'fixtures': [('portable_lattice/l05/continuity/example.json', 'portable_lattice/l05/continuity/example.expected.json')]}, {'id': 'L06-B', 'module': 'portable_lattice.l06.strata.stratum_audit', 'tests': ['portable_lattice.l06.strata.test_stratum_audit'], 'methods': 6, 'fixtures': [('portable_lattice/l06/strata/example.json', 'portable_lattice/l06/strata/example.expected.json')]}, {'id': 'L07-B', 'module': 'portable_lattice.l07.impact.impact_audit', 'tests': ['portable_lattice.l07.impact.test_impact'], 'methods': 10, 'fixtures': [('portable_lattice/l07/impact/example.json', 'portable_lattice/l07/impact/example.expected.json')]}, {'id': 'L08-B', 'module': 'portable_lattice.l08.compose.crosswalk_compose', 'tests': ['portable_lattice.l08.compose.test_crosswalk_compose'], 'methods': 15, 'fixtures': [('portable_lattice/l08/compose/example.json', 'portable_lattice/l08/compose/example.expected.json')]}, {'id': 'L09-B', 'module': 'portable_lattice.l09.capacity.capacity_audit', 'tests': ['portable_lattice.l09.capacity.test_capacity_audit'], 'methods': 11, 'fixtures': [('portable_lattice/l09/capacity/example.json', 'portable_lattice/l09/capacity/example.expected.json')]}, {'id': 'L10-B', 'module': 'portable_lattice.l10.bounds.eligibility_bounds', 'tests': ['portable_lattice.l10.bounds.test_eligibility_bounds'], 'methods': 5, 'fixtures': [('portable_lattice/l10/bounds/example.json', 'portable_lattice/l10/bounds/example.expected.json')]}, {'id': 'L11-B', 'module': 'portable_lattice.l11.stability.stability_audit', 'tests': ['portable_lattice.l11.stability.test_stability'], 'methods': 9, 'fixtures': [('portable_lattice/l11/stability/example.json', 'portable_lattice/l11/stability/example.expected.json')]}, {'id': 'L12-B', 'module': 'portable_lattice.l12.balanced.balanced_panel', 'tests': ['portable_lattice.l12.balanced.test_balanced_panel'], 'methods': 16, 'fixtures': [('portable_lattice/l12/balanced/example.json', 'portable_lattice/l12/balanced/example.expected.json')]}, {'id': 'L13-B', 'module': 'portable_lattice.l13.delta.dictionary_delta', 'tests': ['portable_lattice.l13.delta.test_dictionary_delta'], 'methods': 6, 'fixtures': [('portable_lattice/l13/delta/example.json', 'portable_lattice/l13/delta/example.expected.json')]}, {'id': 'L14-B', 'module': 'portable_lattice.l14.chunks.chunk_transport', 'tests': ['portable_lattice.l14.chunks.test_chunk_transport'], 'methods': 12, 'fixtures': [('portable_lattice/l14/chunks/example.split.json', 'portable_lattice/l14/chunks/example.split.expected.json'), ('portable_lattice/l14/chunks/example.assemble.json', 'portable_lattice/l14/chunks/example.assemble.expected.json')]}, {'id': 'L15-C', 'module': 'portable_lattice.l15.wildcard.wildcard_shape', 'tests': ['portable_lattice.l15.wildcard.test_wildcard_shape'], 'methods': 16, 'fixtures': [('portable_lattice/l15/wildcard/example.json', 'portable_lattice/l15/wildcard/example.expected.json')]}, {'id': 'L16-B', 'module': 'portable_lattice.l16.custody.custody', 'tests': ['portable_lattice.l16.custody.test_custody'], 'methods': 9, 'fixtures': [('portable_lattice/l16/custody/example.split.json', 'portable_lattice/l16/custody/example.split.expected.json'), ('portable_lattice/l16/custody/example.restore.json', 'portable_lattice/l16/custody/example.restore.expected.json')]}, {'id': 'L17-B', 'module': 'portable_lattice.l17.impact.lineage_impact', 'tests': ['portable_lattice.l17.impact.test_lineage_impact'], 'methods': 6, 'fixtures': [('portable_lattice/l17/impact/example.json', 'portable_lattice/l17/impact/example.expected.json')]}, {'id': 'L18-B', 'module': 'portable_lattice.l18.intervals.bounds_audit', 'tests': ['portable_lattice.l18.intervals.test_bounds_audit'], 'methods': 12, 'fixtures': [('portable_lattice/l18/intervals/example.json', 'portable_lattice/l18/intervals/example.expected.json')]}, {'id': 'L19-B', 'module': 'portable_lattice.l19.comparative.dashboard', 'tests': ['portable_lattice.l19.comparative.test_dashboard'], 'methods': 7, 'fixtures': [('portable_lattice/l19/comparative/example.json', 'portable_lattice/l19/comparative/example.expected.json')]})

if __name__=="__main__":raise SystemExit(main())
