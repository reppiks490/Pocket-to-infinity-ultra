"""Fixed reviewed five-pack source addendum v11 verification; no manifest dispatch."""
import hashlib,io,json,os,pathlib,re,stat,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent
ROOT_PREFIX=pathlib.PurePosixPath('portable_lattice')
STDLIB_ENV={'PATH':os.defpath,'PYTHONDONTWRITEBYTECODE':'1'}
# Literal per-pack source and CLI entrypoints, not commands read from metadata.
FIXED={
 'L01-V3-A':('portable_lattice/l01/partition-proof',
     ['-B','-m','unittest','-v','test_partition.py'],'portable_lattice/l01/partition-proof',
     ['-I','-B','portable_lattice/l01/partition-proof/partition_proof.py'],
     [('example.json','example.expected.json',[])],8),
 'L03-V3-A':('portable_lattice/l03/uncertain-grid',
     ['-B','portable_lattice/l03/uncertain-grid/test_uncertain_grid.py'],'',
     ['-I','-B','portable_lattice/l03/uncertain-grid/uncertain_grid.py'],
     [('example.json','example.expected.json',[])],16),
 'L04-V3-A':('portable_lattice/l04/asof-surface',
     ['-B','portable_lattice/l04/asof-surface/test_surface.py'],'',
     ['-B','portable_lattice/l04/asof-surface/surface.py'],
     [('example.json','example.expected.json',[]),('example.json','lookup.expected.json',
       ['--lookup','2026-01-01T00:00:02Z','2026-01-01T00:00:03Z'])],12),
 'L19-V3-A':('portable_lattice/l19/exception-dossier',
     ['-B','-m','unittest','-v','portable_lattice.l19.exception-dossier.test_dossier'],'',
     ['-B','-m','portable_lattice.l19.exception-dossier.dossier'],
     [('example.json','example.expected.json',[])],8),
 'L20-V3-B':('portable_lattice/l20/compositional-acceptance-v1/slice-b',
     ['-B','portable_lattice/l20/compositional-acceptance-v1/slice-b/test_slice_b.py'],'',
     ['-I','-B','portable_lattice/l20/compositional-acceptance-v1/slice-b/slice_b.py'],
     [('example.json','example.expected.json',[])],15),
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
def check_tests(root,args,cwd,n,mission):
    p=call(root,args,cwd)
    combined=p.stdout+p.stderr
    found=re.findall(rb'Ran (\d+) tests? in ',combined)
    require(p.returncode==0 and found==[str(n).encode()] and re.search(rb'\nOK\s*$',combined) is not None,
            'suite did not pass exact expected count: '+mission)
def replay(root,mission,files):
    d,test,cwd,cli,fixtures,n=FIXED[mission]
    check_tests(root,test,cwd,n,mission)
    fixture_hashes=[];family_receipt=None;separate_artifacts=None
    for in_name,out_name,flags in fixtures:
        p=call(root,cli+flags,data=files[d+'/'+in_name])
        expected=files[d+'/'+out_name]
        require(p.returncode==0 and not p.stderr and p.stdout==expected,'fixed CLI fixture mismatch: '+mission)
        fixture_hashes.append({'input':d+'/'+in_name,'input_sha256':sha(files[d+'/'+in_name]),
                              'output':d+'/'+out_name,'output_sha256':sha(p.stdout)})
        if mission=='L20-V3-B':
            result=json.loads(p.stdout)
            require(result['family_count']==3 and result['families']==['L08','L07','L02'] and result['prior_external']['families']==6 and result['prior_external']['executed_here'] is False,'compositional scope mismatch')
            family_receipt={'sha256':sha(p.stdout),'executed_families':result['families'],'prior_slice_a_executed_here':False,'prior_slice_a_family_count':6}
        if mission=='L19-V3-A':
            result=json.loads(p.stdout)
            separate_artifacts={}
            for key,ext in [('html','html'),('text','txt')]:
                content=result[key].encode('utf-8')
                require(content==files[d+'/example.'+ext] and sha(content)==result[key+'_sha256'],'static dossier artifact mismatch')
                separate_artifacts[key]=sha(content)
            require(sha(json.dumps(result['machine'],ensure_ascii=True,sort_keys=True,separators=(',',':')).encode())==result['machine_sha256'],'dossier machine digest mismatch')
            separate_artifacts['machine']=result['machine_sha256']
    pinned_methods=0;pinned_fixtures=[]
    if mission=='L04-V3-A':
        # Existing root suite/fixture are repeated controls, never new credit.
        check_tests(root,['-B','portable_lattice/l04/test_bitemporal.py'],'',12,'L04 original root controls')
        pinned_methods=12
        source='portable_lattice/l04/example.json';expected='portable_lattice/l04/example.expected.json'
        p=call(root,['-B','portable_lattice/l04/bitemporal.py'],data=files[source])
        require(p.returncode==0 and not p.stderr and p.stdout==files[expected],'old L04 root fixture mismatch')
        pinned_fixtures=[{'input':source,'input_sha256':sha(files[source]),'output':expected,'output_sha256':sha(p.stdout)}]
    after={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
    require(after=={n:sha(v) for n,v in files.items()},'source changed during replay')
    return {'mission':mission,'new_source_methods_replayed':n,'new_source_fixtures_replayed':fixture_hashes,
            'prior_pinned_methods_replayed':pinned_methods,'prior_pinned_fixtures_replayed':pinned_fixtures,
            'compositional_scope':family_receipt,'dossier_artifacts_checked_no_fixture_credit':separate_artifacts,
            'member_count':len(files),'source_unchanged':True}
def main():
    manifest=json_read(HERE/'SOURCE_MANIFEST.json')
    require(manifest['schema']=='pocket.lattice.l20.source_addendum_v11.v1','wrong manifest')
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
    previous=HERE/'PRIOR_V10_SOURCE_MANIFEST.json'
    require(sha(previous.read_bytes())=='231754d9726ab1a53a6d8bd3be50048350fb8512488144891b0ff5d9ac2a1463','prior v10 manifest changed')
    prior=json_read(previous)
    require(prior['combined_distinct_methods']==806 and prior['combined_distinct_fixtures']==101,'prior source totals mismatch')
    older={}
    for pin in prior['originals']:
        for name,d in pin['members'].items():older.setdefault(name,[]).append((pin['mission'],d['sha256']))
    across=[]
    for name,pairs in sorted(overlaps.items()):
        if name not in older:continue
        old=older[name];equal=len({h for _,h in old+pairs})==1
        require(equal or name=='SHA256SUMS','duplicate prior source path differs: '+name)
        across.append({'path':name,'prior_v10_members':old,'v11_members':pairs,'byte_identical':equal})
    results=[]
    for mission in sorted(FIXED):
        files=all_files[mission]
        with tempfile.TemporaryDirectory(prefix='lattice-v11-') as td:
            root=pathlib.Path(td)
            for n,b in files.items():
                target=root/n
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(b)
            results.append(replay(root,mission,files))
    methods=sum(r['new_source_methods_replayed'] for r in results)
    fixtures=sum(len(r['new_source_fixtures_replayed']) for r in results)
    old_methods=sum(r['prior_pinned_methods_replayed'] for r in results)
    old_fixtures=sum(len(r['prior_pinned_fixtures_replayed']) for r in results)
    require((methods,fixtures,old_methods,old_fixtures)==(59,6,12,1),'fixed replay totals mismatch')
    return {'schema':'pocket.lattice.l20.source_addendum_v11.replay.v1','source_manifest_sha256':sha((HERE/'SOURCE_MANIFEST.json').read_bytes()),
            'prior_references_sha256':sha((HERE/'FROZEN_REFERENCES.json').read_bytes()),
            'prior_v10_manifest_sha256':sha(previous.read_bytes()),
            'original_archives':len(results),'new_source_methods_replayed':methods,'new_source_fixed_fixtures_replayed':fixtures,
            'prior_pinned_methods_repeated':old_methods,'prior_pinned_fixtures_repeated':old_fixtures,
            'total_test_method_executions':methods+old_methods,'total_fixture_replays':fixtures+old_fixtures,
            'new_packaging_method_credit':0,'new_packaging_fixture_credit':0,
            'combined_distinct_methods':865,'combined_distinct_fixtures':107,
            'compositional_scope':'Slice B 3 families executed; Slice A prior 6 not executed here as a composition; no joined nine-family or portfolio/native/device/browser/deployment claim',
            'native_indexes_replayed':False,'duplicate_paths_preserved_separately':duplicated,
            'cross_v10_duplicate_paths_preserved_separately':across,'packs':results}
PINNED={'L01-V3-A': ('Pocket-Lattice-L01-V3-A-source.zip',
              22822,
              'f154e1c98ddc8dfe5e009b3f9fc591867841cf8dac5a23f82c7e7d743d933010',
              '8592d1c7a6389ddfe1c673e3542ec05e5968192b',
              '01a1577979dd3be07e82ba4e42492f6eda00482a'),
 'L03-V3-A': ('Pocket-Lattice-L03-V3-A-uncertain-grid-source.zip',
              15337,
              'ee6dc20d80b7c0df3af9e2051ebe7a962b8e7a3a3a0bf4c81b7c47531b6ac134',
              '854e33eb7f3f9cc6c94010d34f74844eb780600a',
              '0bcec6ee7feffa31f869d670d604b10f206753f4'),
 'L04-V3-A': ('Pocket-Lattice-L04-V3-A-source.zip',
              18786,
              'dfc2203c860593dca21139c30f34ce189d2e3b6ac74e49c79ba39bef97e7c5ef',
              'f7d0323c81392921ec3b30aed9937626fc2dfd6b',
              '4da107946dc4a3db8f502d2b37633a16d000db6a'),
 'L19-V3-A': ('Pocket-Lattice-L19-V3-A-source.zip',
              35959,
              '8465f95395803f3b04529d26a2cf10113b57a588bbf4250fb7b3206a13ec7c51',
              '71cf1539ef1d63377e60b61eaf030d9816d775f9',
              '51d9a1e1b0709470edebf6930d0a6f7eb7511e85'),
 'L20-V3-B': ('Pocket-Lattice-L20-V3-B-compositional-source.zip',
              30608,
              '13e29e274ae199450b1d599cc2dbea7a165e0b0a365e9eb941db7702560dd536',
              '74315a06b2c1c7ad60a90b8ff61ecb01230dff8a',
              'e3921482988a8b306f1ea1b53c1d0bfa92fe38be')}
if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
