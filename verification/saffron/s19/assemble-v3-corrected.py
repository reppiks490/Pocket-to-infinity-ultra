"""Deterministic reviewed Saffron capsule; exact member allowlist and clean replay."""
from pathlib import Path
import hashlib,json,zipfile,tempfile,subprocess,sys
import replay
ROOT=Path(__file__).resolve().parent
META={"MANIFEST.json":"646952f16e749bc3f5afd2c7debad625a7f79d16d939b8ba18fb11a09f6bceb8",
      "replay.py":"4950c9a1fbcf5d560d8008cae0ac0a8ade82e29f0529eccae8ac99f2ba141509",
      "START-HERE.md":"6cb17ae4fb31ea0192aedb42ac919679c016b1d68f6ca9093a6bc28897a9581f"}
def sha(b):return hashlib.sha256(b).hexdigest()
def build(path,expected):
    with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_STORED) as z:
        for name,h in sorted(expected.items()):
            b=(ROOT/name).read_bytes();assert sha(b)==h,name
            z.writestr(zipfile.ZipInfo(name,(2026,12,31,0,0,0)),b)
def main():
    rows=replay.check_source(ROOT)
    expected={r["member"]:r["sha256"] for r in rows}|META
    assert len(expected)==81
    out=ROOT/"Saffron-V3-Corrected-12-Tools.zip"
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
                      "workflows":json.loads(result),"grade":"same environment clean temporary extraction; not clean machine, native host or deployment"},indent=2,sort_keys=True))
if __name__=="__main__":main()
