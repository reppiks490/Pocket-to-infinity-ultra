"""Collection proof chain and batch refusal tests."""
import base64
import hashlib
import io
import json
import zipfile
from unittest import TestCase
from lab_core import TOOLS
from local_collection import collect
from local_studio import READERS,EXPORTS
from pocket_executor import Executor


class Collection(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Executor(http=lambda *_:(_ for _ in ()).throw(AssertionError("Network call")))
        cls.items=[]
        for kind,outputs in EXPORTS.items():
            route,_=READERS[kind]
            row=dict(format=kind,output=next(k for k in outputs if k.endswith("_zip")),
                     text=TOOLS[route].example["text"])
            if kind=="project":row["start"]="2026-04-06"
            cls.items.append(row)

    def execute(self,*items):
        plan=collect(self.e,dict(mode="plan",collection=dict(items=list(items))))
        self.assertEqual(plan["status"],"TASK_PLANNED",plan)
        return plan,collect(self.e,dict(mode="execute",
            collection=dict(items=list(items),review=plan["review_sha256"])))

    def test_four_domain_collection(self):
        p,r=self.execute(*self.items)
        self.assertFalse(p["attempted"])
        self.assertEqual("TASK_EXECUTED",r["status"],r)
        self.assertTrue(r["attempted"])
        raw=base64.b64decode(r["artifact"]["file"]["file"]["base64"],validate=True)
        self.assertEqual(len(raw),r["artifact"]["file"]["bytes"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),r["artifact"]["file"]["sha256"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertIsNone(z.testzip())
            names=set(z.namelist())
            meta=json.loads(z.read("collection.json"))
            self.assertEqual(meta["schema"],"pocket.collection/1")
            self.assertEqual(meta["review_sha256"],p["review_sha256"])
            self.assertIn("index.html",names)
            self.assertEqual(len(meta["jobs"]),4)
            self.assertEqual(len({j["folder"] for j in meta["jobs"]}),4)
            self.assertTrue(all(j["status"]=="VERIFIED" and len(j["steps"])>=2 for j in meta["jobs"]))
            checks=z.read("SHA256SUMS.txt").decode()
            self.assertEqual(set(line[66:] for line in checks.splitlines()),names-{"SHA256SUMS.txt"})
            for line in checks.splitlines():
                pin,name=line.split("  ",1)
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),pin,name)
            for job in meta["jobs"]:
                internal=set(z.namelist())
                pref=job["folder"]+"/"
                self.assertTrue(all(n.startswith(pref) for n in internal if n.startswith(pref)))
                if job["output"].endswith("_zip"):
                    self.assertIn(pref+"manifest.json",names)
                    children=[z.read(n) for n in names if n.startswith(pref)]
                    self.assertTrue(all(children))
        again,second=self.execute(*self.items)
        b=base64.b64decode(second["artifact"]["file"]["file"]["base64"])
        self.assertEqual(raw,b)

    def test_review_mismatch_and_input_change(self):
        plan=collect(self.e,dict(collection=dict(items=self.items)))
        for items,review in [(self.items,"0"*64),(self.items,None),
                            ([dict(self.items[0],text=self.items[0]["text"]+" ")]+self.items[1:],plan["review_sha256"])]:
            spec=dict(items=items)
            if review:spec["review"]=review
            result=collect(self.e,dict(collection=spec,mode="execute"))
            self.assertEqual("TASK_BLOCKED",result["status"])
            self.assertFalse(result["attempted"])
            self.assertNotIn("file",result["artifact"])

    def test_duplicate_request_is_shared_safely(self):
        item=self.items[0]
        plan,result=self.execute(item,item)
        self.assertEqual("TASK_EXECUTED",result["status"],result)
        self.assertEqual([dict(item=2,same_as=1)],result["duplicates"])
        self.assertEqual(1,len(result["jobs"]))
        raw=base64.b64decode(result["artifact"]["file"]["file"]["base64"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(1,len(json.loads(z.read("collection.json"))["jobs"]))

    def test_malformed_collection_never_emits_a_file(self):
        for value in [None,{"items":[]},{"items":self.items,"review":"0"*64},
                      {"items":self.items+[self.items[0]]*3},
                      {"items":[{**self.items[0],"path":"/etc/passwd"}]},
                      {"items":[{**self.items[0],"format":"not-a-format"}]}]:
            result=collect(self.e,dict(collection=value,mode="execute"))
            self.assertFalse(result.get("artifact",{}).get("file"))
        too_big=[dict(format="md",output="reader_html",text="A"*11000) for _ in range(6)]
        result=collect(self.e,dict(collection=dict(items=too_big)))
        self.assertIn(result["status"],("TASK_BLOCKED","TASK_PARTIAL"))
        self.assertNotIn("file",result.get("artifact",{}))

    def test_collected_outputs_are_reviewed_child_receipts(self):
        flows=[]
        plan,result=self.execute(*self.items)
        self.assertEqual(len(result["jobs"]),4)
        for job in result["jobs"]:
            self.assertEqual(job["status"],"VERIFIED")
            self.assertTrue(all(len(s["input_sha256"])==len(s["result_sha256"])==64 for s in job["steps"]))
