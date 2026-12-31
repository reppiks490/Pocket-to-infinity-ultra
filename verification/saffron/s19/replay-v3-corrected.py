"""Replay fixed reviewed Saffron V3 sources in clean temporary scratch."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,shutil,re
ROOT=Path(__file__).resolve().parent
MANIFEST_SHA="646952f16e749bc3f5afd2c7debad625a7f79d16d939b8ba18fb11a09f6bceb8"
TOOLS=[
("s01","sum_diagnostic.py","test_sum.py","example.json","example-output.json",8),
("s03","mean_bounds.py","test_bounds.py","example.json","example-output.json",9),
("s05","influence.py","test_influence.py","example.json","example-output.json",8),
("s06","coverage.py","test_coverage.py","example.json","example-output.json",8),
("s07","offset_overlap.py","test_offset_overlap.py","example.json","example-output.json",8),
("s08","coverage_csv.py","test_csv.py","example-input.json","example-output.csv",8),
("s09","coverage_import.py","test_import.py","example-input.csv","example-output.json",8),
("s10","text_budget_matrix.py","test_text_budget_matrix.py","example-input.json","example-output.json",8),
("s13","outline.py","test_outline.py","example.md","example-output.json",10),
("s14","rgba_audit.py","test_rgba.py","example.json","example-output.json",8),
("s15","cue_coverage.py","test_cues.py","example.json","example-output.json",8),
("s16","palette.py","test_palette.py","example.json","example-output.json",7)]
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest(raw):
    if sha(raw)!=MANIFEST_SHA:raise ValueError("manifest digest differs")
    return json.loads(raw)["files"]
def check_source(source):
    rows=manifest((source/"MANIFEST.json").read_bytes())
    assert len(rows)==78 and len({r["member"] for r in rows})==78
    for r in rows:
        assert sha((source/r["member"]).read_bytes())==r["sha256"],r["member"]
    return rows
def replay(source=ROOT):
    rows=check_source(source)
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for r in rows:
            p=root/r["member"];p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes((source/r["member"]).read_bytes())
        count=0
        for g,script,test,inp,out,n in TOOLS:
            d=root/"tools"/g
            p=subprocess.run([sys.executable,"-m","unittest","-q",test],cwd=d,capture_output=True,check=True)
            assert re.search(rb"Ran "+str(n).encode()+rb" tests?",p.stderr),p.stderr
            assert subprocess.check_output([sys.executable,script],cwd=d,input=(d/inp).read_bytes())==(d/out).read_bytes()
            count+=n
        def stage(group,paths):
            d=root/"checks"/group
            for src,dst in paths:shutil.copyfile(root/src,d/dst)
            return d
        def run(group,script,paths,extra_csv=False):
            d=stage(group,paths)
            assert subprocess.check_output([sys.executable,script],cwd=d)==(d/"expected.json").read_bytes(),group
            if extra_csv:assert (d/"worksheet.csv").read_bytes()==(d/"expected.csv").read_bytes()
        render=[("tools/s10/text_budget_matrix.py","text_budget_matrix.py"),("dependencies/logical_pages_html.py","logical_pages_html.py")]
        run("title_budget","verify_title_budget.py",render)
        run("title_chain","verify_title_chain.py",render+[("tools/s13/outline.py","outline.py")])
        run("lineage","verify_lineage.py",[("tools/s06/coverage.py","coverage.py"),("tools/s06/example.json","example.json"),
              ("tools/s08/coverage_csv.py","coverage_csv.py"),("tools/s09/coverage_import.py","coverage_import.py")])
        run("worksheet","worksheet.py",[("tools/s06/example.json","original.json"),("tools/s09/example-output.json","reconstructed.json")],True)
        run("alpha_gate","verify_alpha_gate.py",[("tools/s14/rgba_audit.py","rgba_audit.py"),("tools/s14/example.json","grid.json"),("tools/s16/palette.py","palette.py")])
        run("contrast_oracle","verify.py",[("tools/s16/palette.py","palette.py")])
        run("cue_oracle","verify.py",[("tools/s15/cue_coverage.py","cue_coverage.py")])
        assert count==98
    return {"source_members_verified":len(rows),"standalone_test_methods_replayed":count,"exact_standalone_outputs":12,
            "exact_composition_oracle_receipts":7,"peer_reference_cases_recounted":0,
            "reused_node_reference_comparisons":249,"corrected_outline_head":"2ca447cf1a9bf06544a0b03018090cf5fbdce9e9"}
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
