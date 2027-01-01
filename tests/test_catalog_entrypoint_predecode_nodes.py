"""Reject oversized lexical node/depth input before allocating a JSON tree."""
import json,unittest
from unittest.mock import patch
import pocket
class EntryPredecodeNodes(unittest.TestCase):
    def test_node_and_depth_refuse_before_decoder(self):
        for raw in ('{"v":['+'0,'*49999+'0]}','{"v":'+'['*64+'0'+']'*64+'}'):
            with self.subTest(size=len(raw)),patch.object(pocket.json,'loads',wraps=json.loads) as decode:
                self.assertFalse(pocket.active_entrypoint_metadata_valid(raw));self.assertEqual(decode.call_count,0)
    def test_positive_exact_node_depth_and_escaped_strings(self):
        for raw in (json.dumps({'v':[0]*4093}),'{"v":'+'['*63+'0'+']'*63+'}',json.dumps({'v':'\\\"[]{}:,'*5000})):
            with self.subTest(size=len(raw)),patch.object(pocket.json,'loads',wraps=json.loads)as decode:
                self.assertTrue(pocket.active_entrypoint_metadata_valid(raw));decode.assert_called_once()
    def test_invalid_in_budget_still_reaches_strict_decoder(self):
        for raw in ('{"a":1,"a":2}','{"x":1e999}','{"x":true false}'):
            self.assertFalse(pocket.active_entrypoint_metadata_valid(raw))
