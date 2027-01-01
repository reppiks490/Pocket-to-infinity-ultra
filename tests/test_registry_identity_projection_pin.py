"""The same keys must not certify different identity projections."""
import hashlib
import struct
import unittest
from unittest.mock import patch
import registry_compatibility as m
import test_registry_required_evidence as f

class IdentityProjectionPin(unittest.TestCase):
    setUp=f.RequiredEvidence.setUp
    fixture=f.RequiredEvidence.fixture
    def paths(self):
        return [self.fixture(str(i),(True,)*4,(True,)*2) for i in range(2)]
    def test_same_ids_wrong_identity_pin_refused(self):
        paths=self.paths()
        original=m.history.compare_history
        def changed(*args,**kwargs):
            result=original(*args,**kwargs)
            result['snapshots'][0]['identity_projection_sha256']='0'*64
            return result
        with patch.object(m.history,'compare_history',side_effect=changed):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'identity projections disagree'):
                m.compare_compatibility(paths)
    def test_canonical_projection_is_value_sensitive(self):
        rows=[(0,'α','β'),(2**63-1,'local','☃')]
        wire=bytearray(b'pocket-registry-identity-projection-v1\0')
        for idx,kind,name in rows:
            wire.extend(struct.pack('>Q',idx))
            for val in (kind,name):
                value=val.encode('utf-8')
                wire.extend(struct.pack('>I',len(value)))
                wire.extend(value)
        expected=hashlib.sha256(wire).hexdigest()
        self.assertEqual(m.structure.identity_projection_digest(iter(rows)),expected)
        self.assertNotEqual(m.structure.identity_projection_digest([(0,'α','γ'),rows[1]]),expected)
    def test_schema_and_history_bind_same_projection(self):
        p,q=self.paths()
        a=m.structure.audit(p)['tables']['records']['identity_projection_sha256']
        b=m.history.read_copy(p)[0]['identity_projection_sha256']
        self.assertEqual(a,b)
        self.assertIsNotNone(a)
        self.assertEqual(m.compare_compatibility([p,q],require_complete_metadata=True)['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED')
    def test_refuse_malformed_or_over_budget_projection(self):
        for rows in ([(1,'k','x'),(1,'k','y')],[(2,'k','x'),(1,'k','y')],[(True,'k','x')],[(0,'','x')],[(0,'k','x'*4096)]):
            with self.subTest(rows=str(rows)[:50]),self.assertRaises(m.structure.AuditRefusal):
                m.structure.identity_projection_digest(rows)
