"""Fixed five-source top-level CLI runtime/locale/time-zone portability witness."""
import collections, copy, hashlib,io,json,os,pathlib,re,stat,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent
DIR='portable_lattice/l20/compositional-acceptance-v1'
FIXED={
 'A':(DIR+'/slice_a.py',[DIR+'/example']),
 'B':(DIR+'/slice-b/slice_b.py',[DIR+'/slice-b/example']),
 'C':(DIR+'/slice-c/slice_c.py',[DIR+'/slice-c/example']),
 'D':(DIR+'/slice-d/slice_d.py',[DIR+'/slice-d/example',DIR+'/slice-d/example.aligned']),
 'E':(DIR+'/slice-e/slice_e.py',[DIR+'/slice-e/example',DIR+'/slice-e/example.withheld']),
}
# These are immutable local installed interpreter paths, not caller-selected executables.
RUNTIMES={'python3.12':'/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12','python3.13':'/usr/bin/python3.13'}
LOCALES=('C','C.UTF-8')
ZONES=('UTC','America/Chicago')
PROBE=r"""
import json,locale,platform,sys,time,os
startup=locale.setlocale(locale.LC_CTYPE)
realized=locale.setlocale(locale.LC_ALL,'')
time.tzset()
print(json.dumps(dict(python=platform.python_version(),implementation=platform.python_implementation(),system=platform.system(),machine=platform.machine(),kernel=platform.release(),lc_all=os.environ.get('LC_ALL'),lang=os.environ.get('LANG'),tz=os.environ.get('TZ'),lc_ctype_startup=startup,realized_locale=realized,default_encoding=sys.getdefaultencoding(),filesystem_encoding=sys.getfilesystemencoding(),preferred_encoding=locale.getpreferredencoding(False),utf8_mode=sys.flags.utf8_mode,isolated=sys.flags.isolated,dont_write_bytecode=sys.dont_write_bytecode,jan_2026_offset=time.localtime(1767225600).tm_gmtoff,jul_2026_offset=time.localtime(1782864000).tm_gmtoff,tzname=list(time.tzname)),sort_keys=True))
"""
MAX_ARCHIVE=2*1024*1024
MAX_EXPANDED=4*1024*1024
MAX_MEMBER=2*1024*1024
MAX_OUTPUT=8*1024*1024
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def json_read(b):
    def pairs(ps):
        out={}
        for k,v in ps:
            require(k not in out,'duplicate JSON field')
            out[k]=v
        return out
    return json.loads(b,object_pairs_hook=pairs)
def safe_name(n):
    p=pathlib.PurePosixPath(n)
    return bool(re.fullmatch(r'[A-Za-z0-9._/-]+',n) and not p.is_absolute() and p.as_posix()==n
        and p.parts[0]=='portable_lattice' and not any(i in ('.','..') or i.startswith('.') for i in p.parts))
def archive(path,pin):
    require(path.is_file() and not path.is_symlink(),'source file unavailable or not regular')
    b=path.read_bytes()
    require(len(b)==pin['bytes']<=MAX_ARCHIVE and sha(b)==pin['sha256'] and git(b)==pin['git_blob'],'source archive identity mismatch')
    files={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        total=0
        require(1<=len(z.infolist())<=100,'member count limit')
        for i in z.infolist():
            n=i.filename
            require(safe_name(n) and n not in files and not i.is_dir(),'unsafe duplicate archive member')
            require(stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'nonregular ZIP entry')
            require(not i.flag_bits&1 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'unsupported ZIP entry')
            total+=i.file_size
            require(i.file_size<=MAX_MEMBER and total<=MAX_EXPANDED,'expanded byte limit')
            files[n]=z.read(i)
        require(z.testzip() is None,'CRC mismatch')
    require({n:{'bytes':len(b),'sha256':sha(b)} for n,b in sorted(files.items())}==pin['members'],'exact member inventory mismatch')
    d=pathlib.PurePosixPath(FIXED[pin['lane']][0]).parent.as_posix();sums=d+'/SHA256SUMS';covered={}
    for line in files[sums].decode('utf-8').splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (?:\./)?([A-Za-z0-9._/-]+)',line)
        require(m is not None,'invalid checksum line')
        h,n=m.groups();require(n not in covered and n in files and sha(files[n])==h,'member checksum mismatch');covered[n]=h
    require(set(covered)==set(files)-{sums},'incomplete checksum coverage')
    return files
def probes(exe,env):
    p=subprocess.run([exe,'-I','-B','-c',PROBE],env=env,capture_output=True,timeout=20)
    require(p.returncode==0 and not p.stderr,'runtime environment probe failure')
    v=json_read(p.stdout)
    return v
def cases(lane,files):
    _,fixtures=FIXED[lane]
    out=[]
    for base in fixtures:
        raw=files[base+'.json'];expected=files[base+'.expected.json']
        out.append({'name':base.rsplit('/',1)[-1],'raw':raw,'expect':expected,'kind':'fixed_cli'})
    q=json_read(files[fixtures[0]+'.json'])
    # These narrow controls are copied from the respective reviewed test contracts.
    if lane=='A':q['after_jsonl']='{"x":{"a":1}}\n';needle='QUARANTINE'
    elif lane=='B':
        w=copy.deepcopy(q);w['right'][0]['value']=99
        out.append({'name':'conflict_withheld','raw':canon(w),'expect':None,'kind':'withheld_control'})
        q['right'][0]['category']='unknown';needle='UNKNOWN_SOURCE_CATEGORY'
    elif lane=='C':q['chains'][0]['anchor']['entry_sha256']='f'*64;needle='CHAIN_GATE'
    elif lane=='D':q['uncertain_grid']['receipt_sha256']='0'*64;needle='invalid_slice_d'
    else:q['upstream_receipts']['retention_sha256']='0'*64;needle=None
    out.append({'name':'narrow_refusal','raw':canon(q),'expect':None,'kind':'refused_control','needle':needle})
    return out
def run_case(exe,env,root,lane,case):
    cli=FIXED[lane][0]
    p=subprocess.run([exe,'-I','-B',cli],cwd=root,env=env,input=case['raw'],capture_output=True,timeout=90)
    require(len(p.stdout)+len(p.stderr)<=MAX_OUTPUT,'excess output')
    typ=case['kind'];expected=case['expect']
    if typ=='fixed_cli':
        passed=p.returncode==0 and not p.stderr and p.stdout==expected
    elif typ=='withheld_control':
        passed=p.returncode==0 and not p.stderr
        if passed:
            try:
                v=json_read(p.stdout)
                passed=(v['status']=='CONFLICT_WITHHELD' and v['preview']['merged_rows'] is None and v['preview']['merged_verification'] is None)
            except (ValueError,KeyError,TypeError):passed=False
    else:
        passed=p.returncode==2 and not p.stdout
        if passed:
            needle=case.get('needle')
            passed=bool(p.stderr) and (needle is None or needle.encode() in p.stderr)
    r={'case':case['name'],'kind':typ,'request_sha256':sha(case['raw']),'expected_stdout_sha256':sha(expected) if expected is not None else None,'exit':p.returncode,'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'stderr_bytes':len(p.stderr),'contract_passed':passed}
    return r
def main(source_dir):
    manifest=json_read((HERE/'SOURCE_PINS.json').read_bytes());pins=manifest['originals']
    require(len(pins)==5 and {p['lane'] for p in pins}==set(FIXED),'wrong original set')
    require({p['lane']:(p['filename'],p['bytes'],p['sha256'],p['git_blob'],p['head']) for p in pins}==PINNED,'archive identity pin changed')
    require({p.name for p in source_dir.iterdir()}=={x['filename'] for x in pins},'source directory contains unknown files')
    # Preflight all five exact reviewed source archives before any subprocess.
    all_files={p['lane']:archive(source_dir/p['filename'],p) for p in pins}
    all_cases={lane:cases(lane,fs) for lane,fs in all_files.items()}
    baseline={};matrix=[];errors=[];counts=collections.Counter()
    for name,exe in RUNTIMES.items():
        require(pathlib.Path(exe).is_file(),'approved installed runtime missing')
        for locale in LOCALES:
            for zone in ZONES:
                env={'PATH':os.defpath,'LC_ALL':locale,'LANG':locale,'TZ':zone,'PYTHONDONTWRITEBYTECODE':'1'}
                probe=probes(exe,env)
                require(probe['lc_all']==locale and probe['tz']==zone and probe['realized_locale'] in (locale,locale.replace('UTF-8','utf8')) and probe['isolated']==1 and probe['dont_write_bytecode'] is True,'requested environment not realized')
                require((zone=='UTC' and (probe['jan_2026_offset'],probe['jul_2026_offset'])==(0,0)) or (zone=='America/Chicago' and (probe['jan_2026_offset'],probe['jul_2026_offset'])==(-21600,-18000)),'time zone offsets not realized')
                cell={'runtime':name,'locale':locale,'timezone':zone,'environment':probe,'results':[]}
                for lane in sorted(FIXED):
                    fs=all_files[lane]
                    # Fresh exact source tree per case; never join or reuse pack trees.
                    for case in all_cases[lane]:
                        with tempfile.TemporaryDirectory(prefix='lattice-port-') as td:
                            root=pathlib.Path(td)
                            for n,b in fs.items():
                                target=root/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
                            result=run_case(exe,env,root,lane,case)
                            observed={x.relative_to(root).as_posix():sha(x.read_bytes()) for x in root.rglob('*') if x.is_file()}
                            result['source_unchanged']=observed=={n:sha(b) for n,b in fs.items()}
                        tag=lane+'/'+result['case']
                        signature=(result['exit'],result['stdout_sha256'],result['stderr_sha256'],result['stdout_bytes'],result['stderr_bytes'])
                        if tag not in baseline:baseline[tag]=signature
                        result['matches_first_cell']=signature==baseline[tag]
                        result['lane']=lane
                        counts[result['kind']]+=1
                        if not (result['contract_passed'] and result['source_unchanged'] and result['matches_first_cell']):
                            errors.append({'runtime':name,'locale':locale,'zone':zone,'case':tag})
                        cell['results'].append(result)
                matrix.append(cell)
    return {'schema':'pocket.lattice.l20.v3.top_level_portability.v1','source_pins_sha256':sha((HERE/'SOURCE_PINS.json').read_bytes()),
            'matrix_cells':len(matrix),'case_executions':sum(counts.values()),'fixed_fixture_replays':counts['fixed_cli'],
            'additional_withheld_replays':counts['withheld_control'],'narrow_refusal_replays':counts['refused_control'],
            'new_method_credit':0,'new_fixture_credit':0,'all_matrix_contracts_passed':not errors,'mismatches':errors,
            'scope':'Exact top-level fixed local Python CLI outputs on Linux; environment probe is direct same-runtime same-environment subprocess. Slice D nested producer subprocesses use its own minimal environment, so locale and TZ propagation to those children is not qualified. No separate test suite, joined 19-family, host/device/browser/Windows/native/deployment qualification.',
            'cells':matrix}
PINNED={'A': ('Pocket-Lattice-L20-V3-A-compositional-source.zip',
       39829,
       'a1e7309d42d8beb690c755686726a80534b0ecbc96e1bdeb631267b23cea4e78',
       '66dfe6fbac349dd225d3d7e1895520c83a54c413',
       '13d247a8d58dbd1e09e4e170fabd7dd36b1cf2f9'),
 'B': ('Pocket-Lattice-L20-V3-B-compositional-source.zip',
       30608,
       '13e29e274ae199450b1d599cc2dbea7a165e0b0a365e9eb941db7702560dd536',
       '74315a06b2c1c7ad60a90b8ff61ecb01230dff8a',
       'e3921482988a8b306f1ea1b53c1d0bfa92fe38be'),
 'C': ('Pocket-Lattice-L20-V3-C-compositional-source.zip',
       48940,
       '79e122fbabaa458fcbc55951535964cfc9a709367062ba85337f0190618deb17',
       '1ca7b1a7df99388fc5941ee08cb38065b7318a75',
       '67ae66fb6044374fb61348f6f8cfa0239bca64db'),
 'D': ('Pocket-Lattice-L20-V3-D-compositional-source.zip',
       55950,
       '126754490c26d274c4ac5f6f1c4112e08ddbaf7791277a2da9e1f715ad67d693',
       '5ca7d5a5abbd154fdaeda20da30c8f2724ed0e31',
       'f3ae34fcf15ad78a675ebcc76791510429c9b647'),
 'E': ('Pocket-Lattice-L20-V3-E-compositional-source.zip',
       42956,
       '53b8cde44c747c97bf586278ff6aa9c9fa97ecafec2ee8a969aa7f33375b79a7',
       'bccc9d6f4c4d5b0fab5dd7c3c23434ee6bc82306',
       'b0c3dc2ae931dbab1cc627f6dafe8769154c5f0a')}
if __name__=='__main__':
    require(len(sys.argv)==2,'usage: verify_matrix.py exact-originals-directory')
    r=main(pathlib.Path(sys.argv[1]).resolve())
    print(json.dumps(r,sort_keys=True,indent=2))
    raise SystemExit(0 if r['all_matrix_contracts_passed'] else 1)
