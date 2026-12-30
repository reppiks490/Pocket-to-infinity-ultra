"""Drive the real Home API, comparing every example with the two source builds."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
def read(path):return json.loads((ROOT/path).read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
def validate(records):
    regular=read('reports/home/forward/infinity-browser.json')
    forward={x['route']:x['result_sha256'] for x in regular['checks']}
    workflows={x['name']:x['steps'] for x in regular['workflows']}
    field={x['name']:x['outputSha256'] for x in read('reports/field/browser.json')['invocations']}
    expected=set(forward)|set(workflows)|set(field)
    assert len(expected)==len(forward)+len(workflows)+len(field)
    assert {x["name"]for x in records}==expected and len(records)==len(expected),"Missing or duplicate route"
    failures=[]
    for r in records:
        n=r['name']
        if not r.get('ok') or r.get('externalCalls')!=0:
            failures.append([n,r.get("error","unverified response")]);continue
        if n in workflows:
            if [s["sha256"]for s in r.get("steps",[])]!=workflows[n]:failures.append([n,"workflow differs"])
        elif r['sourceHash']!=(forward.get(n) or field.get(n)):failures.append([n,"source result differs"])
    return dict(local=len(forward),field=len(field),workflows=len(workflows),passed=len(records)-len(failures),
                differences=failures,external_calls=0)

def run(opts):
    url=opts.file.resolve().as_uri()
    report={"index_sha256":sha(opts.file.read_bytes()),"network":"offline","nonlocal":0,"pageErrors":[]}
    def monitor(r):
        if r.url!=url and not r.url.startswith(("blob:","data:","about:")):report['nonlocal']+=1
    start=time.monotonic()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"))
        report["chromium"]=browser.version
        try:
            page=browser.new_page(viewport={"width":390,"height":844},offline=True,is_mobile=True,has_touch=True,accept_downloads=True)
            page.on("request",monitor)
            page.on("pageerror",lambda e:report["pageErrors"].append(str(e)[:180]))
            page.on("console",lambda m:print("Browser error",m.text[:150],flush=True) if m.type=="error" else None)
            page.goto(url)
            page.wait_for_function("()=>window.PocketHome && PocketHome.list().length>1200",timeout=20000)
            rows=page.evaluate("PocketHome.list().map(({name,kind,available})=>({name,kind,available}))")
            planned=[r["name"]for r in rows if not r["available"]]
            assert len(planned)==236 and not page.evaluate("PocketHome.status().loaded.length")
            report['refusedProviders']=page.evaluate("""async names=>{
              let count=0;
              for(const n of names)try{await PocketHome.run(n,{});}catch(e){if(e.code==='PROVIDER') count++;}
              return count;
            }""",planned)
            assert report['refusedProviders']==len(planned) and not page.evaluate("PocketHome.status().loaded.length")
            records=[]
            for kind in ('field','local','workflow'):
                group=[r["name"]for r in rows if r["kind"]==kind]
                for i in range(0,len(group),60):
                    rec=page.evaluate("""async names=>{
                      const out=[];
                      for(const name of names){
                        try{
                          const {args}=await PocketHome.describe(name);
                          const job=await PocketHome.run(name,args);
                          out.push({name,ok:job.ok,...job.receipt});
                        }catch(e){out.push({name,ok:false,error:String(e.message||e).slice(0,150)});}
                      }
                      return out;
                    }""",group[i:i+60])
                    records.extend(rec)
                    if not any(x['ok']for x in rec):
                        raise RuntimeError(str(rec[:2]))
                print(kind,len(group),"done",sum(not r['ok']for r in records),"refusals",flush=True)
            report['summary']=validate(records)
            report['executions']=records
            report['elapsed_s']=round(time.monotonic()-start,3)
            page.evaluate("PocketHome.stop()")
        finally:
            browser.close()
    print(str(report['summary'])[:400],flush=True)
    if opts.out:
        with opts.out.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    assert not report["pageErrors"] and not report["nonlocal"] and not report['summary']['differences']

if __name__=='__main__':
    assert __debug__,"Verification needs assertions"
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--out',type=Path)
    run(ap.parse_args())
