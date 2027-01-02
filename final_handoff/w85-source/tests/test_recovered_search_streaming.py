import unittest,json,hashlib,random
from unittest.mock import patch
import pocket

class RecoveredSearchStreaming(unittest.TestCase):
    def test_canonical_full_inventory_and_no_array_serialization(self):
        tools=[{'id':f'ultra.t.{i}','title':f'Title {i} á😀 "\\"'} for i in range(900)]
        random.Random(74).shuffle(tools)
        expected=hashlib.sha256(json.dumps(sorted(tools,key=lambda x:x['id']),sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')).hexdigest()
        original=json.dumps
        def guard(value,*a,**kw):
            self.assertFalse(isinstance(value,list),"whole inventory serialized")
            return original(value,*a,**kw)
        with patch.object(pocket.core,'manifest',return_value={'tools':tools}),patch.object(pocket.json,'dumps',side_effect=guard):
            rows=pocket.local_rows('ultra.t.1',limit=1)
        self.assertEqual(rows[0]['descriptor_snapshot_sha256'],expected)
        self.assertFalse(rows[0]['selection_authority_verified'])
    def test_unselected_descriptor_affects_digest(self):
        tools=[{'id':'ultra.a','title':'a'},{'id':'ultra.b','title':'b'}]
        with patch.object(pocket.core,'manifest',return_value={'tools':tools}):
            a=pocket.local_rows('ultra.a',limit=1)[0]['descriptor_snapshot_sha256']
            tools[1]['title']='different'
            b=pocket.local_rows('ultra.a',limit=1)[0]['descriptor_snapshot_sha256']
        self.assertNotEqual(a,b)
