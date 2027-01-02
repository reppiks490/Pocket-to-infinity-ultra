"""Schema and directional contract labels must be ordinary caller objects."""
import unittest
import route_wire_contract as wire
import schema_compatibility as compare
class ForeignKey(str):pass
RULE={"kind":"integer","required":True,"nullable":False}
S={"count":RULE}
C={"request":S,"result":S}
class ContractOrdinaryKey(unittest.TestCase):
    def test_rule_key_subclass_refused_before_schema_digest(self):
        bad={"count":{ForeignKey(k) if k=="kind" else k:v for k,v in RULE.items()}}
        r=wire.check_wire('{"count":1}',bad)
        self.assertEqual(r["status"],"REFUSED")
        self.assertIsNone(r["schema_sha256"])
    def test_contract_role_key_subclass_refused(self):
        bad={ForeignKey(k) if k=="request" else k:v for k,v in C.items()}
        with self.assertRaises(ValueError):compare.compare(bad,C,"a"*40,"b"*40)
    def test_ordinary_schema_positive_and_field_key_negative(self):
        r=wire.check_wire('{"count":1}',{ForeignKey("count"):RULE})
        self.assertEqual(r["status"],"REFUSED")
        self.assertIsNone(r["schema_sha256"])
        self.assertEqual(compare.compare(C,C,"a"*40,"b"*40)["status"],"SYNTHETIC_SUBSETS_CHECKED")
