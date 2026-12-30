"""Local Office adapter tests. The independent producer checks are optional."""
import base64
import hashlib
import importlib.util
import io
import random
import unittest
import zipfile

from compact_office import compact, MAX_SOURCE
from lab_core import Refused, TOOLS
from lab_files import _pack, docx_create, xlsx_create
from lab_presentation import pptx_create
import lab_readers as readers
from local_office import MAX_PACKAGE


def _bytes(result):
    return base64.b64decode(result["file"]["base64"], validate=True)


def _parts(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def _save(document):
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def _word_styles(count=1):
    """A self-contained style template exercising the ordinary size limits."""
    parts = _parts(_bytes(docx_create("Log book", ["First entry.", "Second entry."])))
    path = "[Content_Types].xml"
    parts[path] = parts[path].replace(b"</Types>", (
        f'<Override PartName="/word/styles.xml" ContentType="{readers._OFFICE_MIME}'
        'wordprocessingml.styles+xml"/></Types>').encode())
    parts["word/_rels/document.xml.rels"] = (
        f'<Relationships xmlns="{readers._REL[1:-1]}">'
        f'<Relationship Id="styles" Type="{readers._OFFICE}/styles" Target="styles.xml"/></Relationships>').encode()
    rng = random.Random(17)
    styles = "".join(f'<w:style w:type="paragraph" w:styleId="s{i}"><w:name w:val="Title {rng.randbytes(6).hex()}"/>'
                     '<w:qFormat/><w:rPr><w:b/></w:rPr></w:style>' for i in range(count))
    parts["word/styles.xml"] = (f'<w:styles xmlns:w="{readers._W[1:-1]}">'+styles+'</w:styles>').encode()
    return parts


class CompactOfficeTests(unittest.TestCase):
    def check(self, kind, original):
        result = compact(kind, original)
        self.assertEqual(set(result), {"data", "source_sha256", "source_bytes", "compact_sha256",
                                       "compact_bytes", "removed_parts", "notices"})
        raw = base64.b64decode(result["data"], validate=True)
        self.assertEqual(base64.b64encode(raw).decode("ascii"), result["data"])
        self.assertEqual(hashlib.sha256(original).hexdigest(), result["source_sha256"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), result["compact_sha256"])
        self.assertEqual(len(original), result["source_bytes"])
        self.assertEqual(len(raw), result["compact_bytes"])
        self.assertLessEqual(len(raw), MAX_PACKAGE)
        self.assertEqual(result["removed_parts"], len(set(_parts(original)) - _parts(raw).keys()))
        self.assertTrue(all(type(s) is str and s for s in result["notices"]))
        self.assertEqual(compact(kind, original), result)
        self.assertEqual(compact(kind, raw)["data"], result["data"])
        return result["data"]

    def test_local_only_style_allowance(self):
        parts = _word_styles(2400)
        raw = _pack(parts)
        self.assertGreater(len(parts["word/styles.xml"]), 256*1024)
        self.assertTrue(MAX_PACKAGE < len(raw) < MAX_SOURCE, len(raw))
        source = base64.b64encode(raw).decode("ascii")
        with self.assertRaises(Refused):
            readers.docx_read(source)
        data = self.check("docx", raw)
        self.assertEqual(readers.docx_read(data)["text"], "Log book\nFirst entry.\nSecond entry.")
        self.assertEqual(_parts(base64.b64decode(data))["word/document.xml"], parts["word/document.xml"])
        self.assertNotIn("word/styles.xml", _parts(base64.b64decode(data)))
        with self.assertRaises(Refused):
            TOOLS["doc.docx_read"].validate({"data": data, "encoded_limit": 65536})

    def test_simple_document_identity_and_original_limits(self):
        original = _bytes(docx_create("Minutes", ["One.", "Two."]))
        self.assertEqual(base64.b64decode(self.check("docx", original)), original)
        for kind, payload in [("odt", original), ("xlsx", original), ("docx", original[:-4]),
                              ("docx", bytearray(original)), ("docx", b""), ("docx", b"x"*(MAX_SOURCE+1))]:
            with self.subTest(kind=kind, length=len(payload)), self.assertRaises(Refused):
                compact(kind, payload)
        # This legitimate body remains too large even after ZIP compression.
        rng = random.Random(782)
        noise = base64.b64encode(rng.randbytes(26000)).decode("ascii")
        document = _bytes(docx_create("Appendix", [noise]))
        self.assertTrue(MAX_PACKAGE < len(document) < MAX_SOURCE)
        with self.assertRaisesRegex(Refused, "23 KiB"):
            compact("docx", document)

    def test_unretained_parts_are_validated(self):
        parts = _word_styles()
        style = "word/styles.xml"
        rels = "word/_rels/document.xml.rels"
        types = "[Content_Types].xml"
        invalid = [
            (style, b'<!DOCTYPE styles>'+parts[style]),
            (style, b'<?ignore this?>'+parts[style]),
            (style, parts[style][:-3]),
            (style, parts[style].replace(b"<w:qFormat/>", b'<w:instrText>field</w:instrText>')),
            (style, parts[style].replace(b"<w:qFormat/>", b'<w:rPr w:macro="example"/>')),
            (style, parts[style].replace(b"<w:qFormat/>", b'<w:settings href="https://example.invalid"/>')),
            (style, parts[style].replace(b"<w:qFormat/>", b"x"*180000)),
            (rels, parts[rels].replace(b"Target=", b'TargetMode="External" Target=')),
            (rels, parts[rels].replace(b'Target="styles.xml"', b'Target="https://example.invalid"')),
            (rels, parts[rels].replace(b'Id="styles"', b'Id="styles" xml:base="https://example.invalid"')),
            (rels, parts[rels].replace(b'/styles"', b'/attachedTemplate"')),
            (rels, parts[rels].replace(b'Target="styles.xml"', b'Target="missing.xml"')),
            (types, parts[types].replace(b'wordprocessingml.styles+xml', b'application/xml')),
            (types, parts[types].replace(b'wordprocessingml.styles+xml', b'vbaProject')),
            ("word/orphan.xml", b"<x/>"),
            ("word/extra.bin", b"attachment"),
        ]
        for i, (name, value) in enumerate(invalid):
            with self.subTest(index=i, name=name), self.assertRaises(Refused):
                compact("docx", _pack({**parts, name: value}))

    def test_local_task_accepts_and_pins_large_template(self):
        from local_delivery import run_local_task
        source = _pack(_word_styles(2400))
        encoded = base64.b64encode(source).decode("ascii")
        e = __import__("pocket_executor").Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError("Network")))
        request = {"goal":"Make a PDF", "format":"docx", "text":encoded}
        plan = run_local_task(e,{**request,"mode":"plan"})
        self.assertEqual(plan["status"],"TASK_PLANNED",plan.get("next_action"))
        self.assertFalse(plan["attempted"])
        self.assertEqual(plan["import_receipt"]["source_sha256"],hashlib.sha256(source).hexdigest())
        self.assertLessEqual(plan["import_receipt"]["compact_bytes"],MAX_PACKAGE)
        denied = run_local_task(e,{**request,"mode":"execute","review":"e"*64})
        self.assertNotEqual(denied["status"],"TASK_EXECUTED")
        self.assertFalse(denied["attempted"])
        result = run_local_task(e,{**request,"mode":"execute","review":plan["review_sha256"]})
        self.assertEqual(result["status"],"TASK_EXECUTED",result.get("next_action"))
        pdf = base64.b64decode(result["artifact"]["file"]["file"]["base64"],validate=True)
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(result["import_receipt"]["source_sha256"],plan["import_receipt"]["source_sha256"])
        self.assertTrue(all(r["hash_verified"] for r in result["receipts"]))

    def test_presentation_content_and_order(self):
        raw = _bytes(pptx_create("Start", [dict(title="Table", layout="table", headers=["Day", "Room"],
                                                rows=[["Mon", "007"]], notes="Line one\nLine two.")]))
        data = self.check("pptx", raw)
        self.assertEqual(readers.pptx_read(data), readers.pptx_read(base64.b64encode(raw).decode("ascii")))
        parts = _parts(raw)
        parts["ppt/_rels/presentation.xml.rels"] = parts["ppt/_rels/presentation.xml.rels"].replace(
            b'Target="slideMasters/', b'TargetMode="External" Target="slideMasters/')
        with self.assertRaises(Refused):
            compact("pptx", _pack(parts))

    def test_external_workbook_reference_blocked(self):
        raw = _bytes(xlsx_create(["Name", "Value"], [["Tea", 9]]))
        self.check("xlsx", raw)
        parts = _parts(raw)
        sheet = "xl/worksheets/sheet1.xml"
        for formula in ("[other.xlsx]Sheet1!A1", 'HYPERLINK("https://example.invalid","site")'):
            with self.subTest(formula=formula), self.assertRaises(Refused):
                compact("xlsx", _pack({**parts, sheet: parts[sheet].replace(
                    b"<v>9</v>", ("<f>"+formula+"</f><v>9</v>").encode())}))

    def test_capsule_dependency_isolation(self):
        from lab_capsules import export_tool
        for kind in ("docx", "xlsx", "pptx"):
            parts = _parts(_bytes(export_tool("doc."+kind+"_read")))
            self.assertNotIn("compact_office.py", parts)
            self.assertNotIn("local_office.py", parts)
            self.assertNotIn(b"compact_office", parts["lab_readers.py"])

    @unittest.skipUnless(importlib.util.find_spec("docx"), "Optional installed python-docx")
    def test_independent_docx(self):
        from docx import Document
        doc = Document()
        doc.add_heading("Résumé", level=2)
        doc.add_paragraph("First\titem\nSecond.")
        row = doc.add_table(rows=1, cols=2).rows[0]
        row.cells[0].text = "Tea"
        row.cells[1].text = "茶"
        raw = _save(doc)
        self.assertGreater(len(raw), MAX_PACKAGE)
        result = readers.docx_read(self.check("docx", raw))
        self.assertEqual(result["headings"], ["Résumé"])
        self.assertEqual(result["paragraphs"], ["Résumé", "First\titem\nSecond.", "Tea", "茶"])

    @unittest.skipUnless(importlib.util.find_spec("pptx"), "Optional installed python-pptx")
    def test_independent_pptx(self):
        from pptx import Presentation
        deck = Presentation()
        for title in ("Arrival", "Departure"):
            slide = deck.slides.add_slide(deck.slide_layouts[1])
            slide.shapes.title.text = title
            slide.placeholders[1].text = "Body for " + title
            slide.notes_slide.notes_text_frame.text = "Notes for " + title
        raw = _save(deck)
        self.assertGreater(len(raw), MAX_PACKAGE)
        result = readers.pptx_read(self.check("pptx", raw))
        self.assertEqual([s["title"] for s in result["slides"]], ["Arrival", "Departure"])
        for slide in result["slides"]:
            self.assertIn("Body for "+slide["title"], slide["text"])
            self.assertEqual(slide["notes"], "Notes for "+slide["title"])
        parts = _parts(raw)
        for name in ("ppt/printerSettings/printerSettings1.bin", "docProps/thumbnail.jpeg"):
            if name in parts:
                with self.subTest(part=name), self.assertRaises(Refused):
                    compact("pptx", _pack({**parts, name: parts[name][:-1]+b"!"}))

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "Optional installed openpyxl")
    def test_independent_xlsx(self):
        from openpyxl import Workbook
        workbook = Workbook()
        workbook.active.title = "North"
        workbook.active.append(["Code", "Value"])
        workbook.active.append(["0007", 42.5])
        tab = workbook.create_sheet("South")
        tab.append(["Open", "Double"])
        tab.append([True, "=2*3"])
        tab.sheet_state = "hidden"
        raw = _save(workbook)
        data = self.check("xlsx", raw)
        self.assertEqual(readers.xlsx_read(data)["rows"], [["0007", 42.5]])
        result = readers.xlsx_read(data, sheet="South", formulas=True)
        self.assertEqual(result["sheets"], ["North", "South"])
        self.assertEqual(result["cells"]["B2"], "=2*3")
        self.assertEqual(result["uncached_count"], 1)
        self.assertEqual(result["rows"], [[True, None]])
        parts = _parts(raw)
        path = "xl/worksheets/sheet2.xml"
        with self.assertRaises(Refused):
            compact("xlsx", _pack({**parts, path: parts[path].replace(b'r="A2"', b'r="A900"')}))


if __name__ == "__main__":
    unittest.main()
