"""Independent framed-entry and small coordinate set omission oracle."""
import base64,copy,hashlib,itertools,json,random,struct,subprocess,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'redundancy.py'
A=ROOT/'portable_lattice/l05/payload-chain/payload_chain.py';C=ROOT/'portable_lattice/l05/segment-custody/segment_custody.py'
ANCHOR='a'*64;ENTITY='synthetic-entity'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(path,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def invoke(path,q):
    r=call(path,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout),sha(r.stdout)
def payload(seq,prev,tag=None):
    b=('synthetic-payload-'+str(seq) if tag is None else tag).encode();rid='private-revision-'+str(seq)
    frame=lambda x:struct.pack('>I',len(x))+x
    d=sha(b'pocket.lattice.l05.payload-chain.v1'+bytes([0])+frame(ENTITY.encode())+struct.pack('>Q',seq)+frame(rid.encode())+struct.pack('>Q',len(b))+hashlib.sha256(b).digest()+bytes.fromhex(prev))
    return dict(sequence=seq,revision_id=rid,payload_base64=base64.b64encode(b).decode(),payload_sha256=sha(b),previous_entry_sha256=prev,entry_sha256=d)
def build(intervals,n=4,anchor_n=0):
    rows=[];prev=ANCHOR
    for seq in range(anchor_n+1,anchor_n+n+1):
        row=payload(seq,prev);rows.append(row);prev=row['entry_sha256']
    segs=[]
    for ident,lo,hi in intervals:
        start=anchor_n+lo;end=anchor_n+hi
        prior=ANCHOR if lo==1 else rows[lo-2]['entry_sha256']
        chain=dict(entity_id=ENTITY,anchor=dict(sequence=start-1,entry_sha256=prior),expected_end=end,entries=copy.deepcopy(rows[lo-1:hi]))
        ar=invoke(A,chain)[0];segs.append(dict(segment_id=ident,chain=chain,receipt_sha256=sha(canon(ar))))
    return dict(entity_id=ENTITY,anchor=dict(sequence=anchor_n,entry_sha256=ANCHOR),expected_end=anchor_n+n,segments=segs)
def request(c,ids):
    actual,h=invoke(C,c)
    return dict(custody_request=c,original_c_stdout_sha256=h,nominated_segment_ids=ids),actual
def output(q):return invoke(CLI,q)[0]
def dense_ranges(points,lo,hi):
    gaps=[]
    for x in range(lo,hi+1):
        if x not in points:
            if gaps and gaps[-1][1]==x-1:gaps[-1][1]=x
            else:gaps.append([x,x])
    return gaps
def oracle(q,r):
    c=q['custody_request'];start=c['anchor']['sequence'];end=c['expected_end'];all_ids=sorted(q['nominated_segment_ids'])
    expected={}
    for k in range(len(all_ids)+1):
        for removed in itertools.combinations(all_ids,k):
            retained=[x for x in c['segments'] if x['segment_id'] not in removed]
            rows={x['sequence']:x for s in retained for x in s['chain']['entries']}
            points=set(rows);prefix=0
            while start+prefix+1 in points:prefix+=1
            gaps=dense_ranges(points,start+1,end)
            expected[removed]=(len(points),prefix,prefix==end-start,gaps)
    actual={tuple(s['omitted_segment_ids']):s for s in r['scenarios']}
    assert list(actual)==list(expected)
    for removed,(count,prefix,complete,gaps) in expected.items():
        s=actual[removed]
        assert (s['qualified_coordinate_count'],s['anchored_prefix']['count'],s['complete_relative_to_expected_anchor'],s['qualified_missing_ranges'])==(count,prefix,complete,gaps)
        q2=dict(c,segments=[x for x in c['segments'] if x['segment_id'] not in removed]);actual_c,h=invoke(C,q2)
        assert s['c_stdout_sha256']==h and s['verified_spans']==actual_c['verified_spans'] and s['anchored_prefix']==actual_c['anchored_prefix']
        assert not s['source_completeness_verified']
    for k,idx in [('qualified_coordinate_loss',0),('anchored_prefix_loss',1),('complete_status_loss',2)]:
        loss=lambda x:expected[x][idx]!=expected[()][idx]
        want=[x for x in expected if x and loss(x) and all(not loss(x[:i]+x[i+1:]) for i in range(len(x)))]
        got=r['minimal_omission_sets'][k]
        assert [tuple(x['omitted_segment_ids']) for x in got]==want
        for x in got:
            key=tuple(x['omitted_segment_ids'])
            assert x['c_stdout_sha256']==actual[key]['c_stdout_sha256']
            assert len(x['drop_one'])==len(key)
            for i,w in enumerate(x['drop_one']):
                dropped=key[:i]+key[i+1:];d=actual[dropped]
                assert tuple(w['omitted_segment_ids'])==dropped and w['c_stdout_sha256']==d['c_stdout_sha256']
                assert (w['qualified_coordinate_count'],w['anchored_prefix_count'],w['complete_relative_to_expected_anchor'])==(d['qualified_coordinate_count'],d['anchored_prefix']['count'],d['complete_relative_to_expected_anchor'])
class Test(unittest.TestCase):
    def test_redundant_copies_and_unique_tail(self):
        c=build([('copy-a',1,2),('copy-b',1,2),('tail',3,4)])
        q,_=request(c,['tail','copy-b','copy-a']);r=output(q);oracle(q,r)
        self.assertEqual([x['omitted_segment_ids'] for x in r['minimal_omission_sets']['complete_status_loss']],[['tail'],['copy-a','copy-b']])
        s=next(s for s in r['scenarios'] if s['omitted_segment_ids']==['copy-a','copy-b'])
        self.assertEqual(s['anchored_prefix']['count'],0);self.assertEqual(s['qualified_coordinate_count'],2);self.assertFalse(s['verified_spans'][0]['anchored_to_expected'])
    def test_original_incomplete_withholds(self):
        c=build([('only',1,2)],n=4);q,_=request(c,['only']);r=output(q)
        self.assertEqual(r['classification'],'withheld_incomplete_baseline');self.assertIsNone(r['scenarios']);self.assertIsNone(r['minimal_omission_sets'])
    def test_conflicting_overlap_no_recovery_on_omission(self):
        c=build([('good',1,4),('other',2,2)],n=4)
        s=c['segments'][1];s['chain']['entries']=[payload(2,s['chain']['anchor']['entry_sha256'],'alternate')]
        s['receipt_sha256']=sha(canon(invoke(A,s['chain'])[0]))
        q,_=request(c,['other']);r=output(q);self.assertEqual(r['classification'],'withheld_incomplete_baseline');self.assertIsNone(r['scenarios'])
    def test_zero_nomination_and_empty_window(self):
        for c in [build([],n=0),build([('s',1,1)],n=1)]:
            q,_=request(c,[]);r=output(q);oracle(q,r);self.assertEqual(len(r['scenarios']),1)
    def test_four_nomination_boundary(self):
        c=build([('a',1,1),('b',2,2),('c',3,3),('d',4,4)])
        q,_=request(c,['a','b','c','d']);r=output(q);oracle(q,r);self.assertEqual(len(r['scenarios']),16)
    def test_safe_integer_coordinates(self):
        c=build([('a',1,1),('b',2,2)],n=2,anchor_n=2**53-3)
        q,_=request(c,['a','b']);r=output(q);oracle(q,r)
    def test_seeded_coverage_oracle(self):
        rng=random.Random(93)
        for _ in range(7):
            n=rng.randrange(1,6);intervals=[('base',1,n)]
            for i in range(rng.randrange(3)):
                lo=rng.randrange(1,n+1);hi=rng.randrange(lo,n+1);intervals.append(('copy'+str(i),lo,hi))
            c=build(intervals,n);q,_=request(c,[x[0] for x in intervals]);oracle(q,output(q))
    def test_refusals(self):
        c=build([('a',1,1),('b',2,2)],n=2);q,_=request(c,['a'])
        for b in [dict(q,original_c_stdout_sha256='0'*64),dict(q,nominated_segment_ids=['x']),dict(q,nominated_segment_ids=['a','a']),dict(q,nominated_segment_ids=['a','b','c','d','e']),dict(q,nominated_segment_ids=[False]),dict(q,x=1)]:
            r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
        for b in [b'{"x":1.0}',b'{"x":-0}',b'{"custody_request":{},"custody_request":{}}',b'\xff',b' '*(6*1024*1024+1)]:
            r=call(CLI,raw=b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_no_payload_or_revision_echo_and_input_unchanged(self):
        c=build([('one',1,2)],n=2);q,_=request(c,['one']);before=canon(q);r=output(q)
        self.assertEqual(canon(q),before)
        self.assertNotIn('private-revision',json.dumps(r));self.assertNotIn('payload_base64',json.dumps(r));self.assertNotIn('synthetic-payload',json.dumps(r))
    def test_pin_tamper_missing_all_three(self):
        import tempfile,shutil
        q,_=request(build([('a',1,1)],n=1),['a'])
        paths=('portable_lattice/l05/revision_audit.py','portable_lattice/l05/payload-chain/payload_chain.py','portable_lattice/l05/segment-custody/segment_custody.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
            for f in paths:
                d=root/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,d)
            for f in paths:
                d=root/f;b=d.read_bytes();marker=root/'ran'
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                d.write_bytes(payload+b' '*(len(b)-len(payload)))
                r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
                d.unlink();r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                d.write_bytes(b)
            self.assertEqual(call(entry,q).stdout,call(CLI,q).stdout)
    def test_sparse_huge_incomplete_withheld(self):
        c=build([('a',1,1)],n=1);c['expected_end']=2**53-1
        q,_=request(c,['a']);r=output(q)
        self.assertEqual(r['classification'],'withheld_incomplete_baseline')
        self.assertEqual(r['baseline']['counts']['qualified_missing_coordinates'],2**53-2)
        self.assertEqual(r['scenario_count'],0)
    def test_nomination_order_and_exact_C_receipt(self):
        c=build([('a',1,2),('b',1,2)],n=2);q,_=request(c,['b','a']);x=output(q)
        q['nominated_segment_ids'].reverse();y=output(q)
        self.assertEqual(x['scenarios'],y['scenarios']);self.assertEqual(x['minimal_omission_sets'],y['minimal_omission_sets']);self.assertNotEqual(x['request_sha256'],y['request_sha256'])
if __name__=='__main__':unittest.main()
