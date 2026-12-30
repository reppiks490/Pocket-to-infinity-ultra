"""Static source integrity, access bounds and real ZIP exports."""
import base64
import hashlib
import io
import json
from pathlib import Path
import unittest
import zipfile
from pocket_executor import Executor
import lab_archive as archive
from lab_core import TOOLS
from lab_capsules import portable
from evidence_manifest import runtime_identity,validate_runtime


class SourceArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Executor(http=lambda *a:cls.fail("Unexpected external call"))

    def test_identity_includes_source(self):
        identity=runtime_identity(Path(__file__).resolve().parent)
        validate_runtime(identity)
        self.assertIn("catalog/source-tree.sha256",identity["files"])

    def test_contained_exports(self):
        self.assertGreaterEqual(len(archive._pins()),24)
        for repo,info in archive._pins().items():
            with self.subTest(repo=repo):
                output=archive.source_zip(repo)
                data=base64.b64decode(output['file']['base64'],validate=True)
                self.assertEqual(output["sha256"],hashlib.sha256(data).hexdigest())
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(json.loads(z.read("PIN.json")),info)
                    self.assertIn("LICENSE.txt",z.namelist())
                    for f in info["files"]:
                        b=z.read(f["archive"])
                        self.assertEqual(hashlib.sha256(b).hexdigest(),f["sha256"])
                        self.assertEqual(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),f["blob"])
                index=archive.source_index(repo)
                self.assertEqual(len(index["files"]),len(info["files"])-1)
                self.assertEqual(index["execution"],"none")

    def test_nonmembers_and_invalid_names(self):
        for name in ("","../notes","not-installed","rea.source","file:///missing","mapbox/../../other"):
            for action,arg in (("rea.source_zip","repo"),("rea.source_index","repo"),("rea.tool_bundle","route")):
                self.assertEqual(self.e.run(action,{arg:name},"execute")["status"],"REFUSED")

    def test_reference_only(self):
        from lab_rea import audits, DATA
        refs=json.loads((DATA/"fallbacks.json").read_bytes())
        self.assertGreaterEqual(len(refs),4)
        for name in refs:
            result=self.e.run("rea.repository",{"repo":name},"execute")["result"]
            self.assertEqual(result,audits()[name])
            self.assertEqual(result["upstream"],"setup_required")
            self.assertNotIn("snapshot",result)
            self.assertEqual(self.e.run("rea.source_zip",{"repo":name},"execute")["status"],"REFUSED")

    def test_bom(self):
        res=archive.inventory_bom()
        bom=json.loads(base64.b64decode(res["file"]["base64"]))
        self.assertEqual(bom["bomFormat"],"CycloneDX")
        self.assertEqual(len(set(c["bom-ref"] for c in bom["components"])),res["components"])

    def test_exportability(self):
        for route in TOOLS:
            self.assertEqual(self.e.describe(route)["standalone"],portable(route))
        self.assertTrue(portable("learn.knn"))
        self.assertFalse(portable("rea.source_index"))
