"""Independent native v70 Sturm root count interval workload."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.literal_typed_lookup_preview"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="74.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def a(l,r,policy="literal"):return dict(left=l,right=r,left_keys=["id","group"],right_keys=["key","class"],right_fields=["label","value"],null_policy=policy)
cases=[]
for key,group,label,value in [(0,"book","zero",0),(False,"sheet","false",False),(True,"chart","true",True),(1,"task","one",1),("1","date","string","one"),(None,"paper","null",None),("雪","record","unicode","é"),("","grid","empty","")]:
 cases.append((a([dict(id=key,group=group)],[dict(key=key,**{"class":group},label=label,value=value)]),"matched",dict(label=label,value=value),1))
cases.extend([(a([{"id":"x"}],[]),"missing_key",None,0),(a([{"id":None,"group":"x"}],[],"never"),"null_key",None,0),(a([{"id":False,"group":"x"}],[{"key":0,"class":"x"}]),"unmatched",None,0),(a([{"id":1,"group":"x"}],[{"key":1,"class":"x"},{"key":1,"class":"x"}]),"ambiguous",None,2)])
bad=[{},dict(a([],[]),left=[{}]*257),dict(a([],[]),left_keys=["id","id"]),dict(a([],[]),right=[{"key":2**53}]),dict(a([],[]),right_fields=[]),dict(a([],[]),null_policy="coerce")]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for args,status,projection,count in cases:
  z=call(args,mode);x=z["rows"][0]
  assert x["status"]==status;assert x["right_projection"]==projection;assert x["match_count"]==count;assert z["counts"][status]==1
  positive+=1;checks+=4;out.append(z)
 for args in bad:call(args,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
