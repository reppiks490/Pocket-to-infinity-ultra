"""Exact descriptive worksheet for a bounded, validated civil-date coverage receipt."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import hashlib,json,subprocess,sys
LIMIT=1048576
COMPACTOR_SHA256="52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a"
def digest(b):return hashlib.sha256(b).hexdigest()
def worksheet(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 1048576 bytes")
    dependency=Path(__file__).resolve().with_name("compact_coverage.py")
    if not dependency.is_file() or digest(dependency.read_bytes())!=COMPACTOR_SHA256:raise ValueError("missing or mismatched pinned compactor")
    p=subprocess.run([sys.executable,"-B",str(dependency)],input=raw,capture_output=True,timeout=10)
    if p.returncode:raise ValueError(p.stderr.decode("utf8",errors="replace").strip()[:300])
    data=json.loads(p.stdout)
    per_id=Counter();hist=Counter()
    for row in data["segments"]:
        days=row["days"];ids=row["ids"];hist[len(ids)]+=days
        for name in ids:per_id[name]+=days
    assignments=sum(per_id.values())
    if assignments!=sum(active*days for active,days in hist.items()):raise ValueError("assignment totals disagree")
    total=data["days"];covered=data["covered_days"]
    return {"schema":"saffron-coverage-capacity-worksheet-v1",
      "receipt_sha256":digest(raw),"source_input_sha256_label":data["input_sha256"],
      "horizon_days":total,"covered_days":covered,"overlap_days":data["overlap_days"],"uncovered_days":data["uncovered_days"],
      "assignment_days":assignments,"covered_fraction":str(Fraction(covered,total)),
      "average_active_all":str(Fraction(assignments,total)),"average_active_covered":str(Fraction(assignments,covered)) if covered else None,
      "peak_active":max(hist),"active_day_histogram":[{"active":active,"days":hist[active]} for active in sorted(hist)],
      "per_id_days":[{"id":name,"days":per_id[name]} for name in sorted(per_id)],
      "limitations":"Civil-date counts only, not workdays, hours, cost, capacity constraints or authenticated source truth."}
def main():
    try:result=worksheet(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError,OSError,subprocess.TimeoutExpired) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    print(json.dumps(result,ensure_ascii=True,sort_keys=True,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
