"""Known-answer tests for Markdown, manuscripts and independent file consumers."""
import base64
from hashlib import sha256
import importlib.util
import io
import os
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET
import zipfile

import lab_manuscript as m
from lab_core import TOOLS, Refused, canonical
from lab_files_time import srt_read
from lab_readers import docx_read


def raw(artifact):
    data = base64.b64decode(artifact["file"]["base64"],validate=True)
    assert len(data) == artifact["bytes"]
    assert sha256(data).hexdigest() == artifact["sha256"]
    return data


class Manuscripts(unittest.TestCase):
    def test_contracts_and_examples(self):
        names = [k for k in TOOLS if k.startswith("manuscript.")]
        self.assertEqual(len(names),10)
        for name in names:
            with self.subTest(route=name):
                op = TOOLS[name]
                args = op.validate(op.example)
                result = op.execute(args,None)
                self.assertEqual(canonical(result),canonical(op.execute(op.validate(op.example),None)))
                for key,value in op.expected.items():
                    if key == "file":
                        self.assertEqual(result["file"]["name"],value["name"])
                        raw(result)
                    else:
                        self.assertEqual(result[key],value)
                with self.assertRaises(Refused):
                    op.validate(dict(op.example, unexpected=True))

    def test_parse_code_and_quotes(self):
        data=m.read("\ufeff# Notes\r\nFirst line\r\nand second.\r\n> words\r\n```sh\r\n# literal\r\n  ls\r\n```")
        self.assertEqual(data["sections"],[{"title":"Notes","level":1,"blocks":[
            ["p","First line and second."],["quote","words"],["code","# literal\n  ls"]]}])
        self.assertEqual(m.read("A page of prose.")["title"],"Untitled")
        self.assertEqual(m.review(data["sections"])["body_words"],5)

    def test_bounds(self):
        for text in (""," \n", "```py\nhello", "# bad\x00title", "# "+"a"*161, "# A\n"*65,
                     "- b\n"*361, "x"*32768, "\uffff"):
            with self.assertRaises(Refused):
                m.read(text)
        for payload in ({}, {"title":"A","level":False,"blocks":[]},
                        {"title":"A","level":1,"blocks":[["script","a"]]},
                        {"title":"A","level":1,"blocks":[["p","\x00"]]}):
            with self.assertRaises(Refused):
                m.reader([payload])
        with self.assertRaises(Refused):
            m.epub(m._SECTIONS,language="en><")
        with self.assertRaises(Refused):
            m.srt(m._SECTIONS,words_per_minute=0)

    def test_review_findings(self):
        sections=m.read("# Draft\nTODO check the the notes\n### June\n### june\n```\nTODO\n```")["sections"]
        review=m.review(sections)
        self.assertEqual([r["issue"] for r in review["findings"]],
                         ["draft marker","repeated word","skipped heading level","empty section","duplicate heading"])
        self.assertEqual(review["words_per_section"],[5,0,0])
        self.assertEqual(m.brief(sections)["chapters"][0]["quote"],"TODO check the the notes")

    def test_editorial_tools(self):
        result=m.index(m._SECTIONS,["JOURNAL","sky","absent"])
        self.assertEqual(result["missing"],["absent"])
        self.assertEqual(result["entries"][0],dict(term="journal",hits=2,sections=[1,3]))
        self.assertEqual(m.index(m._SECTIONS)["entries"][0]["term"],"journal")
        before=m.read("# A\none two\n# B\nthree\n# C\nfour")["sections"]
        after=m.read("# B\nthree\n# A\none\n# D\nfive six")["sections"]
        diff=m.compare(before,after)
        self.assertEqual([diff[k] for k in ["shifted","edited","added","removed","word_delta"]],[2,1,1,1,0])
        with self.assertRaises(Refused):
            m.compare(before,before+before)
        data=m.read("# A\n"+"one "*30+"\n# B\n"+"yes "*18+"\n# C\n"+"no "*55)["sections"]
        r=m.schedule(data,1,50)
        self.assertEqual(r["oversize_sections"],[3])
        self.assertEqual(r["session_count"],2)
        self.assertEqual(r["sessions"][0]["seconds"],58)
        self.assertEqual(r["total_seconds"],124)

    def test_docx_roundtrip(self):
        document=m.docx(m._SECTIONS)
        text=docx_read(document["file"]["base64"])
        self.assertEqual(text["headings"],[s["title"] for s in m._SECTIONS])
        self.assertIn("Keep a night journal",text["text"])
        self.assertEqual(text["paragraph_count"],9)
        with zipfile.ZipFile(io.BytesIO(raw(document))) as z:
            self.assertIsNone(z.testzip())
            for name in z.namelist():
                ET.fromstring(z.read(name))
            self.assertIn(b'w:styleId="Heading2"',z.read("word/styles.xml"))
            self.assertIn(b'<w:i/>',z.read("word/document.xml"))

    @unittest.skipUnless(importlib.util.find_spec("docx"), "Optional python-docx reader")
    def test_independent_docx(self):
        from docx import Document
        doc=Document(io.BytesIO(raw(m.docx(m._SECTIONS))))
        self.assertEqual(doc.paragraphs[2].style.name,"Heading 2")
        self.assertTrue(doc.paragraphs[1].runs[1].bold)
        self.assertEqual(doc.paragraphs[-1].style.name,"Code")

    def test_epub_navigation_and_order(self):
        sections=m.read("# Moon & sea\nAn *evening*.\n## Harbor\n- <image>\n- **waves**")["sections"]
        with zipfile.ZipFile(io.BytesIO(raw(m.epub(sections)))) as z:
            self.assertEqual(z.infolist()[0].filename,"mimetype")
            self.assertEqual(z.infolist()[0].compress_type,zipfile.ZIP_STORED)
            self.assertEqual(z.read("mimetype"),b"application/epub+zip")
            for f in z.namelist():
                if f.endswith((".xml",".xhtml",".opf")):
                    ET.fromstring(z.read(f))
            opf=ET.fromstring(z.read("book.opf"))
            refs={x.get("id"):x.get("href") for x in opf.findall(".//{*}item")}
            nav=ET.fromstring(z.read("nav.xhtml"))
            paths=[x.get("href") for x in nav.findall(".//{*}a")]
            self.assertEqual(paths,[refs[x.get("idref")] for x in opf.findall(".//{*}itemref")])
            self.assertEqual(len(paths),2)
            self.assertIn(b'<em>evening</em>',z.read(paths[0]))
            self.assertIn(b'<li>&lt;image&gt;</li>',z.read(paths[1]))
            self.assertIn(b'<strong>waves</strong>',z.read(paths[1]))

    def test_narration_times(self):
        result=m.srt(m._SECTIONS)
        cues=srt_read(raw(result).decode())["cues"]
        self.assertEqual(cues[0][0],0)
        self.assertEqual(cues[-1][1],result["duration_ms"])
        self.assertTrue(all(x[1]<y[0] for x,y in zip(cues,cues[1:])))
        self.assertTrue(all(len(c[2].splitlines())<=2 for c in cues))
        self.assertNotIn("Date | Time | Sky",str(cues))

    @unittest.skipUnless(importlib.util.find_spec("playwright") and
                         Path(os.environ.get("CHROMIUM_PATH","/usr/bin/chromium")).is_file(),
                         "Optional Chromium interaction check")
    def test_offline_reader(self):
        from playwright.sync_api import sync_playwright
        sections=m.read(m._EXAMPLE+"\n## Coda\n</script><img src=x>\n")["sections"]
        html=raw(m.reader(sections)).decode()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"))
            try:
                p=browser.new_page(viewport={"width":320,"height":620},is_mobile=True,has_touch=True)
                p.set_default_timeout(4500)
                errors,requests=[],[]
                p.on("pageerror",lambda e:errors.append(str(e)))
                p.on("request",lambda r:requests.append(r.url))
                p.context.set_offline(True)
                p.set_content(html)
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                self.assertEqual(p.locator("img").count(),0)
                p.locator("#query").fill("HORIZON")
                self.assertEqual(p.locator("section:visible").count(),1)
                p.locator("#query").fill("")
                self.assertEqual(p.locator("section:visible").count(),4)
                p.locator("#theme").click()
                p.locator("#size").click()
                self.assertEqual(p.locator("#theme").inner_text(),"Light")
                self.assertEqual(p.locator("#size").get_attribute("aria-pressed"),"true")
                p.locator("summary").click()
                p.locator("nav a").nth(1).click()
                self.assertEqual(p.evaluate("location.hash"),"#chapter-2")
                self.assertFalse(errors)
                self.assertFalse(requests)
            finally:
                browser.close()

