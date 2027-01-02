import base64,copy,hashlib,json,random,struct,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;A=P.parent/'payload-chain'/'payload_chain.py';C=P.parent/'segment-custody'/'segment_custody.py';MAKE=P/'make_witness.py';VERIFY=P/'verify_witness.py'
ENTITY='ordinary-synthetic-entity'
ANCHOR=dict(sequence=0,entry_sha256='11'*32)
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def run(path,q,ok=True):
    p=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else enc(q),capture_output=True,timeout=40)
    if ok:
        assert p.returncode==0,p.stderr;return json.loads(p.stdout),sha(p.stdout)
    assert p.returncode==2 and not p.stdout,(p.returncode,p.stderr)
def frame(entity,seq,rid,length,payload_hash,prev):
    # Independent framing oracle with direct integer.to_bytes rather than
    # production struct.pack construction.
    def field(v):
        b=v.encode('utf8');return len(b).to_bytes(4,'big')+b
    return sha(b'pocket.lattice.l05.payload-chain.v1\0'+field(entity)+seq.to_bytes(8,'big')+field(rid)+length.to_bytes(8,'big')+bytes.fromhex(payload_hash)+bytes.fromhex(prev))
def rows(payloads,anchor=ANCHOR):
    out=[];prev=anchor['entry_sha256']
    for i,raw in enumerate(payloads,anchor['sequence']+1):
        rid='rev-é-'+str(i);h=sha(raw);entry=frame(ENTITY,i,rid,len(raw),h,prev)
        out.append(dict(sequence=i,revision_id=rid,payload_base64=b64(raw),payload_sha256=h,previous_entry_sha256=prev,entry_sha256=entry));prev=entry
    return out
def make(payloads,selected,anchor=ANCHOR,copies=False):
    data=rows(payloads,anchor);end=anchor['sequence']+len(data)
    a=dict(entity_id=ENTITY,anchor=anchor,expected_end=end,entries=data)
    report,_=run(A,a);segment=dict(segment_id='synthetic-a',chain=a,receipt_sha256=sha(enc(report)))
    segs=[segment]
    if copies:
        x=copy.deepcopy(segment);x['segment_id']='synthetic-b';segs.append(x)
    c=dict(entity_id=ENTITY,anchor=anchor,expected_end=end,segments=segs)
    _,h=run(C,c)
    tip=dict(sequence=end,entry_sha256=data[-1]['entry_sha256'])
    q=dict(custody_request=c,custody_stdout_sha256=h,expected_anchor=anchor,expected_tip=tip,selected_sequences=selected)
    return q,data
def vreq(q,w,rows):
    return dict(witness=w['witness'],expected_witness_sha256=w['witness_sha256'],expected_anchor=q['expected_anchor'],expected_tip=q['expected_tip'],expected_selected_sequences=sorted(q['selected_sequences']),
                selected_payloads=[dict(sequence=x['sequence'],payload_base64=x['payload_base64']) for x in rows if x['sequence'] in q['selected_sequences']])
def oracle(q,w,r,vs):
    witness=w['witness'];prior=q['expected_anchor']['entry_sha256'];size=0
    for x,row0 in zip(witness['entries'],r):
        raw=base64.b64decode(row0['payload_base64']);size+=len(raw)
        assert x['payload_length']==len(raw) and x['payload_sha256']==sha(raw)
        assert prior==x['previous_entry_sha256']
        assert x['entry_sha256']==frame(ENTITY,x['sequence'],x['revision_id'],len(raw),sha(raw),prior)
        prior=x['entry_sha256']
        assert 'payload_base64' not in x
    assert prior==q['expected_tip']['entry_sha256'] and vs['coordinate_count']==len(r)
    assert vs['selected_payload_verified_count']==len(q['selected_sequences']) and vs['hidden_payload_unverified_count']==len(r)-len(q['selected_sequences'])
    assert vs['declared_payload_bytes']==size
class Tests(unittest.TestCase):
    def test_partial_and_all(self):
        for selected in ([2],[1,2,3]):
            q,r=make([b'abc',b'\xff\0',b''],selected,copies=True)
            w,_=run(MAKE,q);v=vreq(q,w,r);s,_=run(VERIFY,v);oracle(q,w,r,s)
            self.assertEqual(s['all_payload_bytes_verified'],len(selected)==3)
            self.assertNotIn('payload_base64',str(w));self.assertNotIn('payload_base64',str(s))
    def test_alternate_suffix(self):
        q,r=make([b'a',b'b'],[1]);w,_=run(MAKE,q)
        z,t=make([b'a',b'c'],[1]);other,_=run(MAKE,z)
        v=vreq(z,other,t);v['expected_tip']=q['expected_tip'];run(VERIFY,v,False)
        z['expected_tip']=q['expected_tip'];run(MAKE,z,False)
    def test_seeded(self):
        rng=random.Random(505)
        for _ in range(12):
            a=dict(sequence=rng.randrange(10),entry_sha256='ab'*32)
            payloads=[bytes(rng.randrange(256) for _ in range(rng.randrange(8))) for _ in range(4)]
            q,r=make(payloads,rng.sample(list(range(a['sequence']+1,a['sequence']+5)),2),a)
            w,_=run(MAKE,q);s,_=run(VERIFY,vreq(q,w,r));oracle(q,w,r,s)
    def test_refusals(self):
        q,r=make([b'a',b'b'],[1]);w,_=run(MAKE,q);v=vreq(q,w,r)
        for fn in [lambda x:x.update(expected_witness_sha256='0'*64),lambda x:x['selected_payloads'][0].update(payload_base64='Yg=='),lambda x:x['selected_payloads'][0].update(payload_base64='YR=='),lambda x:x.update(selected_payloads=[]),lambda x:x.update(expected_selected_sequences=[2]),lambda x:x['witness']['selected_sequences'].__setitem__(0,True),lambda x:x['witness']['entries'].reverse(),lambda x:x['witness']['entries'][1].update(revision_id=x['witness']['entries'][0]['revision_id'])]:
            z=copy.deepcopy(v);fn(z)
            if z['witness']!=v['witness']:z['expected_witness_sha256']=sha(enc(z['witness']))
            run(VERIFY,z,False)
        for raw in (b'{"x":1,"x":2}',b'{"x":-0}',b'\xff'):run(VERIFY,raw,False)
        z=copy.deepcopy(q);z['custody_stdout_sha256']='0'*64;run(MAKE,z,False)
    def test_detached_without_c_sources(self):
        q,r=make([b'a',b'hidden',b'c'],[1,3]);w,_=run(MAKE,q);v=vreq(q,w,r)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for n in ('verify_witness.py','membership_core.py'):shutil.copyfile(P/n,d/n)
            actual,_=run(d/'verify_witness.py',v)
            self.assertFalse(actual['custody_stdout_receipt_recomputed'])
            self.assertEqual(actual['hidden_payload_unverified_count'],1)
            self.assertFalse(actual['all_payload_bytes_verified'])
    def test_max_coordinate_and_selection_caps(self):
        anchor=dict(sequence=(1<<53)-1-2048,entry_sha256='ac'*32)
        q,r=make([b'']*2048,list(range(anchor['sequence']+1,anchor['sequence']+65)),anchor)
        w,_=run(MAKE,q);s,_=run(VERIFY,vreq(q,w,r));self.assertEqual(s['coordinate_count'],2048)
        oracle(q,w,r,s);self.assertEqual(s['selected_payload_verified_count'],64)
        z=copy.deepcopy(q);z['selected_sequences'].append(anchor['sequence']+65);run(MAKE,z,False)
    def test_payload_cap(self):
        q,r=make([b'x'*65536,b''],[1]);w,_=run(MAKE,q);s,_=run(VERIFY,vreq(q,w,r))
        self.assertEqual(s['selected_verified_payload_bytes'],65536)
        v=vreq(q,w,r);v['selected_payloads'][0]['payload_base64']=b64(b'x'*65537);run(VERIFY,v,False)
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l05';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'segment-custody'/'segment_custody.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(d/P.name/MAKE.name,{},False);self.assertFalse(marker.exists())
            q=d/P.name/'membership_core.py';q.write_bytes(q.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(d/P.name/VERIFY.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
