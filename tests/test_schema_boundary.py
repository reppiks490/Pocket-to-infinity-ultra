"""Maximum-byte directional schema witnesses, synthetic only."""
import hashlib
import json
import unittest
import schema_compatibility as c
from route_wire_contract import check_wire, MAX_WIRE_BYTES

def field(kind="string", required=True):
    return {"kind":kind,"required":required,"nullable":False}

def encode(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()

def contract(request):
    return {"request":request,"result":{"n":field("integer")}}

def keys(last_length=65):
    # Distinct astral names: 128 code points/512 bytes each.
    return [chr(0x10000+i)*128 for i in range(126)]+[chr(0x10000+126)*last_length]

class BoundaryWitness(unittest.TestCase):
    def test_removed_required_field_within_wire_budget(self):
        names=keys()
        source={name:field() for name in names}
        target=dict(source); target.pop(names[0])
        raw=encode(dict.fromkeys(names,""))
        self.assertLessEqual(len(raw),MAX_WIRE_BYTES)
        self.assertGreater(len(encode(dict.fromkeys(names,"synthetic"))),MAX_WIRE_BYTES)
        self.assertEqual(check_wire(raw,source)["status"],"SHAPE_CHECKED")
        self.assertEqual(check_wire(raw,target)["reason"],"UNKNOWN_FIELD")
        verdict=c.compare(contract(source),contract(target),"a"*40,"b"*40)
        issue=verdict["request"]["issues"][0]
        self.assertEqual(issue["kind"],"FIELD_REMOVED")
        self.assertEqual(issue["witness_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertFalse(verdict["execution_authorized"])

    def test_number_narrowing_retains_fractional_witness(self):
        names=keys(64)
        source={name:field() for name in names}
        source[names[-1]]=field("number")
        target=dict(source); target[names[-1]]=field("integer")
        obj=dict.fromkeys(names,"");obj[names[-1]]=0.5
        raw=encode(obj)
        self.assertLessEqual(len(raw),MAX_WIRE_BYTES)
        self.assertEqual(check_wire(raw,source)["status"],"SHAPE_CHECKED")
        self.assertEqual(check_wire(raw,target)["reason"],"TYPE_MISMATCH")
        issue=c.compare(contract(source),contract(target),"a"*40,"b"*40)["request"]["issues"][0]
        self.assertEqual(issue["kind"],"TYPE_NARROWED_OR_CHANGED")
        self.assertEqual(issue["witness_sha256"],hashlib.sha256(raw).hexdigest())

    def test_truly_over_budget_source_is_not_claimed_as_counterexample(self):
        names=keys(128)
        source={name:field() for name in names}
        target=dict(source);target.pop(names[0])
        self.assertGreater(len(encode(dict.fromkeys(names,""))),MAX_WIRE_BYTES)
        with self.assertRaisesRegex(ValueError,"counterexample not independently established"):
            c.compare(contract(source),contract(target),"a"*40,"b"*40)

    def test_ordinary_witness_digest_unchanged(self):
        source={"x":field(),"y":field()}
        target={"y":field()}
        raw=encode({"x":"synthetic","y":"synthetic"})
        issue=c.compare(contract(source),contract(target),"a"*40,"b"*40)["request"]["issues"][0]
        self.assertEqual(issue["witness_sha256"],hashlib.sha256(raw).hexdigest())
