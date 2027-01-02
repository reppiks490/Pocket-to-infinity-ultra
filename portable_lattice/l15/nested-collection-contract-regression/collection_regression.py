"""Fixed synthetic nested collection contract regression."""
import base64,collections,hashlib,json,math,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l15/collection-cardinality-reconciliation/collection_cardinality.py', 16201, '4802de23b08b0688e8a058cdf0279cb77dad823856001fe56d2ceacd5319f907'), ('portable_lattice/l15/source-bound-joint/source_bound.py', 11506, 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'), ('portable_lattice/l15/nested_shape.py', 7604, '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'), ('portable_lattice/l15/parent-context/parent_context.py', 14677, 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'), ('portable_lattice/l15/parent-joint-support/joint_support.py', 8941, '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'))
MAX_E=2*1048576+4096
MAX_INPUT=2*MAX_E+4096
CLASSES=('below_min','within','above_max')
KINDS=('object','array','null','boolean','integer','real','string')
FAILURES=('missing_key','index_out_of_range','empty_wildcard','null_intermediate','wrong_kind_intermediate')
DOC_KEYS=('documents_with_terminal','documents_without_terminal','documents_with_array','documents_without_array','documents_with_null_terminal','documents_with_wrong_kind_terminal','documents_with_raw_violation','documents_with_object_violation','documents_with_any_both_within','documents_with_every_array_both_within','documents_with_eligible_object_item','documents_with_qualifying_object_item')
TRANSITIONS={('met','met'):'stable_met',('not_met','not_met'):'stable_not_met',('withheld','withheld'):'stable_withheld',('met','not_met'):'definite_regression',('not_met','met'):'definite_recovery',('met','withheld'):'became_withheld_from_met',('not_met','withheld'):'became_withheld_from_not_met',('withheld','met'):'newly_met',('withheld','not_met'):'newly_not_met'}
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_COLLECTION_REGRESSION')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(s!='-0' and len(s)<=17);v=int(s);require(abs(v)<=2**53-1);return v
def inner_int(s):require(len(s)<=17);v=int(s);require(abs(v)<=2**53-1);return v
def inner_real(s):require(len(s)<=512);v=float(s);require(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_COLLECTION_REGRESSION')
def sources():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((rel,b))
    return held
def actual(root,side):
    q=side['request'];raw=canon(q);require(len(raw)<=MAX_E)
    p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[0][0])],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=raw,capture_output=True,timeout=420)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==side['stdout_sha256'])
    r=json.loads(p.stdout.decode('utf-8','strict'),object_pairs_hook=pairs);require(p.stdout==canon(r)+b'\n' and r['input_sha256']==digest(q) and r['schema']=='pocket.lattice.l15.collection_cardinality_reconciliation.v1')
    require(r['nested_stdout_sha256']==q['nested_stdout_sha256'] and r['array_context_stdout_sha256']==q['array_context_stdout_sha256'] and r['raw_cardinality']==q['raw_cardinality'] and r['object_cardinality']==q['object_cardinality'])
    require(all(r[k] is False for k in ('schema_inferred','array_identity_inferred','source_completeness_verified','raw_payload_disclosed','automatic_action_performed')))
    return r['sides'][side['selected_side']]
def physical(raw):
    parts=raw.split(b'\n');return [p+b'\n' for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
def docs_from(q,label,Q):
    n=q['nested_request'];res=n[label+'_resume'];require(res['operation']=='resume')
    raw=bytearray()
    for z in res['prefix']['chunks']+res['suffix_chunks']:
        b=base64.b64decode(z['base64'],validate=True);require(base64.b64encode(b).decode()==z['base64'] and z['length']==len(b) and z['offset']==len(raw) and z['sha256']==sha(b));raw.extend(b);require(len(raw)<=262144)
    raw=bytes(raw);require(len(raw)==res['total_bytes'] and sha(raw)==res['source_sha256'])
    docs=[];rej=0;lines=physical(raw);require(len(lines)<=256)
    for line in lines:
        # Actual original quarantine accepts wider irrelevant scalar integers
        # in the OUTER JSONL envelope; selected encoded document alone uses
        # inner portable lexical bounds. Do not apply inner grammar to outer.
        try:r=Q._parse(line)
        except Q.Rejected:rej+=1;continue
        s=r[n['document_field']];require(type(s) is str)
        d=json.loads(s,object_pairs_hook=pairs,parse_int=inner_int,parse_float=inner_real,parse_constant=bad);docs.append(d)
    require(len(docs)+rej==len(lines));return docs,rej
def kind(v):return {dict:'object',list:'array',type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def expand(doc,path,failed,visits):
    # Independent breadth-by-depth frontier, unlike original E stack.
    current=[doc];visits[0]+=len(current)
    for step in path:
        out=[]
        for x in current:
            if x is None:failed['null_intermediate']+=1
            elif 'key' in step:
                if type(x) is not dict:failed['wrong_kind_intermediate']+=1
                elif step['key'] not in x:failed['missing_key']+=1
                else:out.append(x[step['key']])
            elif type(x) is not list:failed['wrong_kind_intermediate']+=1
            elif 'index' in step:
                if step['index']>=len(x):failed['index_out_of_range']+=1
                else:out.append(x[step['index']])
            elif not x:failed['empty_wildcard']+=1
            else:out.extend(x)
        current=out;visits[0]+=len(current);require(visits[0]<=8192)
    return current
def klass(n,c):return 'below_min' if n<c['min'] else 'above_max' if n>c['max'] else 'within'
def qualifies(row,c,mode):
    k=c['key']
    if mode=='present':return k in row
    if mode=='nonnull':return k in row and row[k] is not None
    if k not in row:return not c['required']
    x=row[k]
    if x is None:return c['nullable']
    return kind(x)==c['allowed_kind'] and (c['cardinality'] is None or c['cardinality']['min']<=len(x)<=c['cardinality']['max'])
def raw_fraction(k,n):return dict(numerator=k,denominator=n) if n else None
def independently_profile(q,label,Q):
    docs,rej=docs_from(q,label,Q);n=len(docs);path=q['collection_path'];rr,oc=q['raw_cardinality'],q['object_cardinality'];nc=q['nested_request'];cs={x['key']:x for x in nc['child_contracts']};subset=nc['witness_subset']
    fail=collections.Counter();tt=collections.Counter();it=collections.Counter();joint=collections.Counter();dcount=collections.Counter();ac=collections.Counter();visits=[0]
    for d in docs:
        terminals=expand(d,path,fail,visits);tt.update(kind(x) for x in terminals);require(sum(tt.values())<=2048)
        arrays=[a for a in terminals if type(a) is list]
        dcount['documents_with_terminal']+=bool(terminals);dcount['documents_without_terminal']+=not terminals;dcount['documents_with_array']+=bool(arrays);dcount['documents_without_array']+=not arrays
        dcount['documents_with_null_terminal']+=any(x is None for x in terminals);dcount['documents_with_wrong_kind_terminal']+=any(x is not None and type(x) is not list for x in terminals)
        docs_classes=[];eligible=qual=0
        for a in arrays:
            objects=[o for o in a if type(o) is dict];items=[kind(x) for x in a];it.update(items);eligible+=len(objects);qual+=sum(all(qualifies(x,cs[k],subset['mode']) for k in subset['keys']) for x in objects)
            ac['empty_arrays']+=not a;ac['arrays_without_object_items']+=not objects;ac['arrays_with_nonobject_items']+=len(a)!=len(objects);ac['qualifying_object_items']+=sum(all(qualifies(x,cs[k],subset['mode']) for k in subset['keys']) for x in objects)
            rc,ob=klass(len(a),rr),klass(len(objects),oc);joint[rc,ob]+=1;docs_classes.append((rc,ob))
        dcount['documents_with_raw_violation']+=any(x!='within' for x,y in docs_classes);dcount['documents_with_object_violation']+=any(y!='within' for x,y in docs_classes)
        dcount['documents_with_any_both_within']+=('within','within') in docs_classes;dcount['documents_with_every_array_both_within']+=bool(docs_classes) and all(x==y=='within' for x,y in docs_classes)
        dcount['documents_with_eligible_object_item']+=eligible>0;dcount['documents_with_qualifying_object_item']+=qual>0
    total=tt['array'];require(sum(joint.values())==total);matrix={x:{y:joint[x,y] for y in CLASSES} for x in CLASSES}
    return dict(accepted_documents=n,rejected_physical_lines=rej,collection_path_failures={k:fail[k] for k in FAILURES},terminal_type_counts={k:tt[k] for k in KINDS},
        array_count=total,empty_arrays=ac['empty_arrays'],arrays_without_object_items=ac['arrays_without_object_items'],arrays_with_nonobject_items=ac['arrays_with_nonobject_items'],
        raw_items=sum(it.values()),item_type_counts={k:it[k] for k in KINDS},eligible_object_items=it['object'],qualifying_object_items=ac['qualifying_object_items'],
        raw_cardinality_counts={k:sum(joint[k,y] for y in CLASSES) for k in CLASSES},object_cardinality_counts={k:sum(joint[x,k] for x in CLASSES) for k in CLASSES},
        cardinality_joint=matrix,both_within_arrays=joint['within','within'],document_counts={k:dcount[k] for k in DOC_KEYS},
        both_within_array_fraction=raw_fraction(joint['within','within'],total),every_reached_array_both_within_document_fraction=raw_fraction(dcount['documents_with_every_array_both_within'],dcount['documents_with_array']))
def frac(q):
    exact(q,('numerator','denominator'));a,b=q['numerator'],q['denominator'];require(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0);return Fraction(a,b)
def contract(q):
    exact(q,('rejected_policy','min_accepted_documents','min_reached_arrays','min_array_documents','min_reached_document_fraction','min_both_within_array_fraction','min_every_array_within_document_fraction'))
    require(q['rejected_policy'] in ('strict_no_rejected','accepted_only'))
    for key,cap in [('min_accepted_documents',256),('min_reached_arrays',2048),('min_array_documents',256)]:require(type(q[key]) is int and 1<=q[key]<=cap)
    for key in ('min_reached_document_fraction','min_both_within_array_fraction','min_every_array_within_document_fraction'):frac(q[key])
def fraction(k,n):return Fraction(k,n) if n else None
def rat(v):return None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
def evaluate(s,c):
    docs=s['accepted_documents'];arr=s['array_count'];d=s['document_counts']['documents_with_array'];every=s['document_counts']['documents_with_every_array_both_within'];reason=None
    if c['rejected_policy']=='strict_no_rejected' and s['rejected_physical_lines']:reason='strict_rejected'
    elif docs<c['min_accepted_documents']:reason='zero_accepted_documents' if not docs else 'below_minimum_accepted_documents'
    out=[]
    for label,k,n,threshold,floor,empty in [
        ('reached_document_coverage',d,docs,'min_reached_document_fraction',c['min_accepted_documents'],'zero_accepted_documents'),
        ('both_within_arrays',s['both_within_arrays'],arr,'min_both_within_array_fraction',c['min_reached_arrays'],'zero_reached_arrays'),
        ('every_reached_array_within_documents',every,d,'min_every_array_within_document_fraction',c['min_array_documents'],'zero_array_documents')]:
        why=reason or (empty if not n else 'below_minimum_'+label if n<floor else None)
        state='withheld' if why else 'met' if Fraction(k,n)>=frac(c[threshold]) else 'not_met'
        out.append(dict(metric=label,numerator=k,denominator=n,state=state,reason=why))
    disp='not_met' if any(z['state']=='not_met' for z in out) else 'withheld' if any(z['state']=='withheld' for z in out) else 'met'
    return out,disp
def audit(v):
    exact(v,('before','after','contract'));require(len(canon(v))<=MAX_INPUT);contract(v['contract'])
    for name in ('before','after'):
        z=v[name];exact(z,('request','stdout_sha256','selected_side'));require(z['selected_side'] in ('before','after') and type(z['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',z['stdout_sha256']) is not None)
    a,b=v['before']['request'],v['after']['request']
    require(all(canon(a[k])==canon(b[k]) for k in ('collection_path','raw_cardinality','object_cardinality')))
    require(all(canon(a['nested_request'][k])==canon(b['nested_request'][k]) for k in ('document_field','parent_path','child_contracts','witness_subset')))
    held=sources()
    with tempfile.TemporaryDirectory(prefix='l15-collection-regression-') as tmp:
        root=Path(tmp)
        for rel,buf in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        ar=actual(root,v['before']);br=actual(root,v['after'])
        for rel,buf in held:require((root/rel).read_bytes()==buf)
    p,buff=held[5];Q=ModuleType('_exact_quarantine');Q.__file__=str(ROOT/p);exec(compile(buff,Q.__file__,'exec',dont_inherit=True),Q.__dict__)
    aa=independently_profile(a,v['before']['selected_side'],Q);bb=independently_profile(b,v['after']['selected_side'],Q)
    require(aa==ar and bb==br)
    ac,ad=evaluate(aa,v['contract']);bc,bd=evaluate(bb,v['contract']);out=[]
    for x,y in zip(ac,bc):
        require(x['metric']==y['metric']);l,n=x['numerator'],x['denominator'];r,d=y['numerator'],y['denominator'];p,q=fraction(l,n),fraction(r,d);ls,rs=x['state'],y['state']
        out.append(dict(metric=x['metric'],before_state=ls,after_state=rs,transition=TRANSITIONS[ls,rs],before_withheld_reason=x['reason'],after_withheld_reason=y['reason'],
             before_numerator=l,before_denominator=n,after_numerator=r,after_denominator=d,numerator_delta=r-l,denominator_delta=d-n,before_rate=rat(p),after_rate=rat(q),rate_delta=rat(q-p) if p is not None and q is not None else None))
    keys=('accepted_documents','rejected_physical_lines','array_count','empty_arrays','arrays_without_object_items','arrays_with_nonobject_items','raw_items','eligible_object_items','qualifying_object_items','both_within_arrays')
    return dict(schema='pocket.lattice.l15.nested_collection_contract_regression.v1',scope='Synthetic explicitly selected independent collection audit sides with unchanged literal collection criteria. No inferred source chronology, identity, source truth, repair or authorization.',
        request_sha256=digest(v),before_stdout_sha256=v['before']['stdout_sha256'],after_stdout_sha256=v['after']['stdout_sha256'],before_disposition=ad,after_disposition=bd,overall_transition=TRANSITIONS[ad,bd],clauses=out,
        count_deltas={k:bb[k]-aa[k] for k in keys},document_count_deltas={k:bb['document_counts'][k]-aa['document_counts'][k] for k in DOC_KEYS},
        cardinality_joint_deltas={x:{y:bb['cardinality_joint'][x][y]-aa['cardinality_joint'][x][y] for y in CLASSES} for x in CLASSES},
        terminal_type_count_deltas={k:bb['terminal_type_counts'][k]-aa['terminal_type_counts'][k] for k in KINDS},path_failure_count_deltas={k:bb['collection_path_failures'][k]-aa['collection_path_failures'][k] for k in FAILURES},
        inferred_identity=False,source_chronology_verified=False,raw_payload_emitted=False,repair_performed=False,authorization_granted=False,selection_performed=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
        b=canon(audit(v))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_COLLECTION_REGRESSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
