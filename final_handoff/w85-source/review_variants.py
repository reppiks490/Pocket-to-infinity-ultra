"""Compose explicit query-stability and exact review-only evidence.
No live registry, gateway, authority, execution, or inferred equivalence.
"""
import intent_retrieval as intent
import intent_stability as stability
import review_binding as binding
import review_workflow as workflow
SCOPE='synthetic_variant_review_replay_only'
SCHEMA='pocket.synthetic-variant-review/1'
FIELDS={'schema','scope','context_sha256','result_sha256','result','source_authenticity_verified','execution_authorized','invocation_authorized'}
INPUT_FIELDS={'queries','descriptors','coverage_rows','source_commit','expected_pins','context','request','raw','schema'}

def validate(inputs):
    if set(inputs)!=INPUT_FIELDS:raise ValueError('explicit review fixture fields required')
    q=inputs['queries']
    if type(q) is not list or not 2<=len(q)<=stability.MAX_QUERIES:raise ValueError('bounded explicit query list required')
    for item in q:intent._query(item,10)
    if len(set(q))!=len(q):raise ValueError('duplicate query spelling')

def capture(**inputs):
    validate(inputs)
    context_sha=binding.context_hash(inputs)
    discovery=stability.compare(inputs['queries'],inputs['descriptors'])
    result={'status':'REVIEW','reason':'VARIANT_ABSTENTION','scope':SCOPE,
            'variant_status':discovery['status'],'query_count':discovery['query_count'],
            'query_sequence_sha256':discovery['query_sequence_sha256'],'descriptor_sha256':discovery['snapshot_sha256'],
            'stability_sha256':stability.digest(discovery),'consistent_descriptor_id':None,'plan':None,
            'execution_authorized':False,'invocation_authorized':False,'source_authenticity_verified':False}
    if discovery['status']=='DISAGREEMENT':result['reason']='VARIANT_DISAGREEMENT'
    elif discovery['status']=='CONSISTENT_ADVISORY_DISCOVERY':
        # Every supplied variant has the same unique advisory descriptor on
        # the exact snapshot. Once that is established, downstream checks
        # depend on the descriptor and supplied context, not query wording.
        # Reuse the single plan-only verifier; no execution or backend.
        single=workflow.review(query=inputs['queries'][0],**{k:x for k,x in inputs.items() if k!='queries'})
        if (single['descriptor_sha256']!=discovery['snapshot_sha256'] or
                (single['status']=='PLAN_ONLY' and single['selected_id']!=discovery['consistent_descriptor_id'])):
            result['reason']='VARIANT_SNAPSHOT_MISMATCH'
        elif single['status']=='PLAN_ONLY':
            result.update(status='PLAN_ONLY',reason=None,consistent_descriptor_id=single['selected_id'],plan=single['plan'])
        else:result['reason']=single['reason']
    # A changed ordinary input cannot bind the digest to older result bytes.
    # This is a before/after check, not synchronized hostile mutation safety.
    if binding.context_hash(inputs)!=context_sha:raise ValueError('review input changed during computation')
    return {'schema':SCHEMA,'scope':SCOPE,'context_sha256':context_sha,'result_sha256':stability.digest(result),'result':result,
            'source_authenticity_verified':False,'execution_authorized':False,'invocation_authorized':False}

def _digest(x):return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def _valid(r):
    return (type(r) is dict and len(r)==len(FIELDS)
            and all(type(k) is str and k in FIELDS for k in r)
            and type(r['schema']) is str and r['schema']==SCHEMA
            and type(r['scope']) is str and r['scope']==SCOPE
            and all(r[k] is False for k in ('source_authenticity_verified','execution_authorized','invocation_authorized'))
            and all(_digest(r[k]) for k in ('context_sha256','result_sha256')) and type(r['result']) is dict)
def _replay(receipt,inputs):
    if not _valid(receipt):return None,'INVALID_RECEIPT'
    try:expected=capture(**inputs)
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError):return None,'INVALID_REPLAY_INPUT'
    if receipt['context_sha256']!=expected['context_sha256']:return None,'CONTEXT_CHANGED'
    if not binding.same(receipt,expected):return None,'RESULT_MISMATCH'
    return expected['result'],None
def verify(receipt,**inputs):
    result,reason=_replay(receipt,inputs)
    return {'scope':SCOPE,'status':'REPLAY_MATCHED' if result is not None else 'REFUSED','reason':reason,
            'replayed_status':result['status'] if result is not None else None,'source_authenticity_verified':False,
            'execution_authorized':False,'invocation_authorized':False}
def summary(receipt,**inputs):
    result,reason=_replay(receipt,inputs)
    if result is None:
        return 'Variant review replay: REFUSED\nCandidate ID (advisory): none\nPlan: none\nExecution authorization: NO'
    passed=result['status']=='PLAN_ONLY'
    return '\n'.join(('Variant review replay: MATCHED','Variant decision: '+result['variant_status'],
        'Candidate ID (advisory): '+(str(result['consistent_descriptor_id']) if passed else 'none'),
        'Plan: '+('recomputed plan-only shape' if passed else 'none'),
        'Semantic equivalence: UNKNOWN','Source authenticity: UNKNOWN','Execution authorization: NO'))
