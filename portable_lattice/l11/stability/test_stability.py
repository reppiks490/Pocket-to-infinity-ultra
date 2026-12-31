import json,hashlib,subprocess,sys,unittest,copy
from portable_lattice.l11.stability.stability_audit import audit,MAX_ROWS,MAX_INPUT_BYTES
SALT="synthetic-雪"
PARTS=[{"partition":"b","weight":3},{"partition":"a","weight":1}]
def oracle(group):
    # Independent fixed domain hash with cumulative threshold rather than bucket calculation.
    raw=("pocket-lattice-l11-group-v1\x00"+json.dumps([SALT,group],ensure_ascii=False,separators=(",",":"))).encode()
    h=hashlib.sha256(raw).hexdigest();bucket=int(h,16)*4
    return ("a" if bucket<2**256 else "b"),h
def row(r,g):return {"record_id":r,"group_id":g}
def spec(b,a):return {"before":b,"after":a,"salt":SALT,"partitions":PARTS}
def fixture():
    groups={label:[str(i) for i in range(100) if oracle(str(i))[0]==label] for label in ("a","b")}
    a,b=groups["a"][:2];c=groups["b"][0]
    return spec([row("stable",a),row("same_part",a),row("different",a),row("removed","gone")],[row("stable",a),row("same_part",b),row("different",c),row("added","new")])
class StabilityTests(unittest.TestCase):
    def test_movement_categories(self):
        x=fixture();y=copy.deepcopy(x);r=audit(x);self.assertEqual(x,y)
        self.assertEqual(r["records"]["stable_membership"],["stable"])
        self.assertEqual(r["records"]["moved_group_same_partition"][0]["record_id"],"same_part")
        self.assertEqual(r["records"]["moved_group_changed_partition"][0]["record_id"],"different")
        self.assertEqual(r["records"]["added"],["added"]);self.assertEqual(r["records"]["removed"],["removed"])
        self.assertEqual(r["records"]["same_group_partition_changed"],[])
    def test_oracle_all_groups(self):
        r=audit(spec([row(str(i),str(i)) for i in range(100)],[row(str(i),str(i)) for i in range(50,150)]))
        for side in ("before","after"):
            for g in r[side]["manifest"]["groups"]:
                self.assertEqual((g["partition"],g["group_sha256"]),oracle(g["group_id"]))
        self.assertEqual(r["groups"]["changed_assignment"],[])
        self.assertEqual(len(r["groups"]["shared"]),50)
    def test_add_remove_reorder_no_group_movement(self):
        x=spec([row("1","g"),row("2","g"),row("3","h")],[row("3","h"),row("2","g"),row("4","g")])
        r=audit(x);self.assertEqual(r["records"]["stable_membership"],["2","3"])
        self.assertEqual(r["groups"]["added"],[]);self.assertEqual(r["groups"]["removed"],[])
        x["before"].reverse();x["after"].reverse();self.assertEqual(r,audit(x))
    def test_group_member_counts(self):
        r=audit(spec([row("a","g")],[row("a","g"),row("b","g")]))
        self.assertEqual(r["groups"]["shared"][0]["before_records"],1);self.assertEqual(r["groups"]["shared"][0]["after_records"],2)
    def test_partition_and_digest_conservation(self):
        r=audit(fixture())
        for side in ("before","after"):
            m=r[side]["manifest"];p=r[side]["partition_witnesses"]
            self.assertEqual(sum(x["record_count"] for x in p),m["counts"]["records"]);self.assertEqual(sum(x["group_count"] for x in p),m["counts"]["groups"])
            for x in p:
                members=sorted(a["record_id"] for a in m["assignments"] if a["partition"]==x["partition"])
                raw=json.dumps(members,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
                self.assertEqual(x["record_ids_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(r["before"]["manifest"]["config_sha256"],r["after"]["manifest"]["config_sha256"])
    def test_empty_explicit_counts(self):
        r=audit(spec([],[]));self.assertEqual(r["records"]["added"],[]);self.assertEqual(r["groups"]["shared"],[])
        self.assertEqual(sum(x["record_count"] for x in r["before"]["partition_witnesses"]),0)
    def test_refuse_invalid_rows_or_config(self):
        for x in [spec([row("a","g"),row("a","h")],[]),spec([row("a",True)],[]),spec([row("a","")],[]),spec([row("a","\ud800")],[])]:
            with self.assertRaises(ValueError):audit(x)
        for bad in [[],[{"partition":"a","weight":True}],[{"partition":"a","weight":1}]*2]:
            x=fixture();x["partitions"]=bad
            with self.assertRaises(ValueError):audit(x)
        x=fixture();x["salt_after"]="other"
        with self.assertRaises(ValueError):audit(x)
    def test_bounds(self):
        with self.assertRaises(ValueError):audit(spec([row(str(i),"g") for i in range(MAX_ROWS+1)],[]))
        with self.assertRaises(ValueError):audit(spec([row("a","x"*257)],[]))
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l11.stability.stability_audit"]
        raw=json.dumps(fixture()).encode();a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

