"""Compare exact same four prior independent S11 inputs, no new case count."""
import hashlib,json,platform,subprocess
from pathlib import Path
from portable_lattice.l17.impact.lineage_impact import run,InvalidGraph
pinned=[("lineage.mjs","16df6785e58a709d223b56620539167fe2841854","portable_lattice/l17/js-impact/lineage.mjs"),("portable_lattice/l17/impact/lineage_impact.py","378fc74e173993bc54c6d17351f5d4e5d4f8d065","portable_lattice/l17/impact/lineage_impact.py"),("portable_lattice/l17/provenance_dag.py","378fc74e173993bc54c6d17351f5d4e5d4f8d065","portable_lattice/l17/provenance_dag.py"),("prior.json","95f555e605643ac58ed4497048c2310d12dc2508","evidence/saffron/s11/lineage-identity-result.json")]
def sha(b):return hashlib.sha256(b).hexdigest()
def projection(r):
    return dict(affected=r["affected_dataset_ids"],not_reached=r["not_reached_nonseed_dataset_ids"],weak_only=r["weakly_related_not_reached_dataset_ids"],combined_ancestors=next(x["changed_ancestor_dataset_ids"] for x in r["combined_affected"] if x["dataset_id"]=="combined"),execution=r["execution_performed"],actual_invalidated=r["actual_invalidation_verified"])
cases=[]
prior=json.loads(Path("prior.json").read_bytes())
assert len(prior["cases"])==4
for c in prior["cases"]:
    raw=json.dumps(c["args"],sort_keys=True,separators=(",",":")).encode()
    try:py=dict(status="ok",result=run(raw))
    except InvalidGraph:py=dict(status="invalid_graph")
    except ValueError:py=dict(status="invalid_input")
    proc=subprocess.run(["node","lineage-driver.mjs"],input=raw,capture_output=True,timeout=10)
    assert proc.returncode==0 and not proc.stderr
    js=json.loads(proc.stdout)
    assert py==js,(c["id"],py,js)
    actual=projection(py["result"]) if py["status"]=="ok" else py["status"]
    assert actual==c["expected"]
    cases.append(dict(id=c["id"],input=c["args"],input_sha256=sha(raw),expected=c["expected"],actual=actual,python=py,node=js,reused=True,parity=True,status="pass" if py["status"]=="ok" else "refused_as_expected"))
# Wrong content-hash identity would include the sibling report even for single seed.
assert "report-b" not in cases[0]["actual"]["affected"]
print(json.dumps(dict(grade="actual isolated",runtime=dict(python=platform.python_version(),node=subprocess.check_output(["node","--version"],text=True).strip()),sources=[dict(path=path,ref=ref,sha256=sha(Path(local).read_bytes())) for local,ref,path in pinned],cases=cases,negative_control=dict(wrong_sibling_included="report-b",detected=True),new_unique_cases=0,limitations="Reused independent S11 identity oracle, full direct Python/Node result equality, no browser, graph execution, actual invalidation or native registration."),indent=2,sort_keys=True))
