"""Functional checks for the standalone Studio and browser adapters."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
    p=browser.new_page(reduced_motion="reduce")
    p.set_default_timeout(8000)
    errors=[]
    p.on('pageerror',lambda err:errors.append(str(err)))
    p.route("**/*",lambda route:route.fulfill(status=200,content_type='text/html',path='star-atlas/dist/Pocket-Atlas.html') if route.request.url=="https://pocket.test/atlas" else route.abort())
    p.goto("https://pocket.test/atlas")
    p.wait_for_function("view.items.length===9046")
    assert p.evaluate("view.items.filter(x=>x.isLocal).length")==484
    p.click('#studio')
    p.get_by_text("Profile CSV",exact=True).first.wait_for()
    csv=b'id,value,note\r\n'+b'1,2,"hello,\nworld"\r\n2,4,"two ""quotes"""\r\n'*90000
    with p.expect_file_chooser() as fc:
        p.get_by_text('Profile CSV',exact=True).first.click()
    fc.value.set_files(dict(name="long.csv",mimeType="text/csv",buffer=csv))
    p.get_by_text('Use in Studio',exact=True).first.wait_for(timeout=20000)
    assert "180,000" in p.locator("dialog[open]").inner_text()
    p.get_by_text("Use in Studio",exact=True).first.click()
    p.wait_for_function('!document.querySelector("dialog[open]")')
    checked=p.evaluate("""async()=>{
      const t=await profileCsv(new File(['a,b,c\\r\\n1,2,"line\\nbreak"\\r\\n2,4,x\\r\\n3,,y'], 'x.csv'));
      const p=Flow.recipe("larger", Array.from({length:50},()=>['mix.list',{values:[1,2,3]}]));
      const data=await Compute.run("data.csv_parse",{text:'x,y\\n'+('1,2\\n'.repeat(25000))});
      const a=await Compute.run('signal.change_points',{values:[1,1,1,7,7,7,2,2,2],penalty:4});
      return [t[1].mean,t[1].standard_deviation,t[1].missing,Flow.validate(p).nodes.length,data.rows.length,a.indices]
    }""")
    assert checked==[3,1,1,50,25000,[3,6]],checked
    assert not errors,errors
    print("Passed 180000-row stream,",len(csv),"bytes, multiline and escaped CSV, summary transfer, full 25000-row parse, 50-step import and change point analysis")
    browser.close()
