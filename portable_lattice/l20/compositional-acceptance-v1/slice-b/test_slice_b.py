import copy,json,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
def spec():
    return dict(source_vocab=[1,True,"1",1.0],target_vocab=["int","bool","str","real"],selected_version="v2",cardinality="one_to_one",edges=[dict(source=a,target=b,version="v2") for a,b in zip([1,True,"1",1.0],["int","bool","str","real"])])
def fixture():
    base=[dict(id="a",category=1,value=1),dict(id="b",category=True,value=2),dict(id="c",category="1",value=3),dict(id="d",category=1.0,value=4)]
    left=copy.deepcopy(base);left[0]["value"]=10;left.append(copy.deepcopy(left[2]))
    right=copy.deepcopy(base);right[1]["value"]=20;right[3]["value"]=None
    return dict(crosswalks={side:spec() for side in ("base","left","right")},parents=[dict(category=x) for x in spec()["target_vocab"]],base=base,left=left,right=right)
def call(value,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"slice_b.py")],input=raw if raw is not None else json.dumps(value).encode(),capture_output=True)
class Test(unittest.TestCase):
    def ok(self,r):
        out=call(r);self.assertEqual(out.returncode,0,out.stderr.decode());return json.loads(out.stdout)
    def refused(self,r,code):
        out=call(r);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"");self.assertEqual(json.loads(out.stderr)["error"],code)
    def test_disjoint_changes_merge_exactly(self):
        x=self.ok(fixture());self.assertEqual(x["status"],"MERGE_PREVIEW_AVAILABLE")
        self.assertEqual(x["family_count"],3)
        self.assertEqual(x["preview"]["group_counts"],dict(unchanged=0,left_only=2,right_only=2,same_change=0,conflict=0))
        self.assertEqual(sorted(x["preview"]["merged_rows"],key=lambda r:r["id"]),[dict(id="a",category="int",value=10),dict(id="b",category="bool",value=20),dict(id="c",category="str",value=3),dict(id="c",category="str",value=3),dict(id="d",category="real",value=None)])
    def test_conflict_withholds_all(self):
        r=fixture();r["right"][0]["value"]=99;x=self.ok(r)
        self.assertEqual(x["status"],"CONFLICT_WITHHELD");self.assertIsNone(x["preview"]["merged_rows"]);self.assertIsNone(x["preview"]["merged_verification"]);self.assertEqual(x["preview"]["group_counts"]["conflict"],1)
    def test_delete_modify_conflict(self):
        r=fixture();r["left"]=r["left"][1:];r["right"][0]["value"]=99;x=self.ok(r);self.assertEqual(x["status"],"CONFLICT_WITHHELD")
    def test_same_change(self):
        r=fixture();r["right"][0]["value"]=10;x=self.ok(r);self.assertEqual(x["preview"]["group_counts"]["same_change"],1)
    def test_changed_valid_mapping_refused(self):
        r=fixture();e=r["crosswalks"]["right"]["edges"];e[0]["target"],e[1]["target"]=e[1]["target"],e[0]["target"];self.refused(r,"MAPPING_CHANGED")
    def test_ambiguous_mapping_refused(self):
        r=fixture();r["crosswalks"]["right"]["edges"].append(dict(source=1,target="bool",version="v2"));self.refused(r,"CROSSWALK_GATE")
    def test_duplicate_parent_refused(self):
        r=fixture();r["parents"].append({"category":"int"});self.refused(r,"RELATIONAL_GATE")
    def test_missing_parent_refused(self):
        r=fixture();r["parents"]=r["parents"][1:];self.refused(r,"RELATIONAL_GATE")
    def test_unknown_source_refused(self):
        r=fixture();r["right"][0]["category"]="unknown";self.refused(r,"UNKNOWN_SOURCE_CATEGORY")
    def test_signed_zero_category_refused(self):
        r=fixture();r["right"][0]["category"]=-0.0;self.refused(r,"INVALID_INPUT")
    def test_duplicate_json_refused(self):
        out=call(None,b'{"base":[],"base":[]}');self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"");self.assertEqual(json.loads(out.stderr)["error"],"INVALID_INPUT")
    def test_empty_rows(self):
        r=fixture();r.update(base=[],left=[],right=[]);x=self.ok(r);self.assertEqual(x["preview"]["merged_rows"],[])
    def test_prior_receipt_not_reexecuted(self):
        x=self.ok(fixture());self.assertEqual(x["prior_external"]["executed_here"],False);self.assertEqual(x["prior_external"]["families"],6)
    def test_row_limit(self):
        r=fixture();r["base"]=[r["base"][0]]*1001;self.refused(r,"INVALID_INPUT")
    def test_dependency_tamper_refusal(self):
        root=P.parents[3]
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)
            shutil.copytree(root/"portable_lattice",q/"portable_lattice")
            dep=q/"portable_lattice/l08/crosswalk.py"
            dep.write_bytes(dep.read_bytes()+b"\n# tamper")
            cli=q/P.relative_to(root)/"slice_b.py"
            out=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"");self.assertEqual(json.loads(out.stderr)["error"],"DEPENDENCY_MISMATCH")
if __name__=="__main__":unittest.main()
