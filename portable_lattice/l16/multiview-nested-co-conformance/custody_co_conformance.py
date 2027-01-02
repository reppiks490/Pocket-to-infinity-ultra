"""Fixed synthetic exact supplied-root custody and nested co-conformance."""
import base64,hashlib,json,math,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l16/window-evidence-quality-contract/window_quality.py', 9111, '0294372dbc507f9fbdac6b2ee78169a8c7362d1a67e833f645a5865a14165ca8'), ('portable_lattice/l16/multi-window-seam-custody/window_custody.py', 11582, '8bb64f411ddeb70ecebf8188fe5827a88eb7c5451fdeeb173775a116e1378721'), ('portable_lattice/l16/partition-seam-audit/partition_seam.py', 9624, '35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962'), ('portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py', 10467, '5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92'), ('portable_lattice/l16/byte-range-cover/byte_range_cover.py', 11509, '5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7'), ('portable_lattice/l16/physical-line-proof/physical_proof.py', 11216, '1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84'), ('portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py', 11117, '1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/multi-view-disclosure-support/support.py', 15577, '69dd3c6a43526aabdc45910df04914d0850408ed6354cb433d006013d342b61a'), ('portable_lattice/l15/collection-cardinality-reconciliation/collection_cardinality.py', 16201, '4802de23b08b0688e8a058cdf0279cb77dad823856001fe56d2ceacd5319f907'), ('portable_lattice/l15/source-bound-joint/source_bound.py', 11506, 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'), ('portable_lattice/l15/nested_shape.py', 7604, '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'), ('portable_lattice/l15/parent-context/parent_context.py', 14677, 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'), ('portable_lattice/l15/parent-joint-support/joint_support.py', 8941, '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'), ('portable_lattice/l15/nested-collection-contract-regression/collection_regression.py', 17030, '76adf146a8da64942d6a0d2ab6bedf21cd65d3686e8babf78ecd67cf0aaa7c26'), ('portable_lattice/l15/multi-collection-co-conformance/joint_collection.py', 8813, 'ba28dabaf3bb06a52c24c3385eed9793ed5b6efefa43594b5cc110da5538dc3d'))
G='portable_lattice/l15/multi-collection-co-conformance/joint_collection.py'
N='portable_lattice/l16/multi-view-disclosure-support/support.py'
Q='portable_lattice/l16/quarantine.py'
CAP=262144;LIMIT=24*1048576;NCAP=8*1048576;GCAP=2*(2*1048576+4096)+4096
STATES=('met','not_met','withheld');CUST=('full_k','partial_k','none_k')
BYTE=('accepted_verified','rejected_verified','within_window_unverified','undeclared_gap')
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError('INVALID_CUSTODY_CO_CONFORMANCE')
def exact(v,ks):need(type(v)is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(p):
    d={}
    for k,v in p:need(k not in d);d[k]=v
    return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def inner_int(s):need(len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def inner_real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
def held():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def run(root,path,z):
    exact(z,('request','stdout_sha256'));need(type(z['stdout_sha256'])is str and re.fullmatch('[0-9a-f]{64}',z['stdout_sha256']))
    b=canon(z['request']);need(len(b)<=(GCAP if path==G else NCAP))
    p=subprocess.run([sys.executable,'-I','-B',str(root/path)],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=b,capture_output=True,timeout=1300)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=2*1048576 and sha(p.stdout)==z['stdout_sha256'])
    r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout and r['request_sha256']==sha(b))
    if path==G:
        need(r['schema']=='pocket.lattice.l15.multi_collection_co_conformance.v1' and r['left_stdout_sha256']==z['request']['left']['stdout_sha256'] and r['right_stdout_sha256']==z['request']['right']['stdout_sha256'])
        need(all(r[k] is False for k in ('raw_payload_disclosed','inferred_identity','source_completeness_verified','automatic_action_performed')))
    else:
        need(r['schema']=='pocket.lattice.l16.multi_view_disclosure_support.v1' and r['view_stdout_sha256']==[v['stdout_sha256'] for v in z['request']['views']] and r['minimum_view_count']==z['request']['minimum_view_count'] and r['view_count']==len(z['request']['views']))
        need(all(r[k] is True for k in ('same_declared_root_and_header_verified','exact_overlapping_own_clips_verified')))
        need(all(r[k] is False for k in ('source_authenticity_verified','source_completeness_verified','source_independence_verified','missing_bytes_recovered','hidden_classification_inferred','raw_payload_disclosed')))
    return r
def decode(s,cap):
    need(type(s)is str and len(s)<=4*((cap+2)//3));b=base64.b64decode(s,validate=True);need(len(b)<=cap and base64.b64encode(b).decode()==s);return b
def reconstruct(res):
    need(res['operation']=='resume' and type(res['total_bytes'])is int and 0<res['total_bytes']<=CAP)
    raw=bytearray()
    for z in res['prefix']['chunks']+res['suffix_chunks']:
        b=decode(z['base64'],CAP-len(raw));need(z['offset']==len(raw) and z['length']==len(b) and sha(b)==z['sha256']);raw.extend(b)
    b=bytes(raw);need(len(b)==res['total_bytes'] and sha(b)==res['source_sha256']);return b
def u(x):return x.to_bytes(8,'big')
def h(t,*v):return hashlib.sha256(b'L16-PHYSICAL-LINE-v1\0'+t+b'\0'+b''.join(v)).digest()
def inventory(raw,Qm):
    q=Qm.quarantine(raw);need(q['input_sha256']==sha(raw) and q['counts']['lines']<=256)
    entries={z['line']:('accepted',z) for z in q['accepted']}
    for z in q['rejected']:need(z['line'] not in entries);entries[z['line']]=('rejected',z)
    off=0;meta=[];lines=[];leaves=[];records=[]
    while off<len(raw):
        stop=raw.find(b'\n',off);end=len(raw) if stop<0 else stop+1;line=raw[off:end];i=len(meta)+1;s,z=entries[i];need(z['sha256']==sha(line))
        m=dict(line=i,offset=off,length=len(line),sha256=sha(line),status=s,terminated_by_lf=line.endswith(b'\n'))
        reason=b''
        if s=='rejected':m['reason']=z['reason'];reason=z['reason'].encode();records.append(None)
        else:records.append(z['record'])
        leaves.append(h(b'line',u(i),u(off),u(len(line)),bytes.fromhex(m['sha256']),b'A' if s=='accepted' else b'R',u(len(reason))+reason,b'\1' if m['terminated_by_lf'] else b'\0'))
        meta.append(m);lines.append(line);off=end
    counts=q['counts'];need(len(meta)==len(entries)==counts['lines'] and counts['accepted']+counts['rejected']==len(meta))
    level=0
    while len(leaves)>1:
        level+=1;leaves=[h(b'odd',u(level),u(i//2),leaves[i]) if i+1==len(leaves) else h(b'pair',u(level),u(i//2),leaves[i],leaves[i+1]) for i in range(0,len(leaves),2)]
    root=h(b'root',bytes.fromhex(sha(raw)),u(len(raw)),u(counts['lines']),u(counts['accepted']),u(counts['rejected']),leaves[0] if leaves else h(b'empty')).hex()
    return root,counts,meta,lines,records
def view_bytes(v,raw,root,counts,meta,lines):
    n=len(raw);w=v['request']['window_request'];need(w['expected_root']==root and w['expected_range']==dict(start_offset=0,end_offset_exclusive=n))
    out=bytearray(b'\3'*n);last=0
    for win in w['windows']:
        z=win['seam_request'];need(z['expected_root']==root);a,b=z['target']['start_offset'],z['target']['end_offset_exclusive'];need(last<=a<b<=n);last=b;cursor=a
        for p in z['partitions']:
            lo,hi=p['range']['start_offset'],p['range']['end_offset_exclusive'];need(cursor==lo<hi<=b);cursor=hi;out[lo:hi]=b'\2'*(hi-lo)
            if p['disclosure'] is None:continue
            f=p['disclosure']['cover_request']['physical_request'];proof=f['proof']
            need(f['expected_root']==root==proof['root_sha256'] and proof['source_sha256']==sha(raw) and proof['total_bytes']==n and canon(proof['counts'])==canon(counts))
            need(len(proof['selected_lines'])==len(f['selected_raw_lines']))
            for m,wire in zip(proof['selected_lines'],f['selected_raw_lines']):
                i=m['line'];need(type(i)is int and 1<=i<=len(meta) and wire['line']==i and canon(m)==canon(meta[i-1]) and decode(wire['base64'],m['length'])==lines[i-1])
                a0,b0=max(lo,m['offset']),min(hi,m['offset']+m['length'])
                if a0<b0:out[a0:b0]=bytes([0 if m['status']=='accepted' else 1])*(b0-a0)
        need(cursor==b)
    return out
def pattern(views,a,b):return Counter(zip(*(v[a:b] for v in views)))
def reconcile_patterns(views,nq,nr):
    n=len(views[0]);k=nq['minimum_view_count'];bands=nq['views'][0]['request']['bands'];need(len(bands)==len(nr['bands'])==nr['band_count'])
    def check(r,a,b):
        p=pattern(views,a,b);expected=[dict(states=[BYTE[i] for i in z],bytes=v) for z,v in p.items()]
        got={tuple(x['states']):x['bytes'] for x in r['patterns']};need(len(got)==len(r['patterns']) and got=={tuple(x['states']):x['bytes'] for x in expected} and r['bytes']==b-a)
        nknown=lambda z:sum(x<2 for x in z)
        union=sum(v for z,v in p.items() if nknown(z));qual=sum(v for z,v in p.items() if nknown(z)>=k)
        need((r['verified_union_bytes'],r['verified_at_least_k_bytes'],r['known_below_k_bytes'],r['never_verified_bytes'])==(union,qual,union-qual,b-a-union))
    cursor=0
    for z,r in zip(bands,nr['bands']):
        a,b=z['start_offset'],z['end_offset_exclusive'];need(a==cursor<b<=n);cursor=b;check(r,a,b)
    need(cursor==n);check(nr['global_summary'],0,n)
def collection(d,q):
    v=[d];visits=1
    for step in q['collection_path']:
        out=[]
        for x in v:
            if 'key' in step:
                if type(x)is dict and step['key'] in x:out.append(x[step['key']])
            elif type(x)is list:
                if 'index' in step:
                    if step['index']<len(x):out.append(x[step['index']])
                else:out.extend(x)
        v=out;visits+=len(v);need(visits<=8192)
    arrays=[x for x in v if type(x)is list];rr,oc=q['raw_cardinality'],q['object_cardinality']
    if not arrays:return 'withheld'
    return 'met' if all(rr['min']<=len(x)<=rr['max'] and oc['min']<=sum(type(j)is dict for j in x)<=oc['max'] for x in arrays) else 'not_met'
def side(g,gr,label,nq,nr,Qm):
    a,b=[g[k]['request'] for k in ('left','right')];left,right=a['nested_request'],b['nested_request']
    need(canon(left[label+'_resume'])==canon(right[label+'_resume']) and left['document_field']==right['document_field'])
    raw=reconstruct(left[label+'_resume']);root,counts,meta,lines,records=inventory(raw,Qm)
    views=[view_bytes(v,raw,root,counts,meta,lines) for v in nq['views']];k=nq['minimum_view_count'];reconcile_patterns(views,nq,nr)
    m={c:{x:{y:0 for y in STATES} for x in STATES} for c in CUST};rej=dict.fromkeys(CUST,0);whole=Counter();below=never=0;covered=0
    for m0,r in zip(meta,records):
        off,end=m0['offset'],m0['offset']+m0['length'];s=sum(sum(x<2 for x in z)>=k for z in zip(*(v[off:end] for v in views)));covered+=s
        below+=sum(0<sum(x<2 for x in z)<k for z in zip(*(v[off:end] for v in views)))
        never+=sum(all(x>=2 for x in z) for z in zip(*(v[off:end] for v in views)))
        cls='full_k' if s==m0['length'] else 'partial_k' if s else 'none_k'
        nw=sum(all(x<2 for x in v[off:end]) for v in views);whole[cls,nw]+=1
        if r is None:rej[cls]+=1;continue
        doc=r[left['document_field']];need(type(doc)is str)
        d=json.loads(doc,object_pairs_hook=pairs,parse_int=inner_int,parse_float=inner_real,parse_constant=bad)
        x,y=collection(d,a),collection(d,b);m[cls][x][y]+=1
    total={x:{y:sum(m[c][x][y] for c in CUST) for y in STATES} for x in STATES};gs=gr['sides'][label]
    need(total==gs['joint_counts'] and sum(sum(z.values()) for z in total.values())==counts['accepted']==gs['accepted_documents'] and sum(rej.values())==counts['rejected']==gs['rejected_physical_lines'])
    need(covered==nr['global_summary']['verified_at_least_k_bytes'] and below==nr['global_summary']['known_below_k_bytes'] and never==nr['global_summary']['never_verified_bytes'] and covered+below+never==len(raw))
    both=sum(m['full_k'][x][y] for x in STATES[:2] for y in STATES[:2]);met=m['full_k']['met']['met'];why='strict_rejected' if g['rejected_policy']=='strict_no_rejected' and counts['rejected'] else 'zero_full_k_both_observed' if not both else None
    return dict(physical_lines=counts['lines'],accepted_documents=counts['accepted'],rejected_lines=counts['rejected'],accepted_joint_by_custody=m,rejected_by_custody=rej,whole_line_view_count_histogram=[dict(custody=c,whole_view_count=n,physical_lines=v) for (c,n),v in sorted(whole.items())],verified_at_least_k_bytes=covered,known_below_k_bytes=below,never_verified_bytes=never,full_k_both_observed=both,full_k_both_met=met,withheld_reason=why,full_k_both_met_fraction=None if why else dict(numerator=met,denominator=both))
def audit(q):
    exact(q,('nested','before','after'));need(len(canon(q))<=LIMIT)
    need(q['before']['request']['minimum_view_count']==q['after']['request']['minimum_view_count'] and len(q['before']['request']['views'])==len(q['after']['request']['views']))
    buffers=held()
    with tempfile.TemporaryDirectory(prefix='l16-nested-custody-') as t:
        root=Path(t)
        for rel,b in buffers:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        g=run(root,G,q['nested']);n=[run(root,N,q[x]) for x in ('before','after')]
        for rel,b in buffers:need((root/rel).read_bytes()==b)
    b=dict(buffers)[Q];Qm=ModuleType('_exact_quarantine');Qm.__file__=str(ROOT/Q);exec(compile(b,Qm.__file__,'exec',dont_inherit=True),Qm.__dict__)
    return dict(schema='pocket.lattice.l16.multiview_nested_co_conformance.v1',request_sha256=sha(canon(q)),nested_stdout_sha256=q['nested']['stdout_sha256'],before_n_stdout_sha256=q['before']['stdout_sha256'],after_n_stdout_sha256=q['after']['stdout_sha256'],minimum_view_count=q['before']['request']['minimum_view_count'],sides={label:side(q['nested']['request'],g,label,q[label]['request'],r,Qm) for label,r in zip(('before','after'),n)},scope='Exact already supplied source root linked to own-clip coordinate coverage; separate individual whole-line view count. Synthetic only, no source authenticity, identity, independence or hidden recovery.',raw_payload_disclosed=False,source_authenticity_verified=False,source_completeness_verified=False,source_independence_verified=False,missing_bytes_recovered=False,identity_inferred=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);out=canon(audit(parse(raw)))+b'\n';need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_CUSTODY_CO_CONFORMANCE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
