"""A schema digest does not certify an in-budget required-field message."""
import json
import unittest
from schema_compatibility import compare
from route_wire_contract import check_wire, MAX_WIRE_BYTES

A="a"*40
B="b"*40
def rule(kind="integer",required=True):
    return {"kind":kind,"required":required,"nullable":False}
def contract(schema):
    return {"request":schema,"result":{"ok":rule("boolean")}}

class WireFeasibility(unittest.TestCase):
    def huge_fields(self,required=True):
        return {("\u0001"*125+f"{i:03d}"):rule(required=required) for i in range(128)}
    def test_impossible_required_fields_cannot_receive_subset_verdict(self):
        schema=self.huge_fields()
        raw=json.dumps(dict.fromkeys(schema,0),ensure_ascii=False,separators=(",",":"))
        self.assertGreater(len(raw.encode()),MAX_WIRE_BYTES)
        self.assertEqual(check_wire(raw,schema)["reason"],"INPUT_LIMIT")
        with self.assertRaisesRegex(ValueError,"no bounded wire message"):
            compare(contract(schema),contract(schema),A,B)
    def test_optional_large_names_do_not_make_minimum_impossible(self):
        schema=self.huge_fields(required=False)
        self.assertEqual(check_wire("{}",schema)["status"],"SHAPE_CHECKED")
        self.assertEqual(compare(contract(schema),contract(schema),A,B)["status"],"SYNTHETIC_SUBSETS_CHECKED")
    def test_new_result_impossible_is_refused(self):
        valid=contract({"x":rule()})
        impossible={"request":{"x":rule()},"result":self.huge_fields()}
        with self.assertRaisesRegex(ValueError,"no bounded wire message"):
            compare(valid,impossible,A,B)
    def test_unicode_near_cap_still_has_a_witness(self):
        schema={("\U0001f600"*125+f"{i:03d}"):rule() for i in range(128)}
        raw=json.dumps(dict.fromkeys(schema,0),ensure_ascii=False,separators=(",",":"))
        self.assertLessEqual(len(raw.encode()),MAX_WIRE_BYTES)
        self.assertEqual(check_wire(raw,schema)["status"],"SHAPE_CHECKED")
        self.assertEqual(compare(contract(schema),contract(schema),A,B)["status"],"SYNTHETIC_SUBSETS_CHECKED")
