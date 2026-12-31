"""Replay the fixed synthetic AQ01 handoff proof; no provider or network."""
import hashlib,json,pathlib,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
PINS={"bridge.py":"91e2b84f1ff0686864cd6cdc776e2a27f9e338ce48ecac8605a82dad8c296ad9",
      "datacite_receipt.py":"dfd9787ee75f0a7ce8b405925463e7b4ffd63c6839aefcbd76410cc1c695c985",
      "dossier.py":"16a6d2f0aa74c4709038beed36dcef71a5d397b986db3f1a2005415db251c948",
      "intake.py":"13da371d28a191e7c041a911945cf8d7e25b0bfd9a02a76220ad2ddbbf73698a",
      "normalize_doi.py":"538459cd2cda2749c8302ff96efd5dbd8a552a60703fd085fa02376b9fb3a28e"}
COMMIT="bb022d24b3bb1eccf4b39a7ec82547446bf6cc64"
def sha(b):return hashlib.sha256(b).hexdigest()
def verify():
    p=HERE/"aq01-pinned";deps={}
    for file,h in PINS.items():
        with (p/file).open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha(b)!=h:raise ValueError("exact AQ01 dependency required")
        deps[file]=b
    # Run exact pinned entrypoint on one fixed synthetic handoff only.
    proof=json.loads((HERE/"AQ01-HANDOFF-PROOF.json").read_bytes())
    raw=(HERE/"example.json").read_bytes()
    cli=subprocess.run([sys.executable,"-I","-B",str(HERE/"revision_audit.py")],input=raw,capture_output=True,check=True,timeout=30)
    if cli.stdout!=(HERE/"example-output.json").read_bytes():raise ValueError("example output differs")
    o=json.loads(cli.stdout);h=o["aq01_handoff"];req=h["input"]
    if not h["doi_subset_compatible"] or h["ready_for_execution"]:raise ValueError("unsafe handoff")
    req["claims"]=[proof["synthetic_claim"]]
    wire=json.dumps(req,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
    if sha(wire)!=proof["canonical_intake_request_sha256"]:raise ValueError("proof request differs")
    # Execute preverified source bytes, and pass only the already checked four
    # literal dependencies through the reviewed intake’s fixed DEPS interface.
    prefix="DEPS="+repr({k:b.decode("utf-8") for k,b in deps.items() if k!="intake.py"})+"\n"
    cp=subprocess.run([sys.executable,"-I","-B","-c",prefix+deps["intake.py"].decode("utf-8")],input=wire,capture_output=True,check=True,timeout=30)
    r=json.loads(cp.stdout);receipt=r["intake_receipts"][0];q=r["dossier"]["report"]
    expected={"aq01_exact_commit":COMMIT,"reviewed_file_sha256":PINS,"synthetic_claim":req["claims"][0],
              "canonical_intake_request_sha256":sha(wire),"aq01_output_sha256":sha(cp.stdout),
              "canonical_edition_sha256":receipt["canonical_input_sha256"],
              "fractional_timestamp_mapping":receipt["observed_at_mapping"],
              "structural_reference_status":q["claims"][0]["references"][0]["status"],
              "dossier_status":q["status"],"linked_rights":q["records"][0]["rights"]["declared_status"],"tested":True,"exit":cp.returncode}
    if expected!=proof or receipt["validated_receipt"]!=o["editions"][2]["validated_receipt"] or q["records"][0]["source"]["observed_at"] is not None:
        raise ValueError("handoff proof differs")
    return expected
if __name__=="__main__":print(json.dumps(verify(),sort_keys=True,indent=2))
