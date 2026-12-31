"""Generated bounded part inventories, no actual archive or private custody."""
from pathlib import Path
import hashlib
import json
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import custody_resume_fixture as c

def sha(data):return hashlib.sha256(data).hexdigest()
def pin(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
def fixture(label,n):
    parts={i:hashlib.sha256(f"generated:{label}:{i}".encode()).digest()[:12] for i in range(n)}
    manifest={"schema":"synthetic.custody.parts/1","fixture_id":"fixture."+label,
        "parts":[{"ordinal":i,"bytes":len(b),"sha256":sha(b)} for i,b in parts.items()],
        "total_bytes":sum(map(len,parts.values())),"whole_sha256":sha(b"".join(parts.values()))}
    return manifest,parts
class ResumeFixture(unittest.TestCase):
    def check(self,m,parts,trusted=None):
        r=c.inspect_fixture(m,parts,pin(m) if trusted is None else trusted)
        self.assertIs(r["durable_private_custody"],False)
        self.assertIs(r["execution_authorized"],False)
        return r
    def test_separate_501_and_404_generated_wholes(self):
        for label,n in (("base",501),("delta",404)):
            m,p=fixture(label,n)
            r=self.check(m,p)
            self.assertEqual(r["status"],"FIXTURE_WHOLE_VERIFIED")
            self.assertEqual(r["verified_parts"],n)
            self.assertEqual(r["verified_whole_sha256"],m["whole_sha256"])
            self.assertEqual(r["verified_bytes"],12*n)
    def test_partial_then_resume_rechecks_every_current_part(self):
        m,p=fixture("base",501)
        partial=dict(p);del partial[200];partial[21]=b"x"*12;partial[4]=b"short"
        r=self.check(m,partial)
        self.assertEqual(r["status"],"FIXTURE_PARTIAL")
        self.assertEqual(r["verified_parts"],498)
        self.assertEqual(r["missing_ordinals"],[200]);self.assertEqual(r["mismatched_ordinals"],[21])
        self.assertEqual(r["length_mismatch_ordinals"],[4]);self.assertIsNone(r["verified_whole_sha256"])
        r=self.check(m,p);self.assertEqual(r["status"],"FIXTURE_WHOLE_VERIFIED")
        p[17]=b"y"*12
        r=self.check(m,p);self.assertEqual(r["status"],"FIXTURE_PARTIAL");self.assertEqual(r["mismatched_ordinals"],[17])
        self.assertIsNone(r["verified_whole_sha256"])
    def test_all_valid_parts_wrong_whole_refused(self):
        m,p=fixture("delta",404);m["whole_sha256"]="0"*64
        r=self.check(m,p)
        self.assertEqual(r["status"],"FIXTURE_WHOLE_MISMATCH")
        self.assertEqual(r["verified_parts"],404);self.assertIsNone(r["verified_whole_sha256"])
    def test_shuffled_observation_order_does_not_change_whole(self):
        m,p=fixture("base",501);r=self.check(m,dict(reversed(list(p.items()))))
        self.assertEqual(r["verified_whole_sha256"],m["whole_sha256"])
    def test_wrong_pin_or_reordered_manifest_refused(self):
        m,p=fixture("base",3);old=pin(m)
        self.assertEqual(c.inspect_fixture(m,p,None)["status"],"REFUSED")
        m["parts"].reverse()
        self.assertEqual(self.check(m,p,old)["status"],"REFUSED")
        self.assertEqual(self.check(m,p)["status"],"REFUSED")
    def test_duplicate_missing_or_fractional_ordinal_refused(self):
        for ordinal in (0,2,True,1.0):
            m,p=fixture("base",2);m["parts"][1]["ordinal"]=ordinal
            self.assertEqual(self.check(m,p)["status"],"REFUSED")
    def test_cross_fixture_part_substitution_detected(self):
        m,p=fixture("base",3);other,q=fixture("delta",3)
        p[1]=q[1]
        r=self.check(m,p);self.assertEqual(r["mismatched_ordinals"],[1]);self.assertIsNone(r["verified_whole_sha256"])
    def test_unexpected_or_nonbytes_observations_refused(self):
        m,p=fixture("base",2)
        for observed in (dict(p,unexpected=b"x"),{**p,2:b"x"},{0:bytearray(p[0]),1:p[1]},{True:p[0]}):
            self.assertEqual(self.check(m,observed)["status"],"REFUSED")
    def test_nonfixture_and_manifest_budget_denied(self):
        for edit in ("actual","oversize","bool_size"):
            m,p=fixture("base",3)
            if edit=="actual":m["fixture_id"]="real.archive"
            elif edit=="oversize":m["parts"][1]["bytes"]=c.MAX_PART_BYTES+1
            else:m["total_bytes"]=True
            self.assertEqual(self.check(m,p)["status"],"REFUSED")
