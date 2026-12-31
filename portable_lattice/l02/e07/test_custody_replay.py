"""Independent expected typed multiset witness and actual CLI policy tests."""
import base64
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from portable_lattice.l02.e07 import custody_replay as subject

FILE=Path(__file__).with_name("example.json")
def b64(b):return base64.b64encode(b).decode("ascii")
def spec(b,a,policy="strict",keys=None):
    return {"before_base64":b64(b),"after_base64":b64(a),"policy":policy,"key_fields":["id"] if keys is None else keys}
def cli(value):
    data=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l02.e07.custody_replay"],
                          input=data,capture_output=True,check=False)
def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))
def multiset(rows):
    tokens=sorted(canonical(r) for r in rows)
    data=canonical([json.loads(t) for t in tokens]).encode()
    return hashlib.sha256(data).hexdigest()
def jsonl(rows):
    return b"".join(canonical(row).encode()+b"\n" for row in rows)

class CustodyReplayTests(unittest.TestCase):
    def test_actual_cli_accepted_only_and_no_values(self):
        raw=FILE.read_bytes();a=cli(raw)
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertEqual(a.stdout,cli(raw).stdout)
        r=json.loads(a.stdout);source=json.loads(raw)
        self.assertEqual(r["scope"],"accepted_rows_only_partial")
        self.assertFalse(r["source_completeness_verified"])
        self.assertFalse(r["row_order_preserved_by_multiset_replay"])
        self.assertTrue(r["inverse_verified"])
        self.assertTrue(r["target_matches_actual_accepted_after"])
        self.assertEqual(r["request_sha256"],hashlib.sha256(raw).hexdigest())
        for side in ("before","after"):
            s=r["custody"][side];decoded=base64.b64decode(source[side+"_base64"])
            h=hashlib.sha256(decoded).hexdigest()
            self.assertEqual(s["source_sha256"],h)
            self.assertEqual(s["restored_sha256"],h)
            self.assertTrue(s["exact_byte_restore_verified"])
            self.assertEqual(s["counts"]["rejected"],1)
        self.assertEqual(r["custody"]["before"]["rejected_lines"],[{"line":4,"reason":"invalid_utf8"}])
        self.assertEqual(r["custody"]["after"]["rejected_lines"],[{"line":5,"reason":"duplicate_key"}])
        self.assertEqual(r["delta"]["counts"]["rows_before"],3)
        self.assertEqual(r["delta"]["counts"]["rows_after"],4)
        self.assertEqual(r["delta"]["counts"]["unchanged_rows"],2)
        expected_before=[{"id":1,"v":"synthetic-secret"},{"id":1,"v":"synthetic-secret"},{"id":"1","v":0}]
        expected_after=[{"id":"1","v":0},{"id":1,"v":"synthetic-secret"},{"id":1,"v":"changed"},{"id":1.0,"v":2}]
        self.assertEqual(r["replay"]["actual_accepted_after_multiset_sha256"],multiset(expected_after))
        self.assertEqual(r["replay"]["original_accepted_before_multiset_sha256"],multiset(expected_before))
        self.assertEqual(r["replay"]["reconstructed_target_multiset_sha256"],multiset(expected_after))
        self.assertEqual(r["replay"]["inverse_multiset_sha256"],multiset(expected_before))
        for text in (b"synthetic-secret",b'"changed"',b'"id"',b'"v"',source["before_base64"].encode()):
            self.assertNotIn(text,a.stdout)

    def test_strict_exact_stage_digests_and_multiset_reorder(self):
        from portable_lattice.l16.custody.custody import split
        from portable_lattice.l02.multiset_delta import compare
        from portable_lattice.l02.replay.replay_delta import replay
        request=json.loads(FILE.with_name("example.strict.json").read_bytes())
        result=json.loads(cli(request).stdout)
        rows={}
        for side in ("before","after"):
            source=base64.b64decode(request[side+"_base64"])
            inventory=split(source)
            r=result["custody"][side]
            self.assertEqual(r["split_inventory_sha256"],hashlib.sha256(canonical(inventory).encode()).hexdigest())
            self.assertEqual(r["quarantine_receipt_sha256"],hashlib.sha256(canonical(inventory["receipt"]).encode()).hexdigest())
            rows[side]=[x["record"] for x in inventory["receipt"]["accepted"]]
        delta=compare(rows["before"],rows["after"],request["key_fields"])
        inverse=replay(rows["before"],request["key_fields"],delta)
        self.assertEqual(result["delta"]["report_sha256"],hashlib.sha256(canonical(delta).encode()).hexdigest())
        self.assertEqual(result["replay"]["result_sha256"],hashlib.sha256(canonical(inverse).encode()).hexdigest())
        self.assertNotEqual(result["custody"]["before"]["source_sha256"],result["custody"]["after"]["source_sha256"])
        self.assertEqual(result["replay"]["actual_accepted_after_multiset_sha256"],result["replay"]["original_accepted_before_multiset_sha256"])
        self.assertEqual(result["delta"]["counts"]["unchanged_rows"],2)
        self.assertFalse(result["row_order_preserved_by_multiset_replay"])

    def test_strict_refuses_before_delta(self):
        request=json.loads(FILE.read_bytes());request["policy"]="strict"
        with patch.object(subject,"compare") as compare,patch.object(subject,"replay") as replay:
            with self.assertRaises(subject.StrictRejection):subject.workflow(**request)
            compare.assert_not_called();replay.assert_not_called()
        p=cli(request)
        self.assertEqual((p.returncode,p.stdout),(2,b""))
        self.assertEqual(json.loads(p.stderr)["error"]["code"],"QUARANTINE_REJECTED")
        self.assertNotIn(b"synthetic-secret",p.stderr)

    def test_empty_and_exact_raw_boundary(self):
        for b,a in [(b"",b""),(b'{"id":1,"x":null}',b'{"id":1,"x":null}\r\n')]:
            p=cli(spec(b,a));self.assertEqual(p.returncode,0,p.stderr)
            r=json.loads(p.stdout)
            self.assertEqual(r["scope"],"supplied_rows_only")
            self.assertTrue(r["inverse_verified"])
            self.assertFalse(r["source_completeness_verified"])
            self.assertEqual(r["custody"]["before"]["source_length"],len(b))
            self.assertEqual(r["custody"]["after"]["source_length"],len(a))

    def test_random_independent_typed_multiset(self):
        rng=random.Random(207)
        for _ in range(100):
            def rows():return [{"id":rng.choice([True,1,1.0,"1",2,False]),"v":rng.choice([None,1,1.0,"x"])}
                               for _ in range(rng.randrange(8))]
            b,a=rows(),rows()
            x=subject.workflow(**spec(jsonl(b),jsonl(a)))
            self.assertEqual(x["replay"]["reconstructed_target_multiset_sha256"],multiset(a))
            self.assertEqual(x["replay"]["inverse_multiset_sha256"],multiset(b))
            self.assertTrue(x["target_matches_actual_accepted_after"])

    def test_invalid_cli_no_silent_drop(self):
        bad=[b'{"before_base64":"","before_base64":""}',b'\xff',b'{"policy":NaN}',b' '*(subject.MAX_BYTES+1)]
        request=spec(b'{"id":1}\n',b'{"id":2}\n')
        for k,v in [("before_base64","?"),("after_base64","Zg"),("before_base64","Zh=="),("policy","unknown"),
                    ("key_fields",[]),("key_fields",["id","id"]),("key_fields",["missing"]),("key_fields",[None]),("extra",0)]:
            bad.append(json.dumps({**request,k:v}).encode())
        for b,a in [(b'{"id":null}\n',b""),(b'{}\n',b'{"id":1}'),
                    (b'{"id":9007199254740992}\n',b'{"id":1}'),
                    (b'{"id":1}\n'*1001,b''),(b' '* (subject.MAX_RAW_BYTES+1),b"")]:
            bad.append(json.dumps(spec(b,a,"accepted-only")).encode())
        for data in bad:
            p=cli(data)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
            self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
