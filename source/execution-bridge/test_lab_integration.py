"""Portable task integration, evidence and refusal checks."""
import base64
import hashlib
import io
import json
import math
import unittest
import zipfile
from unittest.mock import patch
from pocket_executor import Executor, digest
from lab_core import TOOLS, Refused
from task_intelligence import run_task
from workflow import run_workflow


def blocked(*args):
    raise AssertionError("No network in portable integration tests")


class PortableIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Executor(http=blocked)

    def ask(self,goal,inputs,**more):
        return run_task(self.e,{"goal":goal,"inputs":inputs,"execute_authorized":True,**more},"execute")

    def test_all_operations(self):
        for name,op in TOOLS.items():
            with self.subTest(route=name):
                self.assertEqual(self.e.routes[name].kind,"local_compute")
                self.assertTrue(op.expected)
                self.assertTrue(op.description)
                self.assertEqual(self.e.describe(name)['example_arguments'],op.example)
                self.assertFalse(op.schema['additionalProperties'])
                result=op.execute(op.validate(op.example),blocked)
                self.assertLessEqual(op.expected.keys(),result.keys())
                with self.assertRaises(Refused):
                    op.validate({**op.example,"__proto__":4})

    def test_one_shot(self):
        for goal,data,expected in [
            ("Classify points with naive Bayes",dict(points=[[2],[3],[20],[21]],y=[0,0,1,1],query=[[18]]),"learn.naive_bayes"),
            ("Cluster these points",dict(points=[[1],[2],[3],[9]],k=2),"learn.kmeans"),
            ("Search my notes",dict(documents=["ocean","river","desert"],query="river"),"retrieve.bm25"),
            ("Find a reorder point",dict(values=[8,10,12],days=3,service=.5),"stock.reorder_point"),
            ("route: ml.log_cosh",dict(actual=[0,1],predicted=[0,1]),"ml.log_cosh")]:
            with self.subTest(goal=goal):
                r=self.ask(goal,data)
                self.assertEqual(r["status"],"TASK_EXECUTED",r.get("recovery"))
                self.assertEqual(r["steps"][-1]["route"],expected)
                self.assertTrue(all(x["hash_verified"] for x in r["receipts"]))

    def test_csv_excel_and_document(self):
        r=self.ask("Create an Excel spreadsheet from CSV",dict(csv='Name,Code\nNorth,001\nWest,=1+2\n'))
        self.assertEqual(r["status"],"TASK_EXECUTED")
        f=r["artifact"]["file"]
        raw=base64.b64decode(f["file"]["base64"],validate=True)
        self.assertEqual(f["sha256"],hashlib.sha256(raw).hexdigest())
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            s=z.read("xl/worksheets/sheet1.xml")
            self.assertIn(b'001',s)
            self.assertNotIn(b'<f>',s)
        for goal,data in [
            ("Create a Word brief",dict(title="Team",sentences=["Record A","Record B","Record C"])),
            ("Write a PDF",dict(title="Analysis",text="One\nTwo")),
            ("Create Excel from Python imports",dict(code="import sys\nfrom pathlib import Path")),
            ("Create an Adobe swatch file",dict(stops=["#FFFFFF","#000000"],steps=6))]:
            with self.subTest(goal=goal):
                got=self.ask(goal,data)
                self.assertEqual(got["status"],"TASK_EXECUTED",got)
                self.assertGreater(got['artifact']['file']['bytes'],16)

    def test_negative_and_recovery(self):
        for goal,data in [
            ("Excel and PDF",{}),("Build an Excel workbook",dict(csv=3)),
            ("Make a PDF",dict(title="T",paragraphs=4)),("Run route learn.unknown",{}),
            ("Do not create PDF",{}),("Make a docx",{"password":"unsafe-example"}),
            ("Make an Excel file",{"csv":"a\nb\n","other":5})]:
            with self.subTest(goal=goal):
                r=self.ask(goal,data)
                self.assertFalse(r['attempted'])
                self.assertNotIn("file",r["artifact"])
        denied=self.ask("Write a PDF",dict(title="Report",text="hello"),permissions={"allow_local_compute":False})
        self.assertFalse(denied['attempted'])
        self.assertIn('allow_local_compute',denied["permission_gates"])
        data=dict(title="Report",text="hello")
        mismatch=self.ask("Write a PDF",{**data,'checks':[{'step':'pdf_create','path':'/bytes','equals':1}]})
        self.assertTrue(mismatch['contradictions'])
        self.assertNotIn('file',mismatch['artifact'])
        self.assertEqual(self.ask("Write a PDF",data)['status'],'TASK_EXECUTED')

    def test_altered_dispatch_record(self):
        def tamper(*a,**kwargs):
            answer=run_workflow(*a,**kwargs)
            if answer['status']=='WORKFLOW_EXECUTED':
                answer['steps'][0]['receipt']['result']['bytes']=42
            return answer
        with patch('task_intelligence.run_workflow',side_effect=tamper):
            r=self.ask('Make a PDF',dict(title="T",text="A"))
        self.assertTrue(r["contradictions"])
        self.assertNotIn("file",r["artifact"])
        self.assertEqual(r["status"],"TASK_PARTIAL")

    def test_quantile_boundaries(self):
        for n in range(3,49):
            result=self.e.run('distribution.quantile_cut',dict(values=list(range(n)),bins=n-1),'execute')['result']
            self.assertEqual(result['codes'],[0]+list(range(n-1)))

    def test_inspect_and_repeat(self):
        for key in ('learn.stump','learn.logistic','learn.ridge','learn.kmeans','learn.hierarchy'):
            op=TOOLS[key]
            a,b=[self.e.run(key,op.example,'execute') for _ in range(2)]
            self.assertNotEqual(a['request_id'],b['request_id'])
            self.assertEqual(a['result_sha256'],digest(b['result']))
            src=self.e.run('rea.source',{'route':key},'execute')['result']
            self.assertIn('def '+op.fn.__name__,src['source'])
        self.assertEqual(self.e.run('rea.source',{'route':'unknown.module'},'execute')['status'],'REFUSED')

    def test_unsigned_numbers_rejected(self):
        for a in (True,'1',{},[12],float('nan'),float('inf'),1e13):
            with self.assertRaises(Refused):
                TOOLS['stock.eoq'].validate(dict(demand=a,order_cost=1,holding_cost=1))
