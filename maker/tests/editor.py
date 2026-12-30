"""Real touch interactions, project persistence, field separation and local failure recovery."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json, shutil, sys, zipfile

ROOT = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-background-networking'])
    context=browser.new_context(is_mobile=True,has_touch=True,offline=True,viewport={'width':375,'height':812})
    url='http://localhost/workbench.html'
    context.route(url,lambda route:route.fulfill(path=ROOT/'Pocket-Maker.html',content_type='text/html;charset=UTF-8'))
    errors=[]
    def open_tool(name):
        page=context.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_default_timeout(6500)
        page.goto(url+'#'+name)
        expect(page.locator('html')).to_have_attribute('data-tool',name)
        return page
    p=open_tool('mark.panel')
    q=p.locator
    expect(q('.stations button')).to_have_count(6)
    for width in [320,375,390,768]:
        p.set_viewport_size({'width':width,'height':812})
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
    p.set_viewport_size({'width':375,'height':812})
    q('.stations button').first.tap()
    expect(q('#symbolMatches button')).to_have_count(266)
    if '--capture' in sys.argv:p.screenshot(path=sys.argv[sys.argv.index('--capture')+1])
    q('#symbolQuery').fill('audio')
    expect(q('#symbolMatches [data-icon="headphones"]')).to_have_count(1)
    q('#symbolMatches [data-icon="headphones"]').tap()
    expect(q('#exports')).to_be_hidden()
    q('input[name=columns]').fill('2')
    expect(q('.stations button')).to_have_count(4)
    q('#run').tap()
    expect(q('#save')).to_be_visible()
    with p.expect_download() as event:q('#save').tap()
    with zipfile.ZipFile(event.value.path()) as z:
        assert z.testzip() is None
        plan=json.loads(z.read('project.json'))
        assert plan['steps'][0]['args']['icons']==['headphones','power','camera','mic']
        result=json.loads(z.read('result.json'))
        assert len(result['stations'])==4 and len(result['outlines'])==5
        assert b'ENGRAVE' in z.read('template.dxf')
    q('#shelf summary').tap()
    expect(q('#saved')).to_contain_text('No projects saved')
    for copy in range(2):
        q('#localName').fill('Audio <panel>')
        q('#keep').tap()
        expect(q('.snapshot')).to_have_count(copy+1)
    p.close()
    p=open_tool('sketch.measure')
    q=p.locator
    before=q('#source').input_value()
    q('textarea[name=profile]').fill('[[0,0],[1,0],[1,1],[0,1]]}},{"id":"sketch.measure","args":{"profile":[[0,0],[5,0],[5,4],[0,4]]')
    q('#run').tap()
    expect(q('#notice')).to_contain_text('Invalid JSON')
    assert q('#source').input_value()==before
    q('#discard').tap()
    expect(q('#exports')).to_be_visible()
    p.evaluate("""()=>{
        document.getElementById('source').value='{"steps":[],"steps":[]}'
        document.getElementById('apply').click()
        document.getElementById('run').click()
    }""")
    expect(q('#notice')).to_contain_text('Duplicate')
    assert q('#history button').count()==0
    q('#shelf summary').tap()
    expect(q('.snapshot')).to_have_count(2)
    q('.snapshot button').first.tap()
    expect(q('html')).to_have_attribute('data-tool','mark.panel')
    assert json.loads(q('#source').input_value())==plan
    q('.snapshot').first.get_by_text('Remove',exact=True).tap()
    q('.snapshot').first.get_by_text('Cancel',exact=True).tap()
    expect(q('.snapshot')).to_have_count(2)
    q('.snapshot').first.get_by_text('Remove',exact=True).tap()
    q('.snapshot').first.get_by_text('Delete copy',exact=True).tap()
    expect(q('.snapshot')).to_have_count(1)
    p.evaluate("""async ()=>{
        const db=await new Promise(resolve=>{
            const req=indexedDB.open('pocket-maker-projects',1)
            req.onsuccess=()=>resolve(req.result)
        })
        const tx=db.transaction('plans','readwrite'),store=tx.objectStore('plans')
        const req=store.getAll()
        req.onsuccess=()=>store.put({...req.result[0],plan:'{}'})
        await new Promise(resolve=>tx.oncomplete=resolve)
        db.close()
    }""")
    p.reload()
    expect(q('html')).to_have_attribute('data-tool','sketch.measure')
    q('#shelf summary').tap()
    q('.snapshot button').first.tap()
    expect(q('#localNotice')).to_contain_text('damaged')
    expect(q('html')).to_have_attribute('data-tool','sketch.measure')
    p=context.new_page()
    p.add_init_script("Object.defineProperty(window,'indexedDB',{get(){throw Error('No quota')}})")
    p.goto(url+'#mark.plate')
    q=p.locator
    expect(q('html')).to_have_attribute('data-tool','mark.plate')
    q('#shelf summary').tap()
    expect(q('#localNotice')).to_contain_text('unavailable')
    expect(q('#save')).to_be_visible()
    assert not errors,errors
    print(json.dumps(dict(symbolGallery=266,widths=4,stations=4,panelExport=True,savedCopies=2,
        reopenedInNewPage=True,corruptSaveRejected=True,deleteConfirmation=True,storageDeniedFallback=True,
        fieldIsolation=True,doubleSubmit=True)))
    browser.close()
