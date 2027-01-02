"""Validate eleven fixed, immutable originals; optionally replay literal safe test entrypoints."""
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
PRIOR_N = {"pr":150,"commit":"f9f0e1fffd08858849b63a381a384bb16b2ca3be","path":"portable_lattice/l20/source-addendum-v5/Pocket-Lattice-L20-N-source-addendum-v5.zip","sha256":"83b4bfff80dd409ac30029eb1fa65375fd829061bdde0ca908470d57590ee327","git_blob":"47382131d19455af998fc06c20c793d0cf9a2453","bytes":40709,"methods":5,"fixtures":1}
PRIOR_O = {"pr":150,"commit":"aa1e9205cf0e3195681bd8581336c232c5df2dcb","path":"portable_lattice/l20/source-addendum-v6/Pocket-Lattice-L20-O-source-addendum-v6.zip","sha256":"90cf3966c39f00acf868910a7e6f5fc8724704e725ebb210fb71b5d7cdc138f5","git_blob":"6afcf6045cc17256e4f092b6d98c5e146a979635","bytes":90657,"methods":8,"fixtures":2}
PRIOR_P = {"pr":150,"commit":"55e04a9ab2794d5ab0f322709418ffecef2c1a5e","path":"portable_lattice/l20/source-addendum-v7/Pocket-Lattice-L20-P-source-addendum-v7.zip","sha256":"56df38d0b8b78cfc0048a2cc650b08bda4d50068951a070f76bafd096fd17f17","git_blob":"2f7629e85be3eba213f6471c27b74a3ebd25ea6a","bytes":87151,"methods":8,"fixtures":2}
PRIOR_Q = {"pr":150,"commit":"b67cbbc6d5be2d688667be6a7baf9826e0b434b6","path":"portable_lattice/l20/source-addendum-v8/Pocket-Lattice-L20-Q-source-addendum-v8.zip","sha256":"4a00fc09f69e2c973047026197eec7f276ad3ceb814f76f9176a1af083721253","git_blob":"33ed229ef21b2a21dd6af50f60036bf1d2cb064c","bytes":109860,"methods":19,"fixtures":4}
PINS = (('L01-J', 72, 'e1704e3fd35d3c609216c771cfbd3e7a4949513a', 'portable_lattice/l01/js-schema', 'Pocket-Lattice-L01-J-js-source.zip', 'b22b835851072e54c46a69984855e89666d64be17fed7736170841f06d263f2b', 'eb6a5e72c540846302f774e3f058dd11244a0d8c', 22535, 6, 9), ('L02-I', 85, 'b2b3b7c99edfa1a0af6669df800170613142dc6e', 'portable_lattice/l02/js-chain', 'Pocket-Lattice-L02-I-source.zip', 'f6cb84bd647506131e7b04ba1c921ebc67796cbc0fc0d2bde2a0c2586c5e1e30', '43d5ce7fd3ab1046e216d3351d75b610f0d766b0', 31543, 4, 13), ('L03-E', 109, 'c2bb915d55fb785a0592d8beb55522b3068e1157', 'portable_lattice/l03/js-asof-grid', 'Pocket-Lattice-L03-E-js-source.zip', '041a9a5eb3876f1efbca33ffd93d6e98bb9715dfed30b237504451d1ec88eb46', '6bab2781a0d57975c4078e7e11dfc2604ed27fdd', 58175, 5, 15), ('L05-F', 111, 'b892a2e31cda2f3c0b44d1e2f4ba4137c86b784a', 'portable_lattice/l05/js-sequence', 'Pocket-Lattice-L05-F-source.zip', '32a8f5a2e184d0f50f445d6009534fe543a477d6b7d4117868102b070f9a6b4c', '9b8bf4c672eb09db7e2019823def14ea81768445', 39095, 4, 11), ('L07-F', 123, 'b9bd1150138e0e41388ea8728b711513ba09dc58', 'portable_lattice/l07/js-fk', 'Pocket-Lattice-L07-F-js-fk-source.zip', '45f72364a5a2972857fae0937df59808a6237fff34a54f8a2efcb9acc85d3d58', 'e1ff4be5bc181034a9665d9bbc0e6620cc1cdd26', 25979, 5, 14), ('L08-E', 122, 'b52b631ad6281e083175275133bcdda358ad7477', 'portable_lattice/l08/js-crosswalk', 'Pocket-Lattice-L08-E-js-source.zip', '4081a9d2c969b30f1febe10bcc4c314bd9c358d44e40c3de0844cc2dbf143fd3', '0e492ea6f499d30506abd761cda21f9feac197b7', 26424, 6, 9), ('L09-G', 125, 'c2cda96967e804e36d0c45ddd3fd9046f3013651', 'portable_lattice/l09/js-interval', 'Pocket-Lattice-L09-G-source.zip', 'b40b1188c0d1dac3a44557cced810265e3d999d2a5dc7f0faebe9ba45ec04768', '379392b2393a5c44722035241dceba011c2da6a5', 38127, 4, 11), ('L10-F', 138, '7fa9f4077ec51593dfbd1a2e8b455bdc25d12a31', 'portable_lattice/l10/js-flow', 'Pocket-Lattice-L10-F-js-flow-source.zip', 'f876befd3095dca7cdbec140d95e95aad25c65a0bd143d0ac8f0fdb72ba88f40', '80b3f2e076d8bb3d5f40f0b66c383a342a9732f8', 35336, 5, 14), ('L13-E', 136, '6d43fb3bba87c40ff2782acfa882d82dd90e35fe', 'portable_lattice/l13/js-renderer', 'Pocket-Lattice-L13-E-js-source.zip', 'b9b9ba55499e4bb5c6bf2dbe7d620f753b9fd671511859b2f45d7c64eef4afee', '17908f2e9ceda27e461db5d23d506b9342ead850', 28357, 5, 9), ('L15-E', 147, 'b71d2335c652277c394ef2c09b92d1f946ce3c12', 'portable_lattice/l15/js-exact-path', 'Pocket-Lattice-L15-E-source.zip', '3d5756747b9e63e696a296e3f11c419fadf7ca665a14b7fdee443abd6ababa41', '7ccf9a378682e6f266b4d584dbc17f66f8936783', 39714, 4, 11), ('L17-D', 146, '5f6afb75e3c669dde393c7647fa59e2427aef0a0', 'portable_lattice/l17/js-graph-audit', 'Pocket-Lattice-L17-D-source.zip', '8b828bf8771e0c2a3cf806e09bf829447d065c4c1f3d55e6ed12cd734499a30c', 'c19579a38932fb1b9d6869b70281cdb29d7e8e54', 47747, 4, 11))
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
        if mid in {"L02-I","L05-F","L09-G","L15-E","L17-D"}:
            sums=json.loads(entries["MANIFEST.json"])["files"]; skipped={"MANIFEST.json"}
        else:
            sumfile=dir_+"/SHA256SUMS" if mid in {"L07-F","L10-F"} else "SHA256SUMS"
            lines=entries[sumfile].decode("ascii").splitlines()
            sums={line.split("  ",1)[1]:line.split("  ",1)[0] for line in lines};require(len(sums)==len(lines),"duplicate member checksums");skipped={sumfile}
        require(set(sums)==set(entries)-skipped,mid+" member checksum coverage")
        require(all(sha(entries[k])==v for k,v in sums.items()),mid+" member checksums")
        rows.append({"mission":mid,"pr":pr,"commit":commit,"path":dir_+"/"+name,"archive":name,"sha256":h,"git_blob":g,"bytes":n,"methods":methods,"fixtures":1,"files":[{"path":k,"bytes":len(v),"sha256":sha(v)} for k,v in sorted(entries.items())]})
        extracted.append(entries)
    result={"mission":"L20-R","baseline_reference":BASE,"prior_addendum_reference":PRIOR_ADDENDUM,"prior_m_reference":PRIOR_M,"prior_n_reference":PRIOR_N,"prior_o_reference":PRIOR_O,"prior_p_reference":PRIOR_P,"prior_q_reference":PRIOR_Q,"added_methods":52,"added_fixtures":11,"combined_distinct_methods":761,"combined_fixed_fixtures":95,"archive_count":11,"member_count":127,"sources":rows,"matrix_included":False,"prior_archive_embedded":False}
    require(sum(r["methods"] for r in rows)==52,"method sum")
    return result,extracted

def run(cmd,root,inp=None):
    env={"PATH":os.environ["PATH"],"PYTHONDONTWRITEBYTECODE":"1","LANG":"C.UTF-8","TZ":"UTC"}
    p=subprocess.run(cmd,cwd=root,input=inp,capture_output=True,timeout=300,env=env)
    require(p.returncode==0,f"fixed test failed: {cmd}: {p.stderr.decode(errors='replace')[-2000:]}")
    return p

def rerun(extracted):
    # Fixed, independently reviewed test entrypoints; no archive metadata supplies commands.
    node_specs={
      "L02-I":("test.mjs","receipt.json",False,{"case_count":98,"accepted_chains":78,"node_only_refused":20,"python_compare_calls":406,"python_replay_calls":406,"adjacent_oracle_steps":164,"permutations":10}),
      "L05-F":("test.mjs","receipt.json",False,{"paired_cases":190,"accepted":164,"refused":26,"oracle_cases":164,"independent_entity_reports":10587,"permutations":30}),
      "L07-F":("test_fk.mjs","parity.expected.json",True,{"actual_both_cli_positive_cases":137,"negative_matching_refusals":16,"independent_oracle_cases":137}),
      "L09-G":("test.mjs","receipt.json",False,{"paired_cases":185,"accepted":162,"refused":23,"elementary_segments":4897,"tiny_integer_brute_cases":159,"permutations":30}),
      "L10-F":("test_flow.mjs","parity.expected.json",True,{"actual_both_cli_positive_cases":134,"negative_matching_refusals":18,"independent_fraction_count_cases":134}),
      "L15-E":("test.mjs","receipt.json",False,{"paired_cases":175,"accepted":153,"refused":22,"independent_path_reports":7349,"permutations":17}),
      "L17-D":("test.mjs","receipt.json",False,{"paired_cases":227,"accepted":203,"valid_graphs":50,"invalid_graph_diagnostics":153,"refused":24,"small_scc_oracle":200,"checked_witness_edges":3244,"permutations":30}),
    }
    py_specs={
      "L01-J":("test_schema.py",{"paired_valid_cases":131,"paired_invalid_cases":16,"above_cap_both_refused":1}),
      "L03-E":("test_asof_grid.py",{"paired_valid_workflows":87,"malformed_invalid_inputs":15}),
      "L08-E":("test_crosswalk.py",{"paired_valid_cases":128,"paired_invalid_cases":20,"above_cap_both_refused":1}),
      "L13-E":("test_renderer.py",{"paired_valid_cases":108,"paired_invalid_cases":28,"above_cap_both_refused":1}),
    }
    def one(pair):
        pin,entries=pair
        mid,_,_,d,*_=pin
        methods=pin[-2]
        with tempfile.TemporaryDirectory(prefix=mid+"-") as folder:
            root=Path(folder)
            for k,b in entries.items():
                p=root/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            fixture=run(["node",d+"/cli.mjs"],root,entries[d+"/example.json"])
            require(not fixture.stderr and fixture.stdout==entries[d+"/example.expected.json"],mid+" example fixture")
            if mid in node_specs:
                test,receipt,isolate,extra=node_specs[mid]
                tests=run(["node","--test","--test-reporter=tap",d+"/"+test],root)
                require(re.search(rb"(?m)^# tests "+str(methods).encode()+rb"\r?$",tests.stdout) and re.search(rb"(?m)^# pass "+str(methods).encode()+rb"\r?$",tests.stdout),mid+" methods")
                parity=run([sys.executable]+(["-I"] if isolate else [])+["-B",d+"/parity.py"],root)
                require(not parity.stderr and parity.stdout==entries[d+"/"+receipt],mid+" exact parity receipt")
                extra=dict(extra,parity_receipt_sha256=sha(parity.stdout))
            else:
                require(mid in py_specs,"fixed unittest mission")
                test,extra=py_specs[mid]
                tests=run([sys.executable,"-B",d+"/"+test],root)
                require(re.search(rb"(?m)^Ran "+str(methods).encode()+rb" tests in ",tests.stderr) and re.search(rb"(?m)^OK\r?$",tests.stderr),mid+" methods")
            require(all((root/k).read_bytes()==v for k,v in entries.items()),mid+" source mutation")
            return {"mission":mid,"methods":methods,"fixture_sha256":sha(fixture.stdout),"additional_controls_not_methods":extra,"status":"PASS"}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as ex:
        receipts=list(ex.map(one,zip(PINS,extracted)))
    return {"mission":"L20-R","status":"PASS","methods_replayed":52,"fixtures_replayed":11,"sources":receipts}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rerun",action="store_true");ap.add_argument("--baseline",type=Path,help="optional separately obtained exact L20-I original");ap.add_argument("--prior-addendum",type=Path,help="optional independently obtained exact L20-L");ap.add_argument("--prior-m",type=Path,help="optional independently obtained exact L20-M");ap.add_argument("--prior-n",type=Path,help="optional independently obtained exact L20-N");ap.add_argument("--prior-o",type=Path,help="optional independently obtained exact L20-O");ap.add_argument("--prior-p",type=Path,help="optional independently obtained exact L20-P");ap.add_argument("--prior-q",type=Path,help="optional independently obtained exact L20-Q");a=ap.parse_args()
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
    if a.prior_n:
        b=a.prior_n.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_N["bytes"],PRIOR_N["sha256"],PRIOR_N["git_blob"]),"prior N mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior N CRC")
    if a.prior_o:
        b=a.prior_o.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_O["bytes"],PRIOR_O["sha256"],PRIOR_O["git_blob"]),"prior O mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior O CRC")
    if a.prior_p:
        b=a.prior_p.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_P["bytes"],PRIOR_P["sha256"],PRIOR_P["git_blob"]),"prior P mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior P CRC")
    if a.prior_q:
        b=a.prior_q.read_bytes();require((len(b),sha(b),blob(b))==(PRIOR_Q["bytes"],PRIOR_Q["sha256"],PRIOR_Q["git_blob"]),"prior Q mismatch")
        with zipfile.ZipFile(io.BytesIO(b)) as z: require(z.testzip() is None,"prior Q CRC")
    if a.rerun:
        receipt=canonical(rerun(entries)).encode()
        require(receipt==(HERE/"replay.expected.json").read_bytes(),"exact replay receipt")
        sys.stdout.buffer.write(receipt)
    else:
        print(canonical({"mission":"L20-R","status":"PASS","source_manifest_sha256":sha((HERE/"SOURCE_MANIFEST.json").read_bytes()),"sources":11,"members":127,"baseline_checked":bool(a.baseline),"prior_addendum_checked":bool(a.prior_addendum),"prior_m_checked":bool(a.prior_m),"prior_n_checked":bool(a.prior_n),"prior_o_checked":bool(a.prior_o),"prior_p_checked":bool(a.prior_p),"prior_q_checked":bool(a.prior_q)}),end="")
if __name__=="__main__": main()
