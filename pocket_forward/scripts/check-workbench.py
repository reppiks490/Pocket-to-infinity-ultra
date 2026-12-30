"""Run the shipped HTML and launcher from an isolated extraction."""
import hashlib, json, os, sys, tempfile, threading, zipfile, io
from pathlib import Path
from playwright.sync_api import sync_playwright
import openpyxl, docx, fitz, base64

out=Path(__file__).resolve().parents[1]/'build-galaxy'
evidence=out/'evidence'
evidence.mkdir(exist_ok=True)
archive=out/'pocket.zip'
report={'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'workflows':[],'checks':[]}
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(archive) as z:
        z.extractall(tmp)
    root=Path(tmp)
    sys.path.insert(0,tmp)
    import Launch
    with Launch.make_server() as server,sync_playwright() as p:
        th=threading.Thread(target=server.serve_forever,daemon=True)
        th.start()
        browser=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'))
        errors=[]
        def open_page(mobile,offline):
            page=browser.new_page(viewport={'width':390 if mobile else 1400,'height':844 if mobile else 930},
                                  has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.set_default_timeout(12000)
            if offline:
                # Start a secure context on loopback, then disconnect before loading any HTML.
                page.goto(server.origin+'/recipes.json')
                page.context.set_offline(True)
                page.set_content((root/'Pocket-Workbench.html').read_text())
            else:
                page.goto(server.origin+'/workbench')
            assert not errors,errors[:3]
            page.locator('#hits button').first.wait_for()
            assert page.locator('#hits button').count()>490,page.locator('#note').inner_text()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            return page
        def run(page,name):
            page.locator('#search').fill(name)
            page.locator(f'button[data-name="{name}"]').click()
            page.locator('#run').click()
            page.locator('#note[data-state="ok"], #note[data-state="error"]').wait_for()
            assert page.locator('#note').get_attribute('data-state')=='ok',(name,page.locator('#note').inner_text())
        def download(page,id):
            with page.expect_download() as event:
                page.locator('#'+id).click()
            return event.value.path().read_bytes()
        try:
            report['chromium']=browser.version
            page=open_page(True,True)
            run(page,'ml.adjusted_rand')
            assert abs(json.loads(download(page,'receipt'))['result']['ari']+.5)<1e-8
            page.screenshot(path=str(evidence/'offline-mobile.png'),full_page=True)
            codes=page.evaluate("async()=> (await PocketOffline.run('distribution.quantile_cut',{values:Array.from({length:23},(_,i)=>i),bins:22})).result.codes")
            assert codes[15]==14
            page.locator('#search').fill('workflow.csv_excel')
            page.locator('button[data-name="workflow.csv_excel"]').click()
            page.locator('#easy input[type=file]').set_input_files(dict(name='points.csv',mimeType='text/csv',buffer=b"Code,Note\n001,=1+1\n"))
            page.locator('#run').click()
            page.locator('#note[data-state="ok"]').wait_for()
            uploaded=openpyxl.load_workbook(io.BytesIO(download(page,'download'))).active
            assert uploaded['A2'].value=='001' and uploaded['B2'].value=='=1+1' and uploaded['B2'].data_type=='s'
            report['checks']+=['browser_csv_upload_and_export','literal_cells','quantile_boundary']
            runs=page.evaluate("""async()=>{
              let data=[];
              for(let op of PocketOffline.tools){
                try{
                  const r=await PocketOffline.run(op.route,op.example_arguments);
                  if(r.result==null||!r.result_sha256)throw Error('missing proof');
                  if(op.input_schema){
                    let refused=false;
                    try{await PocketOffline.run(op.route,{unexpected:null})}catch{refused=true}
                    if(!refused)throw Error('invalid accepted')
                  }else delete r.result;
                  data.push(r)
                }catch(e){data.push({route:op.route,problem:String(e)})}
              }
              return data
            }""")
            failures=[r for r in runs if r.get('problem')]
            assert not failures,(len(failures),failures[:10])
            assert len(set(r['route'] for r in runs))==len(runs)==509
            import random,runpy
            from datetime import datetime
            compare=runpy.run_path(str(out.parent/'scripts/check-pocket.py'))['compare']
            from lab_core import TOOLS
            import math
            for r in runs:
                if 'result' in r:
                    op=TOOLS[r['route']]
                    py=op.execute(op.validate(op.example),None)
                    if 'file' in py:
                        result=r['result']
                        data=base64.b64decode(result['file'].pop('base64'),validate=True)
                        assert result['sha256']==hashlib.sha256(data).hexdigest() and len(data)==result['bytes']
                        target=evidence/('browser-'+result['file']['name'])
                        target.write_bytes(data)
                        if target.suffix=='.xlsx':
                            assert openpyxl.load_workbook(target).active.max_row==3
                        elif target.suffix=='.docx':
                            assert 'Field report' in docx.Document(target).paragraphs[0].text
                        else:
                            assert target.suffix=='.pdf' and 'Field report' in fitz.open(target)[0].get_text()
                        continue
                    assert py.keys()==r['result'].keys(),(r,py)
                    if r['route'].startswith('sky.') or r['route']=='mapping.label_point':
                        compare(r['result'],op.expected)
                    else:
                        compare(r['result'],py)
            report['offline']=runs
            report['dependencies']=json.loads((out/'browser-dependencies.json').read_bytes())
            assert {x['repo'] for x in report['dependencies']}=={dep for r in runs for dep in r.get('dependencies',[])}
            rng=random.Random(81)
            cases=[]
            for i in range(64):
                args=dict(timestamp=f"{2000+i%27:04}-{1+i%12:02}-{1+i%28:02}T{i%24:02}:15:00Z",
                          latitude=rng.uniform(-70,70),longitude=rng.uniform(-179,179))
                for k in ('sky.sun_position','sky.moon_position'):
                    cases.append([k,args])
                cases.append(['mapping.clip_path',dict(points=[[rng.uniform(-10,10),rng.uniform(-10,10)] for _ in range(14)],box=[-6,-5,7,6])])
            boxes=[[i,i,i+3,i+4] for i in range(90)]
            cases.append(['mapping.window_queries',dict(boxes=boxes,windows=boxes)])
            cases.append(['mapping.label_point',dict(ring=[[0,0],[5,0],[5,1],[1,1],[1,5],[0,5]],precision=.002)])
            answers=page.evaluate('async cases=>Promise.all(cases.map(async ([k,a])=>(await PocketOffline.run(k,a)).result))',cases)
            offsets={}
            for (route,args),result in zip(cases,answers,strict=True):
                py=TOOLS[route].fn(**args)
                if route.startswith('sky.'):
                    delta=abs(result['altitude_deg']-py['altitude_deg'])
                    offsets[route]=max(delta,offsets.get(route,0))
                    assert delta<(.2 if 'moon' in route else .02),(route,args,delta)
                    if 'moon' in route:
                        assert abs(result['illuminated']-py['illuminated'])<.003
                        assert abs(result['range_km']-py['range_km'])<500
                elif route=='mapping.label_point':
                    assert abs(result['clearance']-py['clearance'])<.004
                else:
                    compare(result,py)
            report['independent_comparisons']=dict(cases=len(cases),seed=81,max_altitude_error_degrees=offsets)
            assert len(cases)==len(answers)
            page.close()
            page=open_page(False,False)
            assert page.locator('#hits button').count()==len(server.local)+len(json.loads((root/'recipes.json').read_bytes()))
            page.screenshot(path=str(evidence/'desktop.png'))
            for row in json.loads((root/'recipes.json').read_bytes()):
                name=row['route']
                print(name,flush=True)
                with page.expect_response(server.origin+'/api/local-workflow') as event:
                    run(page,name)
                receipt=event.value.json()
                assert receipt['status']=='WORKFLOW_EXECUTED'
                last=receipt['steps'][-1]['receipt']['result']
                rec={'route':name,'steps':[{'route':x['receipt']['route'],'sha256':x['receipt']['result_sha256']} for x in receipt['steps']]}
                if 'file' in last:
                    raw=download(page,'download')
                    assert hashlib.sha256(raw).hexdigest()==last['sha256']
                    rec.update(name=last['file']['name'],sha256=last['sha256'])
                    if name=='workflow.csv_excel':
                        book=openpyxl.load_workbook(io.BytesIO(raw))
                        assert book.active['A2'].value=='Cliff' and book.active.max_row==4
                    if name=='workflow.notes_brief':
                        notes=docx.Document(io.BytesIO(raw))
                        assert 'sensor' in ' '.join(p.text for p in notes.paragraphs).lower()
                report['workflows'].append(rec)
            run(page,'ml.adjusted_rand')
            page.locator('#source').click()
            page.locator('#note').filter(has_text='Source loaded').wait_for()
            module=download(page,'download')
            assert b'def ari(' in module
            standalone=download(page,'bundle')
            assert b'__main__.py' in standalone
            with zipfile.ZipFile(io.BytesIO(standalone)) as tool:
                assert json.loads(tool.read('CONTRACT.json'))['route']=='ml.adjusted_rand'
            report['checks'].append('standalone_download')
            page.locator('#json summary').click()
            page.locator('#input').fill('{}')
            assert page.locator('#download').is_hidden()
            page.locator('#run').click()
            page.locator('#note[data-state="error"]').wait_for()
            assert page.locator('#receipt').is_hidden()
            page.locator('#reset').click()
            page.locator('#run').click()
            page.locator('#note[data-state="ok"]').wait_for()
            assert page.request.post(server.origin+'/api/local-execute',data={}).status==403
            report['checks']+=['source_download','input_invalidation','malformed_refusal','recovery','token_gate']
            page.close()
            page=open_page(True,False)
            run(page,'workflow.csv_excel')
            page.screenshot(path=str(evidence/'mobile.png'),full_page=True)
            assert download(page,'download').startswith(b'PK')
            page.close()
            assert not errors,errors[:3]
            (evidence/'workbench.json').write_text(json.dumps(report,indent=2)+'\n')
            print(len(runs),'offline browser routes,',len(report['workflows']),'desktop workflows, downloads and mobile PASS')
        finally:
            browser.close()
            server.shutdown()
            th.join(5)
