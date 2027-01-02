"""Independent fixed reference grid schema from exact sparse dispersion receipt."""
import csv,json,io,hashlib
from sparse_dispersion import sparse
HEAD='kind field detail index present raw state value observed_subset_index absolute_from_mean absolute_from_median value_display mean_distance_display median_distance_display observed_exact full_exact observed_display full_display observed_cf full_cf observed_delta full_delta'.split()
def fixtures():
    pool=[{}, {'value':None},{'value':' '},{'value':False},{'value':'=literal,"é"\r\n😀'},{'value':'0'},{'value':'1/3'}]
    return dict(complete=dict(values=[{'value':f'999999999999.{i:012d}'} for i in range(128)],places=40,mode='half_up'),sparse=dict(values=[pool[i%len(pool)] for i in range(128)],places=40,mode='half_up'))
def reference(d):
    r=sparse(d);o=r['observed_subset'];f=r['full_metrics']
    tab=[]
    for k in ('declared','observed','coverage','complete','places','mode','scope'):tab.append({'kind':'summary','field':k,'detail':r[k]})
    for k in ('absent','null','blank','invalid','observed'):tab.append({'kind':'state','state':k,'detail':r['counts'][k]})
    for k in ('mean','median','mean_absolute_deviation_about_mean','mean_absolute_deviation_about_median','median_absolute_deviation','range'):
        v={'kind':'metric','field':k}
        for prefix,src in [('observed',o),('full',f)]:
            for suffix,group in [('exact',None),('display','display'),('cf','counterfactual_round_first'),('delta','counterfactual_delta')]:
                v[prefix+'_'+suffix]=(src if group is None else src[group])[k] if src else None
        tab.append(v)
    byid={x['original_index']:x for x in o['rows']} if o else {}
    for x in r['records']:
        q=byid.get(x['index'],{})
        tab.append(dict(kind='record',**x,observed_subset_index=q.get('index'),absolute_from_mean=q.get('absolute_from_mean'),absolute_from_median=q.get('absolute_from_median'),value_display=q.get('display'),mean_distance_display=q.get('mean_distance_display'),median_distance_display=q.get('median_distance_display')))
    s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(HEAD)
    for x in tab:w.writerow([json.dumps(x.get(k),ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False) for k in HEAD])
    return s.getvalue()
def main():
    out={}
    for name,d in fixtures().items():
        s=reference(d);a=list(csv.reader(io.StringIO(s,newline=''),strict=True));assert a[0]==HEAD and len(a)==147 and all(len(x)==22 for x in a)
        raw=[dict(zip(HEAD,map(json.loads,x))) for x in a[1:]]
        records=[x for x in raw if x['kind']=='record'];assert [x['index'] for x in records]==list(range(128))
        for k in ('summary','state','metric'):assert sum(x['kind']==k for x in raw)==dict(summary=7,state=5,metric=6)[k]
        if name=='sparse':
            assert records[4]['raw']=='=literal,"é"\r\n😀' and records[5]['value']=='0'
            assert all(x['full_exact'] is None for x in raw if x['kind']=='metric')
            assert [x['observed_subset_index'] for x in records if x['state']=='observed']==list(range(sum(x['state']=='observed' for x in records)))
            assert all(x['value_display'] is None for x in records if x['state']!='observed')
        else:assert all(x['full_exact']==x['observed_exact'] for x in raw if x['kind']=='metric')
        assert s==reference(d)
        out[name]=dict(data_rows=146,columns=22,positions=3212,sha256=hashlib.sha256(s.encode()).hexdigest(),max_cell=max(len(x) for row in a[1:] for x in row),exact_replay=True)
    return dict(results=out,total_positions=6424,scope='Independent reference CSV schema and readback from exact sparse receipt; producer cross-check pending S08, no Office/browser/native.')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
