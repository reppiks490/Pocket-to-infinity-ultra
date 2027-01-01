import json,csv,io,hashlib
from fractions import Fraction as F
from bin_csv import export
FIELDS="kind id lower upper display_lower display_upper upper_closed value_state weight_state value_raw_json weight_raw_json value weight assignment count paired_count weight_share detail".split()
def row(kind,id,**kw):return [dict(kind=kind,id=id,**kw).get(k) for k in FIELDS]
def run():
 data=[];bins=[];records=[]
 for i in range(64):
  k=str(i);j=i%4;w=None if j==0 else str(j-1);paired=w is not None
  r={"id":k,"value":k}
  if paired:r["weight"]=w
  data.append(r)
  bins.append(row("bin",k,lower=k,upper=str(i+1),upper_closed=i==63,count=1,paired_count=int(paired),weight=w,weight_share=str(F(int(w),48)) if paired else None))
  records.append(row("record",k,value_state="observed",weight_state="observed" if paired else "absent",value_raw_json=json.dumps(k),weight_raw_json=json.dumps(w) if paired else None,value=k,weight=w,assignment=i,detail=paired))
 summary={"declared":64,"values_observed":64,"paired_observed":48,"in_range_count":64,"in_range_paired":48,"in_range_weight":"48","paired_weight":"48","grid_mode":"explicit","grid_width":None,"grid_places":None,"grid_rounding":None,"grid_display_collisions":None,"boundary":"left_closed_right_open_last_closed","value_absent":0,"value_null":0,"value_blank":0,"value_invalid":0,"value_observed":64,"weight_absent":16,"weight_null":0,"weight_blank":0,"weight_invalid":0,"weight_observed":48}
 ref=[row("summary",k,detail=v) for k,v in summary.items()]+bins+[row("outside",k,count=0,paired_count=0,weight=None) for k in ("below","above")]+records
 b=export({"grid":{"mode":"explicit","edges":[str(i) for i in range(65)]},"items":data})
 reader=csv.reader(io.StringIO(b,newline=""));assert next(reader)==FIELDS
 actual=[[json.loads(c) for c in x] for x in reader];assert actual==ref
 changes=[]
 for r,c,v in ((23,12,"0"),(25,16,"1/64"),(89,17,True)):
  a=[x.copy() for x in actual];a[r][c]=v;assert a!=ref;changes.append([r,c])
 return {"rows":153,"columns":18,"positions":2754,"records":64,"paired":48,"in_range_weight":"48","mutated_cells_detected":changes,"mismatches":0,"csv_sha256":hashlib.sha256(b.encode()).hexdigest()}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
