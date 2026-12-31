"""Independent fixed AQ14 -> AQ01 intake/revision -> AQ12 evidence-manual acceptance."""
import copy,hashlib,io,json,pathlib,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent
ARCHIVES={
 "aq01":("AQ01-V3-A-source.zip","2dcee27455cf9f2da78015a960c2c4512c512a8c8de004571682f20bf8979f4c"),
 "aq12":("AQ12-V3-A-source.zip","05738c4ea19b255d320c2874054bb51820ac00e2253b7a1dff5f958be4dbcb98"),
 "aq14":("AQ14-V3-A-source.zip","afadaa5e75777e829ad6cfb8418d757d1e247c6f61787d0340b88d9e004393dd"),
}
INTAKE={"intake.py":"13da371d28a191e7c041a911945cf8d7e25b0bfd9a02a76220ad2ddbbf73698a","bridge.py":"91e2b84f1ff0686864cd6cdc776e2a27f9e338ce48ecac8605a82dad8c296ad9","datacite_receipt.py":"dfd9787ee75f0a7ce8b405925463e7b4ffd63c6839aefcbd76410cc1c695c985","dossier.py":"16a6d2f0aa74c4709038beed36dcef71a5d397b986db3f1a2005415db251c948","normalize_doi.py":"538459cd2cda2749c8302ff96efd5dbd8a552a60703fd085fa02376b9fb3a28e"}
AQ01="bb022d24b3bb1eccf4b39a7ec82547446bf6cc64"
def digest(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
def need(x,label):
    if not x:raise ValueError(label)
def extract(pin,dst):
    name,h=pin;p=HERE/"originals"/name;raw=p.read_bytes();need(digest(raw)==h,"archive_identity")
    dst.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(set(names))==len(names) and z.testzip() is None,"archive_members")
        need(all(pathlib.PurePosixPath(n).name==n and n not in (".","..") for n in names),"archive_path")
        checks={}
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split("  ",1);need(n not in checks and digest(z.read(n))==h,"member_hash")
            checks[n]=h
        need(set(checks)|{"SHA256SUMS"}==set(names),"coverage")
        for n in names:(dst/n).write_bytes(z.read(n))
    return dst
def run():
    calls=[]
    with tempfile.TemporaryDirectory(prefix="aq20-fixed-vertical-") as t:
        root=pathlib.Path(t);dirs={k:extract(pin,root/k) for k,pin in ARCHIVES.items()}
        intake=root/"intake";intake.mkdir()
        for name,h in INTAKE.items():
            b=(HERE/"intake"/name).read_bytes();need(digest(b)==h,"intake_pin");(intake/name).write_bytes(b)
        # The four fixed reviewed paths below are the only subprocess entrypoints.
        path14=dirs["aq14"]/"revision_audit.py";path01i=intake/"intake.py"
        path01r=dirs["aq01"]/"revision.py";path12=dirs["aq12"]/"audit_manual.py"
        def invoke(path,req,expected=0,label=""):
            raw=canon(req);p=subprocess.run([sys.executable,"-B",str(path)],input=raw,capture_output=True,timeout=30)
            need(p.returncode==expected,"exit_"+label)
            calls.append({"stage":label,"input_sha256":digest(raw),"output_sha256":digest(p.stdout),"exit":p.returncode})
            return json.loads(p.stdout),p.stdout
        source=json.loads((dirs["aq14"]/"example.json").read_bytes())
        doi="10.99999/aq14-synthetic"
        early=copy.deepcopy(source);early["handoff_index"]=0
        r0,_=invoke(path14,early,label="aq14_before");r2,_=invoke(path14,source,label="aq14_after")
        for index,result in [(0,r0),(2,r2)]:
            chosen=result["aq01_handoff"];original=source["editions"][index]["receipt"]
            need(chosen["edition_index"]==index and chosen["input"]["receipts"]==[original],"handoff_identity")
            need(chosen["canonical_input_sha256"]==digest(canon(original)),"handoff_hash")
            need(not chosen["ready_for_execution"] and chosen["input"]["claims"]==[],"caller_claim_required")
            need(result["doi"]==doi and result["linked_dataset_rights"]=="unknown" and not result["transport_authenticated"] and not result["doi_existence_verified"],"unknowns")
        need([e["selected"]["metadata_version"] for e in r2["editions"]]==[3,4,5],"versions")
        need(r2["comparisons"][1]["descriptor_state"]=="returned_to_prior","descriptor_recurrence")
        claim={"id":"SYNTH-C","statement":"Synthetic caller-authored reference declaration only","references":[{"scheme":"doi","value":doi}]}
        before_req=copy.deepcopy(r0["aq01_handoff"]["input"]);before_req["claims"]=[claim]
        after_req=copy.deepcopy(r2["aq01_handoff"]["input"]);after_claim=copy.deepcopy(claim);after_claim["references"].append({"scheme":"local","value":"absent-evidence"});after_req["claims"]=[after_claim]
        a,_=invoke(path01i,before_req,label="aq01_intake_before");b,_=invoke(path01i,after_req,label="aq01_intake_after")
        def convert(result,source_result,observed):
            report=result["dossier"]["report"];record=report["records"][0];receipt=result["intake_receipts"][0]
            need(receipt["canonical_input_sha256"]==source_result["aq01_handoff"]["canonical_input_sha256"],"intake_receipt_identity")
            need(receipt["validated_receipt"]==source_result["editions"][source_result["aq01_handoff"]["edition_index"]]["validated_receipt"],"intake_full_receipt")
            need(record["identity"]=={"scheme":"doi","value":doi} and record["source"]["observed_at"]==observed and record["rights"]["declared_status"]=="unknown" and record["title"] is None,"intake_normalized_record")
            need(report["claims"][0]["references"][0]["status"]=="linked" and report["status"]=="review_required","intake_review")
            return {"records":[{"identity":x["identity"],"title":x["title"],"source":x["source"],"rights":{"status":x["rights"]["declared_status"],"statement":x["rights"]["statement"]}} for x in report["records"]],
                    "claims":[{"id":c["id"],"statement":c["statement"],"references":[r["identity"] for r in c["references"]]} for c in report["claims"]]}
        e0=convert(a,r0,"2026-01-04T00:00:00Z");e2=convert(b,r2,None)
        need(b["intake_receipts"][0]["observed_at_mapping"]=="fractional_second_unrepresentable","precision_withheld")
        rev,revraw=invoke(path01r,{"before":e0,"after":e2},label="aq01_revision")
        rec0=rev["editions"]["before"]["records"][0];rec2=rev["editions"]["after"]["records"][0]
        need(rec0["record_sha256"]==digest(canon(e0["records"][0])) and rec2["record_sha256"]==digest(canon(e2["records"][0])) and rec0["record_sha256"]!=rec2["record_sha256"],"record_hash_independent")
        ch=rev["changes"][0];changed={r["identity"]["value"]:r for r in ch["references"]}
        need(ch["claim_id"]=="SYNTH-C" and ch["statement_status"]=="unchanged","claim_revision")
        need(changed[doi]["change"]=="changed" and changed[doi]["after"]["candidate_hashes"]==[rec2["record_sha256"]],"reference_hash_change")
        need(changed["absent-evidence"]["change"]=="introduced" and changed["absent-evidence"]["after"]["status"]=="missing","missing_witness")
        exact_hash=digest(revraw)
        ev={"id":"dossier-old","type":"aq01-revision","source_commit":AQ01,"receipt_json":revraw.decode(),"sha256":exact_hash}
        authored={"id":"summary","statement":"Synthetic dossier revision report receipt","references":[{"evidence_id":"dossier-old","type":"aq01-revision","sha256":exact_hash}]}
        old={"title":"Synthetic release acceptance","evidence":[ev],"claims":[authored]};new=copy.deepcopy(old);new["evidence"][0]["id"]="dossier-new"
        report_req={"schema":"AQ12-V3-A-audit-manual-1","old":old,"new":new,"apply":False,"mappings":[]}
        n,_=invoke(path12,report_req,label="aq12_unrepaired")
        fixed=copy.deepcopy(report_req);fixed["apply"]=True;fixed["mappings"]=[{"from":"dossier-old","to":"dossier-new"}]
        y,_=invoke(path12,fixed,label="aq12_explicit_repair")
        need(n["new_after_repair"]["compiled"]["counts"]=={"sections":3,"resolved":0,"broken":1},"missing_link")
        need(y["new_after_repair"]["compiled"]["counts"]=={"sections":3,"resolved":1,"broken":0},"relocation_counts")
        ev_after=y["new_after_repair"]["evidence"][0];rr=y["new_after_repair"]["references"][0]
        need(ev_after["actual_sha256"]==exact_hash and rr["effective_id"]=="dossier-new" and rr["expected_sha256"]==exact_hash and rr["status"]=="relocated_exact_receipt","relocation_digest")
        need(ev_after["projection"]["after_missing_identities"]==1 and ev_after["projection"]["unchanged_claims"]==1,"manual_typed_projection")
        need(not y["repair"]["active_redirect_created"],"no_active_redirect")
        # Negative controls invoke the same explicitly reviewed fixed CLIs, never arbitrary code.
        bad=copy.deepcopy(source);bad["editions"][2]["receipt"]["response"]["data"]["attributes"]["doi"]="10.99999/other"
        err,_=invoke(path14,bad,expected=2,label="aq14_identity_refusal");need(err["error"]=="receipt_refused" and err["checker_error"]=="attribute_doi_mismatch","identity_refused")
        dup=copy.deepcopy(after_req);dup["receipts"]*=2
        amb,_=invoke(path01i,dup,label="aq01_duplicate_ambiguity")
        amb_status=amb["dossier"]["report"]["claims"][0]["references"][0]["status"];need(amb_status=="ambiguous","no_auto_merge")
        wrong=copy.deepcopy(fixed);wrong["new"]["claims"][0]["references"][0]["sha256"]="0"*64
        w,_=invoke(path12,wrong,label="aq12_wrong_expected_digest")
        ws=w["new_after_repair"]["references"][0]["status"];need(ws=="removed_identity_mismatch" and w["repair"]["repaired"]==[],"wrong_hash_not_repaired")
        tamper=copy.deepcopy(report_req);tamper["new"]["evidence"][0]["receipt_json"]+=" "
        z,_=invoke(path12,tamper,label="aq12_tampered_receipt")
        reason=z["new_after_repair"]["evidence"][0]["reason"];need(reason=="receipt_digest_mismatch","tampered_receipt_withheld")
        return {"schema":"AQ20-V3-fixed-vertical-1","status":"verified_fixed_vertical","producer_calls":len(calls),"calls":calls,
          "selected_versions":[r0["editions"][0]["selected"]["metadata_version"],r2["editions"][2]["selected"]["metadata_version"]],
          "selected_receipt_hashes":[r0["aq01_handoff"]["canonical_input_sha256"],r2["aq01_handoff"]["canonical_input_sha256"]],
          "dossier":{"doi":doi,"before_observed_at":rec0["source"]["observed_at"],"after_observed_at":rec2["source"]["observed_at"],
                     "rights":rec2["rights"]["declared_status"],"record_hashes":[rec0["record_sha256"],rec2["record_sha256"]],
                     "doi_change":changed[doi]["change"],"missing_reference_status":changed["absent-evidence"]["after"]["status"],"revision_receipt_sha256":exact_hash},
          "manual":{"unrepaired_counts":n["new_after_repair"]["compiled"]["counts"],"repaired_counts":y["new_after_repair"]["compiled"]["counts"],
                    "active_redirect_created":y["repair"]["active_redirect_created"],"html_sha256":digest(y["new_after_repair"]["compiled"]["html"].encode()),
                    "effective_id":rr["effective_id"],"exact_digest":rr["expected_sha256"]},
          "negative_controls":{"identity_refusal":err["checker_error"],"duplicate_receipt_status":amb_status,"wrong_claim_digest_status":ws,"tampered_receipt_reason":reason},
          "limits":"Synthetic caller-declared offline composition only; no DOI existence, source truth, rights, active redirect, external calls, shared registry, production integration, or deployment."}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":"),ensure_ascii=True))
