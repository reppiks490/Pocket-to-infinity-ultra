import json,csv,io,hashlib
from interval_csv import export
FIELDS="kind id operation left_state left_raw right_state right_raw status exact_lower exact_upper outer_lower outer_upper inner_lower inner_upper grid_points detail".split()
def expected(kind,id,**kw):return [dict(kind=kind,id=id,**kw).get(k) for k in FIELDS]
def run():
 patterns=[
 ("add",["-1/3","2/3"],["0","0"],"observed","observed","bounded",["-1/3","2/3","-0.4","0.7","-0.3","0.6",10,{"exact_width":"1","lower_expansion":"1/15","upper_expansion":"1/30"}]),
 ("subtract",["2","3"],["1","2"],"observed","observed","bounded",["0","2","0.0","2.0","0.0","2.0",21,{"exact_width":"2","lower_expansion":"0","upper_expansion":"0"}]),
 ("multiply",["-2","3"],["-4","5"],"observed","observed","bounded",["-12","15","-12.0","15.0","-12.0","15.0",271,{"exact_width":"27","lower_expansion":"0","upper_expansion":"0"}]),
 ("divide",["1","2"],["-1","1"],"observed","observed","undefined_possible_zero",[None]*8),
 ("add",None,["0","0"],"absent","observed","incomplete",[None]*8),
 ("add",None," ","null","blank","incomplete",[None]*8),
 ("add",False,None,"invalid","absent","incomplete",[None]*8),
 ("add",["1/31","1/30"],["0","0"],"observed","observed","bounded",["1/31","1/30","0.0","0.1",None,None,0,{"exact_width":"1/930","lower_expansion":"1/31","upper_expansion":"1/15"}])]
 data=[];valid=[]
 for i in range(64):
  op,l,r,ls,rs,status,vals=patterns[i%8];id=f"i{i}"
  x={"id":id,"op":op}
  if ls!="absent":x["left"]=l
  if rs!="absent":x["right"]=r
  data.append(x)
  valid.append(expected("record",id,operation=op,left_state=ls,left_raw=l,right_state=rs,right_raw=r,status=status,**dict(zip(FIELDS[8:],vals))))
 summary={"declared":64,"places":1,"both_observed":40,"bounded":32,"undefined":8,"incomplete":24,"both_observed_coverage":"5/8","bounded_fraction_of_observed":"4/5",
 "left_absent":8,"left_null":8,"left_blank":0,"left_invalid":8,"left_observed":40,
 "right_absent":8,"right_null":0,"right_blank":8,"right_invalid":0,"right_observed":48}
 ref=[expected("summary",k,detail=v) for k,v in summary.items()]+valid
 encoded=export({"items":data,"places":1});reader=csv.reader(io.StringIO(encoded,newline=""));assert next(reader)==FIELDS
 actual=[[json.loads(c) for c in row] for row in reader];assert actual==ref,len(actual)
 mods=[]
 for r,c,v in ((18,14,11),(21,7,"bounded"),(25,14,1)):
  alt=[x.copy() for x in actual];alt[r][c]=v;assert alt!=ref;mods.append([r,c])
 return {"rows":len(actual),"columns":len(FIELDS),"positions":82*16,"bounded":32,"undefined":8,"incomplete":24,"mutated_cells_detected":mods,"mismatches":0,"csv_sha256":hashlib.sha256(encoded.encode()).hexdigest()}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
