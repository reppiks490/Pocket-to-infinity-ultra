"""Explicit column-order interoperability for admitted inert transport."""
import base64,hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
I='portable_lattice/l14/inert_table.py'
J='portable_lattice/l14/detached-coverage-admission/coverage_admission.py'
K='portable_lattice/l14/ordered-transport-admission/ordered_transport.py'
PINS=((K,7358,'3ccbe3614feab98a44e9569f3ba65c8353985b7f6c804b438c7b5276714b127a'),(I,6389,'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'),('portable_lattice/l14/range-proof/range_proof.py',9284,'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'),('portable_lattice/l14/multi-range-proof/multi_range.py',7075,'95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'),('portable_lattice/l14/detached-group-admission/detached_group_admission.py',10624,'a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4'),(J,9485,'054db209e1101afc8b599f3775aa8751a5284b956a56ef713240e2f37c0268e6'))
K_LIMIT=6*1024*1024
LIMIT=K_LIMIT+4096
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_COLUMN_ADMISSION')
def exact(v,k):need(type(v) is dict and set(v)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=312 and s!='-0');return int(s)
def real(s):need(len(s)<=312);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_COLUMN_ADMISSION')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def pins():
 held=[]
 for rel,n,h in PINS:
  try:
   p=ROOT/rel
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def call(root,path,q):
 p=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=LIMIT)
 r=parse(p.stdout);need(p.stdout==canon(r)+b'\n');return r,p.stdout
def indices(r,n):
 need(type(r) is list and 1<=len(r)<=16);out=[];last=-1
 for z in r:
  exact(z,('start','end'));a,b=z['start'],z['end'];need(type(a) is int and type(b) is int and last<a<b<=n and a>=0);out.extend(range(a,b));last=b
 return out
def token(t):
 need(type(t) is str and len(t)<=16416 and re.fullmatch('L14_[A-Za-z0-9_-]+',t) is not None)
 x=t[4:];raw=base64.b64decode(x+'='*(-len(x)%4),altchars=b'-_',validate=True);v=parse(raw)
 need(type(v) in (str,int,float,bool,type(None)) and (type(v) is not str or len(v.encode('utf-8','strict'))<=2048) and (type(v) is not int or v.bit_length()<=1024))
 need(canon(v)==raw and 'L14_'+base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')==t)
 return v
def bundle(header,rows):
    h=[token(x) for x in header];rr=[[token(x) for x in row] for row in rows]
    need(all(type(x)is str for x in h) and 1<=len(h)<=64 and len(h)==len(set(h)) and all(len(x)==len(h) for x in rr))
    table=dict(headers=h,rows=rr);transport=''.join(','.join(ts)+'\n' for ts in [header,*rows])
    independent=dict(transport=transport,manifest=dict(schema='l14-inert-table-v1',rows=len(rows),columns=len(h),transport_sha256=sha(transport.encode('ascii')),table_sha256=sha(canon(table))))
    return independent,table
def reconstruct(q):
    order=q['ordered_expected_ordinals'];req=q['coverage']['request'];rows={};header=None;seen=Counter()
    for delivery in req['deliveries']:
        d=delivery['request'];h=d['header_tokens']
        # Actual K/J already qualify the original count and ranges. Independent
        # reconstruction bounds all ordinals by the original maximum only.
        ix=indices(d['expected_group_ranges'],1000);rs=d['selected_rows'];need(len(ix)==len(rs))
        if header is None:header=h
        else:need(canon(header)==canon(h))
        for i,row in zip(ix,rs):
            need(i not in rows or canon(rows[i])==canon(row));rows[i]=row;seen[i]+=1
    expected=set(indices(req['expected_ranges'],1000));need(set(order)==expected and len(order)==len(expected))
    received=set(rows);missing=expected-received;extra=received-expected;duplicates=sum(seen.values())-len(received)
    need(not missing and (req['coverage_mode']=='at_least' or not extra) and (req['overlap_policy']=='allow' or not duplicates))
    return header,[rows[i] for i in order],len(extra)
def audit(q):
    exact(q,('ordered_request','ordered_stdout_sha256','received_column_order'))
    k=q['ordered_request'];need(len(canon(k))<=K_LIMIT)
    pin=q['ordered_stdout_sha256'];need(type(pin)is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
    perm=q['received_column_order'];need(type(perm)is list and 1<=len(perm)<=64 and all(type(i)is int for i in perm) and sorted(perm)==list(range(len(perm))))
    held=pins()
    with tempfile.TemporaryDirectory(prefix='l14-reviewed-column-') as td:
        root=Path(td)
        for rel,raw in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        r,raw=call(root,K,k)
        need(sha(raw)==pin and r['schema']=='pocket.lattice.l14.ordered_transport_admission.v1')
        need(all(r[z] is False for z in ('ordinal_identity_authenticated','source_authenticity_verified','hidden_rows_recovered','generated_proof','raw_tokens_disclosed','actual_sharing_performed')))
        out=dict(schema='pocket.lattice.l14.explicit_column_transport_admission.v1',input_sha256=sha(canon(q)),ordered_request_sha256=sha(canon(k)),ordered_stdout_sha256=pin,
          coverage_satisfied=r['coverage_satisfied'],ordered_expected_rows=r['ordered_expected_rows'],missing_expected_rows=r['missing_expected_rows'],extra_verified_rows_excluded=r['extra_verified_rows_excluded'],codec_invoked=False,received_codec_valid=None,
          expected_columns=None,received_columns=None,received_rows=None,strict_original_transport_matches=None,explicit_column_transport_matches=None,header_matches_explicit_order=None,row_count_matches=None,identity_column_order=None,cell_counts=None,equal_rows=None,changed_rows=None,status='coverage_withheld',
          ordinal_identity_authenticated=False,source_authenticity_verified=False,hidden_rows_recovered=False,generated_proof=False,raw_tokens_disclosed=False,actual_sharing_performed=False,repair_performed=False)
        if not r['coverage_satisfied']:
            need(r['codec_invoked'] is False and r['received_codec_valid'] is None and r['transport_matches_expected_ordered_content'] is None and k['received'] is None);return out
        need(r['codec_invoked'] is True and r['received_codec_valid'] is True)
        header,rows,extra=reconstruct(k);need(extra==r['extra_verified_rows_excluded'] and len(rows)==r['ordered_expected_rows'] and len(perm)==len(header))
        orig,origtable=bundle(header,rows);rec=k['received']
        strict=canon(rec)==canon(orig);need(strict==r['transport_matches_expected_ordered_content'])
        # Caller mapping ONLY: map received column index to original index,
        # with complete explicit permutation and unchanged nominated row order.
        ph=[header[i] for i in perm];pr=[[row[i] for i in perm] for row in rows]
        expected,table=bundle(ph,pr)
        decoded,_=call(root,I,dict(operation='decode',**rec));encoded,_=call(root,I,dict(operation='encode',table=table))
        need(canon(encoded)==canon(expected))
        lines=rec['transport'].splitlines();need(lines and rec['transport'].endswith('\n'))
        rh=lines[0].split(',');rr=[line.split(',') for line in lines[1:]]
        received_independent,rt=bundle(rh,rr);need(canon(received_independent)==canon(rec) and canon(rt)==canon(decoded))
        need(len(rr)==r['received_rows'])
        hmatch=canon(rh)==canon(ph);nmatch=len(rr)==len(pr);identity=perm==list(range(len(perm)))
        match=canon(rec)==canon(expected)
        need(match==(canon(decoded)==canon(table)) and ((strict==match) if identity else not(strict and match)))
        out.update(codec_invoked=True,received_codec_valid=True,expected_columns=len(header),received_columns=len(rh),received_rows=len(rr),strict_original_transport_matches=strict,explicit_column_transport_matches=match,header_matches_explicit_order=hmatch,row_count_matches=nmatch,identity_column_order=identity)
        if not hmatch:need(not match);out['status']='header_mismatch';return out
        if not nmatch:need(not match);out['status']='row_count_mismatch';return out
        counts=dict(unchanged=0,same_type_changed=0,type_changed=0);equal=0
        for a,b in zip(pr,rr):
            equal+=a==b
            for c,d in zip(a,b):
                if c==d:counts['unchanged']+=1
                elif type(token(c)) is type(token(d)):counts['same_type_changed']+=1
                else:counts['type_changed']+=1
        need(sum(counts.values())==len(rows)*len(header) and match==(equal==len(rows))==(counts['unchanged']==len(rows)*len(header)))
        out.update(cell_counts=counts,equal_rows=equal,changed_rows=len(rows)-equal,status=('identity_match' if identity else 'explicit_permutation_match') if match else 'content_mismatch')
        return out
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
        q=parse(raw);need(len(canon(q))<=LIMIT);sys.stdout.buffer.write(canon(audit(q))+b'\n');return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_COLUMN_ADMISSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
