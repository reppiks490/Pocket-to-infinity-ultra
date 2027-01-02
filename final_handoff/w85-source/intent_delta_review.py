"""Synthetic descriptor-drift recipient CLI. stdin only; no registry/gateway."""
import json,re,sys
from intent_stability import digest
import intent_snapshot_delta as delta
from review_binding import same
MAX_BYTES=6*1024*1024
MAX_STRUCTURE=300000
SCHEMA='pocket.synthetic-intent-delta-review/1'
SCOPE='supplied_descriptor_delta_replay_only'
REQUEST={'queries','before','after','k','prefix_review'}
RECEIPT={'schema','scope','context_sha256','result_sha256','result','source_authenticity_verified','invocation_authorized'}
HASH=re.compile(r'[0-9a-f]{64}\Z')

def _fail(x,reason):
    if not x:raise ValueError(reason)
def _unique(pairs):
    out={}
    for k,v in pairs:
        _fail(k not in out,'duplicate JSON key');out[k]=v
    return out
def _integer(raw):
    _fail(len(raw)<=19,'integer wire budget')
    v=int(raw);_fail(abs(v)<10**18,'integer bound');return v
def _no_float(_):raise ValueError('noninteger JSON token')
def _lexical_preflight(text):
    # Bound parser structure before allocation; quoted delimiters are data.
    depth=nodes=0;quoted=False;escape=False
    for ch in text:
        if quoted:
            if escape:escape=False
            elif ch=='\\':escape=True
            elif ch=='"':quoted=False
        elif ch=='"':quoted=True
        elif ch in '[{':
            depth+=1;nodes+=1;_fail(depth<=32,'depth limit')
        elif ch in ']}':depth-=1;_fail(depth>=0,'shape')
        elif ch in ',:':nodes+=1
        _fail(nodes<=MAX_STRUCTURE,'structure limit')
    _fail(depth==0 and not quoted,'shape')
def decode(raw):
    _fail(type(raw) is bytes and len(raw)<=MAX_BYTES,'input byte limit')
    t=raw.decode('utf-8');_lexical_preflight(t)
    return json.loads(t,object_pairs_hook=_unique,parse_int=_integer,parse_float=_no_float,parse_constant=_no_float)
def _keys(x,keys):return type(x) is dict and len(x)==len(keys) and all(type(k) is str and k in keys for k in x)
def capture(request):
    _fail(_keys(request,REQUEST),'request fields')
    _fail(all(type(request[k]) is list for k in ('queries','before','after')),'ordinary list required')
    for k in ('before','after'):
        for row in request[k]:
            _fail(type(row) is dict and type(row.get('aliases')) is list,'ordinary descriptor alias list required')
    result=delta.compare(request['queries'],request['before'],request['after'],k=request['k'],prefix_review=request['prefix_review'])
    return {'schema':SCHEMA,'scope':SCOPE,'context_sha256':digest(request),'result_sha256':digest(result),'result':result,
            'source_authenticity_verified':False,'invocation_authorized':False}
def refusal(reason):
    return {'status':'REFUSED','reason':reason,'scope':SCOPE,'source_authenticity_verified':False,'invocation_authorized':False}
def verify(request,receipt):
    if (not _keys(receipt,RECEIPT) or receipt['schema']!=SCHEMA or receipt['scope']!=SCOPE
            or any(receipt[k] is not False for k in ('source_authenticity_verified','invocation_authorized'))
            or any(type(receipt[k]) is not str or HASH.fullmatch(receipt[k]) is None for k in ('context_sha256','result_sha256'))
            or type(receipt['result']) is not dict):
        return refusal('INVALID_RECEIPT')
    try:expected=capture(request)
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):return refusal('INVALID_REQUEST')
    if receipt['context_sha256']!=expected['context_sha256']:return refusal('CONTEXT_CHANGED')
    if not same(receipt,expected):return refusal('RESULT_MISMATCH')
    result=expected['result'];counts=result['counts'];stable=counts['SAME_DESCRIPTOR_RESULT_MATCHED']+counts['ABSTENTION_RESULT_MATCHED']
    # Only computed fixed labels and bounded aggregate counts are displayed.
    # A changed snapshot with equal ranks is not continuous authority.
    summary='\n'.join(('Exact advisory delta replay: MATCHED',
        'Descriptor snapshot changed: '+('YES' if result['snapshot_changed'] else 'NO'),
        'Queries checked: '+str(result['query_count']),
        'Changed advisory observations: '+str(result['query_count']-stable),
        'Unchanged advisory observations (including abstentions): '+str(stable),
        'Source authenticity: UNKNOWN','Automatic remap: NO','Invocation authorization: NO'))
    return {'status':'REPLAY_MATCHED','reason':None,'scope':SCOPE,'summary':summary,'source_authenticity_verified':False,'invocation_authorized':False}
def main(argv):
    if len(argv)!=1 or argv[0] not in ('capture','verify'):
        out=refusal('INVALID_MODE')
    else:
        try:
            data=decode(sys.stdin.buffer.read(MAX_BYTES+1))
            if argv[0]=='capture':
                out={'status':'CAPTURED_REPLAY_NOT_PERFORMED','scope':SCOPE,'receipt':capture(data),'invocation_authorized':False}
            elif not _keys(data,{'request','receipt'}):out=refusal('INVALID_REQUEST')
            else:out=verify(data['request'],data['receipt'])
        except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):out=refusal('INVALID_INPUT')
    print(json.dumps(out,sort_keys=True,ensure_ascii=True,allow_nan=False))
    return 2 if out['status']=='REFUSED' else 0
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
