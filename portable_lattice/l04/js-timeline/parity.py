"""Fixed test-only exact Python projection with independent probe retrieval."""
import json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]))
from portable_lattice.l04.timeline.visibility_timeline import timeline
from portable_lattice.l04.bitemporal import retrieve

def parity(q):
    r=timeline(**q)
    out={k:r[k] for k in ('effective_at','known_start','known_end','counts','events')}
    out['intervals']=[{k:v for k,v in x.items() if k!='state_sha256'} for x in r['intervals']]
    out['probes']=[]
    for probe in r['oracle_checks']:
        known=probe['known_at']
        oracle=retrieve(q['revisions'],q['effective_at'],known)
        out['probes'].append(dict(known_at=known,selected_count=len(oracle['selected']),
                                 selected_revision_ids=[row['revision_id'] for row in oracle['selected']]))
    out['probe_count']=len(out['probes'])
    return out
if __name__=='__main__':
    raw=sys.stdin.buffer.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError('test input limit')
    cases=json.loads(raw)
    if type(cases) is not list or len(cases)>500:raise ValueError('test case limit')
    print(json.dumps([parity(q) for q in cases],ensure_ascii=True,separators=(',',':')))
