"""Replay fixed reviewed cycle-18 delta in clean temporary scratch."""
from pathlib import Path
from datetime import date,timedelta
import hashlib,json,subprocess,sys,tempfile,shutil,re
ROOT=Path(__file__).resolve().parent
MANIFEST_SHA="a87544e1641fded8cf7a2647cd596c44ac87dba797e04596265690c5e1acd027"
TOOLS=[
("s01_norm","norm_diagnostic.py","test_norm.py","example.json","example-output.json",None),
("s04_rate","rate_duration.py","test_rate.py","example.json","example-output.json",None),
("s09_compact","compact_coverage.py","test_compactor.py","example-input.json","example-output.json",None),
("s14_png","grid_png.py","test_png.py","example-input.json","example-output.json","assets/example.png"),
("s15_wav","silent_wav.py","test_wav.py","example-input.json","example-output.json","assets/example.wav")]
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest(raw):
    if sha(raw)!=MANIFEST_SHA:raise ValueError("manifest digest differs")
    return json.loads(raw)
def checked(source):
    m=manifest((source/"MANIFEST.json").read_bytes())
    rows=m["files"]+m["generated_assets"];assert len(m["files"])==42 and len(rows)==44
    assert len({r["member"] for r in rows})==44
    for r in rows:assert sha((source/r["member"]).read_bytes())==r["sha256"],r["member"]
    return rows
def replay(source=ROOT):
    rows=checked(source)
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for r in rows:
            p=root/r["member"];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((source/r["member"]).read_bytes())
        count=0
        for g,script,test,inp,out,asset in TOOLS:
            d=root/"tools"/g
            q=subprocess.run([sys.executable,"-m","unittest","-q",test],cwd=d,capture_output=True,check=True)
            assert re.search(rb"Ran 8 tests",q.stderr),q.stderr
            actual=subprocess.check_output([sys.executable,script],cwd=d,input=(d/inp).read_bytes())
            if asset:
                assert actual==(root/asset).read_bytes()
                meta=json.loads((d/out).read_bytes())
                assert sha(actual)==meta["png_sha256" if g=="s14_png" else "wav_sha256"]
            else:assert actual==(d/out).read_bytes()
            count+=8
        def run(g,script,inputs):
            d=root/"checks"/g
            for src,dest in inputs:shutil.copyfile(root/src,d/dest)
            assert subprocess.check_output([sys.executable,script],cwd=d)==(d/"expected.json").read_bytes()
        run("mean_max","verify_max_bounds.py",[("dependencies/saffron_mean_bounds.py","saffron_mean_bounds.py")])
        run("coverage_max","verify_max_coverage.py",[("dependencies/saffron_date_coverage.py","saffron_date_coverage.py")])
        run("palette_max","verify_palette_max.py",[("dependencies/saffron_palette.py","saffron_palette.py")])
        run("compact_chain","verify_compact_coverage.py",[("dependencies/saffron_date_coverage.py","coverage.py"),("dependencies/coverage_csv.py","coverage_csv.py"),("dependencies/coverage_import.py","coverage_import.py")])
        run("wav_cue","verify.py",[("tools/s15_wav/silent_wav.py","silent_wav.py"),("dependencies/cue_coverage.py","cue_coverage.py")])
        # Actual new compact adapter on original S10 16-span fixed source fixture.
        start=date(1996,1,1);n=16
        a={"start":start.isoformat(),"end":(start+timedelta(days=2*n)).isoformat(),"spans":[{"id":f"id{i:02d}"+"🙂"*124,"start":(start+timedelta(days=i)).isoformat(),"end":(start+timedelta(days=i+n)).isoformat()} for i in range(n)]}
        def direct(f,b):return subprocess.check_output([sys.executable,str(root/f)],input=b)
        raw=json.dumps(a,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        original=direct("dependencies/saffron_date_coverage.py",raw)
        small=direct("tools/s09_compact/compact_coverage.py",original)
        csv=direct("dependencies/coverage_csv.py",small)
        restored=direct("dependencies/coverage_import.py",csv)
        assert restored==original
        assert sha(small)=="7ffb895381fffab120c89d06a9f1fad3cdfeea957f2fd0e4cac868e24dc49117"
        assert sha(restored)=="8c8e57d7e04ba41c0ac8e592eb9ff308de2e5f01ec6f475358b362746303b38c"
    return {"source_members":42,"generated_assets_verified":2,"standalone_test_methods_replayed":count,
            "exact_standalone_outputs":5,"exact_composition_oracle_receipts":5,"actual_new_adapter_roundtrip_exact":True,
            "prior_cross_language_cases_replayed":24,"prior_multicolor_reference_pairs_replayed":256,
            "grade":"same environment clean scratch; not clean machine/native/physical media playback"}
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
