"""Verify and summarize L20-K evidence without executing archived code."""
import ast,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def summarize(matrix,index):
    pins={p["id"]:p["sha256"] for p in index}
    if len(pins)!=20:raise ValueError("Unexpected archive count")
    cells=matrix["cells"];expected_cells={f"py{p}-{l}-{z}" for p in (312,313) for l in ("c","utf8") for z in ("utc","chicago")}
    if {c["cell"] for c in cells}!=expected_cells or len(cells)!=8:raise ValueError("Cell inventory mismatch")
    rows=[];failures=[];observed=pass_methods=fixture_count=fixture_pass=0
    for c in cells:
        probe=c["runtime_probe"];loc=c["requested_locale"];zone=c["requested_timezone"]
        env_ok=(c["probe_passed"] and probe.get("locale") in ({'C'} if loc=="C" else {"C.UTF-8","C.utf8"})
                and ((probe.get("tz")==["UTC","UTC"] and probe.get("january")=="2025-01-01T00:00:00" and probe.get("july")=="2025-07-01T00:00:00") if zone=="UTC" else
                (probe.get("tz")==["CST","CDT"] and probe.get("january")=="2024-12-31T18:00:00" and probe.get("july")=="2025-06-30T19:00:00")))
        if not env_ok: failures.append({"cell":c["cell"],"kind":"environment_probe","probe":probe})
        packs=c["packs"]
        if len(packs)!=20 or {p["id"]:p["source_sha256"] for p in packs}!=pins:raise ValueError("Pack identity mismatch")
        cm=cp=cf=cfp=0
        for p in packs:
            t=p["tests"];n=t["observed_methods"] or 0;cm+=n;cp+=n if t["passed"] else 0
            if not t["passed"]:failures.append({"cell":c["cell"],"archive":p["id"],"kind":"methods","observed":n,"expected":t["expected_methods"],"exit":t["exit_code"]})
            for f in p["fixtures"]:
                cf+=1;cfp+=int(f["exact_match"])
                if not f["exact_match"]:failures.append({"cell":c["cell"],"archive":p["id"],"kind":"fixture","fixture":f["input"],"exit":f["exit_code"],"actual_sha256":f["actual_sha256"],"expected_sha256":f["expected_sha256"]})
        observed+=cm;pass_methods+=cp;fixture_count+=cf;fixture_pass+=cfp
        rows.append({"cell":c["cell"],"environment_verified":env_ok,"observed_method_executions":cm,"methods_in_passing_suites":cp,"fixture_comparisons":cf,"fixture_exact_matches":cfp})
    extra=matrix["separate_parity_receipts"]
    if len(extra)!=4 or {(p["runtime"],p["id"]) for p in extra}!={(r,n) for r in ("py312","py313") for n in ("L11-C","L17-C")}:raise ValueError("Parity inventory mismatch")
    parity_cases=sum(p["counts"].get("node_cli_invocations",0) for p in extra)
    parity_pass=sum(p["counts"].get("passed",0) for p in extra)
    for p in extra:
        if not p["passed"]:failures.append({"runtime":p["runtime"],"archive":p["id"],"kind":"parity","exit":p["exit_code"]})
    initial=[x["initial_setup_failure"] for c in cells for x in c["packs"] if "initial_setup_failure" in x]
    retries=len(initial)
    if retries!=matrix["setup_retry_count"]:raise ValueError("Retry count mismatch.")
    original_methods=sum(x["tests"]["observed_methods"] or 0 for x in initial)
    original_fixtures=sum(len(x["fixtures"]) for x in initial)
    original_exact=sum(f["exact_match"] for x in initial for f in x["fixtures"])
    return {"schema":"pocket-lattice-l20-k-portability-summary-v1","status":("PASS_AFTER_HARNESS_CORRECTION" if retries else "PASS") if not failures else "PARTIAL",
            "setup_retry_count":retries,"initial_setup_failed_suites":sum(not x["tests"]["passed"] for x in initial),"initial_setup_fixture_mismatches":original_fixtures-original_exact,"all_observed_method_executions_including_retries":observed+original_methods,"all_fixture_attempts_including_retries":fixture_count+original_fixtures,"all_exact_fixture_attempts_including_retries":fixture_pass+original_exact,
            "archives":20,"cells":8,"unique_test_methods_planned":147,"repeated_method_executions_observed":observed,
            "method_executions_in_passing_suites":pass_methods,"direct_fixtures_unique":21,"fixture_comparisons":fixture_count,"fixture_exact_matches":fixture_pass,
            "separate_parity_case_executions":parity_cases,"separate_parity_cases_passed":parity_pass,
            "separate_parity_receipts_exact":sum(p["exact_receipt_match"] for p in extra),"separate_parity_receipts_same_except_runtime":sum(p["same_except_explicit_python_runtime"] for p in extra),
            "cell_summary":rows,"failures":failures}
def main():
    tree=ast.parse((ROOT/"run_matrix.py").read_text());pin=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="INDEX_PIN" for t in n.targets))
    raw=(ROOT/"SOURCE_INDEX.json").read_bytes()
    if sha(raw)!=pin:raise ValueError("Source index pin mismatch.")
    matrix=json.loads((ROOT/"matrix.json").read_text());index=json.loads(raw)
    r=summarize(matrix,index);print(json.dumps(r,sort_keys=True,indent=2))
if __name__=="__main__":main()

