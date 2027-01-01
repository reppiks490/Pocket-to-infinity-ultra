import json,csv,io,hashlib,subprocess
from portable_csv import export
FIELDS="kind id operation left_state left_raw_json right_state right_raw_json status exact_lower exact_upper outer_lower outer_upper inner_lower inner_upper grid_points_exact grid_points_safe detail".split()
def expected(kind,id,**kw):return [dict(kind=kind,id=id,**kw).get(k) for k in FIELDS]
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"))
def run():
 data=[];valid=[]
 for i in range(64):
  j=i%8;id=f"i{i}";op="divide" if j==4 else "add"
  if j in (0,1,2,7):
   upper=[str(2**53-2),str(2**53),str(10**32),"","","","","0"][j]
   l=["0",upper];r=["0","0"];n=int(upper)+1
   ls=rs="observed";status="bounded"
   vals=["0",upper,"0",upper,"0",upper,str(n),n if n<=2**53-1 else None,{"exact_width":upper,"lower_expansion":"0","upper_expansion":"0"}]
  elif j==3:
   l=["1/3","2/3"];r=["0","0"];ls=rs="observed";status="bounded";vals=["1/3","2/3","0","1",None,None,"0",0,{"exact_width":"1/3","lower_expansion":"1/3","upper_expansion":"1/3"}]
  elif j==4:
   l=["0","0"];r=["0","1"];ls=rs="observed";status="undefined_possible_zero";vals=[None]*9
  elif j==5:
   l=r=None;ls="absent";rs="null";status="incomplete";vals=[None]*9
  else:
   l=9007199254740993;r=False;ls=rs="invalid";status="incomplete";vals=[None]*9
  x={"id":id,"op":op}
  if ls!="absent":x["left"]=l
  if rs!="absent":x["right"]=r
  data.append(x)
  valid.append(expected("record",id,operation=op,left_state=ls,left_raw_json=dump(l) if ls!="absent" else None,right_state=rs,right_raw_json=dump(r) if rs!="absent" else None,status=status,**dict(zip(FIELDS[8:],vals))))
 summary={"schema_version":2,"declared":64,"places":0,"both_observed":48,"bounded":40,"undefined":8,"incomplete":16,"both_observed_coverage":"3/4","bounded_fraction_of_observed":"5/6",
 "left_absent":8,"left_null":0,"left_blank":0,"left_invalid":8,"left_observed":48,"right_absent":0,"right_null":8,"right_blank":0,"right_invalid":8,"right_observed":48}
 ref=[expected("summary",k,detail=v) for k,v in summary.items()]+valid
 encoded=export({"items":data,"places":0});reader=csv.reader(io.StringIO(encoded,newline=""));assert next(reader)==FIELDS
 raw=list(reader);actual=[[json.loads(c) for c in row] for row in raw];assert actual==ref
 program="""
const d=JSON.parse(require('fs').readFileSync(0,'utf8'));let checked=0;
function canon(v){if(v&&typeof v==='object'&&!Array.isArray(v))return Object.fromEntries(Object.keys(v).sort().map(k=>[k,canon(v[k])]));if(Array.isArray(v))return v.map(canon);return v}
for(let i=0;i<d.raw.length;i++){const actual=d.raw[i].map(JSON.parse);for(let j=0;j<actual.length;j++){if(JSON.stringify(canon(actual[j]))!==JSON.stringify(canon(d.expected[i][j])))throw Error('cell mismatch');checked++}
if(i>=19&&actual[14]!==null){const n=BigInt(actual[14]);const safe=actual[15];if(n<=9007199254740991n?(safe===null||BigInt(safe)!==n):safe!==null)throw Error('count mismatch')}}
console.log(JSON.stringify({node_positions:checked,node:process.version}));
"""
 q=subprocess.run(["node","-e",program],input=json.dumps({"raw":raw,"expected":ref}),text=True,check=True,capture_output=True)
 res=json.loads(q.stdout);assert res["node_positions"]==83*17
 mods=[]
 for r,c,v in [(20,14,"9007199254740992"),(20,15,9007199254740992),(25,4,"9007199254740992")]:
  alt=[x.copy() for x in actual];alt[r][c]=v;assert alt!=ref;mods.append([r,c])
 return {**res,"rows":83,"columns":17,"positions":1411,"bounded":40,"undefined":8,"incomplete":16,"mutated_cells_detected":mods,"mismatches":0,"csv_sha256":hashlib.sha256(encoded.encode()).hexdigest()}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
