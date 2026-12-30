"""Invoke every exportable route outside the server using only a fresh zipapp."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def check(root, dest, jobs):
    sys.path.insert(0,str(root/"source"/"execution-bridge"))
    from pocket_executor import Executor, digest
    from lab_core import TOOLS
    from lab_capsules import portable
    e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError("network")))
    names=sorted(k for k in TOOLS if portable(k))
    def one(key):
        response=e.run("rea.tool_bundle",{"route":key},"execute")
        assert response["status"]=="EXECUTED",(key,response.get("detail"))
        result=response["result"]
        payload=base64.b64decode(result["file"]["base64"],validate=True)
        assert len(payload)==result["bytes"] and hashlib.sha256(payload).hexdigest()==result["sha256"]
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            assert not z.testzip()
            manifest=z.read("SHA256SUMS.txt").decode().splitlines()
            assert len(manifest)==len(z.namelist())-1
            for line in manifest:
                pin,name=line.split("  ")
                assert hashlib.sha256(z.read(name)).hexdigest()==pin
            contract=json.loads(z.read("CONTRACT.json"))
            assert contract["route"]==key
        with tempfile.TemporaryDirectory(dir=root.parent) as td:
            path=Path(td)/result["file"]["name"]
            path.write_bytes(payload)
            def call(data,*options):
                return subprocess.run([sys.executable,"-I","-S","-B",str(path),*options],input=data,timeout=10,
                                      cwd=td,capture_output=True)
            expected=e.run(key,TOOLS[key].example,"execute")
            r=call(json.dumps(TOOLS[key].example,ensure_ascii=False).encode())
            assert r.returncode==0,(key,r.stderr[:120])
            receipt=json.loads(r.stdout)
            assert receipt['route']==key and receipt["status"]=="EXECUTED"
            assert expected["input_sha256"]==receipt["input_sha256"]
            assert digest(receipt["result"])==expected["result_sha256"]==receipt["result_sha256"],key
            record={"route":key,"tool_sha256":result["sha256"],"result_sha256":receipt["result_sha256"],
                    "size":len(payload),"status":"MATCH"}
            if key in ("learn.ridge","doc.pdf_create","doc.xlsx_create"):
                sample=call(b"","--example")
                assert json.loads(sample.stdout)==receipt
                assert json.loads(call(b"","--describe").stdout)["schema"]==contract["input_schema"]
                malformed=call(b'{"x": 2,"x": 3}')
                assert malformed.returncode!=0 and malformed.stdout==b''
                record["duplicate_field"]="REFUSED"
                if key.startswith("doc."):
                    file=call(b"","--example","--emit")
                    assert file.returncode==0 and hashlib.sha256(file.stdout).hexdigest()==expected["result"]["sha256"]
                    record["binary"]="MATCH"
            return record
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=list(pool.map(one,names))
    assert len(rows)==len(names)>500
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=4,choices=range(1,9))
    parser.add_argument("--archive",type=Path,default=Path("build-galaxy/pocket.zip"))
    parser.add_argument("--report",type=Path,default=Path("build-galaxy/evidence/standalone.json"))
    a=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="Pocket detached ") as d:
        root=Path(d)/"portable"
        with zipfile.ZipFile(a.archive) as z:
            z.extractall(root)
        rows=check(root,a.report,a.jobs)
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(dict(archive_sha256=hashlib.sha256(a.archive.read_bytes()).hexdigest(),
               python=sys.version.split()[0],standalone_checked=len(rows),receipts=rows),indent=2)+"\n")
        print(len(rows),"standalone zipapps produced the exact same results under -I -S with no site packages.")
