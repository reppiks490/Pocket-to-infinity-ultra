"""Verify the single-file edition, including offline downloads and hashes."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import zipfile
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
build=root/'build-galaxy'
evidence=build/'evidence'
pagefile=build/'Pocket-Everywhere.html'
data=pagefile.read_bytes()
spec=json.loads((evidence/'everywhere.json').read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(data)==spec["page_sha256"]
assert spec['archive_sha256']==sha((build/'pocket.zip').read_bytes())
result={"page_sha256":sha(data),"download_hashes":{},"off_origin_requests":[],"errors":[]}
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


def verify_download(page,selector,name,expected):
    with page.expect_download(timeout=16000) as event:
        page.locator(selector).click()
    given=event.value
    assert given.suggested_filename==name,(name,given.suggested_filename)
    raw=given.path().read_bytes()
    assert sha(raw)==expected
    result['download_hashes'][name]=expected
    return raw


with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server, sync_playwright() as p:
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    origin='http://127.0.0.1:'+str(server.server_port)+'/'
    browser=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'))
    result['chromium']=browser.version
    try:
        def open_library(mobile):
            page=browser.new_page(viewport=dict(width=390 if mobile else 1366,height=844 if mobile else 880),
                                  has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
            page.set_default_timeout(15000)
            page.on('pageerror',lambda e:result["errors"].append(str(e)[:100]))
            def monitor(req):
                if not req.url.startswith((origin,'blob:','data:')):
                    result['off_origin_requests'].append(req.url.partition(':')[0])
            page.on('request',monitor)
            page.goto(origin,wait_until='load')
            page.context.set_offline(True)
            page.locator('#library').click()
            page.locator('#kitList button').first.wait_for()
            assert not result['errors'],result['errors']
            assert page.locator('#kitList button').count()==spec['standalone_exports']
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth && document.getElementById('shelf').scrollWidth<=document.getElementById('shelf').clientWidth+1")
            return page
        page=open_library(False)
        master=verify_download(page,'#portableZip','Pocket-Portable.zip',spec['archive_sha256'])
        with zipfile.ZipFile(io.BytesIO(master)) as z:
            assert z.testzip() is None
            for name,button in [('Pocket-Galaxy.html','#galaxyPage'),('Pocket-Atlas.html','#atlasPage')]:
                verify_download(page,button,name,sha(z.read(name)))
        page.locator('#kitProjects').click()
        page.locator('#kitSearch').fill('mapbox/lineclip')
        page.locator('#kitDetail h3').filter(has_text='mapbox/lineclip').wait_for()
        page.screenshot(path=str(evidence/'library.png'))
        source=verify_download(page,'#kitDetail button.primary','mapbox-lineclip-source.zip',spec['source_sha256']['mapbox/lineclip'])
        with zipfile.ZipFile(io.BytesIO(source)) as z:
            assert z.testzip() is None and b'clipPolyline' in z.read('index.js.txt') and b'ISC License' in z.read('LICENSE.txt')
        page.locator('#kitPublic').click()
        assert page.locator('#kitList button').count()==236
        assert page.locator('#kitDetail button').count()==0
        page.locator('#closeShelf').click()
        page.close()
        page=open_library(True)
        page.locator('#kitSearch').fill('layout.nest')
        page.locator('#kitDetail h3').filter(has_text='layout.nest').wait_for()
        page.screenshot(path=str(evidence/'library-mobile.png'))
        pyz=verify_download(page,'#kitDetail button.primary','layout.nest.pyz',spec['export_sha256']['layout.nest'])
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'layout.nest.pyz'
            path.write_bytes(pyz)
            raw=subprocess.check_output([sys.executable,'-I','-B','-S',str(path),'--example'],cwd=temp,timeout=12)
            result["standalone_from_browser"]=json.loads(raw)['result']['placed']
            assert result["standalone_from_browser"]==6
        page.locator('#kitSearch').fill('sky.daylight')
        page.locator('#kitDetail h3').filter(has_text='sky.daylight').wait_for()
        page.get_by_role('button',name='Open tool').click()
        page.locator('#run').click()
        page.locator('#note[data-state="ok"]').wait_for()
        assert json.loads(page.locator('#output').inner_text())['sun']['minutes_above']>900
        page.close()
        assert not result['off_origin_requests'] and not result['errors'],result
        print('Offline desktop and mobile, five native downloads and standalone replay PASS')
        (evidence/'everywhere-browser.json').write_text(json.dumps(result,indent=2)+'\n')
    finally:
        browser.close()
        server.shutdown()
        thread.join(10)

