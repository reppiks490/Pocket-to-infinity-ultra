"""Run the actual task dialog, downloads and command line against a fresh extraction."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import xml.etree.ElementTree as ET
import zipfile
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"build-galaxy"
OUT=BUILD/"evidence"
page_bytes=(BUILD/"Pocket-Infinity.html").read_bytes()
archive=BUILD/"pocket.zip"
sha=lambda x:hashlib.sha256(x).hexdigest()
report={"page_sha256":sha(page_bytes),"archive_sha256":sha(archive.read_bytes()),"runs":[],"errors":[],"requests":[]}
spec=json.loads((OUT/"infinity.json").read_text())
assert report["page_sha256"]==spec["page_sha256"] and report["archive_sha256"]==spec["archive_sha256"]
with zipfile.ZipFile(archive) as z:
    examples={r["route"]:r["example_arguments"] for r in json.loads(z.read("ROUTE-INVENTORY.json"))["routes"]
              if r["route"] in ("track.gpx_read","agenda.ics_read")}

PACKS={
    "Pocket-Analysis.zip": {"report.html","values.xlsx","profile.json","exceptions.json"},
    "Pocket-Trip.zip": {"map.svg","track.geojson","summary.json","quality.json"},
    "Pocket-Agenda.zip": {"agenda.html","conflicts.json","workload.json","selection.json"},
    "Pocket-Image.zip": {"trace.svg","indexed.png","sampled-colors.json"},
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!="/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(page_bytes)))
        self.end_headers()
        self.wfile.write(page_bytes)
    def log_message(self,*a):
        pass


def download(page,id):
    with page.expect_download() as ev:
        page.locator('#'+id).click()
    data=ev.value.path().read_bytes()
    assert data
    return data


def checked(page):
    page.locator('#taskStatus[data-state=ok],#taskStatus[data-state=error]').wait_for(timeout=90000)
    note=page.locator('#taskStatus')
    assert note.get_attribute("data-state")=="ok",note.inner_text()
    return json.loads(download(page,'taskReceipt'))


def checked_after_run(page):
    page.locator('#taskRun').click()
    return checked(page)


def verify_steps(planned, response):
    assert planned["status"]=="TASK_PLANNED" and not planned["attempted"]
    assert response["status"]=="TASK_EXECUTED"
    assert response["workflow_sha256"]==planned["workflow_sha256"]
    assert response["steps"]==planned["steps"]
    routes=[(s["id"],s["route"]) for s in planned["steps"]]
    receipts=response["receipts"]
    assert routes and len(set(routes))==len(routes)
    assert routes==[(r["id"],r["route"]) for r in receipts]
    assert all(s["kind"]=="local_compute" for s in planned["steps"])
    assert all(r["status"]=="EXECUTED" and r["hash_verified"] for r in receipts)


def verify_pack(page, planned, response, raw):
    bundle=planned["bundle"]
    name=bundle["name"]
    assert bundle==response["bundle"] and set(bundle["outputs"].values())==PACKS[name]
    review={"workflow":planned["workflow_sha256"],"bundle":bundle}
    pin=sha(json.dumps(review,separators=(",",":"),sort_keys=True).encode())
    assert pin==planned["review_sha256"]==response["review_sha256"]
    delivery=response["artifact"]["file"]
    assert delivery["file"]["name"]==name and delivery["file"]["mime"]=="application/zip"
    assert delivery["bytes"]==len(raw) and base64.b64decode(delivery["file"]["base64"],validate=True)==raw
    assert sha(raw)==delivery["sha256"]
    steps=[{k:r[k] for k in ("id","route","input_sha256","result_sha256")} for r in response["receipts"]]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert sorted(z.namelist())==sorted(PACKS[name]|{"manifest.json","SHA256SUMS.txt"})
        assert z.testzip() is None
        manifest=json.loads(z.read("manifest.json"))
        assert manifest["schema"]=="pocket.delivery/1" and manifest["steps"]==steps
        assert manifest["workflow_sha256"]==review["workflow"] and manifest["review_sha256"]==pin
        assert manifest["files"]==delivery["members"]
        members=manifest["files"]
        assert len(members)==len(PACKS[name])
        assert {m["step"]:m["name"] for m in members}==bundle["outputs"]
        assert set(bundle["outputs"])<={s["id"] for s in steps}
        for m in members:
            content=z.read(m["name"])
            assert len(content)==m["bytes"]>0 and sha(content)==m["sha256"]
        sums="".join(sha(z.read(k))+"  "+k+"\n" for k in sorted(PACKS[name]|{"manifest.json"}))
        assert sums.encode()==z.read("SHA256SUMS.txt")
        if name=="Pocket-Trip.zip":
            assert json.loads(z.read("summary.json"))["ascent_m"]==105
            assert json.loads(z.read("track.geojson"))["features"][0]["geometry"]["type"]=="LineString"
            assert ET.fromstring(z.read("map.svg")).find("{*}polyline") is not None
        elif name=="Pocket-Agenda.zip":
            assert json.loads(z.read("workload.json"))["overlap_seconds"]==1800
            assert b"Studio review" in z.read("agenda.html")
        elif name=="Pocket-Analysis.zip":
            assert json.loads(z.read("profile.json"))["row_count"]==8
            with zipfile.ZipFile(io.BytesIO(z.read("values.xlsx"))) as workbook:
                assert b"Marsh" in workbook.read("xl/worksheets/sheet1.xml")
        elif name=="Pocket-Image.zip":
            assert z.read("indexed.png").startswith(b"\x89PNG\r\n\x1a\n")
            assert ET.fromstring(z.read("trace.svg")).tag=="{http://www.w3.org/2000/svg}svg"
    assert sorted(page.locator("#taskPreview .packRow b").all_text_contents())==sorted(PACKS[name])
    assert page.locator("#taskPreview .taskMetrics strong").count()>0
    return dict(pack=name,review_sha256=pin,workflow_sha256=review["workflow"],members=members)


def test_track_calendar_files(page,native):
    for ext,mime,reader,label,target in (
        ("gpx","application/gpx+xml","track.gpx_read","Elevation","track.profile_svg"),
        ("ics","text/calendar","agenda.ics_read","Busy times only","agenda.freebusy_ics")):
        source=examples[reader]["text"]
        page.locator("#taskClear").click()
        page.locator("#taskPick").set_input_files(dict(name="fixture."+ext,mimeType=mime,buffer=source.encode()))
        expect(page.locator("#taskFormat")).to_have_value(ext)
        expect(page.locator("#taskInput")).to_have_value(source.replace("\r\n","\n"))
        button=page.locator("#taskNext").get_by_role("button",name=label,exact=True)
        button.click()
        expect(button).to_have_attribute("aria-pressed","true")
        page.locator("#taskPlan").click()
        planned=checked(page)
        assert not page.locator("#taskGet").is_visible()
        response=checked_after_run(page)
        verify_steps(planned,response)
        routes=[s["route"] for s in response["steps"]]
        assert routes==[reader,target]
        raw=download(page,"taskGet")
        assert sha(raw)==response["artifact"]["file"]["sha256"]
        if ext=="gpx":
            assert ET.fromstring(raw).find("{*}polyline") is not None and b"Ascent 105.0 m" in raw
        else:
            assert b"FREEBUSY:20260319T093000Z/20260319T113000Z" in raw
            assert all(x not in raw for x in (b"Studio review",b"Fieldwork",b"East wing",b"SUMMARY:",b"LOCATION:"))
        report["runs"].append(dict(mode="browser-python" if native else "desktop",goal=page.locator("#taskGoal").input_value(),
                                   routes=routes,source_sha256=sha(source.encode()),bytes=len(raw),sha256=sha(raw),
                                   workflow_sha256=planned["workflow_sha256"]))


def test_ui(browser,base,native):
    p=browser.new_page(viewport={"width":390 if native else 1400,"height":844 if native else 940},
                       has_touch=native,is_mobile=native,reduced_motion='reduce')
    p.set_default_timeout(12000)
    p.on("pageerror",lambda e:report["errors"].append(str(e)[:200]))
    p.on("request",lambda r:report["requests"].append(r.method+" "+r.url.split(base)[1].split("?")[0]
             if r.url.startswith(base) else 'memory' if r.url.startswith(('blob:','data:')) else 'UNEXPECTED'))
    p.goto(base+("/" if native else "/workbench?tool=sky.daylight"))
    if native:
        p.context.set_offline(True)
        assert not p.evaluate("navigator.onLine")
    else:
        expect(p.locator("#title")).to_have_text("sky.daylight",timeout=20000)
    p.locator('#askOpen').click()
    assert p.locator('#assistant').is_visible()
    choices=p.locator('#taskSamples').evaluate('(el)=>Array.from(el.options).map(o=>o.value).filter(Boolean)')
    assert len(choices)>=23
    packs=set()
    for i in choices:
        p.locator('#taskSamples').select_option(value=i)
        title=p.locator('#taskGoal').input_value()
        assert not p.locator('#taskGet').is_visible()
        p.locator('#taskPlan').click()
        planned=checked(p)
        assert planned["status"]=="TASK_PLANNED" and not planned["attempted"],title
        if "bundle" in planned:
            assert not p.locator("#taskGet").is_visible()
            assert sorted(p.locator("#taskPreview .packRow b").all_text_contents())==sorted(PACKS[planned["bundle"]["name"]])
        p.locator('#taskRun').click()
        response=checked(p)
        assert response['status']=='TASK_EXECUTED' and response["workflow_sha256"]==planned["workflow_sha256"],title
        assert all(r['hash_verified'] for r in response['receipts']),title
        artifact=response['artifact']
        raw=download(p,'taskGet')
        proof={}
        if 'bundle' in planned:
            verify_steps(planned,response)
            proof=verify_pack(p,planned,response,raw)
            packs.add(proof["pack"])
            if proof["pack"]=="Pocket-Trip.zip":
                p.locator("#taskPreview").evaluate("el=>el.scrollIntoView({block:'center'})")
                p.screenshot(path=str(OUT/("trip-mobile.png" if native else "trip.png")))
        elif 'file' in artifact:
            assert artifact['file']['sha256']==sha(raw)
            if raw[:2]==b"PK":
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    assert not z.testzip()
        else:
            assert json.loads(raw)==artifact['value']
        report['runs'].append(dict(mode="browser-python" if native else "desktop",goal=title,
                                  routes=[s['route'] for s in response['steps']],bytes=len(raw),sha256=sha(raw),**proof))
        assert p.locator('#assistant').evaluate('e=>e.scrollWidth<=e.clientWidth')
        if i==("12" if native else "1"):
            p.screenshot(path=str(OUT/("ask-mobile.png" if native else "ask.png")))
        if i=='1':
            save=download(p,"taskSave")
            p.locator('#taskClear').click()
            p.locator('#taskPick').set_input_files(dict(name="restore.json",mimeType="application/json",buffer=save))
            expect(p.locator("#taskStatus")).to_contain_text("Loaded request")
            assert not p.locator('#taskGet').is_visible()
            assert p.locator('#taskGoal').input_value()==title
    assert packs==set(PACKS)
    test_track_calendar_files(p,native)
    p.locator("#taskGoal").fill("Make an Excel file")
    p.locator("#taskFormat").select_option("csv")
    p.locator('#taskPick').set_input_files(dict(name="books.csv",mimeType="text/csv",buffer=b'book,sales\nB,34\n'))
    expect(p.locator("#taskInput")).to_have_value("book,sales\nB,34\n")
    p.locator('#taskRun').click()
    checked(p)
    with zipfile.ZipFile(io.BytesIO(download(p,"taskGet"))) as z:
        assert b"34" in z.read("xl/worksheets/sheet1.xml")

    # A common editor-generated DOCX can be larger than Pocket's direct reader
    # ceiling because of unused style templates. The local file adapter trims
    # only validated, unneeded parts and preserves every document paragraph.
    sys.path.insert(0,str(ROOT/"execution-bridge"))
    from test_compact_office import _pack, _word_styles
    source=_pack(_word_styles(2400))
    assert 23*1024<len(source)<45*1024
    source_pin=sha(source)
    p.locator("#taskGoal").fill("Make a PDF")
    p.locator("#taskPick").set_input_files(dict(name="field.docx",mimeType="application/vnd.openxmlformats-officedocument.wordprocessingml.document",buffer=source))
    expect(p.locator("#taskPackage")).to_be_visible()
    expect(p.locator("#taskGoal")).to_have_value("Make a PDF")
    p.locator("#taskRun").click()
    response=checked(p)
    assert response["status"]=="TASK_EXECUTED" and response["import_receipt"]["source_sha256"]==source_pin
    assert response["import_receipt"]["source_bytes"]==len(source) and response["import_receipt"]["compact_bytes"]<=23*1024
    assert [x["route"] for x in response["steps"]]==["doc.docx_read","doc.pdf_create"]
    output=download(p,"taskGet")
    assert output.startswith(b"%PDF") and sha(output)==response["artifact"]["file"]["sha256"]
    report["runs"].append(dict(mode="browser-python" if native else "desktop",goal="Word to PDF · large style template",routes=[x["route"] for x in response["steps"]],source_bytes=len(source),output_bytes=len(output),sha256=sha(output)))

    # PNG file selection composes the checked decoder, palette reduction and
    # editable SVG writer entirely in the local runtime.
    from lab_files_raster import _png
    source=_png([[0,1,1],[1,0,1],[0,1,0]],["#103060","#EFC050"],1,-1)
    p.locator("#taskGoal").fill("")
    p.locator("#taskPick").set_input_files(dict(name="mark.png",mimeType="image/png",buffer=source))
    expect(p.locator("#taskPackage")).to_be_visible()
    expect(p.locator("#taskGoal")).to_have_value("Read colors from this PNG")
    p.locator("#taskNext").get_by_role("button",name="Editable SVG",exact=True).click()
    expect(p.locator("#taskGoal")).to_have_value("Trace this PNG to editable SVG")
    response=checked_after_run(p)
    assert [x["route"] for x in response["steps"]]==["raster.png_read","raster.quantize","art.trace_svg"]
    output=download(p,"taskGet")
    assert output.startswith(b"<svg") and sha(output)==response["artifact"]["file"]["sha256"]
    report["runs"].append(dict(mode="browser-python" if native else "desktop",goal="PNG to editable SVG",routes=[x["route"] for x in response["steps"]],source_bytes=len(source),output_bytes=len(output),sha256=sha(output)))

    p.locator("#taskGoal").fill("Send this file by email")
    p.locator("#taskRun").click()
    p.locator("#taskStatus[data-state=error]").wait_for()
    assert not p.locator("#taskGet").is_visible()
    assert not json.loads(download(p,"taskReceipt"))["attempted"]
    p.locator("#taskClear").click()
    assert p.locator('#taskHistory').is_hidden()
    p.close()


def test_cli(d):
    # Twenty kilobytes of input expands to a file larger than an ordinary MCP task response.
    args=[sys.executable,"-I","-S","-B",str(d/"Pocket.py"),"--goal","Make a PDF","--format","note","--out","output.pdf"]
    result=subprocess.run(args,cwd=d,input=b"Field guide\n"+b"Chart "*3200,capture_output=True,check=True,timeout=25)
    raw=(d/"output.pdf").read_bytes()
    assert raw.startswith(b"%PDF") and len(raw)>32768 and sha(raw)==json.loads(result.stdout)["sha256"]
    assert subprocess.run(args,cwd=d,input=b"New\nOther",capture_output=True).returncode!=0
    assert raw==(d/"output.pdf").read_bytes()
    report["cli"]={"bytes":len(raw),"sha256":sha(raw),"refused_overwrite":True}
    for args,data,name in [
        (["--goal","Find the mean","--format","numbers"],b"1,2,3","answer.json"),
        (["doc.csv_write","--example"],b"","table.csv")]:
        subprocess.run([sys.executable,"-I","-S","-B",str(d/"Pocket.py"),*args,"--out",name],
                       cwd=d,input=data,capture_output=True,check=True,timeout=25)
    assert json.loads((d/"answer.json").read_text())["mean"]==2 and (d/"table.csv").stat().st_size>2


with tempfile.TemporaryDirectory(prefix="Ask Pocket ") as tmp:
    root=Path(tmp)
    with zipfile.ZipFile(archive) as z:
        z.extractall(root)
    test_cli(root)
    sys.path.insert(0,tmp)
    import Launch
    with Launch.make_server() as desktop, ThreadingHTTPServer(('127.0.0.1',0),Handler) as files, sync_playwright() as p:
        for server in [desktop,files]:
            Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'))
        try:
            report['chromium']=browser.version
            test_ui(browser,desktop.origin,False)
            test_ui(browser,'http://127.0.0.1:'+str(files.server_port),True)
            assert not report['errors'] and 'UNEXPECTED' not in report['requests']
            assert {r for r in report['requests'] if r.startswith('POST')}=={'POST /api/local-task'}
            print(len(report['runs']),"verified UI requests, file selection, plan review, export, restore and CLI checks passed")
            (OUT/"ask.json").write_text(json.dumps(report,indent=2)+"\n")
        finally:
            browser.close()
            desktop.shutdown()
            files.shutdown()
