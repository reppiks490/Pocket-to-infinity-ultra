"""Build and verify a fixed, reviewed Saffron V3 capsule from named inputs."""
import hashlib,json,sys,subprocess,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS={
"text":("b85720b849919f499ace9a8aaff570e71e88e218","portable_saffron/s10/text_budget_matrix/"),
"outline":("aa291f88ce6e0ac978e228e8912bb3a526a27bbb","portable_saffron/s13/document_outline/"),
"contrast":("c411ac722a70c841de8c3a00a7ef34b12c096811","portable_saffron/s16/contrast_matrix/"),
"oracle":("469a9d249769e4241937d5aec339a27e214ba0f2","")
}
EXPECTED={
"text/README.md":"35ae27e2a7e2197a3a61277200a06beef2bdd30a760493f6d543f5899f2e43e6",
"text/example-input.json":"ed5e97e65c7188705dc72ff9a8f08a43074ff90dfb69ece4d879e297656955dc",
"text/example-output.json":"c03be062ede2ae03191992c7d295b45642dd87ac758183f5fa400d3fc8f3d93e",
"text/test_text_budget_matrix.py":"050f51f2c37948564d0d30a3016d7df5f4875fdea5d18905a574d6ac2f018efa",
"text/text_budget_matrix.py":"3ab1ec369408de6d1ea715441290c6ee36e4382d94faa8aea78a6c9a648623c4",
"outline/README.md":"1e098b832efc9f8c008d105fcd795330143861556e86052efb76ac063b29d422",
"outline/example-output.json":"fd8b80f0ab7b18b18ffca30976f1af7c35065632690793f66beacae9fc109cf2",
"outline/example.md":"5a9fbded040d5a6b7d4b0bdb6132712a99a41b79238eb8b49a3e3173659faa24",
"outline/outline.py":"1fa7c23d390851500d8b05c153b10615bcd928a291772ac1d8273b639e48c3c9",
"outline/test_outline.py":"e5665bf363fe3372c4f05a2d0a7d789fbcc9e5ecac2bf98af9446648de60aa12",
"contrast/README.md":"57c14b6f0bcbb385fd6db66791571e2d6f54eccb686f5e06309d3fc60f7965b7",
"contrast/example-output.json":"084f18f16ffcdfe369860a5c869e65213a09a3cbc890a30f62548a0ab7c1d150",
"contrast/example.json":"d371abea99c745b0a8de6369337e7fc65e63b67f65ddf49da63a898a12fa1407",
"contrast/palette.py":"ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021",
"contrast/test_palette.py":"7ffa55ba2a97f3f94ad628fd74210845792e47080aec2688674cde3e78966801",
"oracle/oracle.mjs":"0ed0fa6d04f7585534ab8e3de0fe4c7697f0c1155915136c73f34d268edf7b6d",
"oracle/receipt.json":"f3f63d17a01d861978827144ea179c46e4b397b8dc269f2df6327bfac7554e33",
"oracle/verify.py":"264d72c51f3fc067bccc82e5cc198950af04fcc2544e558892cbf5d86c153afb"}
ORACLE={"oracle.mjs":"verification/saffron/s18/contrast-oracle.mjs","verify.py":"verification/saffron/s18/verify-contrast-oracle.py","receipt.json":"evidence/saffron/s18/contrast-oracle-receipt.json"}
def sha(b): return hashlib.sha256(b).hexdigest()
def manifest():
    rows=[]
    for name,digest in sorted(EXPECTED.items()):
        group,file=name.split("/")
        pin,prefix=PINS[group]
        rows.append({"member":name,"source_pin":pin,"source_path":ORACLE[file] if group=="oracle" else prefix+file,"sha256":digest})
    return (json.dumps({"repository":"reppiks490/Pocket-to-infinity-ultra","provenance":"original Saffron source and synthetic fixtures; no third-party packages or separate license claim","files":rows},indent=2,sort_keys=True)+"\n").encode()
def verify_manifest(raw):
    if raw!=manifest(): raise ValueError("manifest differs from fixed reviewed source pins")
def make_zip(path):
    with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_STORED) as z:
        for name,h in sorted(EXPECTED.items()):
            raw=(ROOT/name).read_bytes()
            if sha(raw)!=h: raise ValueError("source differs: "+name)
            z.writestr(zipfile.ZipInfo(name,(2026,12,31,0,0,0)),raw)
        z.writestr(zipfile.ZipInfo("MANIFEST.json",(2026,12,31,0,0,0)),manifest())
def replay(path):
    with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)
        assert len(z.namelist())==len(EXPECTED)+1 and set(z.namelist())==set(EXPECTED)|{"MANIFEST.json"}
        assert z.testzip() is None
        verify_manifest(z.read("MANIFEST.json"))
        for name,h in EXPECTED.items():
            raw=z.read(name)
            assert sha(raw)==h
            p=dest/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(raw)
        for group,test,script,ex in [
            ("text","test_text_budget_matrix.py","text_budget_matrix.py","example-input.json"),
            ("outline","test_outline.py","outline.py","example.md"),
            ("contrast","test_palette.py","palette.py","example.json")]:
            d=dest/group
            subprocess.run([sys.executable,"-m","unittest","-q",test],cwd=d,check=True)
            assert subprocess.check_output([sys.executable,script],cwd=d,input=(d/ex).read_bytes())==(d/"example-output.json").read_bytes()
        d=dest/"oracle"
        (d/"palette.py").write_bytes((dest/"contrast/palette.py").read_bytes())
        assert subprocess.check_output([sys.executable,"verify.py"],cwd=d)==(d/"receipt.json").read_bytes()
def main():
    out=ROOT/"Saffron-V3-First-Three.zip"
    make_zip(out)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"repeat.zip";make_zip(p);assert p.read_bytes()==out.read_bytes()
    replay(out)
    try: verify_manifest(manifest()+b" ")
    except ValueError: pass
    else: raise AssertionError("altered manifest accepted")
    (ROOT/"MANIFEST.json").write_bytes(manifest())
    print(json.dumps({"archive_sha256":sha(out.read_bytes()),"archive_bytes":out.stat().st_size,"manifest_sha256":sha(manifest()),"source_members":len(EXPECTED),"unit_tests":23,"examples_exact":3,"oracle_comparisons":8,"oracle_receipt_exact":True,"deterministic_zip":True,"altered_manifest_refused":True,"grade":"clean isolated scratch, same cloud environment; not clean machine/native Pocket"},indent=2,sort_keys=True))
if __name__=="__main__": main()
