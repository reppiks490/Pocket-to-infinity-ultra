import json
from pathlib import Path
from playwright.sync_api import sync_playwright
path=(Path.cwd()/'build-galaxy/Pocket-Galaxy.html').as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
 for width,height in [(320,568),(390,844),(740,390)]:
  p=b.new_page(viewport={'width':width,'height':height},has_touch=True,is_mobile=True,reduced_motion='reduce')
  errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.route("http://**/*",lambda r:r.abort());p.route("https://**/*",lambda r:r.abort())
  p.goto(path);p.locator('#r0').wait_for(timeout=10000)
  p.fill('#query','sensor.allan');p.wait_for_timeout(400)
  d=p.evaluate("""() => ({width:innerWidth,height:innerHeight,overflow:document.documentElement.scrollWidth>innerWidth,total:document.querySelector('#total').textContent,preview:document.querySelector('#title').textContent,controls:[...document.querySelectorAll('header nav button')].map(b=>({id:b.id,h:b.getBoundingClientRect().height,w:b.getBoundingClientRect().width,label:b.getAttribute('aria-label')||b.title||b.textContent}))})""")
  p.tap('#r0');p.wait_for_selector('dialog[open]',timeout=5000)
  d['item']=p.locator('#itemTitle').inner_text()
  d['modal_overflow']=p.evaluate("""() => {const x=document.querySelector('dialog');return x.getBoundingClientRect().right>innerWidth||x.getBoundingClientRect().left<0}""")
  d['close_box']=p.locator('dialog .close').bounding_box()
  p.tap('dialog .close')
  d['errors']=errors
  print(json.dumps(d,ensure_ascii=False))
  p.close()
 b.close()
