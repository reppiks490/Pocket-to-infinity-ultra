"""Known answers, regression checks and offline interaction tests for CSV reports."""
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import unittest
from math import sqrt

import lab_insights as m
from lab_core import MAX_ARTIFACT, TOOLS, Refused, canonical


class Insights(unittest.TestCase):
    def test_closed_contracts(self):
        names = [k for k in TOOLS if k.startswith("insights.")]
        self.assertEqual(len(names), 4)
        for name in names:
            with self.subTest(name=name):
                op = TOOLS[name]
                args = op.validate(op.example)
                result = op.execute(args, None)
                for k, v in op.expected.items():
                    if k == "file":
                        self.assertEqual(result[k]["name"], v["name"])
                    else:
                        self.assertEqual(result[k], v)
                self.assertEqual(canonical(result), canonical(op.execute(args, None)))
                with self.assertRaises(Refused):
                    op.validate(dict(args, extra=1))

    def test_header_and_structure_limits(self):
        for text in ["", "A", "a,\nx,2", "A, a\nx,y", "A,Z\n1,2\n3", "A\n\"bad", "A\n\x00",
                     "A\n" + "x\n"*501, "a\n" + "x"*32768,
                     ",".join(map(str, range(25)))+"\n"+",".join(["1"]*25),
                     ",".join(map(str, range(10)))+"\n"+",".join(["1"]*10)+"\n"+("1,"*9+"1\n")*400]:
            with self.subTest(sample=text[:16]), self.assertRaises(Refused):
                m.csv_profile(text)
        for title in ["", "  ", "bad\n", "x"*121]:
            with self.assertRaises(Refused):
                m.csv_report(m._EXAMPLE, title)
        with self.assertRaises(Refused):
            m.csv_associations(m._EXAMPLE, 2)

    def test_structured_profile(self):
        profile = m.csv_profile('\ufeffID,Book,Day,Score,Other,Zone\r\n'
            '2,"New,\nMoon",2024-02-29,1.0,,001\r\n'
            '3,"New,\nMoon",2024-03-01,2e0,,002\r\n'
            '4,Alto,2024-03-02,3,,003\r\n5,A,2024-03-04,4,,004\r\n')
        cols = profile["fields"]
        self.assertEqual([f["kind"] for f in cols],
                         ["identifier", "category", "date", "number", "empty", "identifier"])
        self.assertEqual(cols[1]["frequent"][0], ["New,\nMoon", 2])
        self.assertEqual(cols[2]["first"], "2024-02-29")
        self.assertEqual(cols[2]["last"], "2024-03-04")
        self.assertEqual([cols[3][k] for k in ("mean", "median", "q1", "q3")], [2.5, 2.5, 1.75, 3.25])
        self.assertEqual(profile["missing_cells"], 4)
        self.assertEqual(profile["flagged_rows"], 4)

    def test_exceptions_keep_original_records(self):
        result = m.csv_exceptions("Site,Score,Cost\nWest,1,1\nWest,2,2\nWest,3,2\nWest,4,2\n"
                                  "East,100, n/a \nEast,100, n/a \n ,4,2\nEast,5,1\n")
        self.assertEqual(result["rows"], [["East", "100", " n/a "], ["East", "100", " n/a "], [" ", "4", "2"]])
        self.assertEqual(result["issues"], [dict(source_row=5, outlier=[2], mixed=[3]),
                                             dict(source_row=6, duplicate_of=5, outlier=[2], mixed=[3]),
                                             dict(source_row=7, missing=[1])])
        self.assertEqual(m.csv_exceptions("N\n1\n2\n3\n100")["issues"], [])
        self.assertEqual(m.csv_exceptions("N\n1\n1\n1\n1\n100")["issues"][-1]["outlier"], [1])

    def test_unsafe_numbers_are_preserved_as_text(self):
        for invalid in ("inf", "nan", "1e300", "1e-99", "1.23456789123456789",
                        "1234567899999", "=3+1", "2023-02-29"):
            with self.subTest(s=invalid):
                got = m.csv_profile("Value\n" + invalid)["fields"][0]
                self.assertEqual(got["kind"], "category")
                self.assertEqual(got["frequent"][0][0], invalid)

    def test_pairwise_reranking_with_ties(self):
        # Complete pairs of (A, B) have ranks (1,2.5,2.5,4) and (4,3,1,2).
        source = "A,B,C,Low\n1,4,1,2\n2,3,1,3\n2,1,1,\n4,2,1,\n3,,1,\n,7,1,\n"
        result = m.csv_associations(source, 4)
        self.assertEqual((result["constant"], result["insufficient"], result["pair_count"]), (2, 3, 1))
        self.assertEqual(result["pairs"][0]["n"], 4)
        self.assertAlmostEqual(result["pairs"][0]["rho"], -3/sqrt(4.5*5), places=9)
        self.assertEqual(m.csv_associations(source)["pairs"], [])
        self.assertEqual(m.csv_associations("A,B,C\n1,2,5\n3,4,3\n4,7,1", 3)["pairs"][1]["rho"], -1)

    def test_integrity_and_user_content_boundary(self):
        hostile = '</script><img src=x onerror=alert(1)>&λ'
        text = "Site,Count\n" + hostile + ",12\n"
        result = m.csv_report(text, '</title><img src=x>')
        data = base64.b64decode(result["file"]["base64"], validate=True)
        self.assertEqual(len(data), result["bytes"])
        self.assertLessEqual(len(data), MAX_ARTIFACT)
        self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(result["source_sha256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertNotIn(b"<img", data)
        self.assertNotIn(b"innerHTML", data)
        self.assertEqual(data.count(b"</script>"), 2)
        self.assertIn(base64.b64encode(hashlib.sha256(m._SCRIPT.encode()).digest()), data)
        payload = json.loads(re.search(rb'application/json">(.*?)</script>', data).group(1))
        self.assertEqual(payload["rows"][0], [hostile, "12"])
        large = m.csv_report("Contents\n"+"文"*10000)
        self.assertLessEqual(large["bytes"], MAX_ARTIFACT)

    @unittest.skipUnless(importlib.util.find_spec("playwright") and
                         Path(os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium")).is_file(),
                         "Offline interaction check requires Playwright and Chromium")
    def test_interactive_report_offline(self):
        from playwright.sync_api import sync_playwright
        source = m._EXAMPLE + '"</script><img src=x>",10,50,150\n'
        html = base64.b64decode(m.csv_report(source)["file"]["base64"]).decode()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium"))
            try:
                errors, requests = [], []
                page = browser.new_page(viewport={"width": 320, "height": 640}, is_mobile=True, has_touch=True)
                page.set_default_timeout(5000)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda r: requests.append(r.url))
                page.context.set_offline(True)
                page.set_content(html)
                records = page.locator("tbody tr")
                self.assertEqual(records.count(), 9)
                self.assertEqual(page.locator("img").count(), 0)
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                page.locator(".freq button").first.click()
                self.assertEqual(records.count(), 4)
                page.locator("#measure").select_option(label="Units")
                self.assertEqual(page.locator("#stats small").nth(3).inner_text(), "53")
                page.locator("#review").select_option("any")
                self.assertEqual(records.count(), 2)
                self.assertEqual(page.locator("#stats small").nth(3).inner_text(), "90")
                page.locator("#query").fill("22")
                self.assertEqual(records.count(), 0)
                self.assertIn("No measured values", page.locator("#stats").inner_text())
                page.locator("button[type=reset]").click()
                self.assertEqual(records.count(), 9)
                sort = page.locator("thead button").nth(1)
                sort.click()
                self.assertEqual(records.first.locator("th").inner_text(), "1")
                sort.click()
                self.assertEqual(records.first.locator("th").inner_text(), "9")
                page.locator(".hist button").first.click()
                self.assertEqual(records.count(), 3)
                self.assertFalse(errors)
                self.assertFalse(requests)
            finally:
                browser.close()
