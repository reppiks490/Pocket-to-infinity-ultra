"""Fixed offline synthetic detached physical/revision selected-byte binding."""
import base64,hashlib,json,os,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
G='portable_lattice/l05/detached-payload-membership/verify_witness.py'
D='portable_lattice/l16/physical-line-proof/physical_proof.py'
PINS={
'portable_lattice/l05/detached-payload-membership/membership_core.py':(5014,'4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556'),
G:(1216,'af3efdc91d8ac6ad27ace679dc43d40fe7ec00cdd311c046ff3dc401fafa62d0'),
'portable_lattice/l16/quarantine.py':(4694,'7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'),
'portable_lattice/l16/chunk-stream/stream_quarantine.py':(6403,'9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'),
'portable_lattice/l16/stream-resume/stream_resume.py':(9453,'88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'),
'portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py':(11117,'1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'),
D:(11216,'1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84')}
MAX=24*1024*1024+4096
def req(x):
    if not x:raise ValueError()
def exact(x,fields):req(type(x) is dict and set(x)==set(fields))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def pairs(p):
    d={}
    for k,v in p:req(k not in d);d[k]=v
    return d
def integer(s):
    req(s!='-0' and len(s)<=17);n=int(s);req(abs(n)<2**53);return n
def nope(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=nope,parse_constant=nope)
def hex64(x):req(type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x));return x
def pos(x):req(type(x) is int and 1<=x<2**53);return x
def anchor(x):
    exact(x,('sequence','entry_sha256'));req(type(x['sequence']) is int and 0<=x['sequence']<2**53);hex64(x['entry_sha256']);return canon(x)
def decode(x):
    req(type(x) is str and len(x)<=4*((65536+2)//3));b=base64.b64decode(x,validate=True);req(len(b)<=65536 and base64.b64encode(b).decode()==x);return b
def pins():
    out={}
    for r,(n,h) in PINS.items():
        p=ROOT/r;req(not p.is_symlink())
        with p.open('rb') as f:b=f.read(n+1)
        req(len(b)==n and sha(b)==h);out[r]=b
    return out
def verify(q):
    exact(q,('physical_request','chain_request','physical_stdout_sha256','chain_stdout_sha256','expected_root','expected_anchor','expected_tip','mapping'))
    req(len(canon(q))<=MAX);d=q['physical_request'];g=q['chain_request']
    req(type(d) is dict and d.get('operation')=='verify' and type(g) is dict)
    req(hex64(q['expected_root'])==hex64(d['expected_root']) and anchor(q['expected_anchor'])==anchor(g['expected_anchor']) and anchor(q['expected_tip'])==anchor(g['expected_tip']))
    db=canon(d);gb=canon(g);req(len(db)<=16*1024*1024 and len(gb)<=8*1024*1024)
    hp=hex64(q['physical_stdout_sha256']);hg=hex64(q['chain_stdout_sha256']);blobs=pins()
    with tempfile.TemporaryDirectory(prefix='l05-detached-') as t:
        t=pathlib.Path(t)
        for r,b in blobs.items():
            p=t/r;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        env={'PATH':os.defpath,'LANG':'C','LC_ALL':'C','TZ':'UTC'}
        def run(path,raw,h):
            p=subprocess.run([sys.executable,'-I','-B',str(t/path)],input=raw,capture_output=True,cwd=t,env=env,timeout=30)
            req(p.returncode==0 and not p.stderr and len(p.stdout)<=1024*1024 and sha(p.stdout)==h)
            o=parse(p.stdout);req(canon(o)+b'\n'==p.stdout);return o
        dr=run(D,db,hp);gr=run(G,gb,hg)
    req(dr['verified'] is True and dr['whole_source_verified'] is False and dr['root_sha256']==q['expected_root'])
    req(gr['metadata_frame_chain_verified'] is True and gr['custody_stdout_receipt_recomputed'] is False and anchor(gr['anchor'])==anchor(q['expected_anchor']) and anchor(gr['tip'])==anchor(q['expected_tip']))
    physical={};meta={}
    for m,x in zip(d['proof']['selected_lines'],d['selected_raw_lines']):
        n=pos(x['line']);req(n==m['line'] and n not in physical);b=decode(x['base64'])
        req(len(b)==m['length'] and sha(b)==m['sha256']);physical[n]=b;meta[n]=m['status']
    chain={};rows={r['sequence']:r for r in g['witness']['entries']}
    for x in g['selected_payloads']:
        n=pos(x['sequence']);req(n not in chain);b=decode(x['payload_base64']);r=rows[n]
        req(len(b)==r['payload_length'] and sha(b)==r['payload_sha256']);chain[n]=b
    req(1<=len(physical)==len(chain)<=64 and sorted(chain)==gr['selected_sequences'])
    req(len(physical)==dr['selected_count'] and len(chain)==gr['selected_payload_verified_count'])
    mapping=q['mapping'];req(type(mapping) is list and len(mapping)==len(physical));lines=set();sequences=set();total=0
    for m in mapping:
        exact(m,('line','sequence'));a=pos(m['line']);b=pos(m['sequence']);req(a not in lines and b not in sequences and a in physical and b in chain)
        req(physical[a]==chain[b]);lines.add(a);sequences.add(b);total+=len(physical[a])
    req(lines==set(physical) and sequences==set(chain) and total==dr['selected_byte_count']==gr['selected_verified_payload_bytes'])
    accepted=sum(v=='accepted' for v in meta.values());rejected=sum(v=='rejected' for v in meta.values())
    req(accepted==dr['selected_accepted'] and rejected==dr['selected_rejected'] and accepted+rejected==len(physical))
    n=len(physical);hidden=gr['coordinate_count']-n;unselected=d['proof']['counts']['lines']-n
    req(hidden==gr['hidden_payload_unverified_count'] and hidden>=0 and unselected>=0)
    return dict(schema='pocket.lattice.l05.detached_physical_binding.v1',bound_count=n,bound_bytes=total,accepted_bound=accepted,rejected_bound=rejected,chain_hidden_unverified_count=hidden,physical_unselected_count=unselected,exact_selected_bytes_equal=True,mapping_authenticity_verified=False,source_authenticity_verified=False,whole_physical_source_verified=False,hidden_payload_bytes_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
def main():
    try:
        req(len(sys.argv)==1);b=sys.stdin.buffer.read(MAX+1);req(len(b)<=MAX);o=canon(verify(parse(b)))+b'\n';req(len(o)<=4096);sys.stdout.buffer.write(o);return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,OverflowError,RecursionError,subprocess.SubprocessError):
        print('{"error":"INVALID_DETACHED_PHYSICAL_BINDING"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
