"""Fixed four-field survey projection receipt issue/consume."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_BYTES=1048576
PINS=(
 ('pivot','portable_pepe/native_data/typed_pivot.py',1842,'8b7a40a5c0c18b32bc425ddae3356fce6348e84eb7372ca7e824516fec013e7a'),
 ('unpivot','portable_pepe/native_data/typed_unpivot.py',2546,'2474fa72fefb9bf92cfcb0b85aa97238073f4176ab346010c5a02d7d9313e1a0'),
 ('missingness','portable_lattice/l06/missingness.py',6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
 ('admission','portable_lattice/l06/projected-observation/admit.py',3954,'fb44f1ece74801e183672da8b457a85482b06134c58170bc99024ad767a672d2'),
 ('survey','portable_lattice/l10/survey_flow.py',6051,'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'),
)
FIELDS=['id','eligibility','invited','response_status']
SCHEMA='pocket.lattice.l06.survey_projection_receipt.v1'
RECEIPT={'schema','source_sha256','status_projection_sha256','eligibility_projection_sha256','survey_report_sha256','source_rows'}
class Refusal(ValueError):pass
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(v):return hashlib.sha256(canonical(v)).hexdigest()
def digest(v):
 if type(v) is not str or len(v)!=64 or any(c not in '0123456789abcdef' for c in v):raise Refusal('digest')
 return v
def obj(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise Refusal('duplicate key')
  d[k]=v
 return d
def integer(s):
 if len(s)>17 or abs(int(s))>9007199254740991:raise Refusal('integer range')
 return int(s)
def no_float(_):raise Refusal('numbers only fixed integer indices')
def fixed_modules():
 for _,path,n,h in PINS:
  f=ROOT/path
  if f.is_symlink() or not f.is_file():raise Refusal('dependency')
  b=f.read_bytes()
  if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise Refusal('dependency')
 mods={}
 for name,path,_,_ in PINS:
  spec=importlib.util.spec_from_file_location('custody_'+name,ROOT/path)
  m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);mods[name]=m
 return mods
def scope(field):return dict(row_field='id',column_field='invited',value_field=field)
def projection(rows,field,mods):
 fields=scope(field);p=mods['pivot'].evaluate(dict(fields,records=rows))
 return dict(fields,**{k:p[k] for k in ('row_axis','column_axis','cells','source_rows')})
def source_report(rows,mods):
 if type(rows) is not list or len(rows)>64 or any(type(r) is not dict or set(r)!=set(FIELDS) for r in rows):raise Refusal('fixed four-field source')
 return mods['survey'].report(rows)
def issue(q,mods):
 if set(q)!={'operation','records','source_sha256'}:raise Refusal('issue schema')
 rows=q['records'];h=digest(q['source_sha256'])
 if sha(rows)!=h:raise Refusal('source digest')
 report=source_report(rows,mods);a=projection(rows,'response_status',mods);b=projection(rows,'eligibility',mods)
 return dict(schema=SCHEMA,source_sha256=h,status_projection_sha256=sha(a),eligibility_projection_sha256=sha(b),survey_report_sha256=sha(report),source_rows=len(rows))
def checked_projection(p,field,h,mods):
 if type(p) is not dict or sha(p)!=digest(h) or any(p.get(k)!=v for k,v in scope(field).items()):raise Refusal('projection pin or scope')
 a=mods['admission'].evaluate(dict(projection=p,projection_sha256=h,columns=FIELDS))
 claimed=list(scope(field).values())
 if a['admitted_columns']!=[c for c in FIELDS if c in claimed] or a['withheld_columns']!=[c for c in FIELDS if c not in claimed]:raise Refusal('projection scope')
 u=mods['unpivot'].evaluate(p)['records']
 if len(u)!=a['projected_row_count'] or any(set(r)!=set(claimed) for r in u):raise Refusal('incomplete projection')
 return u
def consume(q,mods):
 if set(q)!={'operation','receipt','receipt_sha256','status_projection','eligibility_projection'}:raise Refusal('consume schema')
 r=q['receipt'];h=digest(q['receipt_sha256'])
 if type(r) is not dict or set(r)!=RECEIPT or r['schema']!=SCHEMA or sha(r)!=h:raise Refusal('receipt pin')
 n=r['source_rows']
 if type(n) is not int or not 0<=n<=64:raise Refusal('row count')
 for k in RECEIPT-{'schema','source_rows'}:digest(r[k])
 a=checked_projection(q['status_projection'],'response_status',r['status_projection_sha256'],mods)
 b=checked_projection(q['eligibility_projection'],'eligibility',r['eligibility_projection_sha256'],mods)
 if len(a)!=n or len(b)!=n:raise Refusal('row count')
 rows=[]
 for x,y in zip(a,b):
  if canonical([x['id'],x['invited']])!=canonical([y['id'],y['invited']]):raise Refusal('overlap/ordering')
  rows.append(dict(x,eligibility=y['eligibility']))
 if sha(rows)!=r['source_sha256']:raise Refusal('reconstructed source digest')
 report=source_report(rows,mods)
 if sha(report)!=r['survey_report_sha256']:raise Refusal('survey report digest')
 return dict(schema='pocket.lattice.l06.survey_projection_consumed.v1',receipt_sha256=h,source_sha256=r['source_sha256'],source_rows=n,report=report,source_origin_attested=False,scope='exact caller-pinned canonical bounded source bytes, not source origin or population truth')
def main():
 try:
  raw=sys.stdin.buffer.read(MAX_BYTES+1)
  if len(raw)>MAX_BYTES:raise Refusal('input size')
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=integer,parse_float=no_float,parse_constant=no_float)
  if type(q) is not dict or q.get('operation') not in ('issue','consume'):raise Refusal('operation')
  mods=fixed_modules();o=issue(q,mods) if q['operation']=='issue' else consume(q,mods)
  print(canonical(o).decode());return 0
 except (ValueError,TypeError,RecursionError,UnicodeError,OverflowError,KeyError,OSError):
  print('survey projection input or dependency refused',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
