"""Offline package reads, round trips, cached values and resource limits."""
import base64
import io
import re
import unittest
import zipfile

from lab_core import TOOLS, Refused, canonical
from pocket_executor import Executor


def _offline(*args):
    raise AssertionError("Unexpected network access")


def _read(ext, data, **options):
    op = TOOLS["doc."+ext+"_read"]
    return op.execute(op.validate(dict(data=data, **options)), _offline)


def _write(ext, **args):
    op = TOOLS["doc."+ext+"_create"]
    return op.execute(op.validate(args or op.example), _offline)["file"]["base64"]


def _parts(data):
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(data))) as z:
        return {k: z.read(k).decode() for k in z.namelist()}


def _encode(parts):
    from lab_files import _pack
    return base64.b64encode(_pack(parts)).decode()


def _subset(test, result, want):
    if type(want) is dict:
        for k, v in want.items():
            _subset(test, result[k], v)
    elif type(want) is list:
        test.assertEqual(len(result), len(want))
        for r, w in zip(result, want):
            _subset(test, r, w)
    else:
        test.assertIs(type(result), type(want))
        test.assertEqual(result, want)


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor(http=_offline)

    def test_registered_examples(self):
        for ext in ("xlsx", "docx", "pptx", "ods", "odt"):
            name = "doc."+ext+"_read"
            with self.subTest(name=name):
                op = TOOLS[name]
                self.assertEqual(self.executor.routes[name].kind, "local_compute")
                self.assertEqual(op.schema["required"], ["data"])
                self.assertLess(len(canonical(op.example)), 32768)
                result = _read(ext, **op.example)
                _subset(self, result, op.expected)
                self.assertEqual(result, _read(ext, **op.example))
                with self.assertRaises(Refused):
                    op.validate(dict(op.example, path="input"))
                for invalid in ("", "!", "file:///input", "data:application/zip;base64,"+op.example["data"],
                                op.example["data"]+"\n", op.example["data"][:-4], "A"*32768):
                    with self.assertRaises(Refused):
                        _read(ext, invalid)

    def test_typed_round_trip_and_literal_calculation(self):
        from lab_sheet import calculate
        headers = ["=truth", "'X", "Qty", "Empty", "Number", "Notes"]
        rows = [["=2+3", "'=4+5", True, None, -0.125, " λ\tM & M\n👋  "],
                ["", "literal _x000A_", False, None, 0, "  one   two "]]
        for ext in ("xlsx", "ods"):
            data = _write(ext, headers=headers, rows=rows)
            result = _read(ext, data)
            _subset(self, result, dict(headers=headers, rows=rows, formula_count=0, row_count=2))
            _subset(self, result["cells"], {"A1": "'=truth", "B1": "''X", "A2": "'=2+3", "B2": "''=4+5"})
            values = calculate(result["cells"])
            self.assertEqual(values["calculated"], [])
            _subset(self, values["values"], {"A2": "=2+3", "B2": "'=4+5", "F2": rows[0][-1]})
            _subset(self, _read(ext, data, header=False), {"headers": [], "rows": [headers]+rows})
            with self.assertRaises(Refused):
                _read(ext, data, sheet="Missing")

    def test_excel_order_rich_strings_sparse_rows_and_stale_cache(self):
        from lab_sheet import calculate
        from lab_readers import _OFFICE, _X
        parts = _parts(_write("xlsx"))
        parts["xl/workbook.xml"] = parts["xl/workbook.xml"].replace(
            "</sheets>", '<sheet name="East" sheetId="2" r:id="s2"/></sheets>')
        rels = "xl/_rels/workbook.xml.rels"
        parts[rels] = parts[rels].replace("</Relationships>",
            f'<Relationship Id="s2" Type="{_OFFICE}/worksheet" Target="/xl/worksheets/two.xml"/>'
            f'<Relationship Id="st" Type="{_OFFICE}/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
        ns = _X[1:-1]
        parts["xl/sharedStrings.xml"] = (
            f'<sst xmlns="{ns}"><si><r><t>Rich </t></r><r><t>text</t></r><rPh><t>Skip</t></rPh></si></sst>')
        parts["xl/worksheets/two.xml"] = (
            f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c t="s"><v>0</v></c>'
            '<c r="C1" t="b"><v>0</v></c></row><row r="3"><c r="A3"><v>8</v></c>'
            '<c r="B3"><f>A3+2</f><v>12</v></c><c r="C3"><f>2*B3</f></c>'
            '</row></sheetData></worksheet>')
        data = _encode(parts)
        self.assertEqual(_read("xlsx", data)["sheet"], "Data")
        result = _read("xlsx", data, sheet="East")
        _subset(self, result, dict(sheets=["Data", "East"], headers=["Rich text", None, False],
                                  rows=[[None, None, None], [8, 12, None]], formula_count=2, uncached_count=1,
                                  cells={"B3": 12, "C3": None}))
        forwarded = _read("xlsx", data, sheet="East", formulas=True)
        self.assertEqual(forwarded["rows"], result["rows"])
        _subset(self, forwarded["cells"], {"B3": "=A3+2", "C3": "=2*B3"})
        self.assertEqual(calculate(forwarded["cells"])["values"]["C3"], 20)

    def test_ods_groups_repeats_and_cache(self):
        parts = _parts(_write("ods"))
        table = ('<table:table table:name="Two"><table:table-row-group>'
                 '<table:table-row table:number-rows-repeated="2">'
                 '<table:table-cell table:number-columns-repeated="2" office:value-type="float" '
                 'office:value="9" table:formula="of:=3*2"/><table:covered-table-cell/>'
                 '<table:table-cell office:value-type="date" office:date-value="2025-12-31"/>'
                 '</table:table-row></table:table-row-group></table:table>')
        parts["content.xml"] = parts["content.xml"].replace("</office:spreadsheet>", table+"</office:spreadsheet>")
        data = _encode(parts)
        result = _read("ods", data, sheet="Two", header=False)
        _subset(self, result, {"rows": [[9, 9, None, "2025-12-31"]]*2, "formula_count": 4, "cells": {"A1": 9}})
        with self.assertRaises(Refused):
            _read("ods", data, formulas=True)

    def test_document_paragraphs_and_headings(self):
        body = " Two  words.\nThen\tmore & <λ>. "
        data = _write("docx", title="Title", author="By Jo", paragraphs=[body])
        self.assertEqual(_read("docx", data)["paragraphs"], ["Title", "By Jo", body])
        parts = _parts(data)
        parts["word/document.xml"] = parts["word/document.xml"].replace(
            "<w:pPr>", '<w:pPr><w:pStyle w:val="Heading1"/>', 1)
        self.assertEqual(_read("docx", _encode(parts))["headings"], ["Title"])
        data = _write("odt", sections={"Title": body})
        _subset(self, _read("odt", data), dict(headings=["Title"], text="Title\n"+body,
                                               paragraphs=["Title", *body.splitlines()]))

    def test_presentation_order_tables_notes_and_chart_package(self):
        result = _read("pptx", _write("pptx"))
        self.assertEqual(result["slide_count"], 4)
        self.assertEqual(result["slides"][2]["notes"], "The final difference was 14 percentage points.")
        self.assertNotIn("14 percentage points", result["text"])
        parts = _parts(_write("pptx", title="Cover", slides=[
            dict(title="Table", layout="table", headers=["Town", "ID"], rows=[["小", "001"]], notes="A\nB")]))
        path = "ppt/presentation.xml"
        ids = re.findall(r"<p:sldId [^>]+/>", parts[path])
        parts[path] = parts[path].replace("".join(ids), "".join(reversed(ids)))
        slides = _read("pptx", _encode(parts))["slides"]
        self.assertEqual([s["title"] for s in slides], ["Table", "Cover"])
        self.assertEqual(slides[0]["notes"], "A\nB")
        self.assertEqual(slides[0]["paragraphs"][-4:], ["Town", "ID", "小", "001"])

    def test_archive_and_xml_refusals(self):
        parts = _parts(_write("docx"))
        for key, value in [
            ("../outside.xml", "<t/>"), ("word/vbaProject.bin", "x"), ("word/activeX/one.xml", "<x/>"),
            ("word/DOCUMENT.xml", "<doc/>"), ("word/other.xml", '<!DOCTYPE x><x/>'),
            ("word/other.xml", '<?instruction x?><x/>'), ("word/other.xml", "<x>"*57+"</x>"*57),
            ("word/other.xml", '<x xmlns="http://www.w3.org/2001/XInclude"/>'),
            ("word/other.xml", '<x>'+"a"*270000+'</x>'), ("word/other.xml", "<x>λ</x>".encode("utf16")),
            ("word/other.xml", "<x>"+"a"*20000+"</x>"),
            ("_rels/.rels", parts["_rels/.rels"].replace("Target=", 'TargetMode="External" Target=')),
            ("_rels/.rels", parts["_rels/.rels"].replace("word/document.xml", "https://example.org")),
            ("[Content_Types].xml", parts["[Content_Types].xml"].replace("document.main", "macroEnabled.main")),
        ]:
            with self.subTest(key=key, value=value[:25]), self.assertRaises(Refused):
                _read("docx", _encode({**parts, key: value}))
        for ext in ("odt", "ods", "xlsx", "pptx"):
            with self.assertRaises(Refused):
                _read(ext, _encode(parts))

    def test_odf_refusals(self):
        parts = _parts(_write("odt"))
        for fragment in ('<office:scripts><office:script/></office:scripts>',
                         '<text:p><text:s text:c="100000000"/></text:p>',
                         '<text:a xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="file:///secret"/>'):
            body = parts["content.xml"].replace("</office:text>", fragment+"</office:text>")
            with self.assertRaises(Refused):
                _read("odt", _encode({**parts, "content.xml": body}))
        parts = _parts(_write("ods"))
        for tag in ("number-rows-repeated", "number-columns-repeated"):
            element = "<table:table-row" if "rows" in tag else "<table:table-cell"
            body = parts["content.xml"].replace(element, element+f' table:{tag}="1000000"', 1)
            with self.assertRaises(Refused):
                _read("ods", _encode({**parts, "content.xml": body}))

    def test_bad_coordinates_and_values(self):
        parts = _parts(_write("xlsx"))
        path = "xl/worksheets/sheet1.xml"
        for src, dest in [('r="B1"', 'r="A1"'), ('r="B1"', 'r="B2"'), ('r="A1"', 'r="XFD1"'),
                          ("<v>14</v>", "<v>NaN</v>"), ("<v>14</v>", "<v>1e99</v>"),
                          ('t="n"', 't="s"'), ('t="n"', 't="b"')]:
            body = parts[path].replace(src, dest, 1)
            with self.subTest(dest=dest), self.assertRaises(Refused):
                _read("xlsx", _encode({**parts, path: body}))


if __name__ == "__main__":
    unittest.main()
