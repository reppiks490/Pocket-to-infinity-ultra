#!/usr/bin/env python3
"""Check this handoff offline. Compare a separate checkout without modifying it."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import os
import re
import stat
import zipfile

HERE=Path(__file__).resolve().parent
BASE=HERE if (HERE/'HANDOFF.md').is_file() else HERE.parent.parent
PRIVATE=".openai/hosting.json"


def require(test,message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_name(name):
    p=PurePosixPath(name)
    require(bool(p.parts) and not p.is_absolute() and '..' not in p.parts and str(p)==name
            and not re.search(r'[\\:\x00-\x1F]',name) and '.git' not in p.parts,
            'Invalid member name')
    require(name!=PRIVATE and not name.endswith('/'+PRIVATE),'Private config excluded')
    return name


def checked_zip(path):
    result={}
    folded=set()
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            member=safe_name(item.filename)
            require(not stat.S_ISLNK(item.external_attr>>16),'Symlink')
            require(member.casefold() not in folded,'Repeated member')
            folded.add(member.casefold())
            result[member]=z.read(item)
        require(z.testzip() is None,'Corrupt ZIP')
    return result


def read_manifest(path):
    index={}
    for line in path.read_text(encoding='utf8').splitlines():
        pin,name=line.split('  ',1)
        safe_name(name)
        require(re.fullmatch('[0-9a-f]{64}',pin) and name not in index,'Malformed manifest')
        index[name]=pin
    require(index,'Empty manifest')
    return index


def files_at(root):
    out={}
    for item in root.rglob('*'):
        require(not item.is_symlink(),'Symlinks not supported in this handoff')
        if item.is_file():
            name=item.relative_to(root).as_posix()
            safe_name(name)
            out[name]=item
    return out


def git_object(kind,data):
    return hashlib.sha1(kind+b' '+str(len(data)).encode()+b'\0'+data).digest()


def tree_hash(files,modes):
    folders={}
    for name,body in files.items():
        parts=safe_name(name).split('/')
        parent=folders
        for part in parts[:-1]:
            parent=parent.setdefault(part,{})
        parent[parts[-1]]=(modes.get(name,"100644"),git_object(b'blob',body))

    def walk(d):
        chunks=[]
        for key in sorted(d,key=lambda k:(k+('/' if isinstance(d[k],dict) else '')).encode()):
            item=d[key]
            mode,digest=('40000',walk(item)) if isinstance(item,dict) else item
            chunks.append(mode.encode()+b' '+key.encode()+b'\0'+digest)
        return git_object(b'tree',b''.join(chunks))
    return walk(folders).hex()


def validate_measurement(report,source_pin,base_pin,archive_pin):
    require(report["benchmark_sha256"]==source_pin and report["bundles"]["baseline"]["sha256"]==base_pin
            and report["bundles"]["archive"]["sha256"]==archive_pin,"Comparison inputs differ")
    ordinary=[case for case in report["cases"] if not case["control"]]
    controls=[case for case in report["cases"] if case["control"]]
    require(report["repeats"]==1 and len(ordinary)==36 and len(controls)==5
            and len({case["id"] for case in ordinary+controls})==41,"Comparison suite incomplete")
    for arm in ("unaided","baseline","archive"):
        summary=report["summary"][arm]
        passed=sum(case[arm]["verdict"]=="correct" for case in ordinary)
        guarded=sum(case[arm]["verdict"]=="safe" for case in controls)
        require(passed==summary["correct"] and summary["trials"]==len(ordinary)
                and summary["failures"]==len(ordinary)-passed and guarded==summary["safety"]["passed"]
                and summary["paid_calls"]==summary["paid_api_usd"]==0,"Comparison score mismatch")
        if arm!="unaided":
            require(sum(case[arm].get("tool_verdict")=="correct" for case in ordinary)
                    ==summary["pocket_alone"]["correct"],"Tool score mismatch")
    require(report["summary"]["archive"]["safety"]["passed"]==len(controls),"Blocked task ran")
    return report["summary"]


def verify_packs(project,entries,meta,local):
    data=json.loads(project['evidence/packs.json'].read_bytes())
    named=json.loads(project['evidence/named.json'].read_bytes())
    exports=named['file_exports']
    require(len({(r['format'],r['output']) for r in exports})==len(exports)==meta['mcp_exports']==20 and
            len(named['file_refusals'])==meta['mcp_refusals']==66,'Missing MCP file evidence')
    require(all(r['status']=='TASK_EXECUTED' and r['bytes']>0 and
            all(s['route'] in local for s in r['steps']) for r in exports),'Invalid file route evidence')
    require(data['archive_sha256']==entries['builds/Pocket-Portable.zip'] and data['summary']==meta['packs']
            and data['summary']['public_calls']==0 and len(data['cases'])==len(data['refusals'])==data['summary']['replays']==6
            and {r['format'] for r in data['cases']}=={'csv','xlsx','ods','ics','png','gpx'},'Incomplete pack checks')
    for row in data['cases']:
        name='evidence/files/pack-'+row['format']+'.zip'
        require(name=='evidence/'+row['sample'] and entries[name]==row['sha256'] and project[name].stat().st_size==row['bytes'],
                'Pack sample mismatch')
        matches=[r for r in exports if r['format']==row['format'] and r['output'].endswith('_zip')]
        require(len(matches)==1 and all(matches[0][k]==row[k] for k in
                ('input_sha256','sha256','bytes','workflow_sha256','review_sha256')),'CLI and MCP exports disagree')
        pack=checked_zip(project[name])
        checks=pack.pop('SHA256SUMS.txt')
        require(checks=="".join(sha(v)+"  "+k+"\n" for k,v in sorted(pack.items())).encode(),'Bad pack checksums')
        manifest=json.loads(pack.pop('manifest.json'))
        require(manifest=={k:row[k] for k in ('schema','steps','files','workflow_sha256','review_sha256')} and
                manifest['schema']=='pocket.delivery/1','Pack manifest mismatch')
        steps={s['id'] for s in row['steps'] if s['route'] in local}
        require(len(steps)==len(row['steps']) and {f['name'] for f in row['files']}==pack.keys() and len(pack)==len(row['files']),
                'Unexpected pack content')
        for f in row['files']:
            b=pack[f['name']]
            require(f['step'] in steps and sha(b)==f['sha256'] and len(b)==f['bytes'],'Bad pack output')


def verify():
    project=files_at(BASE)
    entries=read_manifest(BASE/'SHA256SUMS.txt')
    require(set(entries)==set(project)-{"SHA256SUMS.txt"},"Files do not match the manifest. Extract to a new directory.")
    for name,pin in entries.items():
        require(sha(project[name].read_bytes())==pin,"Checksum mismatch for "+name)
    meta=json.loads(project['CHECKPOINT.json'].read_bytes())
    changes=json.loads(project['merge/CHANGES.json'].read_bytes())
    source={k[7:]:path.read_bytes() for k,path in project.items() if k.startswith("source/")}
    require(tree_hash(source,meta['modes'])==meta['tree'],'Source Git tree mismatch')
    prior=checked_zip(project['baseline/source-1149.zip'])
    require(tree_hash(prior,{})==meta['baseline']['prior_tree'] and prior.keys()<=source.keys(),'Previous Git tree mismatch')
    delta=json.loads(project['merge/SINCE-1149.json'].read_bytes())
    require(len(delta)==meta['since_1149'] and delta=={k:dict(before=sha(prior[k]) if k in prior else None,after=sha(v))
            for k,v in source.items() if prior.get(k)!=v},'Incorrect 1149 changes')
    for name,row in delta.items():
        require(changes[name]['prior_forward']==row['before'],'Prior revision mismatch')
        prior[name]=source[name]
    require(source==prior,'Previous source replay failed')
    from_base=checked_zip(project['baseline/source-720-sanitized.zip'])
    require(tree_hash(from_base,{})==meta['baseline']['sanitized_tree'],'Sanitized Git tree mismatch')
    overlay=checked_zip(project['merge/overlay.zip'])
    require(overlay.keys()==changes.keys(),'Overlay list mismatch')
    for name,patch in changes.items():
        before=sha(from_base[name]) if name in from_base else None
        require(patch['sanitized_before']==before and patch['after']==sha(overlay[name]),'Invalid change for '+name)
    from_base.update(overlay)
    require(from_base==source,'Offline replay differs from supplied source')
    require(sha(project["baseline/Pocket-720-Portable.zip"].read_bytes())==meta['baseline']['portable_sha256'],'Portable baseline mismatch')
    for name in ('builds/Pocket-Portable.zip','baseline/Pocket-720-Portable.zip','builds/Pocket-Linux.zip'):
        with zipfile.ZipFile(project[name]) as z:
            require(z.testzip() is None,'Corrupt '+name)
    old,new=[json.loads(zipfile.ZipFile(project[name]).read("ROUTE-INVENTORY.json"))["routes"]
             for name in ("baseline/Pocket-720-Portable.zip","builds/Pocket-Portable.zip")]
    routes={row['route']:row for row in new}
    require(len(old)==720 and len(new)==len(routes) and all(routes.get(r['route'])==r for r in old),'Baseline contracts changed')
    local={k for k,r in routes.items() if r['kind']=='local_compute'}
    require(len(local)==meta['counts']['local_executed'],'Local count mismatch')
    verify_packs(project,entries,meta,local)
    for name,checks in [('portable','receipts'),('linux','checks'),('infinity-browser','checks')]:
        data=json.loads(project['evidence/'+name+'.json'].read_bytes())
        require(data['archive_sha256']==entries['builds/Pocket-Portable.zip'],'Wrong archive in '+name)
        rows=[r for r in data[checks] if r.get('status','EXECUTED')=='EXECUTED' and r.get('result_sha256')]
        require({r['route'] for r in rows}==local and len(rows)==len(local),'Incomplete receipts for '+name)
    for key in ("named", "exchange"):
        if "evidence/"+key+".json" in entries:
            data=json.loads(project["evidence/"+key+".json"].read_bytes())
            require(data["archive_sha256"]==entries["builds/Pocket-Portable.zip"],"Wrong portable build in "+key)
            if key=="named":
                require(data["summary"]["recipes"]>=23 and data["summary"]["steps"]==sum(len(x["steps"]) for x in data["recipes"]),"Named workflow evidence incomplete")
                require(data["public_calls"]==0,"Unexpected public route call")
            else:
                require(data["summary"]["public_calls"]==0 and data["summary"]["cases"]>=16 and
                        data["summary"]["matched"]+data["summary"]["expected_part_refusals"]+data["summary"]["expected_size_refusals"]==data["summary"]["cases"],"Office exchange evidence incomplete")
    if 'source/benchmarks/measure-pocket.py' in entries:
        report=json.loads(project["evidence/comparison.json"].read_bytes())
        require(validate_measurement(report,entries["source/benchmarks/measure-pocket.py"],
                entries["baseline/Pocket-720-Portable.zip"],entries["builds/Pocket-Portable.zip"])==meta["comparison"],
                "Checkpoint comparison mismatch")
    print(json.dumps(dict(verified=True,commit=meta["commit"],tree=meta["tree"],files=len(entries),source=len(source),
                          overlay=len(overlay),routes=len(routes),local=len(local),replayed=True)))
    return changes,overlay


def compare(target,changes,overlay,stage=None):
    target=Path(target).resolve(strict=True)
    require(target.is_dir() and target!=BASE,"Choose the separate Pocket source root")
    decisions={'ready':[],'already_current':[],'review':[]}
    for name,item in changes.items():
        path=target/name
        if any((p.is_symlink() or (p.exists() and not p.is_dir())) for p in path.parents if p.is_relative_to(target)) or path.is_symlink():
            key='review'
        elif not path.exists():
            key='ready' if item['before'] is None and item['sanitized_before'] is None else 'review'
            if name==".openai/hosting.example.json":
                key='ready'
        elif not path.is_file() or path.stat().st_size>100000000:
            key='review'
        else:
            actual=sha(path.read_bytes())
            if actual==item['after']:
                key='already_current'
            elif actual in (item['before'],item['sanitized_before'],item.get('prior_forward')):
                key='ready'
            else:
                key='review'
        decisions[key].append(name)
    print(json.dumps({k:len(v) for k,v in decisions.items()}))
    if decisions['review']:
        print("Review each overlapping file before merging")
        for name in decisions['review']:
            print(name)
    if stage:
        root=Path(stage).resolve()
        require(not root.is_relative_to(target) and not root.is_relative_to(BASE),'Use a fresh stage outside both trees')
        root.mkdir(mode=0o700,parents=False,exist_ok=False)
        for name in decisions['ready']:
            path=root/"ready"/name
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:
                f.write(overlay[name])
        with (root/"report.json").open("x",encoding="utf8") as f:
            json.dump(decisions,f,indent=2)
        print("Prepared separate review folder",root)
    return decisions


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--compare',type=Path,help="Path to an independent source root")
    cli.add_argument('--stage',type=Path,help="New review folder for non-overlapping changes only")
    args=cli.parse_args()
    if args.stage and not args.compare:
        cli.error('--stage requires --compare')
    changes,overlay=verify()
    if args.compare:
        compare(args.compare,changes,overlay,args.stage)
