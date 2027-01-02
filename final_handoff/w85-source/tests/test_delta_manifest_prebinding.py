"""Manifest identity must be bound before planning and archive read."""
import copy,unittest
from unittest.mock import patch
import delta_restore_fixture as r
import test_delta_manifest_binding as fixtures
class ManifestPrebinding(unittest.TestCase):
    setUp=fixtures.ManifestBinding.setUp
    run_fixture=fixtures.ManifestBinding.run_fixture
    def test_in_plan_mutation_never_certifies_reordered_manifest(self):
        original=r._plan
        def mutate(base,delta,manifest):
            value=original(base,delta,manifest);manifest["operations"].reverse();return value
        with patch.object(r,"_plan",side_effect=mutate):
            with self.assertRaises(r.RestoreRefusal):self.run_fixture("bad",copy.deepcopy(self.m))
        self.assertFalse((self.root/"bad").exists())
    def test_future_mutated_manifest_pin_refused_before_plan(self):
        changed=copy.deepcopy(self.m);changed["operations"].reverse()
        pin=fixtures.h(fixtures.canon(changed))
        original=r._plan
        def mutate(base,delta,manifest):
            value=original(base,delta,manifest);manifest["operations"].reverse();return value
        with patch.object(r,"_plan",side_effect=mutate) as plan:
            with self.assertRaises(r.RestoreRefusal):self.run_fixture("bad",copy.deepcopy(self.m),trusted_manifest_sha256=pin)
            plan.assert_not_called()
        self.assertFalse((self.root/"bad").exists())
    def test_invalid_ordinary_manifest_refuses_before_archive_reader_and_positive(self):
        bad=copy.deepcopy(self.m);bad["operations"][0]["unused"]="x"*300
        with patch.object(r,"_read_tar",wraps=r._read_tar) as reader:
            with self.assertRaises(r.RestoreRefusal):self.run_fixture("bad",bad)
            reader.assert_not_called()
        result=self.run_fixture("ok",trusted_manifest_sha256=fixtures.h(fixtures.canon(self.m)))
        self.assertTrue(result["manifest_pin_verified"])
