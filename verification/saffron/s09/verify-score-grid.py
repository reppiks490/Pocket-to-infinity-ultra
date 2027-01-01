"""Independent typed 500-item synthetic score receipt grid."""
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from fractions import Fraction as F
import csv,io,json,hashlib
from score_csv import export,verify
from score_coverage import audit
HEADER=["kind","id","status","weight","maximum","earned_type","earned_json","percent_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold","detail_value"]
def j(v):return "json:"+json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"))
def display(p):
 with localcontext() as c:
  c.prec=80
  return str((Decimal(p.numerator)/Decimal(p.denominator)).quantize(Decimal("0.01"),rounding=ROUND_HALF_EVEN))
items=[];obs=[];expect=[];known=F(0);ow=0;tw=0;seen=0;threshold=F(70)
for i in range(500):
 k=f"I{i:03}";m=i%9+1;w=i%7+1;tw+=w;items.append({"id":k,"maximum":m,"weight":w})
 status=("observed","absent","missing","null","blank","invalid","observed","invalid")[i%8];val=None
 if status=="observed":val=0 if i%8==6 else (i*11)%(m+1)
 elif status=="blank":val=" \t"
 elif status=="invalid":val=False if i%8==5 else "e\u0301，🙂\r\n\"quoted\""
 t="absent" if status=="absent" else "missing" if status=="missing" else "null" if val is None else {int:"integer",bool:"boolean",str:"text"}[type(val)]
 if t!="absent":
  r={"id":k}
  if t!="missing":r["earned"]=val
  obs.append(r)
 score=[""]*5
 if status=="observed":
  x=F(val,m);known+=x*w;ow+=w;seen+=1;p=x*100;d=display(p);ex=p>=threshold;rd=F(d)>=threshold
  score=[str(p),d,str(ex).lower(),str(rd).lower(),str(ex!=rd).lower()]
 expect.append(["item",k,status,str(w),str(m),t,"" if t in ("absent","missing") else j(val),*score,""])
a={"items":items,"observations":obs,"threshold_percent":"70","places":2,"mode":"half_even"};raw=export(a);g=list(csv.reader(io.StringIO(raw,newline="")))
assert g[0]==HEADER and len(g)==521 and g[21:]==expect
meta={(r[0],r[1]):json.loads(r[12][5:]) for r in g[1:20]}
for k,v in {"total_items":500,"observed_items":seen,"total_weight":tw,"observed_weight":ow,"weight_coverage":str(F(ow,tw)),"lower_percent":str(known*100/tw),"upper_percent":str((known+tw-ow)*100/tw),"threshold_state":"unresolved"}.items():assert meta["summary",k]==v,(k,v)
assert meta["observed_score","percent_exact"]==str(known*100/ow)
d=hashlib.sha256(json.dumps(audit(a),sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest();assert g[20][12]=="sha256:"+d
assert not verify(a,raw.replace("json:false","json:true",1));a["items"].reverse();a["observations"].reverse();assert raw==export(a)
print(json.dumps({"source_ref":"dd1f39f8477d372738acf1d3f0c1e9646130cad8","source_sha256":"7c5c5d658e897023f668890f675f024161d28ec94ac36449fc2bdb6e8f1b94de","command":"python3 -B verify-score-grid.py","data_rows":520,"item_rows":500,"exact_item_cells":6500,"observed_items":seen,"weight_coverage":str(F(ow,tw)),"observed_percent":str(known*100/ow),"lower_percent":str(known*100/tw),"upper_percent":str((known+tw-ow)*100/tw),"digest":d,"csv_bytes":len(raw.encode()),"csv_sha256":hashlib.sha256(raw.encode()).hexdigest(),"mutation_refused":True,"reverse_identical":True,"scope":"actual isolated synthetic score checks; no official grade, actual gradebook or native host"},sort_keys=True,indent=2))
