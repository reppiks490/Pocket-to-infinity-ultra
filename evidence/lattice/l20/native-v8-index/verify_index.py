"""Read-only verification of fixed exact evidence references; never execute archive content."""
import argparse,hashlib,io,json,pathlib,stat,zipfile
HERE=pathlib.Path(__file__).resolve().parent
MAIN="db0b6da960390bb640a1d09b0a73bb60f70e61ae"
WRAPPER="cce25a34dc29b97a8abab03416de867aa5f4c27e"
SOURCE_REF={"pr":150,"head":"9896cd84cc76ebd3b36868c56095f0bd0c990c80","path":"portable_lattice/l20/source-addendum-v9/Pocket-Lattice-L20-R-source-addendum-v9.zip","sha256":"cccfcbedbbbfb48235d2e593f9dabf66b75c38ec7d98cfb932ab97ae2609069f","git_blob":"693d2e3b0719da7662cab2bf16a40a07f05929ad","bytes":317622,"distinct_methods":761,"fixed_fixtures":95}
# Fixed pins from exact publications and verified remote readbacks.
# Mission, PR, commit, publication comment, path, SHA256, Git blob, bytes, receipt member, prior receipt member, outer index member, prior generation
PINS=(
 ("L01-K",72,"ac1e6ed46b446bd348b9f5e2b487b874c7767b9c",8250515386,"evidence/lattice/l01/native-cli-v8/Pocket-Lattice-L01-K-native-cli-v8-evidence.zip","7110bc081f22fc7da60491ac3c2ad1d8bf87965c3727793d1e0986af44ebfe11","b578955afab0a0fe24f630cf6372b43d17631f92",70521,"evidence/lattice/l01/native-cli-v8/receipt.expected.json","evidence/lattice/l01/native-cli-v8/v7.receipt.json","evidence/lattice/l01/native-cli-v8/SHA256SUMS","v7"),
 ("L02-J",85,"1ca528f7a636bc85df1d125815cff54d83dff506",8250617244,"evidence/lattice/l02/native-cli-v8/Pocket-Lattice-L02-J-native-cli-v8-evidence.zip","3db87de54c3560d847022f502b59981fbe3e2fdbb398faaa63532ece68d93c6f","1a1264b5265803ff69b11a5537b1f2be0b19d694",137657,"evidence/lattice/l02/native-cli-v8/receipt.json","evidence/lattice/l02/native-cli-v8/prior-receipt.json","MANIFEST.json","v5"),
 ("L05-G",111,"6185c9ef19f71f6d570f70a61f07a7d21f97a0c5",8250618110,"evidence/lattice/l05/native-cli-v8/Pocket-Lattice-L05-G-native-cli-v8-evidence.zip","620a94421fe065d6cdcc5b3fd2e58be8d17480bf72927e62d880d6bf48428adc","dee2f60689cf966fa6ce788eb0e7b038faa65e21",121495,"evidence/lattice/l05/native-cli-v8/receipt.json","evidence/lattice/l05/native-cli-v8/prior-receipt.json","MANIFEST.json","v5"),
 ("L07-G",123,"7c07abfc477560e7bbdd4ff2dd226332e599fd36",8250618822,"evidence/lattice/l07/native-cli-v8/Pocket-Lattice-L07-G-native-v8-evidence.zip","191a15cef473bd6bdf786e4680342bcef5fc5be3c0ea95d02efabdbffe5931fa","0450bc1e15af37963197d301574912d56aed67cd",119055,"RECEIPT.json","PRIOR_RECEIPT.json","SHA256SUMS","v5"),
 ("L08-F",122,"5a22008b4802112bad6de4c54625cef4b74d7708",8250609609,"evidence/lattice/l08/native-cli-v8/Pocket-Lattice-L08-F-native-v8-evidence.zip","91ef0c62962924255cae8a220fe55497e3a6a261b96a682b574e33c747904ad0","88328ed9ec4b6f5d10d2a5dc4e657ccc3fba7003",460311,"RECEIPT.json","PRIOR_RECEIPT.json","SHA256SUMS","v6"),
 ("L18-E",148,"c661bc7749549f8d5fc85eca183a520f2e75a26f",8250610554,"evidence/lattice/l18/native-cli-v8/Pocket-Lattice-L18-E-native-v8-evidence.zip","1448c5508470905584fa87d97b38043822e194750b1f1678354962267ebe8fab","1670f7b94268c8a8596225a605f38648d1e07996",334493,"RECEIPT.json","PRIOR_RECEIPT.json","SHA256SUMS","v6"),
 ("L03-F",109,"047cc69999cb13151629550cd0fa18fa8a4208d6",8250635093,"evidence/lattice/l03/native-cli-v8/Pocket-Lattice-L03-F-native-cli-v8-evidence.zip","5eeea21f9a09f49821a1c25e8ab9d16b0d40ea52e40e637b47a50e258ae9a2f7","21fa80724dc8cd9f204f6b565cf5916ff0c7ceda",138300,"evidence/lattice/l03/native-cli-v8/receipt.expected.json","evidence/lattice/l03/native-cli-v8/v7.receipt.json","evidence/lattice/l03/native-cli-v8/SHA256SUMS","v7"),
 ("L09-H",125,"4a5b68b126a9b3e2abf5f0feba609006ad81f4ba",8250636009,"evidence/lattice/l09/native-cli-v8/Pocket-Lattice-L09-H-native-cli-v8-evidence.zip","eeb1cdbc560ec926d6f0174be9dbf3e0ef379a2a4f3c697a7bc272951fa7ff3b","28861bd9988798fdefe48d2b587b152fc3a52d17",145073,"evidence/lattice/l09/native-cli-v8/receipt.expected.json","evidence/lattice/l09/native-cli-v8/v7.receipt.json","evidence/lattice/l09/native-cli-v8/SHA256SUMS","v7"),
 ("L19-F",145,"d147d4a72f150a2c3adabdce7c954dc246365ae4",8250636724,"evidence/lattice/l19/native-cli-v8/Pocket-Lattice-L19-F-native-cli-v8-evidence.zip","96660fdf2acaf03b727cafaa9a2864e96a5dc37fceb440dc0528f69c29cae372","1ca788c298c27c27f38750253bfeab2a2ead29a2",71033,"evidence/lattice/l19/native-cli-v8/receipt.expected.json","evidence/lattice/l19/native-cli-v8/v7.receipt.json","evidence/lattice/l19/native-cli-v8/SHA256SUMS","v7"),
)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def require(x,why):
    if not x:raise ValueError(why)
def canonical(x):return json.dumps(x,sort_keys=True,indent=2)+"\n"
def read_original(path,n,h,g):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==n,"exact original file path/size")
    b=path.read_bytes();require((len(b),sha(b),git(b))==(n,h,g),"exact original bytes")
    return b
def inspect_archive(b,outer):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        require(z.testzip() is None,"CRC")
        records={}
        require(len(z.infolist())<=100 and sum(i.file_size for i in z.infolist())<5_000_000,"archive bounds")
        for i in z.infolist():
            n=i.filename;p=pathlib.PurePosixPath(n)
            require(p.as_posix()==n and not p.is_absolute() and ".." not in p.parts and "\\" not in n and not i.is_dir() and n not in records and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),"unsafe member")
            records[n]=z.read(i)
    if outer=="MANIFEST.json":
        sums=json.loads(records[outer])["files"]
    else:
        base=pathlib.PurePosixPath(outer).parent
        lines=records[outer].decode("ascii").splitlines();sums={}
        for line in lines:
            h,n=line.split("  ",1);k=(base/pathlib.PurePosixPath(n)).as_posix()
            require(k not in sums,"duplicate checksum member")
            sums[k]=h
    require(set(sums)==set(records)-{outer},"outer index coverage")
    require(all(sha(records[n])==h for n,h in sums.items()),"outer member checksum")
    return records,len(sums)
def counts(mid,a,b):
    require(b.get("main",b.get("native_commit",MAIN))==MAIN,"receipt v8 main")
    if mid in {"L01-K","L02-J","L05-G","L03-F"}:
        require(a["cases"]==b["cases"],mid+" historical cases")
        if mid=="L01-K":
            c=b["counts"];n=(c["passed"]-c["negative"],c["negative"],0,0)
        elif mid=="L02-J":n=(b["valid"],b["refused"],0,0)
        elif mid=="L05-G":n=(b["valid_oracle_matches"],b["paired_generic_refusals"],b["native_cap_only_refusal"],0)
        else:n=(b["counts"]["valid"],b["counts"]["refused"],0,0)
        require(sum(n)==len(b["cases"]),mid+" case count")
    elif mid in {"L07-G","L09-H"}:
        boundary="native_1mib_boundary" if mid=="L07-G" else "both_1mib_boundary"
        require(a["cases"]==b["cases"] and a["refusal_request_sha256"]==b["refusal_request_sha256"] and a[boundary]==b[boundary],mid+" historical records")
        require(len(b["cases"])==b["valid_paired"] and len(b["refusal_request_sha256"])==b["paired_refused"],mid+" recorded counts")
        n=(b["valid_paired"],b["paired_refused"]+(mid=="L09-H"),int(mid=="L07-G"),0)
    elif mid in {"L08-F","L18-E"}:
        c=b["current_harness_receipt"];require(c["cases"]==a["cases"] and b["recorded_case_equality"],mid+" historical records")
        require(b["prior_receipt_sha256"] is not None,mid+" prior receipt reference")
        if mid=="L08-F":
            require(c["counts"]==a["counts"]==b["counts"],"crosswalk counts")
            t=b["lexical_discrepancy"];require(t["native_exit"]==0 and t["producer_exit"]==2 and t["kind"]=="lexical_difference" and t in c["cases"],"known reverse lexical discrepancy")
            q=b["counts"];n=(q["parity"],q["both_refuse"],q["gateway_refuse"],q["lexical_difference"])
            require(sum(n)==len(c["cases"])==b["case_count"],"crosswalk count")
        else:
            require(c["refusal_request_sha256"]==a["refusal_request_sha256"] and c["native_1mib_boundary"]==a["native_1mib_boundary"],"measurement refusal/cap")
            q=b["counts"];n=(q["valid_paired"],q["paired_refused"],q["native_above_cap_refusal"],0)
            require(sum(n)==b["case_count"],"measurement count")
    else:
        require(a==b and b["positive_compositions"]==54 and len(b["records"])==54,"linked full prior receipt")
        require(b["large_linked_native_refused_root_accepted"] is True and b["large_linked_receipt_bytes"]==1568039,"linked cap")
        return {"linked_compositions":54,"actual_native_calls":b["native_linked_positive_cli_calls"]+b["native_boundary_calls"]+b["tamper_refusals"]+b["duplicate_key_refusal"],"actual_direct_calls":b["root_positive_cli_calls"]+b["root_boundary_calls"]}
    return dict(fixed_labels=sum(n),supported_valid=n[0],shared_refused=n[1],intentionally_narrower_native=n[2],reverse_discrepancy=n[3])
def inventory(readback_root=None,archive_dir=None):
    rows=[];totals={k:0 for k in ("fixed_labels","supported_valid","shared_refused","intentionally_narrower_native","reverse_discrepancy")}
    for mid,pr,head,comment,path,h,g,n,r,p,outer,generation in PINS:
        file=(readback_root/("pocket-lattice-"+mid.lower()+"-20261231")/"root_remote/source.zip") if readback_root is not None else (archive_dir/pathlib.Path(path).name)
        records,checked=inspect_archive(read_original(file,n,h,g),outer)
        old,new=records[p],records[r]
        a,b=json.loads(old),json.loads(new)
        c=counts(mid,a,b)
        if mid=="L19-F":require(old==new,"full linked receipt bytes")
        for k in totals:totals[k]+=c.get(k,0)
        row={"mission":mid,"pr":pr,"head":head,"publication_comment":comment,"path":path,"sha256":h,"git_blob":g,"bytes":n,"member_count":len(records),"member_checksum_matches":checked,"outer_index_member":outer,"outer_index_sha256":sha(records[outer]),"receipt_member":r,"receipt_sha256":sha(new),"prior_receipt_member":p,"prior_receipt_sha256":sha(old),"prior_native_generation":generation,"recorded_continuity":True,"counts":c,"replayed_here":False,"embedded_here":False,"product_method_credit":0}
        rows.append(row)
    require(totals=={"fixed_labels":1329,"supported_valid":1134,"shared_refused":185,"intentionally_narrower_native":9,"reverse_discrepancy":1},"historical total")
    return {"mission":"L20-S","claim":8250645310,"native_main":MAIN,"wrapper_blob":WRAPPER,"source_scope_reference":SOURCE_REF,"evidence_only":True,"archive_count":9,"archive_member_count":sum(r["member_count"] for r in rows),"verified_member_checksums":sum(r["member_checksum_matches"] for r in rows),"historical_fixed_request_counts":totals,"historical_linked_compositions":54,"linked_native_calls":173,"linked_direct_calls":163,"blanket_pass":False,"new_method_credit":0,"new_fixture_credit":0,"native_evidence_reexecuted":False,"native_evidence_embedded":False,"records":rows}
def main():
    p=argparse.ArgumentParser();grp=p.add_mutually_exclusive_group(required=True);grp.add_argument("--readback-root",type=pathlib.Path);grp.add_argument("--archive-dir",type=pathlib.Path);p.add_argument("--source-ref",type=pathlib.Path);a=p.parse_args()
    results=inventory(a.readback_root,a.archive_dir)
    require(canonical(results).encode()==(HERE/"NATIVE_V8_INDEX.json").read_bytes(),"exact index")
    if a.source_ref:
        ref=SOURCE_REF;raw=read_original(a.source_ref,ref["bytes"],ref["sha256"],ref["git_blob"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:require(z.testzip() is None,"source reference CRC")
    print(canonical({"mission":"L20-S","status":"PASS_INDEX_ONLY","index_sha256":sha((HERE/"NATIVE_V8_INDEX.json").read_bytes()),"archive_count":9,"verified_member_checksums":results["verified_member_checksums"],"historical_fixed_request_counts":results["historical_fixed_request_counts"],"linked_compositions":54,"source_reference_checked":bool(a.source_ref),"new_method_credit":0}),end="")
if __name__=="__main__":main()
