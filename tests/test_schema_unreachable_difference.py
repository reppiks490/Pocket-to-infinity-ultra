"""Explicit bounded-wire structural differences without observable counterexample."""
import json
import unittest
from schema_compatibility import compare
from route_wire_contract import check_wire,MAX_WIRE_BYTES

A="a"*40;B="b"*40
def field(kind="string",required=True,nullable=False):
    return {"kind":kind,"required":required,"nullable":nullable}
def contract(req):return {"request":req,"result":{"ok":field("boolean")}}
def keys(last=65):return [chr(0x10000+i)*128 for i in range(126)]+[chr(0x10000+126)*last]
def raw(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()

class WireUnreachable(unittest.TestCase):
    def test_removed_optional_field_cannot_fit_any_wire_message(self):
        names=keys();base=dict.fromkeys(names,"")
        src={k:field() for k in names};src["x"]=field("integer",False)
        dst={k:v for k,v in src.items() if k!="x"}
        self.assertEqual(len(raw(base)),65535)
        self.assertEqual(check_wire(raw(base),src)["status"],"SHAPE_CHECKED")
        self.assertEqual(check_wire(raw(dict(base,x=0)),src)["reason"],"INPUT_LIMIT")
        result=compare(contract(src),contract(dst),A,B)["request"]
        self.assertEqual(result["breaking_count"],0)
        self.assertEqual(result["wire_unreachable_count"],1)
        self.assertEqual(result["wire_unreachable_differences"][0]["minimum_wire_bytes"],65541)
        self.assertEqual(result["wire_unreachable_differences"][0]["kind"],"FIELD_REMOVED")
    def test_nullability_narrowing_unreachable_at_exact_boundary(self):
        names=keys();src={k:field() for k in names};src[names[-1]]=field(nullable=True)
        dst=dict(src);dst[names[-1]]=field()
        obj=dict.fromkeys(names,"");obj[names[-1]]=None
        self.assertEqual(len(raw(obj)),65537)
        self.assertEqual(check_wire(raw(obj),src)["reason"],"INPUT_LIMIT")
        result=compare(contract(src),contract(dst),A,B)["request"]
        self.assertEqual(result["breaking_count"],0)
        self.assertEqual(result["wire_unreachable_differences"][0]["kind"],"NULLABILITY_NARROWED")
    def test_fractional_number_token_minimum_at_bounded_edge(self):
        names=keys(64);names[-1]+="abcde"
        src={k:field() for k in names};src[names[-1]]=field("number")
        dst=dict(src);dst[names[-1]]=field("integer")
        obj=dict.fromkeys(names,"");obj[names[-1]]=0
        self.assertEqual(len(raw(obj)),65535)
        self.assertEqual(check_wire(raw(obj),src)["status"],"SHAPE_CHECKED")
        obj[names[-1]]=0.5
        self.assertEqual(len(raw(obj)),65537)
        self.assertEqual(check_wire(raw(obj),src)["reason"],"INPUT_LIMIT")
        result=compare(contract(src),contract(dst),A,B)["request"]
        self.assertEqual(result["breaking_count"],0)
        self.assertEqual(result["wire_unreachable_differences"][0]["kind"],"TYPE_NARROWED_OR_CHANGED")
    def test_reachable_optional_removal_remains_breaking(self):
        names=keys(63);src={k:field() for k in names};src["x"]=field("integer",False)
        dst={k:v for k,v in src.items() if k!="x"}
        result=compare(contract(src),contract(dst),A,B)["request"]
        self.assertEqual(result["breaking_count"],1)
        self.assertEqual(result["issues"][0]["kind"],"FIELD_REMOVED")
        self.assertEqual(result.get("wire_unreachable_count",0),0)
