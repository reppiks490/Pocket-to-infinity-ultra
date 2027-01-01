import csv,io,json,hashlib
from tolerance_csv import export,read_rows
from sparse_tolerance import sparse
def main():
    pool=[{'reference':'1/3','candidate':'1/3'},{'reference':'0','candidate':'0'},{'reference':'0','candidate':'0.010000000001'},{'reference':'0.049','candidate':'0.051'},{'reference':'=x,"é"\r\n😀','candidate':'0'},{},{'reference':None,'candidate':' '},{'reference':False,'candidate':'0'}]
    d={'pairs':[pool[i%len(pool)] for i in range(128)],'absolute':'0.01','relative':'0','places':40,'mode':'half_even'}
    r=sparse(d);s=export(d);rows=list(csv.reader(io.StringIO(s,newline=''),strict=True));header=rows.pop(0)
    expected=['kind','field','detail','index','ref_present','ref_raw','ref_state','can_present','can_raw','can_state','reference','candidate','signed_error','abs_error','relative_error','absolute_limit','relative_limit','limit','margin','within','absolute_pass','relative_pass','governing','display_reference','display_candidate','display_limit','display_abs_error','display_margin','display_within','decision_effect']
    assert header==expected and len(rows)==158
    decoded=[dict(zip(header,[json.loads(v) for v in row],strict=True)) for row in rows]
    assert decoded==read_rows(s)
    meta=[x for x in decoded if x['kind']=='summary'];states=[x for x in decoded if x['kind']=='state'];records=[x for x in decoded if x['kind']=='pair']
    assert {x['field']:x['detail'] for x in meta}=={k:v for k,v in r.items() if k not in ('reference_counts','candidate_counts','records')}
    for f,key in [('reference','ref_state'),('candidate','can_state')]:
        assert {x[key]:x['detail'] for x in states if x['field']==f}==r[f+'_counts']
    for row,orig in zip(records,r['records'],strict=True):assert {k:v for k,v in row.items() if k not in ('kind','field','detail')}==orig
    assert records[0]['display_reference']=='0.'+'3'*40 and records[1]['display_reference']=='0.'+'0'*40 and records[5]['within'] is None
    assert records[4]['ref_raw']==pool[4]['reference'] and records[4]['ref_state']=='invalid'
    assert records[7]['ref_raw'] is False and records[6]['can_raw']==' '
    z=read_rows(export(dict(d,places=1)));z=[x for x in z if x['kind']=='pair'];assert z[2]['decision_effect']=='apparent_false_pass' and z[3]['decision_effect']=='apparent_false_fail'
    bad=0
    for value in ('wrong\r\n',s+'null\r\n',s.replace('null','NaN',1)):
        try:read_rows(value)
        except ValueError:bad+=1
    assert bad==3
    return dict(rows=158,columns=30,typed_cells=158*30,exact_records=128,summary=20,states=10,shape_refusals=bad,wrong_decision_control=True,csv_sha256=hashlib.sha256(s.encode()).hexdigest(),scope='Isolated typed CSV readback of supplied abstract pairs, exact decisions separate from display. No Office/installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
