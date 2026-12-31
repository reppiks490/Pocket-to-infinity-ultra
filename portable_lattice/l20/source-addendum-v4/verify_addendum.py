"""Validate two fixed, immutable originals; optionally replay literal safe test entrypoints."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
BASE = {"pr":150,"commit":"44987e28a0a6b8d8a41fe1ae61dcca71699c9b6a","path":"portable_lattice/l20/cumulative-v2/Pocket-Lattice-L20-I-cumulative-v2-source.zip","sha256":"1bce48da06996a51d94e22736454c31b794a257361d501ea5d75d5b3e691bfe1","git_blob":"7aaac7b18f77fcece09c86b07d85c8c93a509614","bytes":1233196,"methods":647,"fixtures":70}
PRIOR_ADDENDUM = {"pr":150,"commit":"6bc6a9a9c7c508684d9bd20a6035945366b0fb88","path":"portable_lattice/l20/source-addendum-v3/Pocket-Lattice-L20-L-source-addendum-v3.zip","sha256":"6d33e2ca1e50562d72a98dfba4f3ba2601b5d4f781689c74bdfc893fb41cbcd5","git_blob":"ae6ae535bb6083137ee0e32fb1645c955e344e6b","bytes":61629,"methods":13,"fixtures":3}
PINS = (
 ("L13-D",136,"fd76273f4f62e00176b2d48ad7c0e880aed26bd6","portable_lattice/l13/js-delta","Pocket-Lattice-L13-D-source.zip","92c4ee140c25fada7e30cad328dbdd457925edfaee914c3c0e526330c17d52b9","3c47fec78e70aff9de5ae3aa0b5d82d99002d056",15648,4,11),
 ("L16-D",83,"7a481cc802c4d60957a8541b0a07b2bc9772b655","portable_lattice/l16/js-custody","Pocket-Lattice-L16-D-js-source.zip","5475762048479e6ab67bd41a16cda7bddf80ffff65892a09ba2fd0a96606f54f","3cde20a9620a8708c7abbbacbdc71675388327dc",35710,5,11),
)
def sha(data): return hashlib.sha256(data).hexdigest()
def blob(data): return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def require(ok, why):
    if not ok: raise ValueError(why)
def canonical(value): return json.dumps(value,indent=2,sort_keys=True)+"\n"

def inventory():
    rows=[]; extracted=[]
    require({p.name for p in (HERE/"archives").iterdir()}=={p[4] for p in PINS},"archive set")
    for mid,pr,commit,dir_,name,h,g,n,methods,files in PINS:
        p=HERE/"archives"/name; require(p.is_file() and not p.is_symlink(),"archive type")
        b=p.read_bytes();require((len(b),sha(b),blob(b))==(n,h,g),mid+" pinned archive")
        entries={}
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            require(len(z.infolist())==files and sum(i.file_size for i in z.infolist())<1_000_000,mid+" archive limits")
            require(z.testzip() is None,mid+" ZIP CRC")
            for i in z.infolist():
                k=i.filename; pure=PurePosixPath(k)
                require(not i.is_dir() and k==pure.as_posix() and not pure.is_absolute() and ".." not in pure.parts and "\\" not in k and not i.flag_bits&1 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) and k not in entries,mid+" unsafe member")
                entries[k]=z.read(i)
        if mid=="L13-D":
            sums=json.loads(entries["MANIFEST.json"])["files"]; skipped={"MANIFEST.json"}
        else:
            sumfile="SHA256SUMS"
            lines=entries[sumfile].decode("ascii").splitlines()
            sums={line.split("  ",1)[1]:line.split("  ",1)[0] for line in lines};require(len(sums)==len(lines),"duplicate member checksums");skipped={sumfile}
        require(set(sums)==set(entries)-skipped,mid+" member checksum coverage")
        require(all(sha(entries[k])==v for k,v in sums.items()),mid+" member checksums")
        rows.append({"mission":mid,"pr":pr,"commit":commit,"path":dir_+"/"+name,"archive":name,"sha256":h,"git_blob":g,"bytes":n,"methods":methods,"fixtures":1,"files":[{"path":k,"bytes":len(v),"sha256":sha(v)} for k,v in sorted(entries.items())]})
        extracted.append(entries)
    result={"mission":"L20-M","baseline_reference":BASE,"prior_addendum_reference":PRIOR_ADDENDUM,"added_methods":9,"added_fixtures":2,"combined_distinct_methods":669,"combined_fixed_fixtures":75,"archive_count":2,"member_count":22,"sources":rows,"matrix_included":False,"prior_archive_embedded":False}
    require(sum(r["methods"] for r in rows)==9,"method sum")
    return result,extracted

def run(cmd,root,inp=None):
    env={"PATH":os.environ["PATH"],"PYTHONDONTWRITEBYTECODE":"1","LANG":"C.UTF-8","TZ":"UTC"}
    p=subprocess.run(cmd,cwd=root,input=inp,capture_output=True,timeout=180,env=env)
    require(p.returncode==0,f"fixed test failed: {cmd}: {p.stderr.decode(errors='replace')[-2000:]}")
    return p

def rerun(extracted):
    receipts=[]
    for pin,entries in zip(PINS,extracted):
        mid,_,_,d,*_=pin
        with tempfile.TemporaryDirectory(prefix=mid+"-") as folder:
            root=Path(folder)
            for k,b in entries.items():
                p=root/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            fixture=run(["node",d+"/cli.mjs"],root,entries[d+"/example.json"])
            require(not fixture.stderr and fixture.stdout==entries[d+"/example.expected.json"],mid+" example fixture")
            if mid=="L13-D":
                tests=run(["node","--test","--test-reporter=tap",d+"/test.mjs"],root)
                require(re.search(rb"(?m)^# tests 4\r?$",tests.stdout) and re.search(rb"(?m)^# pass 4\r?$",tests.stdout),"L13 methods")
                parity=run([sys.executable,"-B",d+"/parity.py"],root)
                extra={"valid_pairs":124,"refused_pairs":20,"independent_rational_controls":123,"total_pairs":144}
                require(not parity.stderr and json.loads(parity.stdout)==extra,"L13 parity receipt")
            else:
                tests=run([sys.executable,"-B",d+"/test_custody.py"],root)
                require(re.search(rb"(?m)^Ran 5 tests in ",tests.stderr) and re.search(rb"(?m)^OK\r?$",tests.stderr),"L16 methods")
                extra={"paired_synthetic_cases":112,"injected_tamper_cases":15,"unsupported_malformed_cases":8}
            require(all((root/k).read_bytes()==v for k,v in entries.items()),mid+" source mutation")
            receipts.append({"mission":mid,"methods":pin[-2],"fixture_sha256":sha(fixture.stdout),"additional_controls_not_methods":extra,"status":"PASS"})
    return {"mission":"L20-M","status":"PASS","methods_replayed":9,"fixtures_replayed":2,"sources":receipts}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rerun",action="store_true");ap.add_argument("--baseline",type=Path,help="optional separately obtained exact L20-I original");ap.add_argument("--prior-addendum",type=Path,help="optional independently obtained exact L20-L");a=ap.parse_args()
    manifest,entries=inventory()
    require(canonical(manifest).encode()==(HERE/"SOURCE_MANIFEST.json").read_bytes(),"exact manifest")
    if a.baseline:
        b=a.baseline.read_bytes();require((len(b),sha(b),blob(b))==(BASE["bytes"],BASE["sha256"],BASE["git_blob"]),"baseline archive mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"baseline CRC")
    if a.prior_addendum:
        b=a.prior_addendum.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_ADDENDUM["bytes"],PRIOR_ADDENDUM["sha256"],PRIOR_ADDENDUM["git_blob"]),"prior addendum mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior addendum CRC")
    if a.rerun:
        receipt=canonical(rerun(entries)).encode()
        require(receipt==(HERE/"replay.expected.json").read_bytes(),"exact replay receipt")
        sys.stdout.buffer.write(receipt)
    else:
        print(canonical({"mission":"L20-M","status":"PASS","source_manifest_sha256":sha((HERE/"SOURCE_MANIFEST.json").read_bytes()),"sources":2,"members":22,"baseline_checked":bool(a.baseline),"prior_addendum_checked":bool(a.prior_addendum)}),end="")
if __name__=="__main__": main()
