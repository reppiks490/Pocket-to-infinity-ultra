"""Independent component observations may not contradict each other."""
from contextlib import closing
import sqlite3, unittest
from unittest.mock import patch
import registry_compatibility as m
import test_registry_required_evidence as f

class Reconciliation(unittest.TestCase):
    setUp=f.RequiredEvidence.setUp
    fixture=f.RequiredEvidence.fixture
    def paths(self):
        return [self.fixture(str(i),(True,)*4,(True,)*2) for i in range(2)]
    def test_same_count_wrong_reference_membership_refused(self):
        paths=self.paths()
        with patch.object(m.route,'read_reference_membership',return_value=('OBSERVED',{2})):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'reference membership and metadata disagree'):
                m.compare_compatibility(paths,require_complete_metadata=True)
    def test_structural_record_count_disagreement_refused(self):
        paths=self.paths(); original=m.structure.audit
        def altered(path):
            result=original(path); result['tables']['records']['rows']+=1; return result
        with patch.object(m.structure,'audit',side_effect=altered):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'record counts disagree'):
                m.compare_compatibility(paths)
    def test_empty_observed_route_projection_refused(self):
        paths=self.paths()
        with patch.object(m.route,'read_route_metadata',return_value=('OBSERVED',{})):
            with self.assertRaisesRegex(m.structure.AuditRefusal,'route metadata count disagrees'):
                m.compare_compatibility(paths,require_complete_metadata=True)
    def test_valid_and_legacy(self):
        paths=self.paths(); r=m.compare_compatibility(paths,require_complete_metadata=True)
        self.assertEqual(r['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED')
        self.assertFalse(r['execution_authorized'])
        legacy=[self.fixture('legacy'+str(i),(False,)*4,(False,)*2) for i in range(2)]
        self.assertEqual(m.compare_compatibility(legacy)['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED')
