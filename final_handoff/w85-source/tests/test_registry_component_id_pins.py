"""Equal aggregate counts cannot certify a substituted observation keyset."""
from unittest.mock import patch
import hashlib,struct,unittest
import registry_compatibility as m
import test_registry_required_evidence as f
class ComponentIDPins(unittest.TestCase):
    setUp=f.RequiredEvidence.setUp
    fixture=f.RequiredEvidence.fixture
    def paths(self):return [self.fixture(str(i),(True,)*4,(True,)*2)for i in range(2)]
    def test_equal_count_route_key_substitution_refused(self):
        paths=self.paths();fake=('OBSERVED',{2:(b'x'*32,)*4})
        with patch.object(m.route,'read_route_metadata',return_value=fake):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'route metadata ID set disagrees'):m.compare_compatibility(paths)
    def test_both_reference_readers_same_wrong_keyset_refused(self):
        paths=self.paths()
        with patch.object(m.route,'read_reference_membership',return_value=('OBSERVED',{2})),patch.object(m.route,'read_reference_metadata',return_value=('OBSERVED',{2:(b'x'*32,)*2})):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'reference membership ID set disagrees'):m.compare_compatibility(paths)
    def test_history_receipt_wrong_id_pin_refused(self):
        paths=self.paths();original=m.history.compare_history
        def changed(*a,**k):
            r=original(*a,**k);r['snapshots'][0]['id_set_sha256']='0'*64;return r
        with patch.object(m.history,'compare_history',side_effect=changed):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'history and structural ID sets disagree'):m.compare_compatibility(paths)
    def test_exact_positive_and_canonical_hash(self):
        paths=self.paths();r=m.compare_compatibility(paths,require_complete_metadata=True)
        self.assertEqual(r['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED');self.assertFalse(r['execution_authorized'])
        # Ordered unsigned big-endian 8-byte slots, fixed domain tag; no
        # decimal spelling, list order or platform representation ambiguity.
        want=hashlib.sha256(b'pocket-registry-id-set-v1\0'+b''.join(struct.pack('>Q',i)for i in (0,1,2**63-1))).hexdigest()
        self.assertEqual(m.structure.id_set_digest([2**63-1,1,0]),want)
