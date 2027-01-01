import csv,io,json,hashlib
from decimal_csv import export,read_rows
from sparse_decimal import sparse
def main():
    pool=[{'value':'1/549755813888'},{'value':'1/3'},{'value':'0'},{'value':'-0.005'},{'value':'=x,"é"\r\n😀'},{},{'value':None},{'value':' '},{'value':False}]
    d={'positions':[pool[i%len(pool)] for i in range(128)],'places':40,'mode':'half_even'}
    r=sparse(d);s=export(d);rows=list(csv.reader(io.StringIO(s,newline=''),strict=True));header=rows.pop(0)
    expected=['kind','field','detail','index','present','raw','state','exact','denominator','power_two','power_five','residual_denominator','terminates','minimum_places','decimal','fits_places','display','display_exact','error','abs_error','tie','rounded','error_direction']
    assert header==expected and len(rows)==148
    decoded=[dict(zip(header,[json.loads(v) for v in row],strict=True)) for row in rows]
    assert decoded==read_rows(s)
    meta=[x for x in decoded if x['kind']=='summary'];states=[x for x in decoded if x['kind']=='state'];records=[x for x in decoded if x['kind']=='position']
    assert {x['field']:x['detail'] for x in meta}=={k:v for k,v in r.items() if k not in ('counts','records')}
    assert {x['state']:x['detail'] for x in states}==r['counts']
    for row,orig in zip(records,r['records'],strict=True):
        assert {k:v for k,v in row.items() if k not in ('kind','field','detail')}==orig
    assert records[0]['display']=='0.0000000000018189894035458564758300781250'
    assert records[2]['display']=='0.'+'0'*40 and records[5]['display'] is None
    assert records[4]['raw']==pool[4]['value'] and records[4]['state']=='invalid'
    assert records[7]['raw']==' ' and records[8]['raw'] is False
    bad=0
    for value in ('wrong\r\n',s+'null\r\n',s.replace('null','NaN',1)):
        try:read_rows(value)
        except ValueError:bad+=1
    assert bad==3
    # Wrong-scale display loses significant length (even when numeric equality survives).
    assert records[0]['display'].rstrip('0')!=records[0]['display']
    return dict(rows=148,columns=23,typed_cells=148*23,exact_records=128,summary=15,states=5,shape_refusals=bad,wrong_scale_control=True,csv_sha256=hashlib.sha256(s.encode()).hexdigest(),scope='Isolated typed CSV readback of supplied abstract rational records, no Office/installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
