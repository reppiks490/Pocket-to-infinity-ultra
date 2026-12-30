import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit.search import search


def item(route,text,available=True,**inputs):
    return dict(route=route,description=text,inputs=inputs,outputs={"result":"object"},
                engine="test",available=available)


class Discovery(unittest.TestCase):
    def setUp(self):
        self.entries=[
            item("doc.xlsx_read","Read a spreadsheet with Excel",sheetName="string"),
            item("pocket_native_workbook","Generate an editable XLSX",rows="array"),
            item("report.format","Make report",False,headerColor="string"),
            item("table.parse","Parse a delimited CSV",delimiter="string"),
            item("doc.gen","Create CSV",rows="array"),
        ]

    def test_exact_id_including_unavailable(self):
        match=search(self.entries,"REPORT.FORMAT")[0]
        self.assertEqual(match['route'],'report.format')
        self.assertFalse(match['available'])
        self.assertIn('unavailable',match['explanation'])

    def test_invalid_queries(self):
        for q in ["", " ",None,[],{},False,"x"*513,"\ud800"]:
            with self.assertRaises(ValueError):
                search(self.entries,q)

    def test_invalid_limits(self):
        for n in [True,0,-1,31,2.,None]:
            with self.assertRaises(ValueError):
                search(self.entries,'xlsx',n)
        self.assertEqual(len(search(self.entries,'xlsx',1)),1)
        with self.assertRaises(ValueError):
            search(self.entries*1001,'xlsx')

    def test_typo_and_contract(self):
        hit=search(self.entries,'delimtier')[0]
        self.assertEqual(hit['inputs'],{'delimiter':'string'})
        self.assertEqual(hit['outputs'],{'result':'object'})
        self.assertIn("delimiter",hit['explanation'])

    def test_actions(self):
        self.assertEqual(search(self.entries,'create an xlsx')[0]['route'],'pocket_native_workbook')
        self.assertEqual(search(self.entries,'read xlsx')[0]['route'],'doc.xlsx_read')
        self.assertEqual(search(self.entries,'parse my csv')[0]['route'],'table.parse')

    def test_compact_hints_do_not_mutate_descriptors(self):
        before=json.dumps(self.entries)
        r=search(self.entries,'headerColor')[0]
        self.assertEqual(r['route'],'report.format')
        r['inputs']['headerColor']='integer'
        self.assertEqual(before,json.dumps(self.entries))

    def test_abstain(self):
        for q in ['please help', 'file', 'read', 'write', '///', 'xyzzy', 'buy xlsx']:
            self.assertEqual(search(self.entries,q),[])
        self.assertEqual(search([],'read xlsx'),[])

    def test_ties_are_stable(self):
        rows=[item('z','kitchen'),item('a','kitchen')]
        self.assertEqual(search(rows,'kitchen'),search(rows[::-1],'kitchen'))
        self.assertEqual(search(rows,'kitchen')[0]['route'],'a')

    def test_collision_not_autocorrected(self):
        self.assertEqual(search([item('a','cartel'),item('b','carter')],'cartez'),[])

    def test_normalization(self):
        self.assertEqual(search(self.entries,'ＣＳＶ'),search(self.entries,'CSV'))


def atlas_smoke():
    """Explicit developer check only. Never auto-launch a browser on discovery."""
    import shutil
    from playwright.sync_api import sync_playwright
    from orbit.catalog import Catalog
    from orbit.flow import compile_flow
    cat=Catalog()
    from orbit.pilot import atlas
    page_text=atlas(cat)
    browser_path=shutil.which('chromium')
    if not browser_path:
        raise RuntimeError('optional Atlas test requires local Chromium')
    with sync_playwright() as api:
        browser=api.chromium.launch(executable_path=browser_path,headless=True,
                                    args=['--disable-background-networking'],timeout=10000)
        try:
            for width in (390,1280):
                page=browser.new_page(viewport={'width':width,'height':880},offline=True)
                page.set_default_timeout(5000)
                page.set_content(page_text)
                check=unittest.TestCase()
                check.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                for route in ['evidence.search','evidence.pack']:
                    page.locator('#query').fill(route)
                    card=page.locator('#list article').first
                    check.assertEqual(card.locator('h3').inner_text(),route)
                    card.locator('button').click()
                    if width<851:
                        page.locator('#compose').click()
                    step=page.locator('#steps article').last
                    step.get_by_text('Fill with example',exact=True).click()
                    if width<851 and route=='evidence.search':
                        page.locator('#browse').click()
                check.assertTrue(page.locator('#save').is_disabled())
                step.get_by_text('Connect an earlier output',exact=True).click()
                step.locator('select').first.select_option('hits')
                step.get_by_text('Connect field',exact=True).click()
                check.assertTrue(page.locator('#save').is_enabled())
                check.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                workflow=json.loads(page.locator('#json').text_content())
                check.assertEqual(workflow['steps'][1]['args']['hits'],{'$from':'s1','path':['hits']})
                check.assertEqual(compile_flow(cat,workflow)['status'],'PLANNED')
                editor=step.locator('textarea')
                saved=editor.input_value()
                editor.fill('{"hits":[],"hits":[],"budget":100}')
                check.assertTrue(page.locator('#save').is_disabled())
                editor.fill(saved)
                check.assertTrue(page.locator('#save').is_enabled())
                page.locator('#steps article').first.get_by_text('Remove',exact=True).click()
                check.assertTrue(page.locator('#save').is_disabled())
                print(width,'px, field connected, valid plan, duplicate key and dangling link refused')
                page.close()
        finally:
            browser.close()


if __name__=="__main__":
    if sys.argv[1:]==['--atlas']:
        atlas_smoke()
    else:
        unittest.main()
