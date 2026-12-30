import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import offline_cli as core

def hash_tools(tools):
    return hashlib.sha256(json.dumps(tools,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

class InventoryBinding(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"offline"
        shutil.copytree(core.CORE,self.root)
        p=patch.object(core,"CORE",self.root)
        p.start()
        self.addCleanup(p.stop)
        self.file=self.root/"manifest.json"
        self.data=json.loads(self.file.read_text())
    def write(self):
        self.file.write_text(json.dumps(self.data))
    def rejected(self):
        self.write()
        with self.assertRaises(core.Refusal) as err:
            core.manifest()
        self.assertEqual(err.exception.code,"COMPONENT_INVALID")
    def test_clean_inventory_digest(self):
        self.assertEqual(core.manifest()["inventory_digest"],hash_tools(self.data["tools"]))
    def test_metadata_mutation(self):
        self.data["tools"][0]["title"]+=" changed"
        self.rejected()
    def test_metadata_removed(self):
        self.data["tools"].pop()
        self.rejected()
    def test_invalid_pack_even_with_recomputed_digest(self):
        self.data["tools"][0]["pack"]="not_a_registered_pack"
        self.data["inventory_digest"]=hash_tools(self.data["tools"])
        self.rejected()
    def test_non_string_title_even_with_recomputed_digest(self):
        self.data["tools"][0]["title"]=[]
        self.data["inventory_digest"]=hash_tools(self.data["tools"])
        self.rejected()
    def test_missing_inventory_digest(self):
        self.data.pop("inventory_digest",None)
        self.rejected()

    def test_duplicate_manifest_key_refused(self):
        original=self.file.read_text()
        self.file.write_text('{"digest":'+json.dumps(self.data["digest"])+','+original[1:])
        with self.assertRaises(core.Refusal) as err:
            core.manifest()
        self.assertEqual(err.exception.code,"COMPONENT_INVALID")
    def test_unknown_top_level_field_refused(self):
        self.data["unbound_metadata"]="not part of canonical manifest"
        self.rejected()
    def test_oversize_manifest_refused(self):
        with self.file.open("ab") as out:
            out.write(b" "*(core.LIMIT+1))
        with self.assertRaises(core.Refusal) as err:
            core.manifest()
        self.assertEqual(err.exception.code,"COMPONENT_INVALID")

    def test_matching_oversize_source_refused(self):
        source = self.root / "host.mjs"
        content = b" "*(core.LIMIT+1)
        source.write_bytes(content)
        self.data["files"]["host.mjs"] = hashlib.sha256(content).hexdigest()
        self.data["digest"] = hashlib.sha256(json.dumps(self.data["files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.rejected()

    def test_matching_aggregate_oversize_source_refused(self):
        content = b" "*(core.LIMIT//2+1)
        for name in ("host.mjs","runtime.mjs"):
            (self.root/name).write_bytes(content)
            self.data["files"][name] = hashlib.sha256(content).hexdigest()
        self.data["digest"] = hashlib.sha256(json.dumps(self.data["files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.rejected()

class OfflineReceiptEnvelope(unittest.TestCase):
    def local_reply(self,body,code=0,mode="execute"):
        import io, contextlib, subprocess
        with patch.object(core,"manifest",return_value={"digest":"d"*64,"tools":[{"id":"ultra.validation.point","pack":"validation"}]}),patch.object(core,"node_runtime",return_value="/fixture/node"),patch.object(core.subprocess,"run",return_value=subprocess.CompletedProcess([],code,body,b"synthetic")),contextlib.redirect_stdout(io.StringIO()) as out:
            result=core.local("offline.call",{"id":"ultra.validation.point","mode":mode,"args":{}})
        return result,json.loads(out.getvalue())

    def valid(self):
        return {"status":"EXECUTED","route":"ultra.validation.point","mode":"execute","offline":True,
                "attempt_count":1,"retry_count":0,"input_sha256":"a"*64,"result_sha256":"b"*64,
                "pack":"validation","permission":"local_compute",
                "bundle_sha256":hashlib.sha256(json.dumps({"digest":"d"*64,"pack":"validation"},sort_keys=True,separators=(",",":")).encode()).hexdigest(),"validated_output":True,"result":{"ok":True}}

    def test_success_matches_route_mode_and_exit(self):
        self.assertEqual(self.local_reply(json.dumps(self.valid()).encode()),(0,self.valid()))
        for field,val in (("route","ultra.other"),("mode","plan"),("validated_output",False),
                          ("result_sha256","invalid"),("offline",False),("attempt_count",0),
                          ("bundle_sha256","c"*64),("pack","other"),("permission","unknown")):
            with self.subTest(field=field):
                body=self.valid();body[field]=val
                with self.assertRaises(core.Refusal) as err:self.local_reply(json.dumps(body).encode())
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")

    def test_exit_status_contradiction_and_duplicate_refused(self):
        for body,code in ((json.dumps(self.valid()).encode(),3),(b'{"status":"REFUSED"}',0),
                          (b'{"status":"REFUSED","status":"EXECUTED"}',0)):
            with self.subTest(code=code):
                with self.assertRaises(core.Refusal) as err:self.local_reply(body,code)
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
        self.assertEqual(self.local_reply(b'{"status":"REFUSED","error_code":"INPUT_INVALID"}',3),
                         (3,{"status":"REFUSED","error_code":"INPUT_INVALID"}))

    def test_plan_cannot_carry_execution_evidence(self):
        body=self.valid()
        body.update(status="SHAPE_CHECKED",mode="plan",attempt_count=0)
        with self.assertRaises(core.Refusal):
            self.local_reply(json.dumps(body).encode(),mode="plan")
        for k in ("result","result_sha256","validated_output"):body.pop(k)
        self.assertEqual(self.local_reply(json.dumps(body).encode(),mode="plan"),(0,body))

    def test_file_receipt_binds_actual_decoded_bytes(self):
        import base64
        data=b"synthetic artifact"
        body=self.valid()
        body["result"]={"file":{"name":"fixture.txt","mime":"text/plain","base64":base64.b64encode(data).decode()}}
        body.update(file_sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
        self.assertEqual(self.local_reply(json.dumps(body).encode()),(0,body))
        for k,v in (("bytes",len(data)+1),("file_sha256","f"*64),("bytes",True)):
            changed=dict(body);changed[k]=v
            with self.subTest(key=k,value=v),self.assertRaises(core.Refusal):
                self.local_reply(json.dumps(changed).encode())
        changed=dict(body);changed.pop("file_sha256")
        with self.assertRaises(core.Refusal):self.local_reply(json.dumps(changed).encode())
        changed=dict(body,result={"ok":True})
        with self.assertRaises(core.Refusal):self.local_reply(json.dumps(changed).encode())
