"""Offline ledger calculations, table fidelity, interactive reporting and refusal behavior."""
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import unittest
import zipfile
from xml.etree import ElementTree

import lab_cashbook as m
from lab_core import Refused, TOOLS, canonical
from lab_files import xlsx_create


def event(day, cents, description="Cafe", category="Food"):
    return dict(date=day, description=description, category=category, cents=cents)


class CashbookTests(unittest.TestCase):
    def test_examples_are_verified_and_isolated(self):
        names = [k for k in TOOLS if k.startswith("cashbook.")]
        self.assertEqual(len(names), 11)
        for key in names:
            with self.subTest(route=key):
                op = TOOLS[key]
                args = op.validate(op.example)
                before = canonical(args)
                res = op.execute(args, None)
                for name,want in op.expected.items():
                    if name == "file":
                        self.assertEqual(want["name"], res[name]["name"])
                    else:
                        self.assertEqual(want, res[name])
                self.assertEqual(canonical(res), canonical(op.execute(args, None)))
                self.assertEqual(before, canonical(args))
                with self.assertRaises(Refused):
                    op.validate(dict(args, extra=True))

    def test_import_amounts_and_dates(self):
        result = m.read('\ufeffAmount,DATE, Description\r\n+0.10,2024-02-29,"A, B"\r\n'
                        '\r\n0.2,2024-03-01,C\r\n-0.30,2024-03-01,D\r\n')
        self.assertEqual(result["count"],3)
        self.assertEqual(result["net_cents"],0)
        self.assertEqual(result["entries"][0],event("2024-02-29",10,"A, B","Other"))
        self.assertEqual([e["cents"] for e in result["entries"]],[10,20,-30])
        for amount in ["", "0.001", "1e5", "NaN", "++6", "USD 12", "10000000.01", "(13.25)", '"1,000"']:
            with self.subTest(amount=amount), self.assertRaises(Refused):
                m.read("description,amount,date\nCafe,"+amount+",2026-01-01")
        for text in ["", "date,amount\n2024-01-01,1", "date,description,amount,DATE\n2024-01-01,A,1,2024-01-01",
                     "date,description,amount\n2026-02-29,A,0", "date,description,amount\n2026-03-08,A",
                     "date,description,amount\n2026-03-08,\"A,1", "date,description,amount\n2026-03-08,A\x00B,1",
                     "date,description,amount\n"+"2026-01-01,A,1\n"*241, "X"*32769,
                     "date,description,amount\n"+("2026-01-01,"+"X"*110+",1\n")*225]:
            with self.assertRaises(Refused):
                m.read(text)

    def test_distinct_records_and_boundaries(self):
        e = event("2026-06-02", 132)
        for bad in [[], [dict(e,cents=1.1)], [dict(e,secret=5)], [dict(e,cents=False)],
                    [dict(e,date="20260602")], [dict(e,description=" ")], [dict(e,category="x"*65)]]:
            with self.assertRaises(Refused):
                m.monthly(bad)
        for func, args in [(m.balances, (True,)), (m.merchants,(0,)), (m.refunds,(-1,)), (m.budget,({},)),
                           (m.budget,({"Food":-1},)), (m.budget,({"Food":2.7},)), (m.report,("A\nB",))]:
            with self.assertRaises(Refused):
                func([e], *args)

    def test_summary_identities(self):
        entries = m.read(m._SOURCE)["entries"]
        monthly = m.monthly(entries)
        self.assertEqual([row["net_cents"] for row in monthly["months"]],[114180,115920,123750])
        by_category = m.categories(entries)
        for field in ("inflow_cents","outflow_cents","net_cents"):
            self.assertEqual(sum(row[field] for row in by_category["categories"]),monthly[field])
        self.assertEqual(m.categories([entries[0]])["categories"][0]["share_bps"],0)
        self.assertIsNone(m.categories([entries[0]])["largest_expense_category"])
        result = m.budget(entries, {"Travel":5000, "Food":2200})
        self.assertEqual(result["uncapped_cents"],8320)
        self.assertEqual(result["budgets"][0]["remaining_cents"],2200)
        self.assertEqual(result["budgets"][1]["remaining_cents"],-660)

    def test_order_and_literal_excel_cells(self):
        entries = [event("2026-04-03",100,"=2+2"),event("2026-04-01",-51),event("2026-04-03",-121)]
        r = m.balances(entries, 25)
        self.assertEqual(r["negative_records"],[2,3])
        self.assertEqual(r["minimum_cents"],-47)
        t = m.table(entries)
        self.assertEqual([row[0] for row in t["rows"]],[2,1,3])
        self.assertEqual([row[-1] for row in t["rows"]],[-51,49,-72])
        file = xlsx_create(t["headers"],t["rows"])
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(file["file"]["base64"]))) as z:
            doc = ElementTree.fromstring(z.read("xl/worksheets/sheet1.xml"))
            self.assertFalse(doc.findall(".//{*}f"))
            self.assertEqual(doc.find(".//{*}c[@r='C3']/{*}is/{*}t").text,"=2+2")
            self.assertEqual(doc.find(".//{*}c[@r='E3']/{*}v").text,"100")

    def test_refunds_are_bounded_fifo(self):
        entries = [event("2025-12-15",-437),event("2026-01-03",-437,"CAFE"),
                   event("2026-01-03",-437),event("2026-01-04",437),event("2026-01-04",437),
                   event("2026-01-04",437),event("2026-01-04",437,"Unrelated")]
        r = m.refunds(entries,max_days=1)
        self.assertEqual([(m["charge"],m["credit"]) for m in r["matches"]],[(2,4),(3,5)])
        self.assertEqual(m.duplicates(entries)["groups"],[[2,3],[4,5,6]])
        self.assertFalse(m.refunds(entries,max_days=0)["matches"])
        self.assertEqual(m.merchants(entries)["merchants"][0]["outflow_cents"],1311)

    def test_charge_cadences(self):
        dates = ["2025-12-31","2026-01-31","2026-01-31","2026-02-28","2026-03-31"]
        entries = [event(day,-120) for day in dates]
        entries += [event(f"2026-03-{day:02d}",-320) for day in (2,9,16)]
        entries += [event(f"2026-03-{day:02d}",-220) for day in (1,15,29)]
        out = m.recurring(entries)
        self.assertEqual({row["cadence"] for row in out["series"]},{"weekly","fortnightly","monthly"})
        self.assertEqual(out["series"][0]["records"],[1,2,4,5])
        self.assertEqual(out["observed_cents"],480+960+660)
        self.assertFalse(m.recurring(entries[:3])["series"])

    def test_report_content_is_inert(self):
        text = "</script><img src=x>"
        r = m.report([event("2026-03-01",-8,text)], title=text)
        html = base64.b64decode(r["file"]["base64"],validate=True)
        self.assertEqual(hashlib.sha256(html).hexdigest(),r["sha256"])
        self.assertIn(base64.b64encode(hashlib.sha256(m._SCRIPT.encode()).digest()),html)
        self.assertNotIn(b"<img",html)
        self.assertNotIn(b"innerHTML",html)
        self.assertEqual(html.count(b"</script>"),2)
        self.assertEqual(json.loads(re.search(rb'id="records">(.*?)</script>',html)[1])[0]["description"], text)

    @unittest.skipUnless(importlib.util.find_spec("playwright") and
                         Path(os.environ.get("CHROMIUM_PATH","/usr/bin/chromium")).is_file(),
                         "Interactive check requires Chromium and Playwright")
    def test_phone_filters_without_network(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"))
            try:
                errors, requests = [], []
                page = browser.new_page(viewport={"width":320,"height":640}, is_mobile=True, has_touch=True)
                page.set_default_timeout(4500)
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("request",lambda r:requests.append(r.url))
                page.context.set_offline(True)
                page.set_content(base64.b64decode(m.report(**m._EXAMPLE)["file"]["base64"]).decode())
                rows = page.locator("#ledger .row")
                net = page.locator("#stats strong").first
                self.assertEqual(rows.count(),10)
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                self.assertEqual(net.inner_text(),"3,538.50")
                page.locator("#months button").nth(1).click()
                self.assertEqual(rows.count(),5)
                page.locator("#categories button").first.click()
                self.assertEqual(rows.count(),3)
                self.assertEqual(net.inner_text(),"−28.30")
                page.locator("#review").select_option("duplicate")
                self.assertEqual(rows.count(),2)
                page.locator("#query").fill("café")
                self.assertEqual(rows.count(),0)
                page.locator("#reset").click()
                self.assertEqual(rows.count(),10)
                page.locator("#review").select_option("pattern")
                self.assertEqual(net.inner_text(),"−37.50")
                self.assertFalse(requests)
                self.assertFalse(errors)
            finally:
                browser.close()
