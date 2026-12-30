"""Verify a complete handoff independently of Git. Defaults to checking data only.

Use the SHA-256 obtained from an independently trusted channel. This program
cannot make code from an unknown source safe to run. --run-reviewed-tests is
for a reviewed export only. Keep extraction outside any working directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path,PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HEX=re.compile("[0-9a-f]{64}")
LIMIT=950_000_000


def check(ok):
    if not ok:
        raise ValueError("Invalid or incomplete delivery. Do not use this download.")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def member(key):
    path=PurePosixPath(key)
    check(str(path)==key and not path.is_absolute() and ".." not in path.parts and
          len(path.parts)>=2 and path.parts[0]=="Pocket" and not re.search(r"[:\\\x00-\x1f]",key))
    return path


def extract(file,work):
    paths={}
    with ZipFile(file) as archive:
        entries=archive.infolist()
        check(1<=len(entries)<=30000 and sum(e.file_size for e in entries)<=LIMIT)
        check(len({e.filename.casefold() for e in entries})==len(entries))
        for item in entries:
            path=member(item.filename)
            check(stat.S_ISREG(item.external_attr>>16) and not item.flag_bits&1)
            dest=work/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            with archive.open(item) as src,dest.open("xb") as out:
                shutil.copyfileobj(src,out,1024*1024)
            check(dest.stat().st_size==item.file_size)
            paths[path.relative_to("Pocket").as_posix()]=digest(dest)
    root=work/"Pocket"
    paths.pop("SHA256SUMS")
    checks={}
    for line in (root/"SHA256SUMS").read_text(encoding="utf8").splitlines():
        sha,rel=line.split("  ",1)
        check(HEX.fullmatch(sha) and rel not in checks)
        checks[rel]=sha
    check(checks==paths)
    return root,paths


def verify(file,expected,run=False):
    check(HEX.fullmatch(expected) and file.is_file() and not file.is_symlink()
          and file.stat().st_size<=LIMIT and digest(file)==expected)
    with tempfile.TemporaryDirectory(prefix="pocket-check-") as d:
        work=Path(d)
        root,paths=extract(file,work)
        meta=json.loads((root/"BASELINE.json").read_bytes())
        check(re.fullmatch("[a-f0-9]{40}",meta["head"]))
        rows=json.loads((root/"SOURCE-MANIFEST.json").read_bytes())
        src=root/"ULTRA/source"
        check(len(rows)==meta["source_files"]==len({r["path"] for r in rows}))
        for row in rows:
            rel=row["path"]
            key="ULTRA/source/"+rel
            check(key in paths and paths[key]==row["sha256"])
            data=(src/rel).read_bytes()
            header=("blob "+str(len(data))+"\x00").encode()
            check(len(data)==row["bytes"] and hashlib.sha1(header+data).hexdigest()==row["blob"])
        inventory=json.loads((root/"ROUTE-RECONCILIATION.json").read_bytes())
        result=dict(sha256=expected,head=meta["head"],bytes=file.stat().st_size,
            members=len(paths)+1,source_blobs=len(rows),internal_sha256_matched=len(paths),
            orbit_ids=inventory["orbit_ids"],clean_extraction=True,executed=[])
        if not run:
            return result
        # Only reach these commands with explicit approval for the reviewed SHA.
        home=work/"empty-home"
        home.mkdir(mode=0o700)
        env={"PATH":os.environ["PATH"],"HOME":str(home),"TMPDIR":str(home),"LANG":"C.UTF-8","TZ":"UTC"}
        def call(*args):
            output=subprocess.run([sys.executable,"-IBS",*args],cwd=src,env=env,
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=150,check=True)
            result["executed"].append(args[0] if args[0]!="pocket.py" else "pilot "+args[2])
            return output.stdout
        call("scripts/freeze_labs.py","--check")
        check(json.loads(call("pocket.py","pilot","counts"))["ids"]==result["orbit_ids"])
        check(call("pocket.py","pilot","atlas")==(root/"Pocket-Atlas.html").read_bytes())
        flow=(src/"examples/orbit-process-review.json").read_text(encoding="utf8")
        plan=json.loads(call("pocket.py","pilot","plan",flow))
        check(plan["executed"]==0 and plan["permission"]=="local_compute")
        report=json.loads(call("pocket.py","pilot","run",flow,"--approve",plan["plan_sha256"]))
        check(report["status"]=="EXECUTED" and report["result"]["repair"]["total_cost"]==2)
        result["replayed_process_result_sha256"]=report["result_sha256"]
        if (root/"Pocket-Trials.html").exists():
            check(call("scripts/orbit_benchmark_report.py")==(root/"Pocket-Trials.html").read_bytes())
            call("tests/test_guide.py")
            call("tests/test_cpu_host.py")
            review=json.loads(call("tests/check_guided_mcp.py"))
            check(all(review["controls"].values()) and all(r["lossless_recovery"] for r in review["cases"]))
            result["guided_mcp_cases"]=len(review["cases"])
        if (src/"tests/test_questions.py").is_file():
            call("tests/test_questions.py")
            plain=json.loads(call("tests/check_plain.py","--run-reviewed-fixtures"))
            check(all(plain[k]["accuracy"]==1 for k in ("known","additional")))
            result["plain_questions"]=sum(plain[k]["cases"] for k in ("known","additional"))
        if (root/"Optional/model").exists():
            checked=json.loads(call("scripts/fetch_cpu_data.py",str(root/"Optional/model")))
            check(checked["revision"]==meta["model_revision"])
            result["verified_parameters"]=checked["parameters"]
        if (root/"W08").exists():
            check(digest(root/"W08/Pocket-W08-complete-source.zip")==meta["w08_source_sha256"])
            check(digest(root/"W08/Pocket-W08-portable.zip")==meta["w08_portable_sha256"])
        return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--run-reviewed-tests",action="store_true")
    args=parser.parse_args()
    print(json.dumps(verify(args.archive,args.sha256,args.run_reviewed_tests),indent=2))
