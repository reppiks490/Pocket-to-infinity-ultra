import csv,io,json,hashlib
from contingency_csv import export,read_rows
from sparse_contingency import sparse
def check(d):
    r=sparse(d);s=export(d);rows=list(csv.reader(io.StringIO(s,newline=''),strict=True));header=rows.pop(0)
    expected=['kind','field','detail','index','declared_cells','observed_cells','coverage','observed_total','full_total','display_total','display_error','row','column','present','raw','state','count','expected','residual','contribution','display_expected','display_tie']
    assert header==expected and len(rows)==20+r['rows']+r['columns']+r['declared_cells']
    decoded=[dict(zip(header,[json.loads(v) for v in row],strict=True)) for row in rows];assert decoded==read_rows(s)
    meta=[x for x in decoded if x['kind']=='summary'];states=[x for x in decoded if x['kind']=='state']
    assert {x['field']:x['detail'] for x in meta}=={k:v for k,v in r.items() if k not in ('counts','row_margins','column_margins','cells')}
    assert {x['state']:x['detail'] for x in states}==r['counts']
    for name,key in [('row_margin','row_margins'),('column_margin','column_margins'),('cell','cells')]:
        actual=[x for x in decoded if x['kind']==name]
        for x,y in zip(actual,r[key],strict=True):
            assert {k:x[k] for k in y}==y
            assert all(x[k] is None for k in header if k not in set(y)|{'kind'})
    return s,decoded
def main():
    a={'cells':[[{'value':999999999999}]*16 for _ in range(16)],'places':40,'mode':'half_up'}
    s,r=check(a);assert len(r)==308 and all(x['display_expected']=='999999999999.'+'0'*40 for x in r if x['kind']=='cell')
    pool=[{'value':0},{'value':1},{'value':'=x,"é"\r\n😀'},{},{'value':None},{'value':' '},{'value':False}]
    b={'cells':[[pool[(i*16+j)%len(pool)] for j in range(16)] for i in range(16)],'places':2,'mode':'half_even'}
    sb,rb=check(b);assert len(rb)==308 and all(x['expected'] is None for x in rb if x['kind']=='cell')
    assert next(x for x in rb if x['kind']=='cell' and x['row']==0 and x['column']==0)['count']==0
    _,z=check({'cells':[[{'value':0}]*2]*2,'places':2,'mode':'half_even'});assert next(x['detail'] for x in z if x['field']=='full_total')==0
    _,z=check({'cells':[[{'value':1},{'value':0}],[{'value':0},{'value':1}]],'places':0,'mode':'half_even'});assert next(x['detail'] for x in z if x['field']=='display_total_error')=='-2'
    bad=0
    for v in ('wrong\r\n',s+'null\r\n',s.replace('null','NaN',1)):
        try:read_rows(v)
        except ValueError:bad+=1
    assert bad==3
    return dict(rows=308,columns=22,typed_cells_per_max=6776,max_tables=2,maximum_typed_cells=13552,shape_refusals=bad,zero_vs_missing=True,display_drift_control=True,csv_sha256=hashlib.sha256(s.encode()).hexdigest(),sparse_csv_sha256=hashlib.sha256(sb.encode()).hexdigest(),scope='Isolated typed table readback, abstract count reference; no Office/installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
