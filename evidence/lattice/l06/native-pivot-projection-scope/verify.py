"""Fixed synthetic native pivot roundtrip and L06 missingness scope proof."""
import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'SOURCE_PINS.json').read_text())
def digest(b):return hashlib.sha256(b).hexdigest()
def wire(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
for p in PINS:
    f=ROOT/p['path']; b=f.read_bytes()
    assert f.is_file() and not f.is_symlink() and len(b)==p['size'] and digest(b)==p['sha256']
def fixed_import(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
pivot=fixed_import('fixed_native_pivot','portable_pepe/native_data/typed_pivot.py')
unpivot=fixed_import('fixed_native_unpivot','portable_pepe/native_data/typed_unpivot.py')
FIELDS=dict(row_field='row',column_field='col',value_field='value')
COLUMNS=list(FIELDS.values())
calls=[]
def invoke(stage,fn,arg,refuse=False):
    try:
        out=fn(arg)
    except ValueError:
        assert refuse
        calls.append(dict(stage=stage,input_sha256=digest(wire(arg)),refused=True,output_sha256=None))
        return None
    assert not refuse
    calls.append(dict(stage=stage,input_sha256=digest(wire(arg)),refused=False,output_sha256=digest(wire(out))))
    return out
def project(p):
    return {**FIELDS,**{k:p[k] for k in ('row_axis','column_axis','cells','source_rows')}}
def unpivot_checked(p,expected):
    # Evidence boundary checks caller-provided exact canonical input hash.
    if digest(wire(p))!=expected:raise ValueError('pin mismatch')
    return unpivot.evaluate(p)
def state(r,c):return 'MISSING' if c not in r else 'NULL' if r[c] is None else 'OBSERVED'
def audit(rows,cols):
    q=dict(rows=rows,columns=cols)
    r=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l06/missingness.py')],input=wire(q),cwd=ROOT,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONHASHSEED':'0'},capture_output=True,timeout=30)
    assert r.returncode==0 and r.stdout and not r.stderr
    o=json.loads(r.stdout);n=len(rows);assert o['row_count']==n
    patterns=Counter(tuple(state(row,c) for c in cols) for row in rows)
    assert {tuple(x['states']):x['count'] for x in o['patterns']}==patterns
    for c,col in zip(cols,o['column_counts']):
        assert col['column']==c and col['denominator']==n
        assert (col['absent'],col['null'],col['observed'])==tuple(sum(state(row,c)==s for row in rows) for s in ('MISSING','NULL','OBSERVED'))
    for p in o['pairs']:
        matrix=p['states']
        assert all(matrix[s][t]==sum(state(row,p['left'])==s and state(row,p['right'])==t for row in rows) for s in matrix for t in matrix[s])
    calls.append(dict(stage='l06',input_sha256=digest(wire(q)),refused=False,output_sha256=digest(r.stdout)))
    return r.stdout,o
base=[{'row':False,'col':'c','value':0},{'row':0,'col':'c','value':None},{'row':False,'col':'c'},{'col':None,'value':False},{'row':None,'value':'x'}]
a=[dict(r,excluded=0) for r in base];b=copy.deepcopy(base)
pa=invoke('pivot',pivot.evaluate,dict(FIELDS,records=a));pb=invoke('pivot',pivot.evaluate,dict(FIELDS,records=b))
assert wire(pa)==wire(pb) and pa['collision_cell_count']==1
assert len(pa['row_axis'])==4 # False, int 0, missing, null
request=project(pa);expected=digest(wire(request))
rest=invoke('unpivot',lambda p:unpivot_checked(p,expected),request)
assert wire(rest['records'])==wire(base)
ra,oa=audit(a,COLUMNS);rb,ob=audit(b,COLUMNS);rr,orr=audit(rest['records'],COLUMNS)
assert ra==rb==rr
xa,ao=audit(a,['excluded']);xb,bo=audit(b,['excluded']);xr,ro=audit(rest['records'],['excluded'])
assert xa!=xb==xr and ao['column_counts'][0]['observed']==5 and ro['column_counts'][0]['absent']==5
# Only declared projected fields may be analyzed as observations; excluded fields explicitly withheld.
requested=COLUMNS+['excluded'];accepted=[c for c in requested if c in COLUMNS];withheld=[c for c in requested if c not in COLUMNS]
assert accepted==COLUMNS and withheld==['excluded']
bad=copy.deepcopy(request);bad['cells'][0]['observations'][0]['source_index']=1
invoke('unpivot',unpivot.evaluate,bad,True)
bad=copy.deepcopy(request);bad['cells'].pop()
invoke('unpivot',unpivot.evaluate,bad,True)
invoke('pin_boundary',lambda p:unpivot_checked(p,'0'*64),request,True)
ep=invoke('pivot',pivot.evaluate,dict(FIELDS,records=[]));e=invoke('unpivot',unpivot.evaluate,project(ep))
assert e['records']==[]
zero,zo=audit(e['records'],COLUMNS);assert zo['row_count']==0 and all(x['denominator']==0 for x in zo['column_counts'])
print(wire(dict(schema='lattice.evidence.native_pivot_scope.v1',selected_report_sha256=digest(rr),same_pivot=True,exact_selected_roundtrip=True,excluded_original_counts=[ao['column_counts'][0]['observed'],bo['column_counts'][0]['observed']],naive_excluded_report_matches_absent_original=(xb==xr),withheld=withheld,zero_row_declared_denominator=0,calls=calls,product_credit=0,host_or_deployment_verified=False)).decode())
