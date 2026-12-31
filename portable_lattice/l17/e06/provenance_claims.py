"""E06 fixed offline lineage-gated reconciliation of supplied claim sets."""
import collections
import hashlib
import json
import sys

from portable_lattice.l17 import provenance_dag
from portable_lattice.l05 import revision_audit
from portable_lattice.l18 import reconcile

MAX_BYTES=2*1024*1024
MAX_OUTPUT=32*1024*1024
REQUIRED={'datasets','steps','claim_rows','tolerance'}
OPTIONAL='revision_windows'
ROW={'dataset_id','sequence','claim'}


def canonical(v):
    return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')

def sha(v):return hashlib.sha256(canonical(v)).hexdigest()

def domain(label,v):
    return hashlib.sha256(('pocket-lattice-e06-'+label+'-v1\x00').encode('ascii')+canonical(v)).hexdigest()

def sorted_rows(rows):return sorted(rows,key=canonical)

def dataset_digest(rows):
    """Digest of exact supplied row multiset, including sequences and lexical values."""
    return domain('dataset-claims',sorted_rows(rows))

def _schema(v,keys):
    if type(v) is not dict or v.keys()!=keys:raise ValueError('Invalid object.')

def _stream(m,s):
    return domain('stream',[reconcile._label(m),reconcile._label(s)])

def _validate_claim(c):
    # Reuse exact L18 validation only. L18 numerical audit is invoked after the gate.
    reconcile._schema(c,reconcile.CLAIM_KEYS)
    for k in ('measurement_id','source_id','unit','revision_id'):reconcile._label(c[k])
    if reconcile._time(c['window_start'])>=reconcile._time(c['window_end']):
        raise ValueError('Invalid window.')
    reconcile._decimal(c['value'])

def _receipt(inp,out):return dict(input_sha256=sha(inp),output_sha256=sha(out))


def run(datasets,steps,claim_rows,tolerance,revision_windows=None):
    tol=reconcile._decimal(tolerance)
    if tol<0:raise ValueError('Negative tolerance.')
    graph=provenance_dag.audit(datasets,steps)
    graph_request={'datasets':graph['dataset_claims'],'steps':graph['step_claims']}
    if type(claim_rows) is not list or len(claim_rows)>reconcile.MAX_CLAIMS:
        raise ValueError('Too many claim rows.')
    by_dataset=collections.defaultdict(list)
    stream_map={}
    mapping=[]
    events=[]
    for r in claim_rows:
        _schema(r,ROW)
        did=provenance_dag._id(r['dataset_id'])
        seq=revision_audit._number(r['sequence'])
        c=r['claim'];_validate_claim(c)
        stream=_stream(c['measurement_id'],c['source_id'])
        stream_map[stream]={'stream_id':stream,'measurement_id':c['measurement_id'],'source_id':c['source_id']}
        identity=domain('revision',[stream,c['revision_id']])
        semantic={k:v for k,v in c.items() if k!='revision_id'}
        semantic['value']=reconcile._text(reconcile._decimal(c['value']))
        digest=domain('payload',semantic)
        events.append(dict(entity_id=stream,sequence=seq,revision_id=identity,payload_sha256=digest))
        mapping.append(dict(dataset_id=did,sequence=seq,measurement_id=c['measurement_id'],
                            source_id=c['source_id'],revision_id=c['revision_id'],stream_id=stream,
                            event_revision_id=identity,payload_sha256=digest))
        by_dataset[did].append(r)
    known={d['dataset_id']:d for d in graph['dataset_claims']}
    bindings=[]
    for did in sorted(set(known)|set(by_dataset)):
        rows=by_dataset[did]
        digest=dataset_digest(rows)
        declared=known[did]['sha256'] if did in known else None
        bindings.append(dict(dataset_id=did,row_count=len(rows),declared_sha256=declared,
                             computed_sha256=digest,status='unknown' if declared is None else
                             'match' if declared==digest else 'mismatch'))

    windows=None
    if revision_windows is not None:
        if type(revision_windows) is not list or len(revision_windows)>reconcile.MAX_CLAIMS:
            raise ValueError('Invalid revision windows.')
        windows=[]
        for w in revision_windows:
            _schema(w,{'measurement_id','source_id','start','end'})
            stream=_stream(w['measurement_id'],w['source_id'])
            stream_map[stream]=dict(stream_id=stream,measurement_id=w['measurement_id'],source_id=w['source_id'])
            windows.append(dict(entity_id=stream,start=w['start'],end=w['end']))
        windows=sorted_rows(windows)
    events=sorted_rows(events)
    revision_request=dict(events=events,windows=windows)
    revision=revision_audit.audit(**revision_request)
    gap_streams=[e['entity_id'] for e in revision['entities'] if e['missing_ranges']]
    conflict_streams=[e['entity_id'] for e in revision['entities'] if e['conflicted_sequences']]
    unknown=[b['dataset_id'] for b in bindings if b['status']=='unknown']
    mismatch=[b['dataset_id'] for b in bindings if b['status']=='mismatch']
    blockers=[]
    if unknown:blockers.append('UNKNOWN_CLAIM_DATASET')
    if mismatch:blockers.append('DATASET_DIGEST_MISMATCH')
    if not graph['valid']:blockers.append('LINEAGE_INVALID')
    if gap_streams:blockers.append('REVISION_GAP')
    if conflict_streams:blockers.append('REVISION_CONFLICT')
    qualified=not blockers
    claim_spec=dict(claims=sorted_rows([r['claim'] for r in claim_rows]),tolerance=tolerance)
    comparison=reconcile.audit(claim_spec) if qualified else None
    binding_input=dict(datasets=graph['dataset_claims'],claim_rows=sorted_rows(claim_rows))
    return dict(schema='pocket.lattice.e06.provenance_claims.v1',external_truth_verified=False,
                provider_completeness_verified=False,
                scope='Supplied synthetic claim sets only; no authoritative latest selection or external artifacts read.',
                gate=dict(qualified=qualified,blocker_codes=blockers,unknown_dataset_ids=unknown,
                          digest_mismatch_dataset_ids=mismatch,revision_gap_stream_ids=gap_streams,
                          revision_conflict_stream_ids=conflict_streams,lineage_valid=graph['valid']),
                bindings=bindings,lineage=graph,streams=[stream_map[s] for s in sorted(stream_map)],
                revision_mapping=sorted_rows(mapping),revision_audit=revision,
                reconciliation=comparison,
                stage_hashes=dict(binding=_receipt(binding_input,bindings),lineage=_receipt(graph_request,graph),
                                  revision=_receipt(revision_request,revision),
                                  reconciliation=_receipt(claim_spec,comparison) if qualified else None))


def _object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key.')
        out[k]=v
    return out

def _number(_):raise ValueError('Unexpected numeric value.')
def _int(s):
    if len(s)>17:raise ValueError('Oversize integer.')
    return int(s)


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError('Oversize input.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_int,
                       parse_float=_number,parse_constant=_number)
        if type(req) is not dict or req.keys() not in (REQUIRED,REQUIRED|{OPTIONAL}):
            raise ValueError('Invalid envelope.')
        if OPTIONAL in req and req[OPTIONAL] is None:raise ValueError('Expected windows array.')
        result=run(**req)
        result['request_sha256']=hashlib.sha256(raw).hexdigest()
        encoded=canonical(result)
        if len(encoded)>MAX_OUTPUT:raise ValueError('Oversize output.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid E06 measurement claim request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(encoded+b'\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
