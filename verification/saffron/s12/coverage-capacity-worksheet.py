"""Exact fixed worksheet arithmetic for S06/S09 abstract date coverage."""
from pathlib import Path
from datetime import date,timedelta
from fractions import Fraction
from collections import Counter
import csv,hashlib,io,json
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
original=(here/"original.json").read_bytes();restored=(here/"reconstructed.json").read_bytes()
assert sha(original)=="5406d9b5eeae684f152dbab950ad95a96f06359c0dbeee47e840b71dba0d9066"
assert sha(restored)=="0f65a78f4b88f5fd16658ca6ccd224aa7307faefabc4955c509190091fdc9263"
a=json.loads(original);r=json.loads(restored)
assert r["input_sha256"]==sha(original)
row_total=sum(x["days"]*len(x["ids"]) for x in r["segments"])
by_id=Counter()
for x in r["segments"]:
    for name in x["ids"]:by_id[name]+=x["days"]
# Independent per-day enumeration from original spans, not from segment rows.
start,end=date.fromisoformat(a["start"]),date.fromisoformat(a["end"])
counts=Counter();coverage=overlap=0
for i in range((end-start).days):
    d=start+timedelta(days=i)
    active=[s["id"] for s in a["spans"] if date.fromisoformat(s["start"])<=d<date.fromisoformat(s["end"])]
    coverage+=bool(active);overlap+=len(active)>1;counts.update(active)
assert by_id==counts
assert row_total==sum(counts.values())==5
assert coverage==r["covered_days"]==4 and overlap==r["overlap_days"]==1
assert row_total!=coverage # Detect conflating assignment-days and covered-day count.
assert r["days"]==6 and r["uncovered_days"]==2
rows=[["metric","value","definition"],
      ["horizon_days",r["days"],"sum segment days"],
      ["covered_days",coverage,"sum days with active IDs"],
      ["overlap_days",overlap,"sum days with two or more IDs"],
      ["uncovered_days",r["days"]-coverage,"horizon minus covered"],
      ["assignment_days",row_total,"sum segment days times active ID count"],
      ["mean_active_all_days",str(Fraction(row_total,r["days"])),"assignment days divided by horizon days"],
      ["mean_active_covered_days",str(Fraction(row_total,coverage)) if coverage else "","assignment days divided by covered days; blank if zero"],
      *[["assignment_days_"+k,v,"sum days active for ID"] for k,v in sorted(by_id.items())]]
buf=io.StringIO(newline="");csv.writer(buf,lineterminator="\r\n").writerows(rows);out=buf.getvalue().encode()
(here/"worksheet.csv").write_bytes(out)
print(json.dumps({"grade":"actual isolated exact arithmetic with independent per-day enumeration; worksheet formulas are definitions only",
"source_input_sha256":sha(original),"typed_receipt_sha256":sha(restored),"worksheet_sha256":sha(out),
"assignment_days":row_total,"covered_days":coverage,"overlap_days":overlap,"mean_active_all_days":"5/6",
"mean_active_covered_days":"5/4","per_id":dict(by_id),"wrong_covered_equals_assignment_refused":True},indent=2,sort_keys=True))
