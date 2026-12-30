#!/usr/bin/env python3
"""Verify named local workflows and review-bound exports in the portable CLI and MCP runtime."""
import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"build-galaxy"

def sha(b):return hashlib.sha256(b).hexdigest()
def packed(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
def need(ok,why):
    if not ok:raise AssertionError(why)

EXPORTS={
    "csv":("analysis_zip","report_html","excel"),
    "xlsx":("analysis_zip","report_html","csv"),
    "ods":("analysis_zip","report_html","csv"),
    "ics":("agenda_zip","busy_ics","agenda_html","excel"),
    "gpx":("trip_zip","map_svg","geojson","elevation_svg","excel"),
    "png":("image_zip","trace_svg"),
    "md":("book_zip","reader_html","docx","epub","narration_srt"),
    "srt":("captions_zip","review_html","webvtt","transcript_docx"),
    "cashbook":("cashbook_zip","report_html","excel"),
    "project":("project_zip","board_html","gantt_svg","calendar_ics","excel"),
}


def verify_single(fmt,output,raw,fixture,members):
    """Compare individual downloads to the checked pack or their independent source records."""
    packed_names={"report_html":"report.html","map_svg":"map.svg","geojson":"track.geojson",
                  "trace_svg":"trace.svg","agenda_html":"agenda.html"}
    if fmt in fixture["READERS"]:
        if output=="narration_srt":
            need(b" --> " in raw and b"field guide" in raw and b"night journal" in raw,"Narration timing")
            return
        name={"md":{"reader_html":"reader.html","docx":"book.docx","epub":"book.epub"},
              "project":{"board_html":"board.html","gantt_svg":"gantt.svg","calendar_ics":"schedule.ics","excel":"schedule.xlsx"},
              "cashbook":{"report_html":"cashbook.html","excel":"ledger.xlsx"},
              "srt":{"review_html":"captions.html","webvtt":"track.vtt","transcript_docx":"transcript.docx"}}[fmt][output]
        need(raw==members[name],"Single Studio output differs from the pack")
    elif output in packed_names:
        need(raw==members[packed_names[output]],"Single output differs from the checked ZIP member")
    elif output=="csv":
        rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True))
        need(rows==[fixture["HEADERS"],*fixture["ROWS"]],"Literal spreadsheet cells changed")
    elif output=="busy_ics":
        lines=raw.decode().split("\r\n")
        need("BEGIN:VFREEBUSY" in lines and "END:VFREEBUSY" in lines and
             [s for s in lines if s.startswith("FREEBUSY:")]==["FREEBUSY:20260402T080000Z/20260402T091500Z"]
             and all(name not in raw for name in (b"Field visit",b"Debrief")), "Merged busy interval or omitted titles")
    elif output=="elevation_svg":
        doc=ET.fromstring(raw)
        path=doc.find(".//{http://www.w3.org/2000/svg}polyline")
        need(doc.tag=="{http://www.w3.org/2000/svg}svg" and path is not None,"Elevation plot missing")
        points=[tuple(map(float,s.split(","))) for s in path.attrib["points"].split()]
        need(len(points)==3 and points[0][0]<points[1][0]<points[2][0]
             and points[1][1]<points[2][1]<points[0][1],"Elevation profile changed")
    elif output=="excel":
        with zipfile.ZipFile(io.BytesIO(raw)) as wb:
            need(not wb.testzip(),"Workbook CRC")
            doc=ET.fromstring(wb.read("xl/worksheets/sheet1.xml"))
        rows=[["".join(c.itertext()) for c in r] for r in doc.findall(".//{*}row")]
        if fmt=="csv":
            need(rows==[fixture["HEADERS"],*fixture["ROWS"]],"Workbook changed source records")
        elif fmt=="ics":
            need([(r[0],r[3]) for r in rows[1:]]==[("Field visit","3600"),("Debrief","1800")],"Calendar workbook")
        elif fmt=="gpx":
            need([float(r[3]) for r in rows[1:]]==[36,46,42] and 222<float(rows[-1][5])<223,"GPX workbook")
        else:raise AssertionError("Unexpected spreadsheet source")
    else:raise AssertionError("Unchecked output "+output)


def check_exports(root,call,rpc,report):
    fixture=runpy.run_path(str(ROOT/"scripts/check-packs.py"))
    ishash=fixture["VERIFY"]["ishash"]
    inventory=json.loads((root/"ROUTE-INVENTORY.json").read_bytes())["routes"]
    local={r["route"] for r in inventory if r["kind"]=="local_compute"}
    advertised=rpc("tools/list",{})["result"]["tools"]
    schema=next(t for t in advertised if t["name"]=="pocket_execute")["inputSchema"]["properties"]["local_file"]
    props=schema["properties"]
    need(set(props["format"]["enum"])==set(EXPORTS) and set(props["output"]["enum"])==set().union(*EXPORTS.values())
         and set(schema["required"])=={"format","text","output"} and not schema["additionalProperties"],
         "The packaged server advertises a different local_file schema")
    sources={"csv":fixture["CSV"],"ics":fixture["ICS"],"gpx":fixture["GPX"],"png":fixture["png"]()}
    sources.update({fmt:next(r["example_arguments"]["text"].encode() for r in inventory
                             if r["route"]==name) for fmt,name in fixture["READERS"].items()})
    for fmt in ("xlsx","ods"):
        route="doc."+fmt+"_create"
        need(route in local,"Office fixture unavailable locally")
        r=call("pocket_execute",dict(route=route,mode="execute",
            arguments=dict(headers=fixture["HEADERS"],rows=fixture["ROWS"])))
        need(r["status"]=="EXECUTED" and r["route_kind"]=="local_compute" and
             sha(packed(r["result"]))==r["result_sha256"],"Office fixture creation")
        data=base64.b64decode(r["result"]["file"]["base64"],validate=True)
        need(sha(data)==r["result"]["sha256"],"Office fixture hash")
        sources[fmt]=data
    exports,refusals=[],[]
    def execute(req,mode):
        return call("pocket_execute",dict(mode=mode,local_file=req))
    def deny(req,reason):
        rejected=execute(req,"execute")
        error=rejected.get("rpc_error",{}).get("code")
        need((error==-32602 or (rejected.get("status") in ("TASK_BLOCKED","REFUSED") and
              rejected.get("attempted") is False)) and not rejected.get("receipts")
              and "file" not in rejected.get("artifact",{}),"Failed to stop "+reason)
        refusals.append(dict(format=req["format"],output=req["output"],reason=reason,
                             status=rejected.get("status",error)))
    for fmt,outputs in EXPORTS.items():
        data=sources[fmt]
        text=base64.b64encode(data).decode() if fmt in ("xlsx","ods","png") else data.decode()
        members={}
        for output in outputs:
            label=fmt+" → "+output
            req=dict(format=fmt,output=output,text=text)
            if fmt=="project":req["start"]="2026-04-06"
            plan=execute(req,"plan")
            need(plan.get("status")=="TASK_PLANNED" and plan["attempted"] is False and
                 not plan["receipts"] and "file" not in plan["artifact"],label+" planning")
            review=plan["review_sha256"]
            need(ishash(review) and ishash(plan["workflow_sha256"]) and plan["steps"] and
                 all(s["kind"]=="local_compute" and s["route"] in local for s in plan["steps"]),label+" review")
            deny(req,"missing_review")
            deny(dict(req,review=("0" if review[0]!="0" else "1")+review[1:]),"wrong_review")
            deny(dict(req,review=review,output=outputs[(outputs.index(output)+1)%len(outputs)]),"changed_output")
            result=execute(dict(req,review=review),"execute")
            need(result.get("status")=="TASK_EXECUTED" and result["attempted"] and result["review_sha256"]==review
                 and result["workflow_sha256"]==plan["workflow_sha256"] and result["steps"]==plan["steps"],
                 label+" execution")
            receipts={r["id"]:r for r in result["receipts"]}
            need(len(receipts)==len(result["receipts"])==len(plan["steps"]),label+" receipt count")
            steps=[]
            for step in plan["steps"]:
                r=receipts[step["id"]]
                need(r["status"]=="EXECUTED" and r["route"]==step["route"] and r["attempted"] and r["hash_verified"]
                     and ishash(r["input_sha256"]) and ishash(r["result_sha256"]),label+" receipt")
                if "result" in r:need(sha(packed(r["result"]))==r["result_sha256"],label+" embedded result")
                steps.append({k:r[k] for k in ("id","route","input_sha256","result_sha256")})
            art=result["artifact"]["file"]
            raw=base64.b64decode(art["file"]["base64"],validate=True)
            need(raw and len(raw)==art["bytes"] and sha(raw)==art["sha256"],label+" output integrity")
            if output.endswith("_zip"):
                fixture["validate"](fmt,plan,result,raw,local)
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    members={n:z.read(n) for n in z.namelist()}
            else:
                verify_single(fmt,output,raw,fixture,members)
            exports.append(dict(format=fmt,output=output,input_sha256=sha(data),review_sha256=review,
                workflow_sha256=plan["workflow_sha256"],status=result["status"],steps=steps,
                bytes=len(raw),sha256=sha(raw)))
        deny(dict(req,output="excel" if fmt=="png" else "trace_svg",review=review),"unsupported_output")
    need(len(exports)==37,"Missing file export coverage")
    report.update(file_exports=exports,file_refusals=refusals)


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
        def rpc(method,params):
            nonlocal seq
            seq+=1;proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":seq,"method":method,
                "params":params},allow_nan=False)+"\n");proc.stdin.flush()
            row=json.loads(proc.stdout.readline());need(row.get("id")==seq and ("result" in row or "error" in row),"MCP response framing")
            return row
        def call(name,args):
            row=rpc("tools/call",{"name":name,"arguments":args})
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
            check_exports(root,call,rpc,report)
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
        report["summary"].update(file_exports=len(report["file_exports"]),file_refusals=len(report["file_refusals"]))
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report["summary"],sort_keys=True))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--archive",type=Path,default=BUILD/"pocket.zip");ap.add_argument("--output",type=Path,default=BUILD/"evidence"/"named.json");a=ap.parse_args();check(a.archive,a.output)
