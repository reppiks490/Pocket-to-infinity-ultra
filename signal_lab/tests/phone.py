"""Optional local smoke using pre-existing Chromium and Playwright. No server or disk UI."""
import csv
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'Pocket-Signal.html'
URL = "http://localhost/pocket-signal.html"


def download(page, opener, action, ext, folder):
    if opener:
        page.locator(opener).click()
    with page.expect_download() as event:
        page.locator(action).click()
    item = event.value
    assert item.suggested_filename.endswith(ext)
    path = Path(folder) / ("test" + ext)
    item.save_as(path)
    return path.read_bytes()


def main():
    server = shutil.which("chromium") or shutil.which("google-chrome")
    assert server, "A local Chromium is required for this optional browser test"
    errors, requests = [], []
    with TemporaryDirectory() as folder, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=server, args=['--disable-background-networking'])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, offline=True, accept_downloads=True, device_scale_factor=2)
        page = ctx.new_page()
        page.set_default_timeout(7000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on('request', lambda r: requests.append(r.url))
        page.on("console", lambda m: errors.append(m.text) if m.type == 'error' else None)

        # Feed the checked-in file over a synthetic secure localhost origin.
        # There is no listening port, Internet connection, or remote asset.
        page.route(URL, lambda route: route.fulfill(path=PAGE, content_type='text/html;charset=UTF-8'))
        page.goto(URL)
        q = page.locator
        expect(q('#title')).to_have_text('Vibration sample')
        assert abs(float(q('#tone').inner_text().split()[0]) - 12) < .1
        for width in [320, 390, 768, 1024]:
            page.set_viewport_size({'width': width, 'height': 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert q('#chart').bounding_box()['width'] > 200
        page.set_viewport_size({'width': 390, 'height': 844})
        for view in ['trace', 'spectrum', 'map']:
            q('[data-view="'+view+'"]').tap()
            q('#chart').tap()
            assert 'Drag' not in q('#cursor').inner_text()
            before = q('#cursor').inner_text()
            q('#chart').focus()
            page.keyboard.press('ArrowRight')
            assert q('#cursor').inner_text() != before
        q('#repair').tap()
        expect(q('#repairInfo')).to_contain_text('replaced')
        raw = download(page, '#save', '#saveJSON', '.json', folder)
        report = json.loads(raw)
        assert set(report['result']['indices']) == {82, 184}
        assert 'csv' not in report['settings']['source']
        data = download(page, '#save', '#saveCSV', '.csv', folder)
        rows = list(csv.reader(io.StringIO(data.decode())))
        assert len(rows) == 257 and rows[83][3] == '1'
        assert all(float(row[2]) == value for row, value in zip(rows[1:], report['result']['values']))
        png = download(page, '#save', '#saveImage', '.png', folder)
        assert png.startswith(b'\x89PNG') and len(png) > 3000
        static = download(page, '#save', '#savePage', '.html', folder).decode()
        assert static.count('data:image/png;base64,') == 3
        assert '<script' not in static and report['receipt']['outputHash'] in static
        assert 'Peak to peak' in static and 'Vibration sample' not in static
        q('#sample').tap()
        q('[data-demo="1"]').tap()
        expect(q('#title')).to_have_text("Frequency sweep")
        q('#sample').tap()
        q('[data-demo="3"]').tap()
        expect(q('#delay')).to_contain_text('trails by 5 samples')
        paired = download(page, '#save', '#saveCSV', '.csv', folder)
        assert b'reference,reference_repaired' in paired
        q('#import').tap()
        q('#table').fill('time,reading\n1,abc\n2,1')
        q('#analyze').tap()
        expect(q('#error')).to_contain_text('Invalid or missing number')
        expect(q('#title')).to_have_text("Paired sensors")
        table = 'time;reading;unused\n'+'\n'.join(
            f"{i/128 + (.001 if i==9 else 0)};{math.sin(math.pi*i/4)};=IGNORE()" for i in range(128))
        q('#file').set_input_files({'name': 'sensor.csv', 'mimeType': 'text/csv', 'buffer': table.encode()})
        expect(q('#sep')).to_have_value('semicolon')
        q('#analyze').tap()
        expect(q('#error')).to_contain_text('Irregular')
        q('#gap').fill('.002')
        q('#analyze').tap()
        expect(q('#error')).to_contain_text('gap exceeds')
        q('#gap').fill('.01')
        q('#analyze').tap()
        expect(q('#clock')).to_contain_text('Interpolated')
        assert abs(float(q('#tone').inner_text().split()[0]) - 16) < .1
        assert b'IGNORE' not in download(page, '#save', '#saveJSON', '.json', folder)
        q('#toolbox').tap()
        q('#search').fill('no_such_operation')
        expect(q('#run')).to_be_disabled()
        q('#search').fill('sensor.levels')
        q('#bind').tap()
        q('#run').tap()
        expect(q('#output')).to_contain_text('"samples": 128')
        check = json.loads(download(page, None, '#saveTool', '.json', folder))
        assert check['receipt']['id'] == 'sensor.levels'
        q('#args').fill('{broken')
        q('#run').tap()
        expect(q('#feedback')).to_contain_text('Invalid JSON')
        expect(q('#result')).to_be_hidden()
        q('#args').fill('{"values":[1,2],"values":[3,4]}')
        q('#run').tap()
        expect(q('#feedback')).to_contain_text('Duplicate JSON')
        q('#search').fill('')
        # Run every example in the bundled browser worker, not only in Node.
        ids = q('#tool option').evaluate_all("nodes=>nodes.map(n=>n.value)")
        local = subprocess.check_output(['node', 'pocket-signal.mjs', 'list'], cwd=ROOT)
        assert ids == [d['id'] for d in json.loads(local)]
        for tool_id in ids:
            q('#tool').select_option(tool_id)
            q('#run').click()
            expect(q('#feedback')).to_contain_text('Verified output')
        page.set_viewport_size({'width': 320, 'height': 740})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors[:1]
        assert [r for r in requests if not r.startswith('blob:')] == [URL], requests
        print(f"Offline Chromium {browser.version} passed • four widths, touch + keyboard, all {len(ids)} "
              "examples, malformed input, jitter + gap recovery, HTML/JSON/CSV/PNG exports, zero external requests")
        browser.close()


if __name__ == '__main__':
    main()
