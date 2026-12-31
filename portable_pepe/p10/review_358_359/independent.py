import sys, json, math,csv,io
from datetime import date,timedelta
sys.path[:0]=["sparse_records","shared_workdays"]
from sparse_records import encode,decode
from shared_workdays import compare
p=0;n=0
rows=[{"a":False,"é":-0.0},{"e\u0301":None,"a":0},{"é":"\x00","e\u0301":"😀"},{}]
cols=["e\u0301","a","é"]
packed=encode({"columns":cols,"rows":rows})
assert packed["records"]==[{"present":"011","values":[False,-0.0]},{"present":"110","values":[None,0]},{"present":"101","values":["😀","\x00"]},{"present":"000","values":[]}]
restored=decode(json.loads(json.dumps(packed)))["rows"]
assert json.dumps(restored,sort_keys=True)==json.dumps(rows,sort_keys=True)
assert math.copysign(1,restored[0]["é"])==-1 and type(restored[0]["a"]) is bool
p+=1
for bad in [{"columns":["a"],"records":[{"present":"１","values":[0]}]},{"columns":["a"],"records":[{"present":"1","values":["x"*1025]}]}]:
 try:decode(bad)
 except ValueError:n+=1
 else:raise AssertionError
a=date(2024,2,1);days=[(a+timedelta(days=i)).isoformat() for i in range(50)]
cal=[]
for i in range(16):
 w=[1,2,3,4,5] if i%2==0 else [2,3,4,5,6]
 cal.append({"id":f"C{i}","weekdays":w,"open":[days[3]],"closed":[days[10+i]]})
r=compare({"start":days[0],"end":days[-1],"calendars":cal})
expected=[];counts={c["id"]:0 for c in cal}
for d in days:
 opened=[]
 for c in cal:
  b=d in c["open"] or (d not in c["closed"] and date.fromisoformat(d).isoweekday() in c["weekdays"])
  counts[c["id"]]+=b;opened.append(b)
 if all(opened):expected.append(d)
assert r["shared_dates"]==expected and r["open_counts"]==counts
csvrows=list(csv.reader(io.StringIO(r["csv"])))
assert len(csvrows)==51 and all(len(x)==18 for x in csvrows)
assert [x[0] for x in csvrows[1:] if x[1]=="yes"]==expected
p+=1
for bad in [{"start":days[0],"end":days[-1],"calendars":cal+[cal[0]]},{"start":days[0],"end":days[-1],"calendars":[dict(cal[0],open=[days[3],days[3]]),cal[1]]}]:
 try:compare(bad)
 except ValueError:n+=1
 else:raise AssertionError
print(json.dumps({"additional_positive_workloads":p,"additional_refusals":n,"calendar_common_dates":len(expected),"sparse_rows":len(rows)}))
