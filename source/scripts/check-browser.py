"""Run the built desktop download and validate the browser interactions."""
from pathlib import Path
import sys,tempfile,threading,zipfile,json
from playwright.sync_api import sync_playwright
base=Path('build-galaxy')
with tempfile.TemporaryDirectory(dir=base) as tmp:
    with zipfile.ZipFile(base/'pocket.zip') as z:z.extractall(tmp)
    sys.path.insert(0,str(Path(tmp).resolve()))
    import Launch
    with Launch.make_server() as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        origin='http://'+server.authority+'/'
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
        errors=[]
        page=browser.new_page(viewport={'width':1366,'height':820})
        page.set_default_timeout(6500)
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(origin)
        page.locator('#r0').wait_for()
        assert page.inner_text('#title')=='NeuralGCM'
        page.wait_for_timeout(850)
        page.screenshot(path=str(base/'Galaxy.jpg'),quality=92)
        page.hover('#r2')
        assert 'Holt' in page.inner_text('#title')
        page.click('#launch')
        page.wait_for_selector('#flying')
        page.wait_for_timeout(700)
        page.screenshot(path=str(base/'Flight.jpg'),quality=86)
        page.wait_for_selector('dialog[open]')
        assert 'Holt' in page.inner_text('#itemTitle')
        page.click('dialog .primary')
        assert 'forecast' in page.text_content('dialog pre')
        page.screenshot(path=str(base/'Calculation.jpg'),quality=92)
        page.keyboard.press('Escape')
        page.click('#full')
        page.wait_for_selector('#backlist')
        page.click('#backlist')
        page.click('#run')
        assert page.text_content('#total')=='720 records'
        page.select_option('#kind','local')
        assert page.text_content('#total')=='484 records'
        page.focus('#list')
        page.keyboard.press('End')
        assert page.get_attribute('#list','aria-activedescendant')=='r392'
        page.click('#reset')
        page.fill('#query','DeepSeek-Math-V2')
        page.select_option('#kind','frontier')
        assert page.text_content('#total')=='1 record'
        page.click('#bookmark')
        page.click('#stars')
        assert page.text_content('#total')=='1 record'
        page.click('#reset')
        page.select_option('#topic','Science')
        assert page.inner_text('#title')=='NeuralGCM'
        page.click('#reset')
        page.mouse.move(140,455)
        before=page.inner_text('#title')
        page.mouse.wheel(0,990);page.wait_for_timeout(320)
        assert page.inner_text('#title')!=before
        page.click('#reset')
        checks=page.evaluate("""async()=>{let bad=[];for(let x of items.filter(x=>x.kind==='local')){
           try{let res=await localCompute(x.row[1],x.row[4]);if(res===undefined)bad.push(x.name)}
           catch(e){bad.push([x.name,e.message])}
        }return bad}""")
        assert not checks,checks
        mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce')
        mobile.on('pageerror',lambda e:errors.append(str(e)))
        mobile.set_default_timeout(5000)
        mobile.goto(origin);mobile.wait_for_selector('#r1')
        mobile.wait_for_timeout(600);mobile.screenshot(path=str(base/'Phone.jpg'),quality=92)
        mobile.tap('#r0');mobile.wait_for_selector('dialog[open]')
        assert not mobile.is_visible('#flying')
        assert mobile.inner_text('#itemTitle')=='NeuralGCM'
        mobile.screenshot(path=str(base/'Illustration.jpg'),quality=92)
        mobile.tap('.close')
        mobile.fill('#query','MuJoCo');mobile.tap('#launch');mobile.wait_for_selector('dialog[open]')
        assert 'MuJoCo' in mobile.inner_text('#itemTitle')
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
        mobile.tap('.close');mobile.tap('#save')
        assert mobile.locator('#detail a').count()==5
        browser.close()
        server.shutdown()
        assert not errors,errors
        print('Browser and desktop launch checks passed. All 484 local examples returned results.')
