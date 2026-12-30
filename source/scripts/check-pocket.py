"""Verify the exact portable ZIP in a fresh directory, through real stdio.
No provider dispatch. Evidence includes digests and statuses only.
"""
import argparse
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"portable"))
from Verify import verify_archive
sys.path.insert(0,str(ROOT/"execution-bridge"))
from pocket_executor import Executor, digest
from lab_core import TOOLS


def compare(x,y):
    if type(y) in (float,int):
        assert type(x) in (int,float) and math.isclose(x,y,rel_tol=1e-7,abs_tol=1e-8),(x,y)
    elif isinstance(y,dict):
        assert isinstance(x,dict) and y.keys()<=x.keys(),(list(x)[:10],list(y))
        for k,v in y.items():
            compare(x[k],v)
    elif isinstance(y,list):
        assert isinstance(x,list) and len(y)==len(x)
        for a,b in zip(x,y):
            compare(a,b)
    else:
        assert type(x)==type(y) and x==y,(x,y)


def verify_file(res,folder,route):
    f=res["file"]
    raw=base64.b64decode(f["base64"],validate=True)
    assert len(raw)==res["bytes"] and hashlib.sha256(raw).hexdigest()==res["sha256"]
    if raw[:4]==b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert not z.testzip()
            for name in z.namelist():
                if name.endswith((".xml",".rels")):
                    ET.fromstring(z.read(name))
    if f["name"].endswith((".svg",".xml")):
        ET.fromstring(raw)
    if folder:
        assert Path(f["name"]).name==f["name"]
        (folder/(route+"-"+f["name"])).write_bytes(raw)
    return {"name":f["name"],"bytes":len(raw),"sha256":res["sha256"]}


def check(archive, evidence, examples, baseline):
    e=Executor()
    pin=hashlib.sha256(archive.read_bytes()).hexdigest()
    verify_archive(archive,pin)
    receipts=[]
    failures=[]
    with tempfile.TemporaryDirectory(prefix="Pocket λ ") as d:
        root=Path(d)
        with zipfile.ZipFile(archive) as z:
            z.extractall(root)
        inventory=json.loads((root/"ROUTE-INVENTORY.json").read_bytes())
        rows={r["route"]:r for r in inventory["routes"]}
        assert len(rows)==inventory["bound_routes"]==len(e.routes)
        assert rows.keys()==e.routes.keys()
        assert len(set(rows)-TOOLS.keys())==720
        if baseline:
            with zipfile.ZipFile(baseline) as z:
                assert hashlib.sha256(baseline.read_bytes()).hexdigest()=="6a6150640e2f6fd649e450e98b1b944b1ce1c52a4718d85829e12aa675ce360b"
                old=json.loads(z.read("ROUTE-INVENTORY.json"))["routes"]
                assert len(old)==720 and all(r==rows[r["route"]] for r in old)
        proc=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],cwd=root,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
        seq=0
        def call(tool,args):
            nonlocal seq
            seq+=1
            msg=dict(jsonrpc="2.0",id=seq,method="tools/call",params=dict(name=tool,arguments=args))
            proc.stdin.write(json.dumps(msg,allow_nan=False)+"\n")
            proc.stdin.flush()
            reply=json.loads(proc.stdout.readline())
            assert reply["id"]==seq
            return json.loads(reply["result"]["content"][0]["text"])
        def invoke(k,a,mode):
            return call("pocket_execute",{"route":k,"arguments":a,"mode":mode})
        if examples:
            examples.mkdir(parents=True,exist_ok=True)
        try:
            for name,row in rows.items():
                try:
                    args=row["example_arguments"]
                    local=row["kind"]=="local_compute"
                    desc=call("pocket_execution_routes",{"describe_route":name})
                    assert all(row[k]==v for k,v in desc.items())
                    plan=invoke(name,args,"plan")
                    assert plan["status"]=="READY_TO_TEST" and plan["attempted"] is False,plan.get("detail")
                    rec=dict(route=name,kind=row["kind"],plan=plan["status"],input_sha256=plan["input_sha256"],execution="NOT_DISPATCHED")
                    if local:
                        r=invoke(name,args,"execute")
                        assert r["status"]=="EXECUTED" and r["attempted"],r.get("detail")
                        assert r["result_sha256"]==digest(r["result"]) and r["input_sha256"]==plan["input_sha256"]
                        rec.update(execution=r["status"],result_sha256=r["result_sha256"],duration_ms=r["duration_ms"])
                        if name in TOOLS:
                            op=TOOLS[name]
                            assert op.expected and op.example==args
                            compare(r["result"],op.expected)
                            bad=invoke(name,{**args,"unexpected__input":True},"execute")
                            assert bad["status"]=="REFUSED" and not bad["attempted"]
                            repeat=invoke(name,args,"execute")
                            assert repeat["result_sha256"]==r["result_sha256"],"unstable repeat"
                            rec.update(expected_fields=list(op.expected),invalid_input=bad["status"],repeat="MATCH")
                            if "file" in r["result"]:
                                rec["artifact"]=verify_file(r["result"],examples,name)
                    receipts.append(rec)
                except Exception as exc:
                    failures.append((name,type(exc).__name__,str(exc)[:140]))
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=10)==0
    if failures:
        print(json.dumps(failures,indent=1))
        raise SystemExit(f"{len(failures)} failed")
    summary=dict(planned=len(rows),local_executed=sum(r["execution"]=="EXECUTED" for r in receipts),
                 public_plan_only=sum(r["execution"]=="NOT_DISPATCHED" for r in receipts),public_calls=0,
                 new_routes=len(TOOLS),known_answer_checks=sum("expected_fields" in r for r in receipts),
                 files_checked=sum("artifact" in r for r in receipts),baseline_equal=bool(baseline))
    assert summary["local_executed"]==484+len(TOOLS) and summary["public_plan_only"]==236
    print(json.dumps(summary))
    evidence.parent.mkdir(parents=True,exist_ok=True)
    evidence.write_text(json.dumps(dict(archive_sha256=pin,python=sys.version.split()[0],summary=summary,receipts=receipts),indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,default=ROOT/"build-galaxy/pocket.zip")
    p.add_argument("--baseline",type=Path)
    p.add_argument("--evidence",type=Path,default=ROOT/"build-galaxy/evidence/portable.json")
    p.add_argument("--examples",type=Path)
    a=p.parse_args()
    check(a.archive,a.evidence,a.examples,a.baseline)
