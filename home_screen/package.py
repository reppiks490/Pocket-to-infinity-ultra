"""Assemble a complete standard ZIP offline from a clean, pinned T-216 checkout.
No site state, other workspaces, untracked paths or automatically fetched inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from extract_home import inspect
from verify_handoff import need, safe, sha, verify_zip, verify_dir

FIELD = ("field_delivery/Pocket-Astral-09-a3c8879b7.zip",
         "64e9065b68e87693df5af181aa6fc6cba030d836ad4c32e184cbe852f2aa6b5a")
RECOVERY = ("pocket_delivery/Pocket-Recovery-01-d78de3a95b.zip",
            "5874afd4d0adbb689ee9a0364dced4460ffabd8f90793d35994f273f2efb4154")
SCOPE = ["home_screen", "field_atlas", "pocket_forward", "pocket_atlas",
         "reports/home", "reports/HOME-SCREEN.md", "reports/field", "reports/FIELD-ATLAS.md",
         "lanes/astral-home.md", "lanes/field-atlas.md", "pocket_delivery/examples/home"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, timeout=90,
        env={"LANG":"C.UTF-8","PATH":"/usr/bin:/bin","HOME":"/nonexistent",
             "GIT_OPTIONAL_LOCKS":"0","GIT_CONFIG_NOSYSTEM":"1"})


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def pack(home, destination, label):
    need(re.fullmatch(r"Home-\d{2,3}", label), "Use a Home-NN release name")
    head=git("rev-parse","HEAD").decode().strip()
    need(re.fullmatch("[a-f0-9]{40}",head), "Full source commit")
    need(not git("status","--porcelain","--",*SCOPE), "Commit all source edits first")
    need(destination.is_dir() and not destination.is_symlink() and
         not destination.resolve().is_relative_to(ROOT), "Use an external output directory")
    out=destination/("Pocket-"+label+"-"+head[:10]+".zip")
    side=out.with_suffix(".zip.sha256")
    need(not out.exists() and not side.exists(),"Preserve earlier releases")
    report,payload=inspect(home)
    browser=json.loads((ROOT/"reports/home/browser.json").read_bytes())
    need(browser["index_sha256"]==report["index_sha256"] and not browser["nonlocal"] and
         not browser["pageErrors"] and not browser["summary"]["differences"] and
         browser["summary"]["passed"]==report["examples"] and
         browser["refusedProviders"]==report["provider_plans"],"Run browser checks on this build first")
    content={}

    def add(name,raw,mode=0o100644):
        safe(name)
        need(name not in content, "Duplicate package path "+name)
        need(b"muse.ai/files/" not in raw and not re.search(
            rb"(?:github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[0-9A-Za-z_]{26,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)",raw),
            "Excluded content in "+name)
        content[name]=(raw,0o100755 if mode&0o111 else 0o100644)

    for rel,pin in (FIELD,RECOVERY):
        path=ROOT/rel
        need(path.is_file() and not path.is_symlink(),"Missing prior handoff "+rel)
        verify_zip(path,pin)
    with ZipFile(ROOT/FIELD[0]) as old:
        field=json.loads(old.read("REVISIONS.json"))
        for item in old.infolist():
            name=item.filename
            if name=="SHA256SUMS.txt" or any(name==s or name.startswith(s+"/") for s in SCOPE):
                continue
            if name in {"HANDOFF.md","COMMITS.txt","REVISIONS.json","CHANGED-FILES.txt"}:
                name="history/field/"+name
            add(name,old.read(item),item.external_attr>>16)
        add("field_atlas/dist/Pocket-Field-Atlas.html",payload["field"])
        # Field dist is a generated file, so prefer the actual embedded release.
    with ZipFile(ROOT/RECOVERY[0]) as rec:
        refs=json.loads(rec.read("REVISIONS.json"))
        for item in rec.infolist():
            if item.filename.startswith(("baseline/","verified-examples/forward/","merge/forward-vs-720")):
                add(item.filename,rec.read(item),item.external_attr>>16)
        add("history/recovery/HANDOFF.md",rec.read("HANDOFF.md"))
        add("history/recovery/REVISIONS.json",rec.read("REVISIONS.json"))
        forward=json.loads(rec.read("EXECUTION.json"))
    need(sha(payload["workbench"])==forward["page_sha256"],"Different recovered app")
    for entry in git("ls-tree","-z","-r",head,"--",*SCOPE).split(b"\0"):
        if not entry:
            continue
        meta,name=entry.decode().split("\t")
        mode,kind,oid=meta.split()
        p=ROOT/name
        need(kind=="blob" and mode in {"100644","100755"} and p.is_file() and
             p==p.resolve(),"Unexpected source entry "+name)
        raw=p.read_bytes()
        need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==oid,
             "Source changed during packaging")
        add(name,raw,int(mode,8))
    for p in sorted(home.iterdir()):
        add("builds/Home/"+p.name,p.read_bytes())
    refs.update(field)
    refs.update(head=head,branch="model/astral/T-216",label=label,
                earlier_zip=Path(FIELD[0]).name,earlier_sha256=FIELD[1],
                recovery_zip=Path(RECOVERY[0]).name,recovery_sha256=RECOVERY[1])
    add("REVISIONS.json",encode(refs))
    add("EXECUTION.json",encode(dict(home=report,results=browser["summary"],
        workbench=forward,refused_providers=browser["refusedProviders"],
        counts_note="Operations and composed workflows are separate. Do not sum archives or aliases.")))
    changes=set(content["history/field/CHANGED-FILES.txt"][0].decode().splitlines())
    changes.update(git("diff","--name-only",refs["t216_base"],head,"--",*SCOPE).decode().splitlines())
    add("CHANGED-FILES.txt","".join(k+"\n"for k in sorted(changes)if k and not k.startswith("field_delivery/")).encode())
    # Keep distinct graph commits once, including both sides of the Field merge.
    history=content["history/field/COMMITS.txt"][0]+git("log","--reverse","--format=%H %s",refs["t216_base"]+".."+head)
    add("COMMITS.txt",b"\n".join(dict.fromkeys(history.splitlines()))+b"\n")
    text=content["home_screen/HANDOFF.in.md"][0].decode()
    for marker,value in (("@HEAD@",head),("@FIELD@",refs["field"]),("@LABEL@",label)):
        need(marker in text,"Missing handoff field")
        text=text.replace(marker,value)
    add("HANDOFF.md",text.encode())
    add("SHA256SUMS.txt","".join(sha(content[k][0])+"  "+k+"\n"for k in sorted(content)).encode())
    print("Packing",out.name,len(content),flush=True)
    with ZipFile(out,"x") as z:
        for key,(raw,mode) in sorted(content.items()):
            entry=ZipInfo(key,(2026,12,30,0,0,0))
            entry.create_system=3
            entry.external_attr=mode<<16
            z.writestr(entry,raw,compress_type=ZIP_DEFLATED,compresslevel=7)
    pin=sha(out.read_bytes())
    need(verify_zip(out,pin)==len(content)-1,"ZIP manifest")
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        with ZipFile(out) as z:
            z.extractall(tmp)
        need(verify_dir(Path(tmp))==len(content)-1,"Extraction mismatch")
    with side.open("x") as f:
        f.write(pin+"  "+out.name+"\n")
    print(json.dumps(dict(sha256=pin,bytes=out.stat().st_size,file=out.name,entries=len(content),head=head)))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("home",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("label")
    args=parser.parse_args()
    pack(args.home,args.out,args.label)
