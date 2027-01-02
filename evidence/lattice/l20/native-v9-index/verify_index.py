"""Read-only verification of fixed exact evidence references; never execute archive content."""
import argparse,hashlib,io,json,pathlib,stat,zipfile
HERE=pathlib.Path(__file__).resolve().parent
MAIN="64cee0bbf864a68bc83098841e2e5c7b6b606d55"
WRAPPER="be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6"
SOURCE_REF={"pr":150,"head":"9896cd84cc76ebd3b36868c56095f0bd0c990c80","path":"portable_lattice/l20/source-addendum-v9/Pocket-Lattice-L20-R-source-addendum-v9.zip","sha256":"cccfcbedbbbfb48235d2e593f9dabf66b75c38ec7d98cfb932ab97ae2609069f","git_blob":"693d2e3b0719da7662cab2bf16a40a07f05929ad","bytes":317622,"distinct_methods":761,"fixed_fixtures":95}
# Fixed pins from exact publications and verified remote readbacks.
# Mission, PR, commit, publication comment, path, SHA256, Git blob, bytes, receipt member, prior receipt member, outer index member, prior generation
PRIOR_INDEX_REF={"pr":150,"head":"bc539336ed13e431fdfda7bf64caf9fe1f8d2f30","path":"evidence/lattice/l20/native-v8-index/Pocket-Lattice-L20-S-native-v8-index.zip","sha256":"baa7f2130c08338f00c25cf612bf3661ad67e2478577cf4c116bebed39f8f443","git_blob":"6a1afcc691bf546dfcaad19441eec7b8261c0af7","bytes":12022}
PINS=(
 ("L01-L",72,"bc8762d63474d74edf7a059445120c8242a32127",8251795540,"evidence/lattice/l01/native-cli-v9/Pocket-Lattice-L01-L-native-cli-v9-evidence-transport.zip","236d5cf404aa9326e2be3262c9c7ad685d673a6a2fa79efd3e2039fefffa91a4","846b537d3516f93fd632f02e92bab558a7fd6fb5",139375,"RECEIPT.json","PRIOR_RECEIPT.json","SHA256SUMS","v8"),
 ("L02-K",85,"07f80c7f7430d77b837144105ead6662a63f3c52",8251863751,"evidence/lattice/l02/native-cli-v9/Pocket-Lattice-L02-K-native-cli-v9-evidence.zip","663e84499aea8ecb58e644997212d2cba8cdc7f7ef1a78bf591cccaf8e76e72c","a996047d3ae645d1d880a2204e1db6e04fcd7f85",141288,"evidence/lattice/l02/native-cli-v9/receipt.json","evidence/lattice/l02/native-cli-v9/prior-receipt.json","MANIFEST.json","v8"),
 ("L05-H",111,"010a266050240c45485f7e92147517d0c41dc649",8251862648,"evidence/lattice/l05/native-cli-v9/Pocket-Lattice-L05-H-native-cli-v9-evidence.zip","4d753292fce4c8671eac0a48ef68256e1a51f40b65c6e47c93bf8a610620e294","4795837dc20a4026638249bc87af560135f109bd",125971,"evidence/lattice/l05/native-cli-v9/receipt.json","evidence/lattice/l05/native-cli-v9/prior-receipt.json","MANIFEST.json","v8"),
 ("L07-H",123,"db6afb3e6136988f44ca00ed41395ed6f67e0f6a",8251861494,"evidence/lattice/l07/native-cli-v9/Pocket-Lattice-L07-H-native-cli-v9-evidence.zip","40a18c867ea75aaa48be92412e229373bf7d6f12ffdbf3403246e1095fe94b74","ffc31735b5287cfceeaa3c2012925b293e2fa2a1",133094,"evidence/lattice/l07/native-cli-v9/RECEIPT.json","evidence/lattice/l07/native-cli-v9/PRIOR_RECEIPT.json","MANIFEST.json","v8"),
 ("L08-G",122,"7cb85d35e83a9af92d2fd02f94c556c6a9f60896",8251842749,"evidence/lattice/l08/native-cli-v9/Pocket-Lattice-L08-G-native-v9-evidence.zip","683a00261e41e85eb3e1e38d506820f64914afd513745ed2e50922590b35fb87","e460ca6fb7e0412e87d7862cc0d562e4d3f6f016",166990,"RECEIPT.json","PRIOR_V8_RECEIPT.json","SHA256SUMS","v8"),
 ("L18-F",148,"5f00940023b578503519170035041702a89acc90",8251843594,"evidence/lattice/l18/native-cli-v9/Pocket-Lattice-L18-F-native-v9-evidence.zip","fb22f26e3e233eb1fad80ca680f2eb6d0e0cd963eed507b484a497d41079e947","14b2501f683ee1b4465fb4ccf0302234dd57aecd",147925,"RECEIPT.json","PRIOR_V8_RECEIPT.json","SHA256SUMS","v8"),
 ("L03-G",109,"f9301b9c0713730788afb0edd314b9cf1297221f",8251777692,"evidence/lattice/l03/native-cli-v9/Pocket-Lattice-L03-G-native-cli-v9-evidence.zip","e783214fe71e9986ad0f750b92cbbfdf3d671c5c2eabaa2637bcd72a674aa809","29104dd7b87dc7f8caae6f3a5ac6e787a999d3e5",142618,"evidence/lattice/l03/native-cli-v9/receipt.expected.json","evidence/lattice/l03/native-cli-v9/v8.receipt.json","evidence/lattice/l03/native-cli-v9/SHA256SUMS","v8"),
 ("L09-I",125,"a08d001a4f88c12ffb88df636b8b1445bbef5b37",8251776990,"evidence/lattice/l09/native-cli-v9/Pocket-Lattice-L09-I-native-cli-v9-evidence.zip","8386543fb898faa0e2affcad1c91aea5ca1786ae0ce33ca9447820adf93083f8","a1b623aabd47d1390aacf8468d233aea725b7c25",150515,"evidence/lattice/l09/native-cli-v9/receipt.expected.json","evidence/lattice/l09/native-cli-v9/v8.receipt.json","evidence/lattice/l09/native-cli-v9/SHA256SUMS","v8"),
 ("L19-G",145,"92a76c2032c771af0298a515a373cef9b82ffc11",8251778515,"evidence/lattice/l19/native-cli-v9/Pocket-Lattice-L19-G-native-cli-v9-evidence.zip","5a00cab8148d899d14697a20f33bc4bc280e40f8ea0cdad097983ba690eb7321","3f285181cccc40a96b1f16205028768a04c1a207",72492,"evidence/lattice/l19/native-cli-v9/receipt.expected.json","evidence/lattice/l19/native-cli-v9/v8.receipt.json","evidence/lattice/l19/native-cli-v9/SHA256SUMS","v8"),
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
    require(b.get("main",b.get("native_commit",MAIN))==MAIN,"receipt v9 main")
    if mid=="L01-L":
        c=b["current_harness_receipt"]
        require(a["cases"]==c["cases"] and a["counts"]==c["counts"] and b["recorded_case_equality"],mid+" prior cases")
        q=c["counts"];n=(q["passed"]-q["negative"],q["negative"],0,0)
        require(sum(n)==len(c["cases"]),mid+" count")
    elif mid in {"L02-K","L05-H","L03-G"}:
        require(a["cases"]==b["cases"],mid+" historical cases")
        if mid=="L02-K":n=(b["valid"],b["refused"],0,0)
        elif mid=="L05-H":n=(b["valid_oracle_matches"],b["paired_generic_refusals"],b["native_cap_only_refusal"],0)
        else:n=(b["counts"]["valid"],b["counts"]["refused"],0,0)
        require(sum(n)==len(b["cases"]),mid+" case count")
    elif mid in {"L07-H","L09-I"}:
        boundary="native_1mib_boundary" if mid=="L07-H" else "both_1mib_boundary"
        require(a["cases"]==b["cases"] and a["refusal_request_sha256"]==b["refusal_request_sha256"] and a[boundary]==b[boundary],mid+" historical records")
        require(len(b["cases"])==b["valid_paired"] and len(b["refusal_request_sha256"])==b["paired_refused"],mid+" recorded counts")
        n=(b["valid_paired"],b["paired_refused"]+(mid=="L09-I"),int(mid=="L07-H"),0)
    elif mid in {"L08-G","L18-F"}:
        c=b["current_harness_receipt"];p=a["current_harness_receipt"]
        require(c["cases"]==p["cases"] and b["counts"]==a["counts"] and b["recorded_case_equality"],mid+" historical records")
        if mid=="L08-G":
            t=b["lexical_discrepancy"];require(t==a["lexical_discrepancy"] and t["native_exit"]==0 and t["producer_exit"]==2 and t["kind"]=="lexical_difference" and t in c["cases"],"known reverse lexical discrepancy")
            q=b["counts"];n=(q["parity"],q["both_refuse"],q["gateway_refuse"],q["lexical_difference"])
            require(sum(n)==len(c["cases"])==b["case_count"],"crosswalk count")
        else:
            require(c["refusal_request_sha256"]==p["refusal_request_sha256"] and c["native_1mib_boundary"]==p["native_1mib_boundary"],"measurement refusal/cap")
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
        if mid=="L19-G":require(old==new,"full linked receipt bytes")
        for k in totals:totals[k]+=c.get(k,0)
        row={"mission":mid,"pr":pr,"head":head,"publication_comment":comment,"path":path,"sha256":h,"git_blob":g,"bytes":n,"member_count":len(records),"member_checksum_matches":checked,"outer_index_member":outer,"outer_index_sha256":sha(records[outer]),"receipt_member":r,"receipt_sha256":sha(new),"prior_receipt_member":p,"prior_receipt_sha256":sha(old),"prior_native_generation":generation,"recorded_continuity":True,"counts":c,"replayed_here":False,"embedded_here":False,"product_method_credit":0}
        rows.append(row)
    require(totals=={"fixed_labels":1329,"supported_valid":1134,"shared_refused":185,"intentionally_narrower_native":9,"reverse_discrepancy":1},"historical total")
    return {"mission":"L20-T","claim":8251846921,"native_main":MAIN,"wrapper_blob":WRAPPER,"source_scope_reference":SOURCE_REF,"prior_v8_index_reference":PRIOR_INDEX_REF,"evidence_only":True,"archive_count":9,"archive_member_count":sum(r["member_count"] for r in rows),"verified_member_checksums":sum(r["member_checksum_matches"] for r in rows),"historical_fixed_request_counts":totals,"historical_linked_compositions":54,"linked_native_calls":173,"linked_direct_calls":163,"blanket_pass":False,"new_method_credit":0,"new_fixture_credit":0,"native_evidence_reexecuted":False,"native_evidence_embedded":False,"records":rows}
def main():
    p=argparse.ArgumentParser();grp=p.add_mutually_exclusive_group(required=True);grp.add_argument("--readback-root",type=pathlib.Path);grp.add_argument("--archive-dir",type=pathlib.Path);p.add_argument("--source-ref",type=pathlib.Path);p.add_argument("--prior-index-ref",type=pathlib.Path);a=p.parse_args()
    results=inventory(a.readback_root,a.archive_dir)
    require(canonical(results).encode()==(HERE/"NATIVE_V9_INDEX.json").read_bytes(),"exact index")
    if a.source_ref:
        ref=SOURCE_REF;raw=read_original(a.source_ref,ref["bytes"],ref["sha256"],ref["git_blob"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:require(z.testzip() is None,"source reference CRC")
    if a.prior_index_ref:
        ref=PRIOR_INDEX_REF;raw=read_original(a.prior_index_ref,ref["bytes"],ref["sha256"],ref["git_blob"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            require(z.testzip() is None,"prior index reference CRC")
            previous=z.read("evidence/lattice/l20/native-v8-index/NATIVE_V8_INDEX.json")
        require(sha(previous)=="4bb6e3029dbb39d953f41dbdd463c225b12cad9f9f9b6a1c29846e878b4158d8","prior index member")
        old={r["pr"]:r["receipt_sha256"] for r in json.loads(previous)["records"]}
        require(all(r["prior_receipt_sha256"]==old[r["pr"]] for r in results["records"]),"prior indexed receipt bytes")
    print(canonical({"mission":"L20-T","status":"PASS_INDEX_ONLY","index_sha256":sha((HERE/"NATIVE_V9_INDEX.json").read_bytes()),"archive_count":9,"verified_member_checksums":results["verified_member_checksums"],"historical_fixed_request_counts":results["historical_fixed_request_counts"],"linked_compositions":54,"source_reference_checked":bool(a.source_ref),"prior_index_reference_checked":bool(a.prior_index_ref),"new_method_credit":0}),end="")
if __name__=="__main__":main()
