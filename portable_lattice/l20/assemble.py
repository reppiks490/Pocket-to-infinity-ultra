from pathlib import Path
import hashlib,json,zipfile,re
from pathlib import PurePosixPath as PP
expected='''l01 b7a091547e9c2bf203ed7a609922f4e4df9d70f32de95abe8edc191e4e09e826
l02 e1660b779ab7253c8c3e963bf506ebb42c616d54e5c8207c1f41e20f36445d38
l03 7283df11413b6eb45c03adc7f99161188b23b9c8860bc8a54aba7d8ccf9484ee
l04 c9d4c6db5c7685a247f22ef3bf6b62c103d38b1b4f8eddccb6dcb2ba1217a685
l05 b0d262883b42c8e843c1a9da3b4ea2097eafe282812c7241a1acef046c5f2c09
l06 967923795553289fead75a4c7afdff55665ae4d169e7f904ba2bc7b3aedc0f2f
l07 f6b87f346d8482eaaa8acbf97a0960510048e8f419d2b919647eeefcaf99d14f
l08 becb3e97706866644c23ca06058a9bffa77210a43aa712a3e5c65205b67f999b
l09 1a49f16ee44e2aca5912526292560c82b203e1bfe5e1e2a4d91d156b58484f69
l10 690531e1ad61919c810ff1f1dd25f6f235a92549e1be98f4d363ed5029335eca
l11 96596a1cd28550393b39484bbd87ab5000ec941b5735e339c2e4f14ad543952f
l12 d70dc47341843fc0258d3264923ed8adce158581b4e7235c5e477ab652bae510
l13 9ad785d4236e98b9487a6a5cb7c792c39a03c9506d1fca86e599dadf3c4e7300
l14 b6ba1544fdc634415563065730b8c60bad85b40fe524ed32307da34a1f9913b0
l15 478015dd35742f5f4dcd40ac3c38126640f4850f3be3f2caf3c95c9ec75fd44f
l16 db58707b06e4d0edb7833baae53409119d89a1f1e0c4098beffbdb782d371a64
l17 de762e0f3b5f7b2e32ba041e3609e7f22f91e2ba63e9c7c3d6f295d1ca633c60
l18 b56101a5f0fba34775e445df06214a658ec9238d29eb6b8a5ce94cd188fbe647
l19 b0008a6075bffd404e0f1bc4a407991aa8109771f675a49844889ab11d848d8b
e01 ab25828fffae27c5ad33c8ac1c0d29a277246f11897bbf68dc16337759654d73'''
expected=dict(line.split() for line in expected.splitlines())
sha=lambda b:hashlib.sha256(b).hexdigest()
build=Path('build'); members={}
for mission,expected_digest in expected.items():
 p=Path('..')/f'pocket-lattice-{mission}-20261231'
 z=p/f'Pocket-Lattice-{mission.upper()}-source.zip'
 if not z.is_file():z=p/'portable_lattice'/mission/z.name
 assert sha(z.read_bytes())==expected_digest,mission
 with zipfile.ZipFile(z) as f:
  assert f.testzip() is None
  names=f.namelist()
  assert len(set(names))==len(names)
  for n in names:
   assert PP(n).as_posix()==n and not PP(n).is_absolute() and '..' not in PP(n).parts and not n.endswith('/') and not n.endswith('.zip')
   assert f.getinfo(n).file_size<=2*1024*1024
  if mission!='e01':
   raw={}
   for name in names:
    basename=PP(name).name
    assert name in (basename,f'portable_lattice/{mission}/{basename}')
    assert re.fullmatch(r'[A-Za-z0-9_.-]+',basename)
    assert basename not in raw
    raw[basename]=f.read(name)
   hashes={}
   for line in raw['SHA256SUMS'].decode().splitlines():
    digest,name=line.split('  ',1)
    assert name not in hashes
    hashes[name]=digest
   assert set(hashes)==set(raw)-{'SHA256SUMS'},(mission,set(hashes),set(raw))
   for name,digest in hashes.items():assert sha(raw[name])==digest,(mission,name)
   assembled={f'portable_lattice/{mission}/{n}':data for n,data in raw.items()}
  else:
   raw={n:f.read(n) for n in names}
   man=json.loads(raw['MANIFEST.json'])
   assert set(man['files'])==set(raw)-{'MANIFEST.json'}
   for n,digest in man['files'].items():assert sha(raw[n])==digest
   for n,dep in man['dependencies'].items():
    full='portable_lattice/'+n
    assert full in members and members[full]==raw[full] and sha(raw[full])==dep['sha256']
   assembled={n:data for n,data in raw.items() if n not in members}
  for n,v in assembled.items():
   assert n not in members
   members[n]=v
for n,data in members.items():
 p=build/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
Path('base_manifest.json').write_text(json.dumps({'format':'pocket-lattice-l20-manifest-v1','source_zip_sha256':expected,'members':{n:sha(b) for n,b in sorted(members.items())}},sort_keys=True,indent=2)+'\n')
print('verified component ZIPs',len(expected),'combined members',len(members))
