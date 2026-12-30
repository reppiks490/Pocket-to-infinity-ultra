"""P17 real browser verification, requires already installed Chromium executable."""
import os,tempfile,threading,zipfile,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path('build-galaxy')
with tempfile.TemporaryDirectory(dir=base) as tmp:
    with zipfile.ZipFile(base/'pocket.zip') as z:z.extractall(tmp)
    sys.path.insert(0,str(Path(tmp).resolve()))
    import Launch
    with Launch.make_server() as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        origin='http://'+server.authority+'/'
        browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True)
        errors=[]
        for mobile in (False,True):
            page=browser.new_page(viewport={'width':390 if mobile else 1366,'height':844 if mobile else 820},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
            page.on('pageerror',lambda e:errors.append(str(e)));page.set_default_timeout(5000)
            page.goto(origin);page.locator('#r0').wait_for();page.click('#run');page.fill('#query','math.summary')
            assert page.inner_text('#total')=='1 record';assert 'math.summary' in page.locator('#r0').inner_text();assert '1 local' in page.inner_text('#matchKinds')
            page.click('#bookmark');assert page.locator('#bookmark').get_attribute('aria-pressed')=='true'
            page.click('#stars');assert page.inner_text('#total')=='1 record'
            page.reload();page.locator('#r0').wait_for();page.click('#stars');assert 'math.summary' in page.locator('#r0').inner_text()
            page.click('#launch');page.locator('dialog[open]').wait_for()
            field=page.get_by_label('Tool input JSON');field.fill('{"values":[1,2,6]}')
            page.click('.close');page.click('#launch');page.locator('dialog[open]').wait_for();field=page.get_by_label('Tool input JSON')
            assert json.loads(field.input_value())=={'values':[1,2,6]}
            assert 'Draft restored' in page.locator('.runner-status').inner_text();assert page.locator('.runner-result').is_hidden()
            page.get_by_role('button',name='Format JSON').click();assert json.loads(field.input_value())=={"values":[1,2,6]}
            page.get_by_role('button',name='Check input').click();assert 'Input valid' in page.locator('.runner-status').inner_text()
            page.get_by_role('button',name='Run locally').click();assert json.loads(page.locator('.runner-result').inner_text())['mean']==3
            assert page.get_by_role('button',name='Copy result').is_enabled()
            page.screenshot(path=str(base/('p17-phone-result.png' if mobile else 'p17-desktop-result.png')))
            field.fill('{"values":[true]}');assert not page.get_by_role('button',name='Copy result').is_enabled()
            page.get_by_role('button',name='Check input').click();assert 'invalid or refused' in page.locator('.runner-status').inner_text()
            page.get_by_role('button',name='Reset example').click();assert isinstance(json.loads(field.input_value())['values'],list)
            if mobile:
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                assert page.locator('.runner-toolbar button').first.bounding_box()['height']>=44
            page.click('.close');page.get_by_role('button',name='Clear search').click();assert page.input_value('#query')==''
            page.goto(origin+'#route=math.summary');page.locator('dialog[open]').wait_for();assert 'math.summary' in page.locator('#detail').inner_text();page.close()
        browser.close();server.shutdown();assert not errors,errors
        print('P17 REAL desktop and phone browser checks PASS')
