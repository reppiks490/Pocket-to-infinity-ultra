"""Fixed reviewed five-pack source addendum verification; no manifest dispatch."""
import hashlib,io,json,os,pathlib,re,stat,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent
ROOT_PREFIX=pathlib.PurePosixPath('portable_lattice')
STDLIB_ENV={'PATH':os.defpath,'PYTHONDONTWRITEBYTECODE':'1'}
# Literal per-pack source and CLI entrypoints, not commands read from metadata.
FIXED={
 'L02-V3-A':('portable_lattice/l02/three-way',
     ['-B','-m','unittest','discover','-s','portable_lattice/l02/three-way','-v'],'',
     ['-B','portable_lattice/l02/three-way/three_way.py'],
     [('example.json','example.expected.json'),('example.conflict.json','example.conflict.expected.json')],12),
 'L10-V3-A':('portable_lattice/l10/coupled-wave-bounds',
     ['-B','-m','unittest','-v','test_coupled.py'],'portable_lattice/l10/coupled-wave-bounds',
     ['-I','-B','portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py'],
     [('example.json','example.expected.json')],8),
 'L16-V3-A':('portable_lattice/l16/chunk-stream',
     ['-B','-m','unittest','-v','portable_lattice.l16.chunk-stream.test_stream'],'',
     ['-B','-m','portable_lattice.l16.chunk-stream.stream_quarantine'],
     [('example.json','example.expected.json')],7),
 'L18-V3-A':('portable_lattice/l18/frontier',
     ['-B','-m','unittest','-v','test_frontier.py'],'portable_lattice/l18/frontier',
     ['-I','-B','portable_lattice/l18/frontier/frontier.py'],
     [('example.json','example.expected.json')],8),
 'L20-V3-A':('portable_lattice/l20/compositional-acceptance-v1',
     ['-B','portable_lattice/l20/compositional-acceptance-v1/test_slice_a.py'],'',
     ['-I','-B','portable_lattice/l20/compositional-acceptance-v1/slice_a.py'],
     [('example.json','example.expected.json')],10),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def json_read(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,'duplicate metadata key');d[k]=v
        return d
    return json.loads(path.read_bytes(),object_pairs_hook=unique)
def safe_name(name):
    p=pathlib.PurePosixPath(name)
    return bool(re.fullmatch(r'[A-Za-z0-9._/-]+',name) and not p.is_absolute() and p.as_posix()==name
                and not any(x in ('.','..') or x.startswith('.') for x in p.parts)
                and (name=='SHA256SUMS' or p.parts[:1]==ROOT_PREFIX.parts))
def checked_archive(path,pin):
    b=path.read_bytes()
    require(len(b)==pin['bytes']<=2*1024*1024 and sha(b)==pin['sha256'] and git(b)==pin['git_blob'],'archive identity mismatch')
    files={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        seen=set();total=0
        require(1<=len(z.infolist())<=100,'member count limit')
        for i in z.infolist():
            n=i.filename
            require(safe_name(n) and n not in seen and not i.is_dir(),'unsafe/duplicate member')
            require(stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'nonregular member')
            require(not i.flag_bits&1 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'unsupported ZIP entry')
            total+=i.file_size
            require(i.file_size<=1024*1024 and total<=2*1024*1024,'expanded byte limit')
            seen.add(n);files[n]=z.read(i)
        require(z.testzip() is None,'archive CRC mismatch')
    got={n:{'bytes':len(v),'sha256':sha(v)} for n,v in sorted(files.items())}
    require(got==pin['members'],'member inventory mismatch')
    # Per-pack source manifests differ in location but use root-relative checksums.
    sums='SHA256SUMS' if 'SHA256SUMS' in files else FIXED[pin['mission']][0]+'/SHA256SUMS'
    declared={}
    for line in files[sums].decode('utf-8').splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (?:\./)?([A-Za-z0-9._/-]+)',line)
        require(m is not None,'malformed member checksum')
        h,n=m.groups()
        require(n not in declared and n in files and sha(files[n])==h,'member checksum mismatch')
        declared[n]=h
    require(set(declared)==set(files)-{sums},'checksum coverage mismatch')
    return files
def call(root,args,relative='',data=None):
    env=dict(STDLIB_ENV,PYTHONPATH=str(root))
    return subprocess.run([sys.executable,*args],input=data,capture_output=True,cwd=root/relative,env=env,timeout=180)
def replay(root,mission,files):
    d,test,cwd,cli,fixtures,n=FIXED[mission]
    p=call(root,test,cwd)
    combined=p.stdout+p.stderr
    found=re.findall(rb'Ran (\d+) tests? in ',combined)
    require(p.returncode==0 and found==[str(n).encode()] and re.search(rb'\nOK\s*$',combined) is not None,
            'test suite did not pass exact expected count: '+mission)
    fixture_hashes=[]
    family_receipt=None
    for in_name,out_name in fixtures:
        p=call(root,cli,data=files[d+'/'+in_name])
        expected=files[d+'/'+out_name]
        require(p.returncode==0 and not p.stderr and p.stdout==expected,'fixed CLI fixture mismatch: '+mission)
        fixture_hashes.append({'input':d+'/'+in_name,'input_sha256':sha(files[d+'/'+in_name]),
                              'output':d+'/'+out_name,'output_sha256':sha(p.stdout)})
        if mission=='L20-V3-A':
            result=json.loads(p.stdout)
            cover=result['coverage']
            require(cover['executed_count']==6 and cover['portfolio_total']==19 and cover['executed_families']==['L16','L15','L01','L06','L13','L14'] and len(cover['unexecuted_families'])==13 and cover['external_completeness_verified'] is False,'compositional scope mismatch')
            family_receipt={'sha256':sha(p.stdout),'executed_families':cover['executed_families'],'unexecuted_families':cover['unexecuted_families'],'portfolio_total':19}
    parity=None
    if mission=='L02-V3-A':
        p=call(root,['-B','portable_lattice/l02/three-way/parity.py'])
        expected=files[d+'/parity.expected.json']
        require(p.returncode==0 and not p.stderr and p.stdout==expected,'L02 exact parity receipt mismatch')
        parity=sha(p.stdout)
    after={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
    require(after=={n:sha(v) for n,v in files.items()},'source changed during replay')
    return {'mission':mission,'methods_replayed':n,'fixtures':fixture_hashes,'exact_parity_receipt_sha256':parity,
            'compositional_fixture_sha256':family_receipt,'member_count':len(files),'source_unchanged':True}
def main():
    manifest=json_read(HERE/'SOURCE_MANIFEST.json')
    require(manifest['schema']=='pocket.lattice.l20.source_addendum_v10.v1','wrong manifest')
    # Pin identity tuples literally in source; never select executable module names or commands from the manifest.
    pins=manifest['originals']
    require({p['mission'] for p in pins}==set(FIXED) and len(pins)==len(FIXED),'unexpected original set')
    require({p['mission']:(p['filename'],p['bytes'],p['sha256'],p['git_blob'],p['head']) for p in pins}==PINNED,'original identity changed')
    require({x.name for x in (HERE/'archives').iterdir()}=={p['filename'] for p in pins},'extra nested archive')
    # Preflight ALL ZIPs before any subprocess runs. Extract each into an independent temporary tree.
    all_files={p['mission']:checked_archive(HERE/'archives'/p['filename'],p) for p in pins}
    overlaps={}
    for mission,files in all_files.items():
        for n,v in files.items():overlaps.setdefault(n,[]).append((mission,sha(v)))
    duplicated=[{'path':n,'members':pairs,'byte_identical':len({h for _,h in pairs})==1} for n,pairs in sorted(overlaps.items()) if len(pairs)>1]
    require(all(row['byte_identical'] or row['path']=='SHA256SUMS' for row in duplicated),'conflicting duplicate source path')
    results=[]
    for mission in sorted(FIXED):
        files=all_files[mission]
        with tempfile.TemporaryDirectory(prefix='lattice-v10-') as td:
            root=pathlib.Path(td)
            for n,b in files.items():
                target=root/n
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(b)
            results.append(replay(root,mission,files))
    methods=sum(r['methods_replayed'] for r in results);fixtures=sum(len(r['fixtures']) for r in results)
    require(methods==45 and fixtures==6,'fixed replay totals mismatch')
    return {'schema':'pocket.lattice.l20.source_addendum_v10.replay.v1','source_manifest_sha256':sha((HERE/'SOURCE_MANIFEST.json').read_bytes()),
            'prior_references_sha256':sha((HERE/'FROZEN_REFERENCES.json').read_bytes()),
            'original_archives':len(results),'repeated_method_executions':methods,'fixed_cli_fixtures_replayed':fixtures,
            'new_packaging_method_credit':0,'new_packaging_fixture_credit':0,
            'combined_distinct_methods':806,'combined_distinct_fixtures':101,
            'compositional_scope':'6/19 families actually called by V3-A; no portfolio/native/device/browser/deployment claim',
            'native_indexes_replayed':False,'duplicate_paths_preserved_separately':duplicated,'packs':results}
PINNED={'L02-V3-A': ('Pocket-Lattice-L02-V3-A-three-way-source.zip',
              38412,
              'ea4e8d0946cb177293e1c22567e4cbb5d7601c633bf5a212e25d6425a3bd86a4',
              'a468edd7ad97c5870c6d23969eb02b1970fbe09e',
              '9cf18edd46dc8f9650d10760d41f1f9b434dacde'),
 'L10-V3-A': ('Pocket-Lattice-L10-V3-A-source.zip',
              15386,
              '33f6978a740484a50bf8f6c090d1d1749d181263ba877bfd1df774450669b0b2',
              '94c4166e9918ea01d0e1a990f027e0298d7d696f',
              'fe34871205be25f6c63535d01d250f26d77afbae'),
 'L16-V3-A': ('Pocket-Lattice-L16-V3-A-source.zip',
              11815,
              'f1b202b087a328dc142aa13fe73a2791534c071752be437f47aa5efb9a683987',
              '0679e2f022054616072adab6e92a6bdc125fded6',
              '4e9857e4ec9c80b0f3d439f28ec44edc32237c7c'),
 'L18-V3-A': ('Pocket-Lattice-L18-V3-A-source.zip',
              14783,
              '8e018e00e53aafa40ad6be325d7387c5355289d0e1da92ab10c68346d4a9415d',
              'df15a4234eac1a73124777ff5bd41d75a99fec6a',
              'f8a8a7a988a0de1d87f6d1be3a6a4940bd44c444'),
 'L20-V3-A': ('Pocket-Lattice-L20-V3-A-compositional-source.zip',
              39829,
              'a1e7309d42d8beb690c755686726a80534b0ecbc96e1bdeb631267b23cea4e78',
              '66dfe6fbac349dd225d3d7e1895520c83a54c413',
              '13d247a8d58dbd1e09e4e170fabd7dd36b1cf2f9')}
if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
