"""Local discovery receipts bind typed descriptor snapshot, not execution authority."""
import hashlib,json,unittest
from unittest.mock import patch
import pocket
class LocalDescriptorEvidence(unittest.TestCase):
    def call(self,tools,query='fixture'):
        with patch.object(pocket.core,'manifest',return_value={'tools':tools,'digest':'a'*64}):return pocket.local_rows(query)
    def test_malformed_or_duplicate_descriptors_refuse_before_publication(self):
        for tools in ([{'id':'ultra.fixture','title':1}],[{'id':'ultra.fixture\n','title':'Fixture'}],[{'id':'ultra.fixture','title':'Fixture\nspoof'}],[{'id':'ultra.fixture','title':'Fixture'},{'id':'ultra.fixture','title':'Other'}]):
            with self.subTest(tools=tools):
                with self.assertRaises(pocket.Refusal)as e:self.call(tools)
                self.assertEqual(e.exception.code,'COMPONENT_INVALID')
    def test_descriptor_digest_order_invariant_and_title_bound(self):
        tools=[{'id':'ultra.fixture','title':'Fixture'},{'id':'ultra.other','title':'Fixture'}]
        a=self.call(tools);b=self.call(list(reversed(tools)));self.assertEqual(a,b)
        expected=hashlib.sha256(json.dumps(tools,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
        self.assertEqual(a[0]['descriptor_snapshot_sha256'],expected);self.assertEqual(a[0]['source_file_manifest_sha256'],'a'*64)
        self.assertFalse(a[0]['selection_authority_verified']);self.assertFalse(a[0]['runtime_verified'])
        changed=self.call([{**tools[0],'title':'Fixture updated'},tools[1]])
        self.assertNotEqual(changed[0]['descriptor_snapshot_sha256'],expected)
    def test_name_vs_title_explanation(self):
        a=self.call([{'id':'ultra.fixture','title':'Other'},{'id':'ultra.misc','title':'Fixture'}]);self.assertEqual([x['discovery_matched_fields']for x in a],[['name'],['description']]);self.assertTrue(all(x['selection_authority_verified'] is False for x in a))
