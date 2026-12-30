"""Offline mobile job sheets. Compare the UI and both downloads against CLI calculations."""
import csv
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import shutil
import subprocess
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = {
    'project.bookcase': ['Part','Copy','Sheet','X mm','Y mm','Width mm','Height mm','Rotated'],
    'shop.bars': ['Bar','Part','Copy','Start mm','Length mm','Offcut mm'],
    'mark.panel': ['Station','Symbol','Bore X mm','Bore Y mm','Icon X mm','Icon Y mm'],
    'ref.constants': ['Quantity','Value','Unit','Uncertainty','Source line'],
    'shop.guillotine': ['Step','Source','Axis','Offset mm','Length mm','Keep','Rest'],
    'shop.bookcase': ['Part','Width mm','Height mm','Quantity'],
    'shop.frame': ['Part','Length mm','Quantity'],
    'letter.serial': ['Position','Label'],
}
FORMULAS = ['=<img onerror=x>', '+1,2', '-42', '@ROW()', ' \t=SUM(1,2)', '＠SUM(2)', '\ufeff+5']
NAMES = FORMULAS + ['Oak, "β" & <part>']

def expected(tool,args):
    raw = subprocess.check_output(['node',ROOT/'cli.mjs','call',tool],
                                  input=json.dumps(args).encode(),timeout=20)
    r = json.loads(raw)
    if tool == 'project.bookcase':
        rows = [[p['name'],p['copy'],p['sheet'],p['x'],p['y'],p['width'],p['height'],
                 'Yes' if p['rotated'] else 'No'] for p in r['placements']]
    elif tool == 'shop.bars':
        rows = [[i,c['name'],c['copy'],c['start'],c['length'],bar['offcut']]
                for i,bar in enumerate(r['bars'],1) for c in bar['cuts']]
    elif tool == 'mark.panel':
        rows = [[i+1,args['icons'][i],*p['boreCenter'],*p['iconCenter']]
                for i,p in enumerate(r['stations'])]
    elif tool == 'shop.guillotine':
        rows = [[i,c['source'],c['axis'],c['offset'],c['length'],c['keep'],c['rest']]
                for i,c in enumerate(r['cuts'],1)]
    elif tool == 'shop.bookcase':
        rows = [[p['name'],p['width'],p['height'],p['quantity']] for p in r['parts']]
    elif tool == 'shop.frame':
        rows = [[p['name'],p['length'],p['quantity']] for p in r['pieces']]
    elif tool == 'letter.serial':
        rows = list(enumerate(r['labels'],1))
    else:
        rows = [[p['name'],p['raw'],p['unit'],p['uncertainty'],p['line']] for p in r['records']]
    assert rows
    return [COLUMNS[tool]] + [[str(v) for v in row] for row in rows]

class PrintSheet(HTMLParser):
    """Read the inert file without opening a second browser document."""
    def __init__(self):
        super().__init__()
        self.tables = 0
        self.rows = []
        self.cell = False

    def handle_starttag(self,tag,attrs):
        assert tag not in {'script','link','img','iframe','object','embed','form','base','part'},tag
        for attr,value in attrs:
            assert not attr.startswith('on') and attr not in {'src','href','srcdoc'},attr
            assert not (attr=='http-equiv' and value.lower()=='refresh')
        if tag=='table':
            self.tables += 1
        elif tag=='tr':
            self.rows.append([])
        elif tag in ('th','td'):
            self.cell = True
            self.rows[-1].append('')

    def handle_data(self,data):
        if self.cell:
            self.rows[-1][-1] += data

    def handle_endtag(self,tag):
        if tag in ('th','td'):
            self.cell = False

def download(page,selector,suffix):
    link = page.locator('#sheet '+selector)
    expect(link).to_be_visible()
    with page.expect_download() as event:
        link.tap()
    item = event.value
    assert item.suggested_filename.endswith(suffix)
    assert item.failure() is None
    return item.path().read_bytes().decode('utf-8')

def verify(page,tool):
    q = page.locator
    expect(q('#sheet table')).to_be_visible()
    expect(q('#sheet img, #sheet script, #sheet part, #sheet [onerror]')).to_have_count(0)
    args = json.loads(q('#source').input_value())['steps'][0]['args']
    rows = expected(tool,args)
    actual = q('#sheet table tr').evaluate_all('rs=>rs.map(r=>Array.from(r.cells,c=>c.textContent))')
    assert actual==rows,(tool,actual[:3],rows[:3])
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(tool,width)
    page.set_viewport_size({'width':375,'height':812})
    address = page.url
    text = download(page,'#sheetCsv','.csv')
    saved = list(csv.reader(io.StringIO(text,newline=''),strict=True))
    safe = [[("'" + s if s in FORMULAS else s) for s in row] for row in rows]
    assert saved==safe,(tool,saved[:3],safe[:3])
    document = download(page,'#sheetPrint','.html')
    receipt = json.loads(q('#record').text_content().split('\n\n',1)[0])[-1]
    assert receipt['id']==tool and tool+' · SHA-256 '+receipt['outputHash'] in document
    assert "default-src 'none'" in document
    assert '@import' not in document.lower() and 'url(' not in document.lower()
    sheet = PrintSheet()
    sheet.feed(document)
    sheet.close()
    assert sheet.tables==1 and sheet.rows==rows,(tool,sheet.rows[:3],rows[:3])
    assert page.url==address
    return len(rows)-1

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-background-networking'])
    context = browser.new_context(is_mobile=True,has_touch=True,offline=True,viewport={'width':375,'height':812})
    url = 'http://localhost/workbench.html'
    context.route(url,lambda route:route.fulfill(path=ROOT/'Pocket-Maker.html',content_type='text/html;charset=UTF-8'))
    errors,counts = [],{}
    for tool in COLUMNS:
        p = context.new_page()
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(6500)
        p.goto(url+'#'+tool)
        q = p.locator
        expect(q('html')).to_have_attribute('data-tool',tool)
        counts[tool] = verify(p,tool)
        if tool=='shop.bars':
            pieces = [{'name':name,'length':500.125+i,'quantity':1} for i,name in enumerate(NAMES)]
            q('textarea[name=pieces]').fill(json.dumps(pieces))
            expect(q('#sheetCsv')).to_be_hidden()
            q('#run').tap()
            expect(q('#sheet table')).to_contain_text(NAMES[0])
            counts['untrusted'] = verify(p,tool)
            assert counts['untrusted']==len(NAMES)
            q('#undo').tap()
            expect(q('#sheet table')).to_contain_text('Rails')
            assert verify(p,tool)==counts[tool]
        p.close()
    browser.close()
    assert not errors,errors
    print(json.dumps(dict(rows=counts,downloads=2*(len(counts)+1),widths=3,formulaEscapes=len(FORMULAS),
                          receiptMatches=True,inertMarkup=True,undoRestored=True,offlineChromium=True,physicalIos=False)))
