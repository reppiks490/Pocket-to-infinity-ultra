"""Exact same-input Python/ECMAScript panel comparison; fixed local modules only."""
import hashlib,json,platform,subprocess
from pathlib import Path
from portable_lattice.l12.balanced.balanced_panel import balanced
prior=json.loads(Path("prior.json").read_bytes())
assert hashlib.sha256(Path("prior.json").read_bytes()).hexdigest()=="6b38e7ce654b4a233298dca9b29f3e20ef084248d83e24311b021da42ad8b762"
cases=prior["cases"]
def proj(r):
    return dict(balanced=r["counts"]["all_observed"],eligible=r["counts"]["all_eligible"],wave_observed=[x["counts"]["eligible_observed"] for x in r["selected_wave_audits"]],wave_denominators=[x["eligible_denominator"] for x in r["selected_wave_audits"]],pair_observed=[x["observed_both_count"] for x in r["pairs"]],pair_eligible=[x["eligible_both_count"] for x in r["pairs"]],never=r["counts"]["never_reported_ids"],balanced_over_known_eligible=r["fractions"]["balanced_of_all_eligible"]["ratio"],balanced_over_roster=r["fractions"]["balanced_of_roster"]["ratio"])
def extra(id,roster,records,expected):
    return dict(id=id,args=dict(roster=roster,waves=["a"],selected_waves=["a"],records=records),expected=expected)
def rec(id):return dict(id=id,wave="a",eligible=True,observed=True)
cases += [
extra("unicode-code-point-order",["😀","\ue000","é"],[rec("😀"),rec("é"),rec("\ue000")],dict(balanced=3,eligible=3,wave_observed=[3],wave_denominators=[3],pair_observed=[],pair_eligible=[],never=0,balanced_over_known_eligible="1",balanced_over_roster="1")),
extra("empty-declared-roster",[],[],dict(balanced=0,eligible=0,wave_observed=[0],wave_denominators=[0],pair_observed=[],pair_eligible=[],never=0,balanced_over_known_eligible=None,balanced_over_roster=None))]
Path("requests.json").write_text(json.dumps([x["args"] for x in cases],ensure_ascii=True))
node=subprocess.run(["node","panel-driver.mjs"],capture_output=True,check=True,timeout=15,text=True)
js=json.loads(node.stdout);assert len(js)==len(cases)
out=[]
for c,j in zip(cases,js):
    try:p=balanced(**c["args"])
    except ValueError:
        assert c["expected"]=="refused" and j=={"refused":True}
        out.append(dict(id=c["id"],input=c["args"],expected="refused",python="refused",javascript="refused",status="EXPECTED_REFUSAL",reused=True));continue
    # Python-only provenance properties are explicitly outside parity projection.
    pins={k:p.pop(k) for k in ["l12_source_sha256","l12_full_audit_sha256"]}
    assert p==j["result"],(c["id"],p,j)
    assert proj(p)==c["expected"],(c["id"],proj(p),c["expected"])
    if c["id"]=="unicode-code-point-order":assert p["cohorts"]["balanced_observed_ids"]==["é","\ue000","😀"]
    out.append(dict(id=c["id"],input=c["args"],expected=c["expected"],actual_projection=proj(p),python_only_provenance=pins,common_result_sha256=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),common_result=p,full_common_result_equal=True,status="PASS",reused=c["id"] not in ("unicode-code-point-order","empty-declared-roster")))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
print(json.dumps(dict(source_pin="6f63bd9f9b60fc970e0450b16f635be1eac1bd26",sources={p:sha(p) for p in ["panel.mjs","portable_lattice/l12/balanced/balanced_panel.py","portable_lattice/l12/attrition.py","prior.json","panel-driver.mjs"]},python=platform.python_version(),node=subprocess.check_output(["node","--version"],text=True).strip(),cases=out,limits="Prior five cases replayed, two new. Full common result equality excluding only Python provenance fields, not browser/native/deployed or actual research inference."),separators=(",",":"),sort_keys=True,ensure_ascii=True))
