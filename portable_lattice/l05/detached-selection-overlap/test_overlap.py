import base64,copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
G=P.parent/'detached-payload-membership'/'verify_witness.py';H=P/'selection_overlap.py'
ENTITY='synthetic-entity'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def run(p,q,ok=True):
    r=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else enc(q),capture_output=True,timeout=30)
    if ok:
        assert r.returncode==0,r.stderr;return json.loads(r.stdout),sha(r.stdout)
    assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def frame(entity,seq,rid,n,d,prev):
    f=lambda s:len(s.encode()).to_bytes(4,'big')+s.encode()
    return sha(b'pocket.lattice.l05.payload-chain.v1\0'+f(entity)+seq.to_bytes(8,'big')+f(rid)+n.to_bytes(8,'big')+bytes.fromhex(d)+bytes.fromhex(prev))
def witness(payloads,selected,lo=0,c_label='22'*32):
    anchor=dict(sequence=lo,entry_sha256='11'*32);prev=anchor['entry_sha256'];entries=[]
    for i,raw in enumerate(payloads,lo+1):
        rid='r-é-'+str(i);d=sha(raw);h=frame(ENTITY,i,rid,len(raw),d,prev)
        entries.append(dict(sequence=i,revision_id=rid,payload_length=len(raw),payload_sha256=d,previous_entry_sha256=prev,entry_sha256=h));prev=h
    tip=dict(sequence=lo+len(payloads),entry_sha256=prev);sel=sorted(selected)
    w=dict(schema='pocket.lattice.l05.detached_payload_witness.v1',entity_id=ENTITY,anchor=anchor,tip=tip,custody_stdout_sha256=c_label,selected_sequences=sel,entries=entries)
    v=dict(witness=w,expected_witness_sha256=sha(enc(w)),expected_anchor=anchor,expected_tip=tip,expected_selected_sequences=sel,
           selected_payloads=[dict(sequence=i,payload_base64=b64(payloads[i-lo-1])) for i in sel])
    report,h=run(G,v)
    return dict(verification_request=v,verification_stdout_sha256=h)
def pair(payloads,a,b,lo=0):
    l=witness(payloads,a,lo);r=witness(payloads,b,lo,'33'*32)
    return dict(left=l,right=r,expected_anchor=l['verification_request']['expected_anchor'],expected_tip=l['verification_request']['expected_tip'])
def oracle(q,out):
    left=q['left']['verification_request'];right=q['right']['verification_request'];l=set(left['expected_selected_sequences']);r=set(right['expected_selected_sequences'])
    rows=left['witness']['entries'];n={x['sequence']:x['payload_length'] for x in rows};universe=set(n)
    groups=dict(both=l&r,left_only=l-r,right_only=r-l,neither=universe-(l|r))
    assert out['coverage']=={k:dict(coordinate_count=len(v),declared_payload_bytes=sum(n[i] for i in v)) for k,v in groups.items()}
    assert out['union_verified_count']==len(l|r) and out['hidden_payload_unverified_count']==len(groups['neither'])
    assert out['union_verified_bytes']==sum(n[i] for i in l|r)
    assert out['duplicate_selected_copy_bytes']==sum(n[i] for i in l&r)
class Tests(unittest.TestCase):
    def test_falsifier(self):
        p=[b'same',b'same',b'\xff',b'']
        for sels,want in [(([1,2],[1,2]),(2,2)),(([1,2],[3,4]),(4,0))]:
            q=pair(p,*sels);z,_=run(H,q);oracle(q,z)
            self.assertEqual((z['union_verified_count'],z['hidden_payload_unverified_count']),want)
            self.assertFalse(z['custody_stdout_receipts_equal'])
            self.assertNotIn(ENTITY,str(z));self.assertNotIn('payload_base64',str(z))
    def test_partial_overlap(self):
        q=pair([b'a',b'bb',b'ccc',b''],[1,2],[2,4]);z,_=run(H,q);oracle(q,z)
        self.assertEqual(z['duplicate_selected_copy_bytes'],2)
        self.assertEqual(z['hidden_payload_unverified_count'],1)
    def test_alternate_tip(self):
        q=pair([b'a',b'b'],[1],[2]);q['right']=witness([b'a',b'c'],[2]);run(H,q,False)
    def test_seeded(self):
        rng=random.Random(5054)
        for _ in range(16):
            p=[bytes(rng.randrange(256) for _ in range(rng.randrange(10))) for _ in range(5)]
            lo=rng.randrange(10);v=list(range(lo+1,lo+6))
            q=pair(p,rng.sample(v,rng.randint(1,5)),rng.sample(v,rng.randint(1,5)),lo);z,_=run(H,q);oracle(q,z)
    def test_refusals(self):
        q=pair([b'a',b'b'],[1],[2])
        for modify in [lambda x:x['left'].update(verification_stdout_sha256='0'*64),lambda x:x['right']['verification_request']['selected_payloads'][0].update(payload_base64='YQ=='),lambda x:x['right']['verification_request']['witness']['entries'][1].update(payload_length=2),lambda x:x['expected_tip'].update(entry_sha256='0'*64),lambda x:x['right']['verification_request'].update(expected_selected_sequences=[True])]:
            z=copy.deepcopy(q);modify(z);run(H,z,False)
        for raw in [b'{"x":1,"x":2}',b'\xff',b'{"x":-0}',b' '*(16*1024*1024+1)]:run(H,raw,False)
    def test_max_coordinate_and_union(self):
        lo=(1<<53)-1-2048;payloads=[b'']*2048
        q=pair(payloads,list(range(lo+1,lo+65)),list(range(lo+65,lo+129)),lo)
        z,_=run(H,q);oracle(q,z);self.assertEqual(z['union_verified_count'],128)
        self.assertEqual(z['hidden_payload_unverified_count'],1920)
        self.assertEqual(z['hidden_declared_payload_bytes'],0)
        self.assertFalse(z['all_declared_payload_coordinates_disclosed'])
    def test_actual_two_mebibyte_copies(self):
        payloads=[b'x'*65536]*32;sel=list(range(1,33))
        q=pair(payloads,sel,sel);z,_=run(H,q);oracle(q,z)
        self.assertEqual(z['union_verified_bytes'],2*1024*1024)
        self.assertEqual(z['duplicate_selected_copy_bytes'],2*1024*1024)
        self.assertTrue(z['all_declared_payload_coordinates_disclosed'])
    def test_exact_fixture_stdout_and_changed_valid_receipt(self):
        for name in ('repeated','disjoint'):
            raw=(P/(name+'.json')).read_bytes()
            r=subprocess.run([sys.executable,'-I','-B',str(H)],input=raw,capture_output=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(r.stdout,(P/(name+'.expected.json')).read_bytes())
        q=json.loads((P/'disjoint.json').read_bytes())
        # Both original G requests independently remain valid. Substitute
        # the actual valid right receipt pin for the left's actual receipt,
        # leaving all underlying requests untouched.
        left,lhash=run(G,q['left']['verification_request'])
        right,rhash=run(G,q['right']['verification_request'])
        self.assertEqual(lhash,q['left']['verification_stdout_sha256'])
        self.assertEqual(rhash,q['right']['verification_stdout_sha256'])
        self.assertNotEqual(lhash,rhash)
        q['left']['verification_stdout_sha256']=rhash
        run(H,q,False)
    def test_dependency(self):
        # Build and validate a real pair from pristine exact G receipts
        # before any staged source mutation. Both positive and negative
        # calls use identical valid input; only the pinned bytes change.
        q=pair([b'a',b'b'],[1],[2]);expected,_=run(H,q)
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)/'portable_lattice'/'l05';shutil.copytree(P.parent,d)
            marker=Path(td)/'marker';cli=d/P.name/H.name
            actual,_=run(cli,q);self.assertEqual(actual,expected)
            for name in ('verify_witness.py','membership_core.py'):
                v=d/'detached-payload-membership'/name;pristine=v.read_bytes()
                v.write_bytes(pristine+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
                run(cli,q,False);self.assertFalse(marker.exists())
                v.write_bytes(pristine)
                actual,_=run(cli,q);self.assertEqual(actual,expected)
if __name__=='__main__':unittest.main()
