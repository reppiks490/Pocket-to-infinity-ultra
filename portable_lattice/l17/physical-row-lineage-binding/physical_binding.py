"""Fixed synthetic physical JSONL row binding to explicit declared graph array."""
import base64,hashlib,json,math,re,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py', 10073, 'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'), ('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'), ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'), ('portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py', 11117, '1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'))
MAX_INPUT=4*1024*1024
MAX_SOURCE=256*1024
MAX_LINES=256
MAX_ROWS=128
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_PHYSICAL_ROW_BINDING')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8','strict')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v,ascii=True):return sha(canon(v,ascii))
def valid_hash(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def pairs(v):
    out={}
    for k,x in v:require(k not in out);out[k]=x
    return out
def number(s):require(len(s)<=17 and s!='-0');return int(s)
def real(s):require(len(s)<=512);f=float(s);require(math.isfinite(f));return f
def bad(_):raise ValueError('INVALID_PHYSICAL_ROW_BINDING')
def load():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((p,b))
    def module(i,name):
        p,b=held[i];v=ModuleType(name);v.__file__=str(p);exec(compile(b,str(p),'exec',dont_inherit=True),v.__dict__);return v
    return module(3,'_exact_c'),module(0,'_exact_g'),module(6,'_exact_q')
def physical(raw):
    fragments=raw.split(b'\n')
    return [b+b'\n' for b in fragments[:-1]]+([fragments[-1]] if fragments[-1] else [])
def check_c_domain(v):
    # C permits only exact metadata integer tokens; source scalar numbers
    # remain opaque base64 until original quarantine parses the line.
    if type(v) is dict:
        for x in v.values():check_c_domain(x)
    elif type(v) is list:
        for x in v:check_c_domain(x)
    else:require(type(v) in (str,int,bool,type(None)))
def typed(v):
    if type(v) is float:return ('real',v.hex())
    return (type(v).__name__,v)
def row_identity(rows):
    return [tuple((k,typed(v)) for k,v in sorted(r.items())) for r in rows]
def audit(req):
    exact(req,('custody','graph','dataset_id','rejection_policy'));require(len(canon(req))<=MAX_INPUT)
    policy=req['rejection_policy'];name=req['dataset_id'];require(type(name) is str and policy in ('strict_no_rejected','accepted_only'))
    c,g=req['custody'],req['graph']
    for child in (c,g):exact(child,('request','receipt_sha256'));require(valid_hash(child['receipt_sha256']))
    cq,gq=c['request'],g['request'];check_c_domain(cq);require(len(canon(gq))<=524288)
    require(type(cq['source_base64']) is str and len(cq['source_base64'])<=4*((MAX_SOURCE+2)//3))
    raw=base64.b64decode(cq['source_base64'],validate=True)
    require(len(raw)<=MAX_SOURCE and base64.b64encode(raw).decode()==cq['source_base64'] and sha(raw)==cq['source_sha256'])
    lines=physical(raw);require(len(lines)<=MAX_LINES)
    C,G,Q=load()
    cr=C.audit(cq);require(cr['schema']=='pocket.lattice.l16.checkpoint_consensus.v1' and digest(cr)==c['receipt_sha256'] and cr['input_sha256']==digest(cq))
    require(cr['total_bytes']==len(raw) and cr['source_sha256']==sha(raw) and cr['all_actual_resumes_agree'] is True and cr['line_inventory_sha256']==digest(cr['line_inventory']))
    gr=G.audit(gq);require(digest(gr)==g['receipt_sha256'] and gr['schema']=='pocket.lattice.l17.relationship_path_integrity.v1' and gr['input_sha256']==digest(gq))
    require(gr['row_digest_domain']=='utf8_sorted_json_rows_v1' and gq['row_digest_domain']==gr['row_digest_domain'])
    require(len(gr['content_bound_dataset_digests'])==len(gq['dataset_rows'])==gr['content_bound_dataset_count'])
    arrays={v['dataset_id']:v['rows'] for v in gq['dataset_rows']}
    ds={v['dataset_id']:v['sha256'] for v in gr['content_bound_dataset_digests']}
    require(set(arrays)==set(ds) and name in arrays)
    for key,rows in arrays.items():require(digest(rows,False)==ds[key])
    target=arrays[name];require(len(target)<=MAX_ROWS)
    # Independently resegment complete supplied physical bytes and check
    # full C inventory and original root classification. Rejected lines
    # never enter a row array. Full scalar contract checked against G FK.
    inventory=[];offset=0;observed=[];rejected=0
    for i,b in enumerate(lines,1):
        item=dict(line=i,offset=offset,length=len(b),sha256=sha(b),terminated_by_lf=b.endswith(b'\n'))
        offset+=len(b)
        try:row=Q._parse(b)
        except Q.Rejected as err:item.update(status='rejected',reason=str(err));rejected+=1
        else:
            item['status']='accepted';observed.append(row)
        inventory.append(item)
    require(offset==len(raw) and inventory==cr['line_inventory'] and len(observed)+rejected==len(lines) and cr['counts']==dict(lines=len(lines),accepted=len(observed),rejected=rejected) and len(observed)<=MAX_ROWS)
    # Match the supported G flat row domain before comparison, without
    # inferring or selecting any relationship key. No dropping values.
    for row in observed:
        require(type(row) is dict and len(row)<=G.FK.MAX_FIELDS)
        for k,v in row.items():G.FK._string(k,G.FK.MAX_NAME);G.FK._typed(v)
    blocked=policy=='strict_no_rejected' and rejected>0
    same=None
    if not blocked:
        same=canon(observed,False)==canon(target,False)
        require(same==(row_identity(observed)==row_identity(target)))
    disposition='withheld_rejected' if blocked else 'withheld_zero_accepted' if not observed else 'bound' if same else 'mismatch'
    counts=gr['path_counts'];require(set(counts)==set(MASKS) and sum(int(counts[k]) for k in MASKS)==int(gr['all_declared_path_count']))
    return dict(schema='pocket.lattice.l17.physical_row_lineage_binding.v1',scope='Synthetic supplied physical bytes and one caller-nominated graph row array only, no actual lineage or authority.',
        request_sha256=digest(req),custody_receipt_sha256=c['receipt_sha256'],graph_receipt_sha256=g['receipt_sha256'],
        source_sha256=cr['source_sha256'],physical_inventory_sha256=cr['line_inventory_sha256'],declared_row_array_sha256=ds[name],observed_row_array_sha256=None if blocked else digest(observed,False),row_digest_domain=gr['row_digest_domain'],
        total_source_bytes=len(raw),physical_lines=len(lines),accepted_rows=len(observed),rejected_lines=rejected,declared_rows=len(target),rejection_policy=policy,
        ordered_rows_equal=None if blocked else same,disposition=disposition,positive_binding=disposition=='bound',graph_path_counts=counts,graph_declared_path_count=gr['all_declared_path_count'],
        source_authenticity_verified=False,actual_lineage_verified=False,authorization_granted=False,raw_rows_emitted=False,automatic_action_performed=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=number,parse_float=real,parse_constant=bad)
        out=canon(audit(v))+b'\n';require(len(out)<=65536);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_PHYSICAL_ROW_BINDING"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
