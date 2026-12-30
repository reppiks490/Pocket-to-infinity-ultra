"""Check a complete T-115 extraction and optionally recover the exact base without Git."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
BASE='0298e7b93f4df5295488bb61143e118a912b7d12'
TREE='777b0b5d687350040b55f8355afe9d6cb9433e8d'

def require(ok,message):
    if not ok:
        raise ValueError(message)

def relative(name):
    p=PurePosixPath(name)
    require(p.parts and name and '\\' not in name and not p.is_absolute() and '..' not in p.parts and
            p.as_posix()==name and '.git' not in p.parts and ':' not in name,'Unsafe file name')
    return p

def read(name):
    path=ROOT/relative(name)
    require(path.resolve()==path and path.is_file(),'Invalid path '+name)
    return path.read_bytes()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git_object(kind,body):
    header=kind+b' '+str(len(body)).encode()+b'\0'
    return hashlib.sha1(header+body).digest()

def git_tree(files):
    nodes={}
    for name,(mode,data) in files.items():
        p=relative(name)
        node=nodes
        for part in p.parts[:-1]:
            node=node.setdefault(part,{})
        node[p.name]=(mode,git_object(b'blob',data))
    def visit(node):
        entries=[]
        for label,v in node.items():
            folder=isinstance(v,dict)
            mode,oid=('40000',visit(v)) if folder else v
            key=label.encode()
            entries.append((key+b'/' if folder else key, mode.encode()+b' '+key+b'\0'+oid))
        return git_object(b'tree',b''.join(item[1] for item in sorted(entries)))
    return visit(nodes).hex()

def recover():
    manifest=json.loads(read('maker/evidence/base.json'))
    require(manifest['commit']==BASE and manifest['tree']==TREE,'Base ID')
    files={}
    for name,entry in manifest['files'].items():
        relative(name)
        if 'prior' in entry:
            compressed=base64.b64decode(entry['prior'],validate=True)
            inflater=zlib.decompressobj()
            data=inflater.decompress(compressed,4_000_000)
            require(inflater.eof and not inflater.unused_data,'Bad prior source')
        else:
            data=read(name)
        require(sha(data)==entry['sha256'] and entry['mode'] in ('100644','100755'),'Base mismatch '+name)
        files[name]=(entry['mode'],data)
    require(git_tree(files)==TREE,'Base tree mismatch')
    return files

def operations(data):
    groups=json.loads(data)
    items=[t for group in groups.values() for t in group]
    tools={t['name']:t for t in items}
    require(len(tools)==len(items),'Duplicate operation')
    return tools

def verify():
    files=recover()
    checked=set()
    for folder in ['signal_lab','portable_unified','maker']:
        for line in read(folder+'/SHA256SUMS').decode().splitlines():
            digest,path=line.split('  ',1)
            name=folder+'/'+path
            require(name not in checked and sha(read(name))==digest,'Bad checksum '+name)
            checked.add(name)
        checked.add(folder+'/SHA256SUMS')
    changes=read('maker/CHANGED.tsv').decode().splitlines()
    status={}
    for line in changes[1:]:
        code,name,digest=line.split('\t')
        require(code==('M' if name in files else 'A') and name not in status,'Wrong change status')
        if name not in checked:
            require(sha(read(name))==digest,'Bad change '+name)
        else:
            require(digest=='pack','Expected pack checksum')
        status[name]=code
    modified={name for name,(_,value) in files.items() if read(name)!=value}
    require(modified=={k for k,v in status.items() if v=='M'},'Changed baseline file set')
    require(checked-set(files)<=set(status),'Unlisted addition')
    current=operations(read('portable_unified/manifest.json'))
    previous=operations(files['portable_unified/manifest.json'][1])
    require(len(previous)==226 and len(current)==385 and
            all(current.get(k)==v for k,v in previous.items()),'Base descriptors differ')
    maker=json.loads(read('maker/manifest.json'))
    names={t['name'] for t in maker}
    require(len(names)==118 and all(current[t['name']]==t for t in maker),'Maker schema drift')
    signal={t['id'] for t in json.loads(read('signal_lab/manifest.json'))['tools']}
    require(set(current)-set(previous)==names|signal|{'lab.document'},'Added route set')
    entry=json.loads(read('maker/home-entry.json'))
    require({t['id'] for t in entry['tools']}==signal|names and len(entry['tools'])==158 and
            entry['home_sha256']==sha(read('maker/'+entry['start'])),'Launcher mismatch')
    route_rows=read('maker/evidence/routes.tsv').decode().splitlines()[1:]
    require(len(route_rows)==len(current),'Route receipt length')
    seen=set()
    for line in route_rows:
        n,group,origin,provider,mobile,digest=line.split('\t')
        require(n not in seen and n in current and provider=='local' and
                (mobile=='yes')==(n in names|signal),'Route receipt '+n)
        seen.add(n)
        require(sha(json.dumps(current[n],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())==digest,
                'Descriptor digest '+n)
    pins=json.loads(read('portable_unified/source_pins.json'))
    require(len(pins)==244 and all(sha(read(f))==d for f,d in pins.items()),'Gateway pins')
    gateway=json.loads(read('portable_unified/VERIFICATION.json'))
    maker_report=json.loads(read('maker/evidence/verified.json'))
    require(gateway['entrypoints']==385 and gateway['suites']['maker']['parity']==118,'Gateway evidence')
    require(all(sha(read('maker/'+k))==v for k,v in maker_report['sha256'].items()),'Build evidence')
    print(json.dumps(dict(base=BASE,tree=TREE,baseFiles=len(files),changed=len(status),
                          addedFiles=len(status)-len(modified),modifiedFiles=len(modified),
                          preservedDescriptors=len(previous),gateway=len(current),maker=len(names),
                          homeTools=len(entry['tools']),gatewayPins=len(pins))))
    return files

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extract-base',type=Path,help='New directory for the verified original main tree')
    args=parser.parse_args()
    baseline=verify()
    if args.extract_base:
        dest=Path(os.path.abspath(args.extract_base))
        require(dest.resolve()==dest and not dest.is_relative_to(ROOT),'Choose a new directory outside the checkout with no symlinks')
        dest.mkdir(mode=0o700,exist_ok=False)
        for name,(mode,data) in baseline.items():
            target=dest/name
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:
                stream.write(data)
            target.chmod(0o700 if mode=='100755' else 0o600)
        require(git_tree({name:(mode,(dest/name).read_bytes()) for name,(mode,_) in baseline.items()})==TREE,'Readback mismatch')
        print('Restored the verified original tree in a new folder.')
