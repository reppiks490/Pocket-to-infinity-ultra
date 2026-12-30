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
