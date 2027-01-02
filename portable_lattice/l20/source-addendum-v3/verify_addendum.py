"""Validate three fixed, immutable originals; optionally replay literal safe test entrypoints."""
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
PINS = (
 ("L02-F",85,"e4cf71bb81aa5fc7be052a0bd014dc7fb5c9bd2e","portable_lattice/l02/js-replay","Pocket-Lattice-L02-F-js-replay-source.zip","5afc185aee9f6a78efa0ff8799f2884441c521aab1e4e0f9a1748b18d665ce85","9e4039271b9d686ca5e2d40611a25cbc42b4c626",29065,5,15),
 ("L05-D",111,"c708379439a8ac09ff37983ac581d1dfad1da86f","portable_lattice/l05/js-continuity","Pocket-Lattice-L05-D-source.zip","bbfee63f24c12dfba05a88df993e287ad2175775bd6cccf2d792889589e4ebcf","6d1893fdf17b203680e340a1e3be8eceec3dedd2",15402,4,11),
 ("L07-D",123,"bcb1a4b68e21adc02f5ff807b96fe3c27f3227f8","portable_lattice/l07/js-impact","Pocket-Lattice-L07-D-js-source.zip","a8d3199fae8d3a1be427c8269c4ebe866078851bd430374bac9d5ee70e5ba487","35e59022af080470353a5c2bdb4a58773837b42b",28571,4,10),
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
        if mid=="L05-D":
            sums=json.loads(entries["MANIFEST.json"])["files"]; skipped={"MANIFEST.json"}
        else:
            sumfile=dir_+"/SHA256SUMS" if mid=="L02-F" else "SHA256SUMS"
            lines=entries[sumfile].decode("ascii").splitlines()
            sums={line.split("  ",1)[1]:line.split("  ",1)[0] for line in lines};require(len(sums)==len(lines),"duplicate member checksums");skipped={sumfile}
        require(set(sums)==set(entries)-skipped,mid+" member checksum coverage")
        require(all(sha(entries[k])==v for k,v in sums.items()),mid+" member checksums")
        rows.append({"mission":mid,"pr":pr,"commit":commit,"path":dir_+"/"+name,"archive":name,"sha256":h,"git_blob":g,"bytes":n,"methods":methods,"fixtures":1,"files":[{"path":k,"bytes":len(v),"sha256":sha(v)} for k,v in sorted(entries.items())]})
        extracted.append(entries)
    result={"mission":"L20-L","baseline_reference":BASE,"added_methods":13,"added_fixtures":3,"combined_distinct_methods":660,"combined_fixed_fixtures":73,"archive_count":3,"member_count":36,"sources":rows,"matrix_included":False,"prior_archive_embedded":False}
    require(sum(r["methods"] for r in rows)==13,"method sum")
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
            if mid=="L02-F":
                tests=run(["node","--test","--test-reporter=tap",d+"/test_replay.mjs"],root)
                require(re.search(rb"(?m)^# tests 5\r?$",tests.stdout) and re.search(rb"(?m)^# pass 5\r?$",tests.stdout),"L02 methods")
                parity=run([sys.executable,"-I","-B",d+"/parity.py"],root)
                require(not parity.stderr and parity.stdout==entries[d+"/parity.expected.json"],"L02 parity receipt")
                extra={"positive_exact_cli_cases":133,"negative_js_refusals":9,"parity_receipt_sha256":sha(parity.stdout)}
            elif mid=="L05-D":
                tests=run(["node","--test","--test-reporter=tap",d+"/test.mjs"],root)
                require(re.search(rb"(?m)^# tests 4\r?$",tests.stdout) and re.search(rb"(?m)^# pass 4\r?$",tests.stdout),"L05 methods")
                parity=run([sys.executable,"-B",d+"/parity.py"],root)
                extra={"valid_pairs":126,"refused_pairs":16,"independent_brute_cases":120,"total_pairs":142}
                require(not parity.stderr and json.loads(parity.stdout)==extra,"L05 parity receipt")
            else:
                tests=run([sys.executable,"-B",d+"/test_parity.py"],root)
                require(re.search(rb"(?m)^Ran 4 tests in ",tests.stderr) and re.search(rb"(?m)^OK\r?$",tests.stderr),"L07 methods")
                extra={"paired_valid_cases":117,"paired_invalid_cases":12,"unsupported_numeric_cases":4}
            require(all((root/k).read_bytes()==v for k,v in entries.items()),mid+" source mutation")
            receipts.append({"mission":mid,"methods":pin[-2],"fixture_sha256":sha(fixture.stdout),"additional_controls_not_methods":extra,"status":"PASS"})
    return {"mission":"L20-L","status":"PASS","methods_replayed":13,"fixtures_replayed":3,"sources":receipts}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rerun",action="store_true");ap.add_argument("--baseline",type=Path,help="optional separately obtained exact L20-I original");a=ap.parse_args()
    manifest,entries=inventory()
    require(canonical(manifest).encode()==(HERE/"SOURCE_MANIFEST.json").read_bytes(),"exact manifest")
    if a.baseline:
        b=a.baseline.read_bytes();require((len(b),sha(b),blob(b))==(BASE["bytes"],BASE["sha256"],BASE["git_blob"]),"baseline archive mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"baseline CRC")
    if a.rerun:
        receipt=canonical(rerun(entries)).encode()
        require(receipt==(HERE/"replay.expected.json").read_bytes(),"exact replay receipt")
        sys.stdout.buffer.write(receipt)
    else:
        print(canonical({"mission":"L20-L","status":"PASS","source_manifest_sha256":sha((HERE/"SOURCE_MANIFEST.json").read_bytes()),"sources":3,"members":36,"baseline_checked":bool(a.baseline)}),end="")
if __name__=="__main__": main()
