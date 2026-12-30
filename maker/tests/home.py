"""Serve the static Home Screen only on isolated loopback. Reopen with the server shut down."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import hashlib,json,shutil,subprocess,sys
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'home-entry.json').read_bytes())
assert hashlib.sha256((ROOT/data['start']).read_bytes()).hexdigest()==data['home_sha256']
types={'index.html':'text/html;charset=UTF-8','icon.png':'image/png','icon.svg':'image/svg+xml',
       'manifest.webmanifest':'application/manifest+json','sw.js':'text/javascript'}
class Static(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        path=self.path.split('/')
        if len(path)!=3 or path[1] not in ('good','broken') or path[2] not in types:
            self.send_error(404)
            return
        name=path[2]
        payload=(ROOT/'launch'/name).read_bytes()
        if path[1]=='broken' and name=='icon.png':payload+=b'wrong'
        self.send_response(200)
        self.send_header('Content-Type',types[name])
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
if '--isolated' in sys.argv:
    import socket
    assert socket.if_nameindex()==[(1,'lo')]
    subprocess.run(['/usr/sbin/ip','link','set','lo','up'],check=True)
with ThreadingHTTPServer(('127.0.0.1',0),Static) as server, sync_playwright() as pw, TemporaryDirectory() as tmp:
    Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)
    url=origin+'/good/index.html'
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-background-networking'])
    context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    errors=[]
    def prepare():
        page=context.new_page()
        page.set_default_timeout(6500)
        page.on('pageerror',lambda e:errors.append(str(e)))
        return page
    bad=prepare()
    bad.goto(origin+'/broken/index.html')
    expect(bad.locator('#state')).to_have_text('Offline copy unavailable')
    assert bad.locator('#state').inner_text()!='Available offline'
    bad.close()
    p=prepare()
    p.goto(url)
    expect(p.locator('#state')).to_have_text('Available offline')
    assert p.locator('#list section').count()==len(data['tools'])
    if '--capture' in sys.argv:p.screenshot(path=sys.argv[sys.argv.index('--capture')+1])
    p.locator('#query').fill('Physical constants')
    p.locator('#list .pin').first.tap()
    change_cache="""async ([path,mode])=>{
      const name=(await caches.keys()).find(s=>s.includes('/good/'))
      const cache=await caches.open(name)
      const key=new URL(path,location.href).href
      if(mode==='delete')return cache.delete(key)
      if(mode==='read')return (await cache.match(key))?.arrayBuffer().then(b=>b.byteLength)
      await cache.put(key,new Response('wrong bytes'))
    }"""
    assert p.evaluate(change_cache,['icon.svg','delete'])
    p.reload()
    expect(p.locator('#state')).to_have_text('Available offline')
    assert p.evaluate(change_cache,['icon.svg','read'])==(ROOT/'launch/icon.svg').stat().st_size
    p.close()
    server.shutdown()
    server.server_close()
    context.set_offline(True)
    p=prepare()
    result=p.goto(url)
    assert result.from_service_worker
    expect(p.locator('#state')).to_have_text('Available offline')
    p.get_by_role('button',name='Pinned',exact=True).tap()
    expect(p.locator('#list section')).to_have_count(1)
    p.locator('#list section button').first.tap()
    frame=p.frame_locator('#app')
    expect(frame.locator('#title')).to_have_text('Physical constants')
    p.locator('#home').tap()
    p.locator('#maker').tap()
    expect(frame.locator('#title')).to_have_text('Bored gear blank')
    with p.expect_download() as event:frame.locator('#save').tap()
    assert event.value.path().stat().st_size>100000
    p.locator('#home').tap()
    p.locator('#maker').tap()
    frame.locator('#actions').get_by_text('Inspect').tap()
    expect(p.locator('#label')).not_to_have_text('Bored gear blank')
    p.locator('#home').tap()
    p.locator('#maker').tap()
    expect(frame.locator('#title')).to_have_text('Bored gear blank')
    p.locator('#home').tap()
    p.locator('#signal').tap()
    expect(frame.locator('#tool')).to_have_value('lab.report')
    expect(frame.locator('#tone')).to_contain_text('12')
    p=prepare()
    resp=p.goto(url+'#letter.tag')
    assert resp.from_service_worker
    expect(p.frame_locator('#app').locator('#title')).to_contain_text('nameplate')
    p.evaluate(change_cache,['icon.svg','corrupt'])
    p=prepare()
    assert p.goto(origin+'/good/').from_service_worker
    expect(p.locator('#state')).to_have_text('Offline copy unavailable')
    p.evaluate(change_cache,['index.html','corrupt'])
    resp=p.goto(url)
    assert resp.status==503 and 'could not verify' in p.locator('body').inner_text()
    assert not errors,errors
    print(json.dumps({'browser':'Chromium mobile emulation','homeTools':len(data['tools']),
        'offlineWithServerClosed':True,'deepLink':'letter.tag','pinned':'ref.constants','savedZip':True,
        'signalTool':'lab.report','tamperRejected':True,'offlineCorruptionBlocked':True,'evictionRepaired':True,'reselection':True,'physicalIOS':False}))
    browser.close()
