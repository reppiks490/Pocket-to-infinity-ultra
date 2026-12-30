"""Test checked-in browser build offline with touch emulation, all tools and actual downloads."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, zipfile, hashlib, shutil, sys
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw, TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-background-networking'])
    ctx=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,offline=True)
    p=ctx.new_page()
    p.set_default_timeout(6500)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m: errors.append(m.text) if m.type=='error' else None)
    url='http://localhost/pocket/maker.html'
    p.route(url,lambda route:route.fulfill(path=root/'Pocket-Maker.html',content_type='text/html;charset=UTF-8'))
    p.goto(url)
    q=p.locator
    try:
        expect(q('#title')).to_have_text('Bored gear blank')
        expect(q('#stats')).to_contain_text('12.398')
        if '--capture' in sys.argv:p.screenshot(path=sys.argv[sys.argv.index('--capture')+1],full_page=True)
        for width in [320,375,390,768,1024,1440]:
            p.set_viewport_size({'width':width,'height':844})
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        p.set_viewport_size({'width':390,'height':844})
        before=q('#canvas').screenshot()
        q('#canvas').press('ArrowRight')
        assert q('#canvas').screenshot()!=before
        q('#flat').tap()
        expect(q('#modeLabel')).to_contain_text('PLAN')
        q('input[name="teeth"]').fill('24')
        q('#run').tap()
        expect(q('#stats')).to_contain_text('48')
        with p.expect_download() as e:q('#save').tap()
        z=zipfile.ZipFile(e.value.path())
        assert z.testzip() is None
        assert set(z.namelist())=={'template.svg','template.dxf','template.pdf','part.stl','part.3mf','result.json','project.json','inspection.json','receipt.json'}
        for name,digest in json.loads(z.read('receipt.json'))['hashes'].items():
            assert hashlib.sha256(z.read(name)).hexdigest()==digest
        assert json.loads(z.read('project.json'))['steps'][0]['args']['teeth']==24
        q('input[name="bore"]').fill('500')
        q('#run').tap()
        expect(q('#notice')).to_contain_text('Bore')
        q('#undo').tap()
        expect(q('input[name="teeth"]')).to_have_value('20')
        q('#choose').tap()
        q('#query').fill('shelving')
        expect(q('#matches button').first).to_contain_text('Bookcase cut plan')
        q('#matches button').first.tap()
        expect(q('#stats')).to_contain_text('48')
        q('#actions').get_by_text('Cut sequence').tap()
        expect(q('#history button')).to_have_count(2)
        q('#file').set_input_files({'name':'part.stl','mimeType':'application/octet-stream','buffer':z.read('part.stl')})
        expect(q('#title')).to_contain_text('binary STL')
        q('#actions').get_by_text('Inspect').tap()
        expect(q('#record')).to_contain_text('"closed": true')
        q('#file').set_input_files({'name':'project.json','mimeType':'application/json','buffer':z.read('project.json')})
        expect(q('input[name="teeth"]')).to_have_value('24')
        saved=e.value.path().read_bytes()
        def reopen(bytes_):
            q('#file').set_input_files({'name':'Pocket-Maker.zip','mimeType':'application/zip','buffer':bytes_})
        reopen(saved)
        expect(q('#notice')).to_contain_text('verified and reopened')
        reopen(saved[:-1]+b'X')
        expect(q('#notice')).to_contain_text('did not reproduce')
        expect(q('input[name="teeth"]')).to_have_value('24')
        reopen(saved[:512])
        expect(q('#notice')).to_contain_text('did not reproduce')
        reopen(saved[:30]+b'../outside..'+saved[42:])
        expect(q('#notice')).to_contain_text('original Maker')
        expect(q('input[name="teeth"]')).to_have_value('24')
        q('#ideas summary').tap()
        expect(q('#samples button')).to_have_count(10)
        q('[data-project="photo-frame"]').tap()
        expect(q('#step option')).to_have_count(2)
        old=q('#record').text_content()
        q('#step').select_option('0')
        expect(q('input[name="width"]')).to_have_value('150')
        q('input[name="width"]').fill('170')
        q('#run').tap()
        expect(q('#step')).to_have_value('1')
        assert old!=q('#record').text_content()
        plan=json.loads(q('#source').input_value())
        assert plan['steps'][0]['args']['width']==170 and plan['steps'][1]['bind']=={'pieces':'0.pieces'}
        q('#undo').tap()
        expect(q('#record')).to_have_text(old)
        q('#source').evaluate("el=>el.value='{\"steps\":[],\"steps\":[]}'")
        q('#apply').evaluate('el=>el.click()')
        expect(q('#notice')).to_contain_text('Duplicate')
        ids=[t['name'] for t in json.loads((root/'manifest.json').read_text())]
        results=p.evaluate("""async () => {
          const w=new Worker(URL.createObjectURL(new Blob([workerText],{type:'text/javascript'})))
          const call=data=>new Promise(resolve=>{w.onmessage=e=>resolve(e.data);w.postMessage(data)})
          const spec=(await call({mode:'catalog'})).value, out=[]
          for(const t of spec){
            const r=await call({mode:'build',data:{steps:[{id:t.id,args:t.example}]}})
            if(r.error)throw Error(t.id+' '+r.error)
            out.push([t.id,r.made.receipts[0].outputHash])
          }
          w.terminate()
          return out
        }""")
        assert [x[0] for x in results]==ids
        assert not errors,errors
        print(json.dumps({'browser':'Chromium offline localhost fixture','viewports':6,'exampleCalls':len(ids),
            'filesChecked':len(z.namelist()),'reopenedStl':True,'reopenedPlan':True,'invalidBoreRecovery':True,
            'reopenedZip':True,'badZipRefusals':3,'upstreamEditAndUndo':True,'starterProjects':10,
            'duplicateRefused':True,'physicalIos':False}))
    except Exception:
        print(errors[:3],q('#notice').inner_text(),file=sys.stderr)
        raise
    finally:browser.close()
