"""Build and verify cycle18 delta with fixed reviewed member digests."""
from pathlib import Path
import hashlib,json,zipfile,tempfile,subprocess,sys
import replay
ROOT=Path(__file__).resolve().parent
META={"MANIFEST.json":"a87544e1641fded8cf7a2647cd596c44ac87dba797e04596265690c5e1acd027",
      "replay.py":"cb072633bf20a4787882712712dfe2d66348899173e227fe35075a790dc8b5de",
      "START-HERE.md":"858a8290a9a7727822919b1e0252eaf22f28f4a80b39bf759aa9d1aa4b732eb6"}
def sha(b):return hashlib.sha256(b).hexdigest()
def build(path,expected):
    with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_STORED) as z:
        for name,h in sorted(expected.items()):
            b=(ROOT/name).read_bytes();assert sha(b)==h
            z.writestr(zipfile.ZipInfo(name,(2026,12,31,0,0,0)),b)
def main():
    rows=replay.checked(ROOT);expected={r["member"]:r["sha256"] for r in rows}|META
    assert len(expected)==47
    out=ROOT/"Saffron-V3-Cycle18-Delta-5-Tools.zip"
    build(out,expected)
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t);second=temp/"second.zip";build(second,expected);assert out.read_bytes()==second.read_bytes()
        dest=temp/"reviewed";dest.mkdir()
        with zipfile.ZipFile(out) as z:
            assert len(z.namelist())==len(expected) and set(z.namelist())==set(expected) and z.testzip() is None
            for name,h in expected.items():
                b=z.read(name);assert sha(b)==h
                p=dest/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        result=subprocess.check_output([sys.executable,"replay.py"],cwd=dest)
        assert result==(ROOT/"replay-receipt.json").read_bytes()
    try:replay.manifest((ROOT/"MANIFEST.json").read_bytes()+b" ")
    except ValueError:pass
    else:raise AssertionError("altered manifest accepted")
    print(json.dumps({"archive_sha256":sha(out.read_bytes()),"archive_bytes":out.stat().st_size,"members":len(expected),
                      "manifest_sha256":META["MANIFEST.json"],"replay_sha256":sha(result),"deterministic":True,
                      "altered_manifest_refused":True,"all_member_hashes_verified":True,"clean_extraction_replay_equal":True,
                      "workflows":json.loads(result)},indent=2,sort_keys=True))
if __name__=="__main__":main()
