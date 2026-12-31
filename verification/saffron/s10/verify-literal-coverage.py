"""Reconcile literal Unicode label coverage after corrected compact adapter."""
import csv,hashlib,io,json,sys,unicodedata,subprocess
from pathlib import Path
from datetime import date,timedelta
from fractions import Fraction
root=Path(sys.argv[1]).resolve()
pins={"coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d","coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23","compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a"}
def sha(x):return hashlib.sha256(x).hexdigest()
for f,h in pins.items():assert sha((root/f).read_bytes())==h
def run(f,data,ok=True):
    r=subprocess.run([sys.executable,str(root/f)],input=data,capture_output=True)
    assert (r.returncode==0) if ok else (r.returncode==2 and not r.stdout and r.stderr.startswith(b"Invalid input:"))
    return r.stdout if ok else r.stderr.decode().strip()
def encode(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
labels=["Café","Cafe\u0301","東京","العربية","🙂","👩‍🔬"," A ","001"]
spans=[(0,3),(1,5),(2,4),(3,7),(4,8),(5,9),(6,8),(8,10)]
origin=date(2024,2,26)
def day(i):return (origin+timedelta(days=i)).isoformat()
a={"start":day(0),"end":day(10),"spans":[{"id":x,"start":day(lo),"end":day(hi)} for x,(lo,hi) in zip(labels,spans)]}
raw=encode(a)
orig=run("coverage.py",raw);compact=run("compact_coverage.py",orig);table=run("coverage_csv.py",compact);restored=run("coverage_import.py",table)
assert orig==restored
q=json.loads(restored)
assert q["input_sha256"]==sha(raw)
# Day-by-day membership oracle and literal label totals independent of segment arithmetic.
reference=[{x for x,(lo,hi) in zip(labels,spans) if lo<=d<hi} for d in range(10)]
observed=[]
for row in q["segments"]:observed += [set(row["ids"])]*row["days"]
assert observed==reference
expected_totals={x:hi-lo for x,(lo,hi) in zip(labels,spans)}
actual_totals={x:sum(row["days"] for row in q["segments"] if x in row["ids"]) for x in labels}
assert actual_totals==expected_totals
assignments=sum(actual_totals.values());covered=sum(bool(x) for x in reference);overlap=sum(len(x)>1 for x in reference)
assert (q["covered_days"],q["overlap_days"],q["uncovered_days"])==(covered,overlap,10-covered)
assert len(set(labels))==8 and len({unicodedata.normalize("NFC",x) for x in labels})==7
assert assignments!=covered
w=io.StringIO(newline="");writer=csv.writer(w,lineterminator="\r\n");writer.writerow(["label","literal_codepoints","utf8_bytes","assignment_days"])
for label in labels:writer.writerow([label,len(label),len(label.encode()),actual_totals[label]])
worksheet=w.getvalue().encode()
# The importer explicitly accepts edited rows. Demonstrate provenance consistency
# does not guarantee original producer topology after an edit.
d=json.loads(orig);d["segments"]=[{"start":day(0),"end":day(1),"days":1,"ids":[labels[0]]},{"start":day(1),"end":day(2),"days":1,"ids":[]},{"start":day(2),"end":day(10),"days":8,"ids":[labels[0]]}]
d.update(covered_days=9,overlap_days=0,uncovered_days=1)
edited=run("coverage_csv.py",encode(d));rebuilt=run("coverage_import.py",edited);assert json.loads(rebuilt)["input_sha256"]==sha(raw)
assert json.loads(rebuilt)!=q
refusal=run("compact_coverage.py",rebuilt,False)
assert "reappears" in refusal
Path("literal-coverage-worksheet.csv").write_bytes(worksheet)
print(json.dumps({"schema":"saffron-literal-coverage-correction-v1","source_sha256":pins,"source_refs":{"coverage.py":{"path":"portable_pepe/native_data/saffron_date_coverage.py","ref":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9"},"coverage_csv.py":{"path":"portable_saffron/s08/coverage_csv/coverage_csv.py","ref":"58ea95902739390b0bbc2acfbcc325ce1ee2631c"},"coverage_import.py":{"path":"portable_saffron/s09/coverage_import/coverage_import.py","ref":"d2032523cb5e8d9c377c10bda9e4092ddcd00c17"},"compact_coverage.py":{"path":"portable_saffron/s09/compact_coverage/compact_coverage.py","ref":"03e7e7186122b420fb2a1ac7dd8b4d3d0124de5c"}},"grade":"actual isolated direct source CLI","input":a,"label_totals":actual_totals,"expected_label_totals":expected_totals,"literal_identity_count":8,"NFC_mutant_count":7,"assignment_days":assignments,"covered_days":covered,"overlap_days":overlap,"mean_assignments_per_day":str(Fraction(assignments,10)),"raw_sha256":sha(raw),"original_sha256":sha(orig),"restored_sha256":sha(restored),"compact_sha256":sha(compact),"csv_sha256":sha(table),"worksheet_sha256":sha(worksheet),"edited_receipt_digest_matches_original_input":True,"edited_receipt_equals_original":False,"corrected_compactor_refusal":refusal,"unicode_version":unicodedata.unidata_version,"limitations":"Code points are not grapheme clusters. Edited CSV remains an editable typed representation; preserved digest is not authentication. No formula execution, installed host or deployment."},ensure_ascii=True,indent=2,sort_keys=True))
