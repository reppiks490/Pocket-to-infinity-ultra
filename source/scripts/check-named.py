#!/usr/bin/env python3
"""Verify named local workflows in the portable CLI and MCP stdio runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"build-galaxy"

def sha(b):return hashlib.sha256(b).hexdigest()
def packed(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
def need(ok,why):
    if not ok:raise AssertionError(why)

def check(archive,output):
    sys.path.insert(0,str(ROOT/"portable"))
    from Verify import verify_archive
    pin=sha(archive.read_bytes());verify_archive(archive,pin)
    report={"format":"pocket-named-workflows-1","archive_sha256":pin,"recipes":[],"public_calls":0}
    with tempfile.TemporaryDirectory(prefix="pocket-named-") as temp:
        root=Path(temp)
        with zipfile.ZipFile(archive) as z:z.extractall(root)
        proc=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],cwd=root,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8")
        seq=0
        def call(name,args):
            nonlocal seq
            seq+=1;proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":seq,"method":"tools/call",
                "params":{"name":name,"arguments":args}},allow_nan=False)+"\n");proc.stdin.flush()
            row=json.loads(proc.stdout.readline());need(row.get("id")==seq and ("result" in row or "error" in row),"MCP response framing")
            if "error" in row:return {"rpc_error":row["error"]}
            return json.loads(row["result"]["content"][0]["text"])
        try:
            names=json.loads((root/"recipes.json").read_bytes())
            steps=receipts=0
            for item in names:
                name=item["route"]; contract=call("pocket_execution_routes",{"describe_route":name})
                need(contract["route"]==name and contract["kind"]=="local_workflow","Bound workflow contract")
                args=contract["example_arguments"]
                need(set(args)==set(contract["input_schema"]["properties"]),"Flat schema arguments")
                plan=call("pocket_execute",{"route":name,"arguments":args,"mode":"plan"})
                need(plan["status"]=="WORKFLOW_PLANNED" and not plan["attempted"],"Plan did not dispatch")
                result=call("pocket_execute",{"route":name,"arguments":args,"mode":"execute"})
                need(result["status"]=="WORKFLOW_EXECUTED" and result["workflow_sha256"]==plan["workflow_sha256"],"Execution differs from plan")
                rows=[]
                for step in result["steps"]:
                    r=step["receipt"]
                    need(r["status"]=="EXECUTED" and r["route_kind"]=="local_compute" and
                         r["result_sha256"]==sha(packed(r["result"])),"Receipt digest or permission")
                    rows.append({"route":r["route"],"sha256":r["result_sha256"]})
                steps+=len(rows);receipts+=len(rows)
                report["recipes"].append({"route":name,"plan_sha256":plan["workflow_sha256"],"result_sha256":result["result_sha256"],"steps":rows})
            denied=call("pocket_execute",{"route":"github.repository","arguments":{"repo":"example/project"},"mode":"plan"})
            need(denied.get("status") in ("TASK_BLOCKED","REFUSED","UNBOUND","READY_TO_TEST") and not denied.get("attempted"),"Provider operation ran")
            unknown=call("pocket_execute",{"route":"workflow.no_such_route","arguments":{},"mode":"execute"})
            need("rpc_error" in unknown,"Unknown route was accepted")
        finally:
            proc.stdin.close()
            try:proc.wait(timeout=15)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        need(proc.returncode==0,"MCP process failed")
        cli=root/"Pocket.py"
        found=subprocess.run([sys.executable,"-I","-B",str(cli),"--find","monthly payments fixed mortgage"],cwd=root,capture_output=True,check=True,timeout=20)
        need(any(x["route"]=="finance.loan_schedule" for x in json.loads(found.stdout)),"CLI search")
        shown=subprocess.run([sys.executable,"-I","-B",str(cli),"--describe","workflow.csv_heatmap"],cwd=root,capture_output=True,check=True,timeout=20)
        schema=json.loads(shown.stdout);need(schema["workflow"] and schema["input_schema"]["required"]==["text","types","index","column","value"],"CLI schema")
        vector=subprocess.run([sys.executable,"-I","-B",str(cli),"--describe","workflow.pixel_vector"],cwd=root,capture_output=True,check=True,timeout=20)
        args=json.loads(vector.stdout)["example_arguments"]
        colors=["#12364A","#1BA6A1","#FFE6AD","#FA756E","#C1E9DD"]
        args["colors"]=[[colors[int(char)] for char in row] for row in ("000110000","001221000","012332100","000440100")]
        args["count"]=5
        result=subprocess.run([sys.executable,"-I","-B",str(cli),"workflow.pixel_vector","--args",json.dumps(args),"--out","named.svg","--receipt","named.json"],cwd=root,capture_output=True,check=True,timeout=30)
        art=(root/"named.svg").read_bytes();receipt=json.loads((root/"named.json").read_bytes())
        need(b"<svg" in art and receipt["status"]=="WORKFLOW_EXECUTED","CLI named artifact")
        report["summary"]={"recipes":len(names),"steps":steps,"receipts":receipts,"mcp_calls":seq,"portable_cli":"PASS","local_search":"PASS","artifact_bytes":len(art),"artifact_sha256":sha(art)}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report["summary"],sort_keys=True))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--archive",type=Path,default=BUILD/"pocket.zip");ap.add_argument("--output",type=Path,default=BUILD/"evidence"/"named.json");a=ap.parse_args();check(a.archive,a.output)
