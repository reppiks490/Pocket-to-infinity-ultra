"""Exact synthetic fork comparison and independently framed chain controls."""
import base64,copy,hashlib,json,random,struct,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];CLI=Path(__file__).with_name('anchored_fork.py')
A=ROOT/'portable_lattice/l05/payload-chain/payload_chain.py'
ANCHOR='a'*64
def sha(b):return hashlib.sha256(b).hexdigest()
def c(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def h(v):return sha(c(v))
def entry(entity,seq,rid,raw,prev):
    e,r=entity.encode(),rid.encode();d=sha(raw)
    data=b'pocket.lattice.l05.payload-chain.v1\0'+struct.pack('>I',len(e))+e+struct.pack('>Q',seq)+struct.pack('>I',len(r))+r+struct.pack('>Q',len(raw))+bytes.fromhex(d)+bytes.fromhex(prev)
    return dict(sequence=seq,revision_id=rid,payload_base64=base64.b64encode(raw).decode(),payload_sha256=d,previous_entry_sha256=prev,entry_sha256=sha(data))
def chain(items,entity='entity-é',anchor_seq=0,anchor=ANCHOR):
    rs=[];prev=anchor
    for j,(rid,raw) in enumerate(items,anchor_seq+1):
        q=entry(entity,j,rid,raw,prev);rs.append(q);prev=q['entry_sha256']
    return dict(entity_id=entity,anchor=dict(sequence=anchor_seq,entry_sha256=anchor),expected_end=anchor_seq+len(items),entries=rs)
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=c(q) if not isinstance(q,bytes) else q,cwd=ROOT,capture_output=True,timeout=60)
def report(p,q):
    x=call(p,q)
    if x.returncode:raise AssertionError(x.stdout+x.stderr)
    return json.loads(x.stdout)
def bound(left,right):
    return dict(left=left,right=right,receipt_sha256={'left':h(report(A,left)),'right':h(report(A,right))})
def branches():
    return chain([('r1',b'one'),('r2',b'left')]),chain([('r1',b'one'),('r2b',b'right')])
class Fork(unittest.TestCase):
    def ok(self,q):
        p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);return json.loads(p.stdout)
    def bad(self,q):
        p=call(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def check(self,left,right,status,common,first=None):
        r=self.ok(bound(left,right));self.assertEqual(r['classification'],status)
        self.assertEqual(r['common_anchored_prefix']['count'],common)
        self.assertEqual(r['common_anchored_prefix']['last_entry_sha256'],left['anchor']['entry_sha256'] if common==0 else next(x['entry_sha256'] for x in left['entries'] if x['sequence']==left['anchor']['sequence']+common))
        self.assertEqual(r['first_anchored_divergence']['sequence'] if r['first_anchored_divergence'] else None,first)
        self.assertNotIn('payload_base64',c(r).decode())
        return r
    def test_same_anchor_recomputed_alternate_suffix(self):
        a,b=branches();r=self.check(a,b,'anchored_fork',1,2)
        self.assertTrue(r['relationship_qualified']);self.assertFalse(r['source_authenticity_verified'])
        self.assertEqual(r['first_anchored_divergence']['left_entry_sha256'],a['entries'][1]['entry_sha256'])
    def test_identical_reordered_input(self):
        a,b=branches();b=copy.deepcopy(a);b['entries'].reverse();self.check(a,b,'identical',2)
    def test_exact_extensions_both_directions(self):
        a=chain([('r1',b'one')]);b=chain([('r1',b'one'),('r2',b'two')])
        self.check(a,b,'right_extends_left',1);self.check(b,a,'left_extends_right',1)
    def test_empty_and_zero_prefix(self):
        a=chain([]);b=chain([('r1',b'one')]);self.check(a,a,'identical',0);self.check(a,b,'right_extends_left',0)
        self.check(b,chain([('r1',b'different')]),'anchored_fork',0,1)
    def test_gap_unqualified_no_bridge(self):
        a=chain([('r1',b'one'),('r2',b'two'),('r3',b'three')]);b=copy.deepcopy(a);b['entries'].pop(1)
        r=self.check(a,b,'unqualified',1);self.assertIsNone(r['first_anchored_divergence']);self.assertFalse(r['relationship_qualified'])
    def test_tamper_and_alternate_divergence_before_break(self):
        a,b=branches();b['entries'][1]['payload_base64']=base64.b64encode(b'changed').decode()
        self.check(a,b,'unqualified',1)
        a=chain([('a',b'a'),('b',b'b'),('c',b'c')]);b=chain([('x',b'x'),('y',b'y'),('z',b'z')]);b['entries'].pop(2)
        self.check(a,b,'unqualified',0,1)
    def test_wrong_anchor_link_break(self):
        a=chain([('a',b'x')]);b=chain([('b',b'x')],anchor='b'*64);b['anchor']['entry_sha256']=ANCHOR
        self.check(a,b,'unqualified',0)
    def test_context_mismatch_refusal(self):
        a=chain([('r',b'x')]);b=chain([('r',b'x')],entity='different');self.bad(bound(a,b))
        b=chain([('r',b'x')],anchor='b'*64);self.bad(bound(a,b))
        b=chain([('r',b'x')],anchor_seq=1);self.bad(bound(a,b))
    def test_receipt_tamper(self):
        q=bound(*branches());q['receipt_sha256']['left']='0'*64;self.bad(q)
    def test_global_revision_conflict_and_duplicate(self):
        a=chain([('r1',b'x'),('r2',b'y')]);b=chain([('r1',b'x'),('r1',b'y')]);self.check(a,b,'unqualified',0)
        b=copy.deepcopy(a);b['entries'].append(copy.deepcopy(b['entries'][1]));self.check(a,b,'unqualified',1)
    def test_extreme_sequences(self):
        maxseq=2**53-1;a=chain([('r',b'\xff\x00')],anchor_seq=maxseq-1)
        self.check(a,a,'identical',1)
        b=chain([]);b['expected_end']=maxseq;self.check(b,b,'unqualified',0)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for i in range(30):
            common=rng.randrange(5);left=[(f'r{j}',rng.randbytes(3)) for j in range(common)]
            right=list(left);mode=rng.randrange(4)
            if mode==0:status='identical';first=None
            elif mode==1:left.append(('tail-l',b'L'));status='left_extends_right';first=None
            elif mode==2:right.append(('tail-r',b'R'));status='right_extends_left';first=None
            else:left.append(('tail-l',b'L'));right.append(('tail-r',b'R'));status='anchored_fork';first=common+1
            self.check(chain(left),chain(right),status,common,first)
    def test_caps(self):
        a=chain([(str(i),b'') for i in range(256)]);self.check(a,a,'identical',256)
        b=chain([(str(i),b'') for i in range(257)]);self.bad(bound(a,b))
        a=chain([(str(i),b'a'*65536) for i in range(16)]);self.check(a,a,'identical',16)
        b=chain([(str(i),b'a'*65536) for i in range(16)]+[('extra',b'x')]);self.bad(bound(a,b))
    def test_transport_and_wire_cap(self):
        for v in (b'[]',b'\xff',b'{"a":1,"a":2}',b'{"a":-0}',b'{"a":NaN}'):self.bad(v)
        raw=c(bound(chain([]),chain([])));padded=raw+b' '*(4*1024*1024-len(raw));self.ok(padded);self.bad(padded+b' ')
    def test_preflight_marker_not_activated(self):
        q=bound(*branches())
        with tempfile.TemporaryDirectory(prefix='l05-fork-tamper-') as d:
            t=Path(d)
            for n in ('portable_lattice/l05/payload-chain/payload_chain.py','portable_lattice/l05/revision_audit.py','portable_lattice/l05/anchored-fork/anchored_fork.py'):
                p=t/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
            marker=t/'marker';p=t/'portable_lattice/l05/payload-chain/payload_chain.py'
            p.write_bytes(p.read_bytes()+('\\nfrom pathlib import Path\\nPath('+repr(str(marker))+').touch()\\n').encode())
            x=subprocess.run([sys.executable,'-I','-B',str(t/'portable_lattice/l05/anchored-fork/anchored_fork.py')],input=c(q),cwd=t,capture_output=True,timeout=30)
            self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
    def test_same_payload_different_framed_revision_identity(self):
        a=chain([('left-id',b'same')]);b=chain([('right-id',b'same')])
        r=self.check(a,b,'anchored_fork',0,1)
        self.assertEqual(r['first_anchored_divergence']['left_payload_sha256'],r['first_anchored_divergence']['right_payload_sha256'])
        self.assertNotEqual(r['first_anchored_divergence']['left_entry_sha256'],r['first_anchored_divergence']['right_entry_sha256'])
    def test_oversize_payload_and_invalid_base64_refused(self):
        a=chain([('a',b'x'*65537)]);b=chain([])
        self.bad(dict(left=a,right=b,receipt_sha256=dict(left='0'*64,right=h(report(A,b)))))
        a=chain([('a',b'x')]);q=bound(a,b);q['left']['entries'][0]['payload_base64']='eA===';self.bad(q)
if __name__=='__main__':unittest.main()
