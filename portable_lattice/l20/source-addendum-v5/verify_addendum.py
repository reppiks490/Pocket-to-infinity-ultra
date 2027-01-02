"""Validate one fixed, immutable originals; optionally replay literal safe test entrypoints."""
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
PRIOR_M = {"pr":150,"commit":"4f50266da288b77489a05532d6b65168b3f22abe","path":"portable_lattice/l20/source-addendum-v4/Pocket-Lattice-L20-M-source-addendum-v4.zip","sha256":"8be497b9ccdd39c4e2c170d28d3a37aaee15b358903be5278d2ff689d0e374e8","git_blob":"7bf5e6387433831b6bd576df0a8947e0ebce4ea0","bytes":35619,"methods":9,"fixtures":2}
PINS = (
 ("L09-E",125,"0279a24b9c86bebe2bc49506a14c05a697f24d19","portable_lattice/l09/js-variable-capacity","Pocket-Lattice-L09-E-js-variable-capacity-source.zip","4157d652359a3eb76d4433b858ec1045fb4f5d423ae135301264128fc217fb8b","782ff736a0508d10e2007e346b9a5e7dfa7d8cb6",32395,5,16),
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
        sumfile=dir_+"/SHA256SUMS"
        lines=entries[sumfile].decode("ascii").splitlines()
        sums={line.split("  ",1)[1]:line.split("  ",1)[0] for line in lines};require(len(sums)==len(lines),"duplicate member checksums");skipped={sumfile}
        require(set(sums)==set(entries)-skipped,mid+" member checksum coverage")
        require(all(sha(entries[k])==v for k,v in sums.items()),mid+" member checksums")
        rows.append({"mission":mid,"pr":pr,"commit":commit,"path":dir_+"/"+name,"archive":name,"sha256":h,"git_blob":g,"bytes":n,"methods":methods,"fixtures":1,"files":[{"path":k,"bytes":len(v),"sha256":sha(v)} for k,v in sorted(entries.items())]})
        extracted.append(entries)
    result={"mission":"L20-N","baseline_reference":BASE,"prior_addendum_reference":PRIOR_ADDENDUM,"prior_m_reference":PRIOR_M,"added_methods":5,"added_fixtures":1,"combined_distinct_methods":674,"combined_fixed_fixtures":76,"archive_count":1,"member_count":16,"sources":rows,"matrix_included":False,"prior_archive_embedded":False}
    require(sum(r["methods"] for r in rows)==5,"method sum")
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
            tests=run(["node","--test","--test-reporter=tap",d+"/test_variable.mjs"],root)
            require(re.search(rb"(?m)^# tests 5\r?$",tests.stdout) and re.search(rb"(?m)^# pass 5\r?$",tests.stdout),"L09 methods")
            parity=run([sys.executable,"-I","-B",d+"/parity.py"],root)
            require(not parity.stderr and parity.stdout==entries[d+"/parity.expected.json"],"L09 exact parity receipt")
            q=json.loads(parity.stdout)
            require(q["positive_exact_both_cli_cases"]==133 and q["negative_refusals"]==9 and q["independent_segment_checks"]==1271,"L09 parity counts")
            extra={"valid_dual_cli_cases":133,"exact_refusal_cases":9,"independent_segment_checks":1271,"parity_receipt_sha256":sha(parity.stdout)}
            require(all((root/k).read_bytes()==v for k,v in entries.items()),mid+" source mutation")
            receipts.append({"mission":mid,"methods":pin[-2],"fixture_sha256":sha(fixture.stdout),"additional_controls_not_methods":extra,"status":"PASS"})
    return {"mission":"L20-N","status":"PASS","methods_replayed":5,"fixtures_replayed":1,"sources":receipts}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rerun",action="store_true");ap.add_argument("--baseline",type=Path,help="optional separately obtained exact L20-I original");ap.add_argument("--prior-addendum",type=Path,help="optional independently obtained exact L20-L");ap.add_argument("--prior-m",type=Path,help="optional independently obtained exact L20-M");a=ap.parse_args()
    manifest,entries=inventory()
    require(canonical(manifest).encode()==(HERE/"SOURCE_MANIFEST.json").read_bytes(),"exact manifest")
    if a.baseline:
        b=a.baseline.read_bytes();require((len(b),sha(b),blob(b))==(BASE["bytes"],BASE["sha256"],BASE["git_blob"]),"baseline archive mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"baseline CRC")
    if a.prior_addendum:
        b=a.prior_addendum.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_ADDENDUM["bytes"],PRIOR_ADDENDUM["sha256"],PRIOR_ADDENDUM["git_blob"]),"prior addendum mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior addendum CRC")
    if a.prior_m:
        b=a.prior_m.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_M["bytes"],PRIOR_M["sha256"],PRIOR_M["git_blob"]),"prior M mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior M CRC")
    if a.rerun:
        receipt=canonical(rerun(entries)).encode()
        require(receipt==(HERE/"replay.expected.json").read_bytes(),"exact replay receipt")
        sys.stdout.buffer.write(receipt)
    else:
        print(canonical({"mission":"L20-N","status":"PASS","source_manifest_sha256":sha((HERE/"SOURCE_MANIFEST.json").read_bytes()),"sources":1,"members":16,"baseline_checked":bool(a.baseline),"prior_addendum_checked":bool(a.prior_addendum),"prior_m_checked":bool(a.prior_m)}),end="")
if __name__=="__main__": main()
