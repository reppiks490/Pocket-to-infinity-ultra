"""Verify only the exact locally generated and committed reviewed interval capsule."""
import base64,hashlib,io,json,platform,subprocess,tempfile,zipfile
from pathlib import Path
expected="4091376a288a9c72427169241d3d14feb19c0f32fab3012cd00afc9e628d56b7"
def sha(b):return hashlib.sha256(b).hexdigest()
raw=base64.b64decode(Path("bounds-source.zip.b64").read_text().strip(),validate=True)
assert len(raw)==14999 and sha(raw)==expected
assert sha(raw+b"0")!=expected
m=json.loads(Path("expected-manifest.json").read_bytes())
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert z.testzip() is None
    names=["MANIFEST.json"]+[f["name"] for f in m["files"]]
    assert sorted(z.namelist())==sorted(names)
    assert z.read("MANIFEST.json")==Path("expected-manifest.json").read_bytes()
    with tempfile.TemporaryDirectory(prefix="saffron-bounds-replay-") as folder:
        root=Path(folder)
        for row in m["files"]:
            b=z.read(row["name"]);assert sha(b)==row["sha256"]
            dest=root/row["name"];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        original=(root/"bounds-hosts-result.json").read_bytes()
        actual=subprocess.check_output(["python3","-B","verify-bounds-hosts.py"],cwd=root,timeout=30)
        assert actual==original
        res=json.loads(actual);cases=res["cases"];assert len(cases)==7
        print(json.dumps(dict(archive_sha256=sha(raw),archive_bytes=len(raw),members=len(names),manifest=m,python=platform.python_version(),replay_sha256=sha(actual),byte_identical=True,cases=[dict(id=x["id"],status=x["status"],reused=True) for x in cases],not_run=res["not_run"],negative_control="changed archive byte detected",limits="All seven are replays; no new unique inputs, native registry or deployment."),indent=2,sort_keys=True))
