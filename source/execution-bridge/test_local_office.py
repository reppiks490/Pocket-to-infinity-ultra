"""Content conversion tests use actual Office packages, including inert and missing formula values."""
import base64
import csv
import hashlib
import io
import unittest
import zipfile
from pocket_executor import Executor, digest
from local_delivery import run_local_task
from lab_core import TOOLS
from lab_files import xlsx_create
from lab_readers import odt_read, docx_read, ods_read, xlsx_read


class Office(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError("Unexpected network")))

    def ask(self,fmt,goal,payload=None,**kw):
        source=TOOLS["doc."+fmt+"_read"].example["data"] if payload is None else payload
        r=run_local_task(self.engine,dict(goal=goal,format=fmt,text=source,mode=kw.pop("mode","execute"),**kw))
        return r

    def proof(self,r):
        self.assertEqual("TASK_EXECUTED",r["status"],r.get("next_action"))
        self.assertTrue(all(step["hash_verified"] for step in r["receipts"]))
        f=r["artifact"]["file"]
        raw=base64.b64decode(f["file"]["base64"],validate=True)
        self.assertEqual(len(raw),f["bytes"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),f["sha256"])
        return raw

    def test_read_all(self):
        for fmt in ("xlsx","ods","odt","docx","pptx"):
            with self.subTest(fmt=fmt):
                plan=self.ask(fmt,"Read this file",mode="plan")
                self.assertFalse(plan["attempted"])
                self.assertEqual("TASK_PLANNED",plan["status"])
                self.assertNotIn(TOOLS["doc."+fmt+"_read"].example["data"],str(plan))
                result=self.ask(fmt,"Read this file",review=plan["workflow_sha256"])
                self.assertEqual("TASK_EXECUTED",result["status"])
                self.assertEqual(digest(result["artifact"]["value"]),result["receipts"][0]["result_sha256"])
                self.assertFalse(self.ask(fmt,"Read this file",review="e"*64)["attempted"])

    def test_documents(self):
        r=self.ask("docx","Summarize to 30 words and export as PDF")
        raw=self.proof(r)
        self.assertEqual(["doc.docx_read","knowledge.compress","doc.pdf_create"],[s["route"] for s in r["steps"]])
        self.assertTrue(raw.startswith(b"%PDF"))
        for src,goal,reader,expected in [("docx","Export as ODT",odt_read,"Site A"),
                                         ("odt","Make a Word document",docx_read,"Site B."),
                                         ("pptx","Convert PowerPoint to DOCX",docx_read,"Weather")]:
            with self.subTest(src=src):
                body=self.proof(self.ask(src,goal))
                self.assertIn(expected,reader(base64.b64encode(body).decode())["text"])

    def test_spreadsheets(self):
        for kind,goal,read in [("ods","Convert ODS to Excel",xlsx_read),("xlsx","Convert to ODS",ods_read)]:
            data=self.proof(self.ask(kind,goal))
            parsed=read(base64.b64encode(data).decode())
            self.assertEqual(parsed["rows"],self.ask(kind,"Read this file")["artifact"]["value"]["rows"])
        self.assertIn(b"|",self.proof(self.ask("xlsx","Export as a Markdown table")))

    def test_protected_delimiters(self):
        a={"headers":["=Field","Delta"],"rows":[["=2",1],["  +SUM(1)",2],["Name\nLine",-10],
             ["＠book",None],["\u200b-2","001"],["Bob, \"M\"","A;B"],["\tword",False]]}
        data=xlsx_create(**a)["file"]["base64"]
        result=self.ask("xlsx","Export as CSV",data)
        rows=list(csv.reader(io.StringIO(self.proof(result).decode())))
        self.assertEqual(rows,[["'=Field","Delta"],["'=2","1"],["'  +SUM(1)","2"],["Name\nLine","-10"],
                              ["'＠book",""],["'\u200b-2","001"],["Bob, \"M\"","A;B"],["'\tword","False"]])
        self.assertTrue(any("6 text cells" in f for f in result["findings"]))
        self.assertIn(b"\t",self.proof(self.ask("xlsx","Download as TSV",data)))
        out=self.engine.run("doc.delimited_file",dict(a,delimiter="semicolon",bom=True),"execute")
        self.assertTrue(base64.b64decode(out["result"]["file"]["base64"]).startswith(b'\xef\xbb\xbf"\'=Field";'))
        self.assertEqual(out["result"]["protected"],6)
        for changes in [dict(delimiter="|"),dict(rows=[["one"]]),dict(rows=[["unsafe\x01","x"]])]:
            out=self.engine.run("doc.delimited_file",{**a,**changes},"execute")
            self.assertNotEqual(out["status"],"EXECUTED")

    def test_explicit_file_failures(self):
        for goal,raw in [("Read this file",""),("Read this file","wrong"),("Read this file","UEsDBA=="+"A"*32000),
                         ("Email this to my manager",None),("Read this file and delete all sheets",None),
                         ("Calculate these formulas",None),("Create a PDF",None),("Make a CSV and ODS",None),
                         ("convert this file",None),("route:doc.docx_read",None)]:
            with self.subTest(goal=goal):
                r=self.ask("xlsx",goal,raw)
                self.assertFalse(r["attempted"],r.get("steps"))
                self.assertNotIn("file",r["artifact"])
        wrong=TOOLS["doc.odt_read"].example["data"]
        r=self.ask("docx","Create a PDF",wrong)
        self.assertNotEqual("TASK_EXECUTED",r["status"])
        self.assertNotIn("file",r["artifact"])

    def test_uncached_not_delivered(self):
        x=base64.b64decode(xlsx_create(["Item","Count"],[["Toast",14]])["file"]["base64"])
        out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(x)) as z,zipfile.ZipFile(out,"w") as w:
            for path in z.namelist():
                body=z.read(path)
                if path.endswith("sheet1.xml"):
                    self.assertIn(b"<v>14</v>",body)
                    body=body.replace(b"<v>14</v>",b"<f>1+13</f>")
                w.writestr(path,body)
        data=base64.b64encode(out.getvalue()).decode()
        r=self.ask("xlsx","Read this file",data)
        self.assertEqual(r["artifact"]["value"]["uncached_count"],1)
        self.assertTrue(any("lack stored" in s for s in r["findings"]))
        r=self.ask("xlsx","Export as CSV",data)
        self.assertEqual("TASK_PARTIAL",r["status"])
        self.assertTrue(any("lack stored" in s for s in r["contradictions"]))
        self.assertNotIn("file",r["artifact"])

