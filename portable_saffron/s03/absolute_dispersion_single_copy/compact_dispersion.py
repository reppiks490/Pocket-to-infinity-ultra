"""Explicit lossless single-copy representation of sparse dispersion receipts."""
import json,sys
from dispersion import load
from sparse_dispersion import sparse
VERSION='abstract-dispersion-single-copy-v1'
def dump(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def pack(d):
    r=sparse(d);complete=r['complete'];full=r.pop('full_metrics')
    if complete:
        if full!=r['observed_subset'] or full is None:raise ValueError('inconsistent complete receipt')
    elif full is not None:raise ValueError('inconsistent incomplete receipt')
    return dict(schema=VERSION,full_state='same_as_observed' if complete else 'unavailable',payload=r)
def expand(packet):
    if type(packet) is not dict or set(packet)!={'schema','full_state','payload'} or packet['schema']!=VERSION or packet['full_state'] not in ('same_as_observed','unavailable') or type(packet['payload']) is not dict:raise ValueError('packet schema')
    p=packet['payload']
    if set(p)!={'declared','observed','coverage','counts','complete','records','observed_subset','places','mode','scope'} or type(p['complete']) is not bool:raise ValueError('payload schema')
    records=p['records']
    if type(records) is not list or not 1<=len(records)<=128:raise ValueError('record bound')
    values=[]
    for i,x in enumerate(records):
        if type(x) is not dict or set(x)!={'index','present','raw','state','value'} or x['index']!=i or type(x['present']) is not bool:raise ValueError('record schema')
        values.append({'value':x['raw']} if x['present'] else {})
    original=sparse(dict(values=values,places=p['places'],mode=p['mode']))
    rep=dict(original);rep.pop('full_metrics')
    state='same_as_observed' if original['complete'] else 'unavailable'
    if dump(rep)!=dump(p) or packet['full_state']!=state:raise ValueError('receipt mismatch')
    return original
if __name__=='__main__':
    try:
        d=load(sys.stdin.read(65537));print(dump(pack(d)))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
