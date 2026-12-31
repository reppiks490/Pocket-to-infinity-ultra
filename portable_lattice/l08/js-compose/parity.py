"""Fixed actual Python L08-B projection, lexical input preserved."""
import json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]))
from portable_lattice.l08.compose.crosswalk_compose import compose,decode
def tagged(v):
    if type(v) is list:return [tagged(x) for x in v]
    if type(v) is dict:
        if set(v)=={'type','value'} and v['type']=='integer':return dict(type='integer',value=str(v['value']))
        return {k:tagged(x) for k,x in v.items()}
    return v
def project(q):
    r=compose(**decode(q.encode('utf-8')))
    out={k:r[k] for k in ('counts','middle_vocab_exact_typed_match','cardinality','witnesses','final_mappings','loss_groups','category_reductions','inverse')}
    out['stage_audits']={name:{'selected_version':v['selected_version'],'cardinality':v['cardinality'],
                               'selected_counts':v['selected']['counts'],'other_version_count':v['other_version_count'],
                               'other_invalid_version_count':v['other_invalid_version_count']} for name,v in r['stage_audits'].items()}
    return tagged(out)
if __name__=='__main__':
    raw=sys.stdin.buffer.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError('test input limit')
    cases=json.loads(raw)
    if type(cases) is not list or len(cases)>500:raise ValueError('test case limit')
    print(json.dumps([project(q) for q in cases],ensure_ascii=True,separators=(',',':')))
