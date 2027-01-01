"""Sparse declared abstract rectangles, known-subset extent separate."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from rectangle_coverage import measure,rational,ident,unique,need
PIN='6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73';FIELDS=('x0','y0','x1','y1')
def state(r,k):
 if k not in r:return dict(state='absent')
 v=r[k]
 if v is None:return dict(state='null',raw=v)
 if type(v)is str and not v.strip():return dict(state='blank',raw=v)
 try:x=rational(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(x))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('rectangle_coverage.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'rectangles'},'schema');a=d['rectangles'];need(type(a)is list and 1<=len(a)<=32,'bounds');rows=[];ids=set();valid=[];observed=0
 for r in a:
  need(type(r)is dict and 'id'in r and set(r)<={'id',*FIELDS},'row schema');i=ident(r['id']);need(i not in ids,'duplicate id');ids.add(i);fields={k:state(r,k)for k in FIELDS};n=sum(f['state']=='observed'for f in fields.values());observed+=n
  if n<4:status='incomplete'
  else:
   x,y,X,Y=[F(fields[k]['exact'])for k in FIELDS];status='valid'if x<X and y<Y else 'invalid_extent'
   if status=='valid':valid.append(r)
  rows.append(dict(id=i,fields=fields,status=status,observed=n))
 known=measure(dict(rectangles=valid))if valid else None;full=len(valid)==len(a)
 return dict(rows=rows,declared=len(a),valid=len(valid),valid_fraction=str(F(len(valid),len(a))),observed_coordinates=observed,declared_coordinates=4*len(a),known=known,full=known if full else None,status='complete'if full else 'unknown_incomplete_or_invalid',scope='Known valid rectangles have their own bounding box and coverage. Full extent and areas unknown if any declared rectangle invalid/incomplete; no physical or mapping claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
