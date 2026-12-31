"""Fixed exact rate worksheet; definitions are text, no spreadsheet evaluation."""
from pathlib import Path
from fractions import Fraction
import csv,hashlib,io,json,subprocess,sys
here=Path(__file__).resolve().parent
p=here/"rate_duration.py"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="eef3555cf7ad64fd7d5f4162f465be483c88e2d748926ea0cd6c7741cdd7e610"
data={"segments":[{"rate":"1","rate_unit":"km/h","duration":"3","duration_unit":"s"},
                  {"rate":"2","rate_unit":"m/s","duration":"2","duration_unit":"s"}]}
raw=json.dumps(data,separators=(",",":"),sort_keys=True).encode()
actual_bytes=subprocess.check_output([sys.executable,str(p)],input=raw);actual=json.loads(actual_bytes)
# Exact independent units definition and fixed named arithmetic.
r1=Fraction(1000,3600);r2=Fraction(2);d1=Fraction(3);d2=Fraction(2)
q1,q2=r1*d1,r2*d2
total=q1+q2;seconds=d1+d2;mean=total/seconds if seconds else None
assert [s["rate_per_second"] for s in actual["segments"]]==[str(r1),str(r2)]
assert [s["net_quantity"] for s in actual["segments"]]==[str(q1),str(q2)]
assert actual["total_quantity"]==str(total)=="29/6"
assert actual["mean_rate_per_second"]==str(mean)=="29/30"
rounded_rate=Fraction("0.28");rounded_total=rounded_rate*d1+q2;assert rounded_total!=total
rows=[["parameter","exact_fraction","unit","definition"],
 ["rate_A",str(r1),"m/s","1000 divided by 3600"],["duration_A",str(d1),"s","supplied"],
 ["quantity_A",str(q1),"m","rate_A times duration_A"],["rate_B",str(r2),"m/s","supplied"],
 ["duration_B",str(d2),"s","supplied"],["quantity_B",str(q2),"m","rate_B times duration_B"],
 ["total",str(total),"m","quantity_A plus quantity_B"],["duration_total",str(seconds),"s","duration_A plus duration_B"],
 ["mean_rate",str(mean),"m/s","total divided by duration_total"],
 ["round_first_wrong_total",str(rounded_total),"m","0.28 times duration_A plus quantity_B (wrong)"]]
b=io.StringIO(newline="");csv.writer(b,lineterminator="\r\n").writerows(rows);out=b.getvalue().encode()
(here/"worksheet.csv").write_bytes(out)
print(json.dumps({"grade":"actual isolated fixed arithmetic and reviewed S04 CLI; no spreadsheet engine",
 "source_sha256":sha(p.read_bytes()),"input_sha256":sha(raw),"actual_receipt_sha256":sha(actual_bytes),
 "worksheet_sha256":sha(out),"exact_total_m":str(total),"exact_mean_m_per_s":str(mean),
 "rounded_first_total_m":str(rounded_total),"absolute_difference_m":str(abs(rounded_total-total))},indent=2,sort_keys=True))
