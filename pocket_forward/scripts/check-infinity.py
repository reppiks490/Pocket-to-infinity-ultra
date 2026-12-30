"""Validate the offline CPython worker from the final HTML in Chromium, including recovery and downloads."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import math
import os
from pathlib import Path
import runpy
import sys
import tempfile
from threading import Thread
import time
import zipfile
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
build=root/'build-galaxy'
evidence=build/'evidence'
pagefile=build/'Pocket-Infinity.html'
data=pagefile.read_bytes()
spec=json.loads((evidence/'infinity.json').read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(data)==spec["page_sha256"]
assert spec['archive_sha256']==sha((build/'pocket.zip').read_bytes())
result={"page_sha256":sha(data),"archive_sha256":spec['archive_sha256'],"off_origin_requests":[],"errors":[],
        "checks":[],"differences":[],"workflows":[],"failures":[]}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self,*a):
        pass


def compare_same(actual,reference,path=""):
    if type(reference) in (float,int):
        # A normalized error estimate divides a difference of close trajectories
        # by a tiny tolerance. Compare this diagnostic independently, requiring
        # both integrators to meet their acceptance bound. States keep the
        # same precision as all other numerical outputs.
        if path=="/accuracy/max_accepted_error_ratio":
            assert type(actual) in (int,float) and 0<=reference<=1 and 0<=actual<=1
            if abs(actual-reference)<=1e-7:
                return
        if type(actual) in (int,float) and math.isclose(reference,actual,rel_tol=1e-8,abs_tol=1e-9):
            return
    elif type(actual)==type(reference):
        if isinstance(reference,dict) and set(actual)==set(reference):
            for k,v in reference.items():
                compare_same(actual[k],v,path+"/"+str(k))
            return
        if isinstance(reference,list) and len(reference)==len(actual):
            for i,(x,y) in enumerate(zip(actual,reference)):
                compare_same(x,y,path+"/"+str(i))
            return
        if actual==reference:
            return
    raise AssertionError("different "+path[:110]+" "+str(actual)[:30]+" vs "+str(reference)[:30])


def check_files(x,y):
    # Independently check ZIP member names and uncompressed data if zlib builds differ.
    a,b=[base64.b64decode(z["file"]["base64"],validate=True) for z in (x,y)]
    for raw,res in ((a,x),(b,y)):
        assert len(raw)==res.get("bytes",len(raw)) and sha(raw)==res.get("sha256",sha(raw))
        if "sha256" not in res:
            assert a==b and len(raw)>0, "Legacy file differs from independently executed desktop bytes"
    assert x["file"]["name"]==y["file"]["name"] and x["file"]["mime"]==y["file"]["mime"]
    if a!=b:
        assert a[:4]==b[:4]==b'PK\x03\x04'
        with zipfile.ZipFile(io.BytesIO(a)) as za,zipfile.ZipFile(io.BytesIO(b)) as zb:
            assert za.namelist()==zb.namelist() and all(za.read(k)==zb.read(k) for k in za.namelist())
    compare_same(*[{k:v for k,v in r.items() if k not in ("file","bytes","sha256")} for r in (x,y)])


def verify_run(page, engine, rows, tools):
    started=time.monotonic()
    for ix in range(0,len(rows),15):
        batch=rows[ix:ix+15]
        replies=page.evaluate("""async rows=>{
          const out=[];
          for(const row of rows){
            const r=await PocketNative.call('execute',{route:row.route,arguments:row.example_arguments});
            out.push(r)
          }
          return out
        }""",batch)
        assert len(replies)==len(batch)
        for row,r in zip(batch,replies):
            name=row["route"]
            try:
                assert r.get("status")=="EXECUTED",str(r.get("detail") or r.get("status"))
                assert r["route"]==name and r["runtime"]=="browser-python"
                assert r["route_kind"]=="local_compute" and r["attempted"]
                ref=engine.run(name,row["example_arguments"],"execute")
                assert ref["status"]=="EXECUTED"
                exact=r["result_sha256"]==ref["result_sha256"]
                sample=r["result"]
                record={k:r[k] for k in ("route","input_sha256","result_sha256","duration_ms")}
                if isinstance(sample,dict) and isinstance(sample.get("file"),dict) and "base64" in sample["file"]:
                    check_files(sample,ref["result"])
                    record.update(file=sample["file"]["name"],file_sha256=sha(base64.b64decode(sample["file"]["base64"])))
                else:
                    compare_same(sample,ref["result"])
                if not exact:
                    result["differences"].append({"route":name,"desktop_sha256":ref["result_sha256"]})
                if name in tools:
                    compare(sample,tools[name].expected)
                record.update(desktop_digest_equal=exact)
                result["checks"].append(record)
            except Exception as exc:
                result["failures"].append({"route":name,"detail":str(exc)[:130]})
    result['tolerances']={"absolute":1e-9,"relative":1e-8,"max_accepted_error_ratio_absolute":1e-7}
    result['compare_seconds']=round(time.monotonic()-started,3)


with tempfile.TemporaryDirectory(prefix="Pocket-Ground-") as d,ThreadingHTTPServer(('127.0.0.1',0),Handler) as server,sync_playwright() as p:
    # Load desktop comparators from these exact archive bytes, never the surrounding checkout.
    with zipfile.ZipFile(build/'pocket.zip') as z:
        z.extractall(d)
        inventory=json.loads(z.read('ROUTE-INVENTORY.json'))["routes"]
        rows=[r for r in inventory if r["kind"]=="local_compute"]
        recipes=json.loads(z.read('recipes.json'))
    sys.path.insert(0,str(Path(d)/'source'/'execution-bridge'))
    from pocket_executor import Executor
    from lab_core import TOOLS
    engine=Executor(http=lambda *a:(_ for _ in ()).throw(RuntimeError("offline only")))
    compare=runpy.run_path(str(root/'scripts/check-pocket.py'))["compare"]
    Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)+'/'
    browser=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'))
    result['chromium']=browser.version
    try:
        page=browser.new_page(viewport=dict(width=1320,height=864),reduced_motion='reduce')
        page.set_default_timeout(20000)
        page.on('pageerror',lambda e:result["errors"].append(str(e)[:100]))
        def monitor(req):
            if not req.url.startswith((origin,'blob:','data:')):
                result['off_origin_requests'].append(req.url.partition(':')[0])
        page.context.on('request',monitor)
        page.goto(origin,wait_until='load')
        page.context.set_offline(True)
        assert not page.evaluate('navigator.onLine')
        assert page.locator('#hits button').count()==len(rows)+len(recipes)
        boot=page.evaluate("""async()=>{
          const t=performance.now(), list=await PocketNative.call('list');
          return {python:list.python,boot_ms:Math.round(performance.now()-t),routes:list.tools.map(t=>t.route)}
        }""")
        assert boot.pop('routes')==[r['route'] for r in rows]
        result.update(boot)
        print("Browser offline, CPython",boot["python"],"ready in",boot["boot_ms"],"ms",flush=True)
        verify_run(page,engine,rows,TOOLS)
        print(len(result["checks"]),"passed",len(result["differences"]),"equivalent with digest differences,",
              len(result["failures"]),"failures",result["failures"][:5],flush=True)
        for recipe in recipes:
            reply=page.evaluate("async r=>PocketNative.run(r.route,r.example_arguments)",recipe)
            assert reply['status']=='WORKFLOW_EXECUTED',(recipe['route'],reply['status'])
            result["workflows"].append(dict(name=recipe["route"],steps=[s["receipt"]["result_sha256"] for s in reply["steps"]]))
        fail=page.evaluate("""async()=>{
          const op=(route,args)=>PocketNative.call('execute',{route,arguments:args});
          return Promise.all([op('crossref.search',{query:'time'}),op('unbound',{}),op('learn.knn',{x:null}),PocketNative.call('workflow',
                      {steps:[{id:'external',route:'crossref.work',arguments:{}}],mode:'execute'})])
        }""")
        assert all(not r['attempted'] for r in fail)
        result['refusals']=[r['status'] for r in fail]
        page.locator("#search").fill("terrain.contour_svg")
        page.locator('[data-name="terrain.contour_svg"]').click()
        page.locator('#run').click()
        page.locator('#note[data-state="ok"]').wait_for()
        with page.expect_download() as event:
            page.locator('#download').click()
        svg=event.value.path().read_bytes()
        pin=next(x["file_sha256"] for x in result['checks'] if x['route']=='terrain.contour_svg')
        assert sha(svg)==pin
        page.screenshot(path=str(evidence/'infinity-desktop.png'),full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(evidence/'infinity-phone-width.png'),full_page=True)
        interrupted=page.evaluate("""async()=>{
            const call=PocketNative.call('execute',{route:'pocket.overview',arguments:{}});
            await Promise.resolve();
            PocketNative.stop();
            try{await call;return false}catch{return true}
        }""")
        assert interrupted
        new=page.evaluate("""async()=>PocketNative.call('execute',{route:'math.summary',arguments:{values:[20,40]}})""")
        assert new["result"]["mean"]==30 and new["status"]=="EXECUTED"
        result["restarted_after_stop"]=True
        result["summary"]=dict(tested=len(rows),passed=len(result["checks"]),files=sum('file' in x for x in result["checks"]),
                               exact=len(result["checks"])-len(result["differences"]),workflows=len(result['workflows']))
        print(result["summary"],flush=True)
        assert not result['failures'] and not result['off_origin_requests'] and not result['errors']
        assert len(result["checks"])==len(rows)==spec['tools']
    finally:
        (evidence/"infinity-browser.json").write_text(json.dumps(result,indent=2)+"\n")
        browser.close()
        server.shutdown()
