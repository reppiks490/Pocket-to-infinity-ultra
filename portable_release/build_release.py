"""Construct/verify one fixed reviewed Pocket source ZIP. No generic archive or installer."""
import hashlib,io,json,os,pathlib,re,shutil,sys,zipfile
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent
MANIFEST_SHA256='39a1b6c6f94c99de67cd26f60a1edc946078da5fb28ee3a01ce7595849c61cf5'
FORMAT='pocket-ultra-reviewed-source-v1'
ARCHIVE='pocket-ultra-207-source.zip'
EXTRACTED='pocket-ultra-207-source'
MAX_FILE=500000
MAX_TOTAL=2000000
MAX_ZIP=2500000
STAMP=(1980,1,1,0,0,0)
MODE=0o100644<<16
def require(ok):
    if not ok:raise ValueError('fixed release contract refused')
def sha(b):return hashlib.sha256(b).hexdigest()
def path_ok(s):
    require(type(s) is str and len(s)<=160 and re.fullmatch(r'[A-Za-z0-9_.\-/]+',s) is not None)
    p=pathlib.PurePosixPath(s)
    require(not p.is_absolute() and str(p)==s and all(x not in ('','.','..') for x in p.parts))
    require(s=='START_HERE.md' or (len(p.parts)>=2 and (p.parts[0].startswith('portable_') or p.parts[0]=='offline') and p.parts[0]!='portable_release'))
    return p
def file_bytes(root,rel,max_bytes,length=None):
    p=pathlib.PurePosixPath(rel);require(not p.is_absolute() and all(x not in ('','.','..') for x in p.parts))
    dest=root
    for part in p.parts:
        dest=dest/part;require(not dest.is_symlink())
    require(dest.is_file() and dest.resolve().is_relative_to(root.resolve()))
    n=dest.stat().st_size;require(n<=max_bytes and (length is None or n==length))
    with dest.open('rb') as f:b=f.read(max_bytes+1)
    require(len(b)==n)
    return b
def manifest():
    raw=file_bytes(HERE,'PACKAGE_MANIFEST.json',100000)
    require(sha(raw)==MANIFEST_SHA256)
    m=json.loads(raw);require(m['format']==FORMAT and m['entrypoints']==207 and m['original_source_members']==201)
    require(type(m['members']) is list and len(m['members'])==202)
    seen=set();total=0
    for e in m['members']:
        require(set(e)=={'path','bytes','sha256'});p=path_ok(e['path'])
        require(str(p).casefold() not in seen and re.fullmatch(r'[0-9a-f]{64}',e['sha256']) is not None)
        seen.add(str(p).casefold());n=e['bytes'];require(type(n) is int and 0<=n<=MAX_FILE);total+=n
    require(total<=MAX_TOTAL and 'start_here.md' in seen and len(seen)==202)
    return raw,m
def member_data(root):
    raw,m=manifest()
    known={e['path'] for e in m['members'] if e['path']!='START_HERE.md'}
    # Only inspect the known portable source directories, not repository root,
    # other branches, legacy archive areas or unreviewed offline extras.
    dirs={pathlib.PurePosixPath(p).parts[0] for p in known if p.startswith('portable_')}
    for name in sorted(dirs):
        top=root/name;require(top.is_dir() and not top.is_symlink())
        count=0
        for folder,subdirs,files in os.walk(top,followlinks=False):
            for d in subdirs:require(not (pathlib.Path(folder)/d).is_symlink())
            for f in files:
                count+=1;require(count<=300)
                p=pathlib.Path(folder)/f;require(not p.is_symlink() and p.relative_to(root).as_posix() in known)
    data={}
    for e in m['members']:
        rel=e['path']
        b=file_bytes(HERE,'START_HERE.md',MAX_FILE,e['bytes']) if rel=='START_HERE.md' else file_bytes(root,rel,MAX_FILE,e['bytes'])
        require(sha(b)==e['sha256']);data[rel]=b
    data['PACKAGE_MANIFEST.json']=raw
    return data
def canonical_zip(data):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for path,b in sorted(data.items()):
            i=zipfile.ZipInfo(path,date_time=STAMP);i.create_system=3;i.external_attr=MODE;i.compress_type=zipfile.ZIP_STORED
            i.extra=b'';i.comment=b'';z.writestr(i,b)
    b=out.getvalue();require(len(b)<=MAX_ZIP);return b
def build_bytes(root=ROOT):return canonical_zip(member_data(root))
def verify_bytes(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_ZIP)
    trusted,m=manifest();records={e['path']:e for e in m['members']};expected=set(records)|{'PACKAGE_MANIFEST.json'}
    data={}
    with zipfile.ZipFile(io.BytesIO(raw),'r',allowZip64=False) as z:
        members=z.infolist();require(len(members)==203 and {x.filename for x in members}==expected and z.comment==b'')
        for i in members:
            n=i.filename;size=len(trusted) if n=='PACKAGE_MANIFEST.json' else records[n]['bytes']
            require(i.file_size==size and i.compress_size==size and i.compress_type==zipfile.ZIP_STORED and i.date_time==STAMP and i.create_system==3 and i.external_attr==MODE and not i.extra and not i.comment and not i.is_dir())
            b=z.read(i);require(len(b)==size)
            require(b==trusted if n=='PACKAGE_MANIFEST.json' else sha(b)==records[n]['sha256'])
            data[n]=b
        require(z.testzip() is None)
    # Reject all noncanonical archive framing; exact bytes, not merely same payload.
    require(canonical_zip(data)==raw)
    receipt={'format':FORMAT,'source_commit':m['source_commit'],'entrypoints':m['entrypoints'],'members':len(data),'source_members':m['original_source_members'],'bytes':len(raw),'sha256':sha(raw),'manifest_sha256':MANIFEST_SHA256}
    return receipt,data
def fixed_archive(cwd):
    return file_bytes(cwd,ARCHIVE,MAX_ZIP)
def write_archive(cwd,raw):
    receipt,_=verify_bytes(raw)
    with (cwd/ARCHIVE).open('xb') as f:f.write(raw)
    return receipt
def extract_verified(cwd,raw):
    receipt,data=verify_bytes(raw);dest=cwd/EXTRACTED
    dest.mkdir() # no overwrite, no symlink following; only exact validated names.
    try:
        for rel,b in sorted(data.items()):
            p=dest/pathlib.PurePosixPath(rel);p.parent.mkdir(parents=True,exist_ok=True)
            require(not p.is_symlink() and p.resolve().is_relative_to(dest.resolve()))
            with p.open('xb') as f:f.write(b)
    except Exception:
        # Only our newly and exclusively created directory.
        shutil.rmtree(dest);raise
    return {**receipt,'extracted_directory':EXTRACTED}
def main():
    require(len(sys.argv)==2 and sys.argv[1] in ('build','verify','extract'))
    cmd=sys.argv[1];cwd=pathlib.Path.cwd()
    if cmd=='build':r=write_archive(cwd,build_bytes())
    elif cmd=='verify':r,_=verify_bytes(fixed_archive(cwd))
    else:r=extract_verified(cwd,fixed_archive(cwd))
    print(json.dumps(r,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,TypeError,KeyError,zipfile.BadZipFile,RuntimeError):raise SystemExit('Reviewed source package refused or unavailable') from None
