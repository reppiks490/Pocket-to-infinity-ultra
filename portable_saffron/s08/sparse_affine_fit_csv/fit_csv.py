"""Typed literal CSV for exact descriptive paired fit evidence."""
import csv,io,json,sys,hashlib
from pathlib import Path
from fit_coverage import audit
from affine_fit import need,unique
PINS={'affine_fit.py':'291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef','fit_coverage.py':'c4d286768504ffe32c8f7e55ddb9b00aa8aca1f0047e305abcffdd562b9ba159'}
HEADER=['kind','id','role','status','x_state','x_raw','x_exact','y_state','y_raw','y_exact','fitted','residual','within_tolerance','outside_fit_range','value']
def lit(v):return 'json:'+json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def exact(v):return 'exact:'+str(v)
def export(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 a=audit(d);fit=a['fit'] or {};byindex={v['index']:v for v in fit.get('rows',[])};buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=HEADER,lineterminator='\r\n');w.writeheader()
 summary=[('status',a['status']),('reason',a['reason']),('tolerance',a['tolerance']),('source_digest',hashlib.sha256(lit(d).encode()).hexdigest())]
 for role in ('fit','check'):
  summary.extend((role+'_'+k,v) for k,v in a['coverage'][role].items())
 for k in ('slope','intercept','fit_sse','normal_residual_sum','normal_x_residual_sum','naive_float_slope','check_within_tolerance'):
  summary.append((k,fit.get(k)))
 for k,v in summary:w.writerow(dict(kind='summary',id=k,value=lit(v)))
 for p in a['rows']:
  row=dict(kind='pair',id=exact(p['index']),role=p['role'],status='included' if p['index'] in byindex else 'complete_fit_unavailable' if p['complete'] else 'incomplete')
  for axis in ('x','y'):
   v=p[axis];row[axis+'_state']=v['state']
   if 'raw'in v:row[axis+'_raw']=lit(v['raw'])
   if 'exact'in v:row[axis+'_exact']=exact(v['exact'])
  if p['index'] in byindex:
   v=byindex[p['index']]
   for k in ('fitted','residual'):row[k]=exact(v[k])
   for k in ('within_tolerance','outside_fit_range'):row[k]=lit(v[k])
  w.writerow(row)
 return buf.getvalue()
def verify(d,b):
 need(type(b) is str and b==export(d),'exact CSV mismatch');return True
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
