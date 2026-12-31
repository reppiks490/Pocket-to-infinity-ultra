"""Synthetic independent exact digest, coverage and no-bridge oracle."""
import base64,copy,hashlib,json,pathlib,random,struct,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
ENTITY='e雪'
ANCHOR='a'*64
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def framed(b):return struct.pack('>I',len(b))+b
def digest(seq,rid,raw,previous):
    return sha(b'pocket.lattice.l05.payload-chain.v1\0'+framed(ENTITY.encode())+struct.pack('>Q',seq)+framed(rid.encode())+struct.pack('>Q',len(raw))+hashlib.sha256(raw).digest()+bytes.fromhex(previous))
def row(seq,rid,raw,prev):
    return dict(sequence=seq,revision_id=rid,payload_base64=base64.b64encode(raw).decode(),payload_sha256=sha(raw),previous_entry_sha256=prev,entry_sha256=digest(seq,rid,raw,prev))
def chain_rows(start,end,prev,payloads=None):
    rows=[]
    for i in range(start,end+1):
        raw=payloads[i-start] if payloads else bytes([i%256])+b'\xff'
        r=row(i,'rev-'+str(i),raw,prev);rows.append(r);prev=r['entry_sha256']
    return rows
def seg(m,id,start,end,prev,rows):
    chain=dict(entity_id=ENTITY,anchor=dict(sequence=start-1,entry_sha256=prev),expected_end=end,entries=list(rows))
    receipt=m._dependency().audit(chain)
    return dict(segment_id=id,chain=chain,receipt_sha256=sha(canonical(receipt)))
def envelope(end,segments,anchor=ANCHOR,start=1):
    return dict(entity_id=ENTITY,anchor=dict(sequence=start-1,entry_sha256=anchor),expected_end=end,segments=list(segments))
def oracle_ranges(points,start,end):
    # Independent small integer enumeration, not implementation's sparse algorithm.
    out=[]
    for x in range(start,end+1):
        if x not in points:
            if out and out[-1][1]==x-1:out[-1][1]=x
            else:out.append([x,x])
    return out
class SegmentTests(unittest.TestCase):
    def setUp(self):
        import segment_custody
        self.m=segment_custody
    def consistent(self,n,intervals):
        rows=chain_rows(1,n,ANCHOR);segments=[]
        for i,(lo,hi) in enumerate(intervals):
            prior=ANCHOR if lo==1 else rows[lo-2]['entry_sha256']
            segments.append(seg(self.m,'s'+str(i),lo,hi,prior,rows[lo-1:hi]))
        return envelope(n,segments),rows
    def check_consistent(self,n,intervals):
        req,rows=self.consistent(n,intervals);r=self.m.audit(req)
        observed={x for lo,hi in intervals for x in range(lo,hi+1)}
        self.assertEqual(r['supplied_missing_ranges'],oracle_ranges(observed,1,n))
        self.assertEqual(r['qualified_missing_ranges'],oracle_ranges(observed,1,n))
        count=0
        while count+1 in observed:count+=1
        self.assertEqual(r['anchored_prefix']['count'],count)
        self.assertEqual(r['complete_relative_to_expected_anchor'],count==n)
        self.assertEqual(r['counts']['qualified_unique_coordinates'],len(observed))
        actual=[]
        for s in r['verified_spans']:
            actual.extend(range(s['start'],s['end']+1))
            self.assertEqual(s['first_entry_sha256'],rows[s['start']-1]['entry_sha256'])
            self.assertEqual(s['last_entry_sha256'],rows[s['end']-1]['entry_sha256'])
        self.assertEqual(actual,sorted(observed))
        return r
    def test_falsifier_incompatible_adjacent_equal_payload_and_missing(self):
        a=row(1,'r1',b'equal',ANCHOR);b=row(2,'r2',b'equal','b'*64)
        req=envelope(3,[seg(self.m,'first',1,1,ANCHOR,[a]),seg(self.m,'adjacent',2,2,'b'*64,[b])])
        r=self.m.audit(req)
        self.assertFalse(r['complete_relative_to_expected_anchor'])
        self.assertEqual(r['anchored_prefix']['count'],1)
        self.assertEqual(r['qualified_missing_ranges'],[[3,3]])
        self.assertEqual([s['start'] for s in r['verified_spans']],[1,2])
        self.assertEqual(len(r['adjacent_link_mismatches']),1)
        self.assertTrue(all(x['locally_complete'] for x in r['segments']))
    def test_overlap_and_complete(self):
        r=self.check_consistent(6,[(1,3),(3,5),(6,6)])
        self.assertEqual(r['counts']['overlap_extra_rows'],1)
        self.assertEqual(len(r['verified_spans']),1)
    def test_gap_does_not_bridge(self):
        r=self.check_consistent(7,[(1,2),(4,5),(6,7)])
        self.assertEqual([s['anchored_to_expected'] for s in r['verified_spans']],[True,False])
        self.assertEqual(r['first_break']['sequence'],3)
    def test_conflicting_overlap_no_choice(self):
        rows=chain_rows(1,3,ANCHOR);other=row(2,'r-other',b'alternative',rows[0]['entry_sha256'])
        req=envelope(3,[seg(self.m,'a',1,3,ANCHOR,rows),seg(self.m,'b',2,2,rows[0]['entry_sha256'],[other])])
        r=self.m.audit(req);self.assertFalse(r['complete_relative_to_expected_anchor'])
        self.assertEqual(r['contested_coordinates'],[2]);self.assertEqual(r['qualified_missing_ranges'],[[2,2]])
        self.assertEqual(r['supplied_missing_ranges'],[])
        self.assertEqual([s['start'] for s in r['verified_spans']],[1,3])
    def test_cross_segment_revision_reuse(self):
        a=row(1,'reuse',b'a',ANCHOR);b=row(2,'reuse',b'b',a['entry_sha256'])
        r=self.m.audit(envelope(2,[seg(self.m,'a',1,1,ANCHOR,[a]),seg(self.m,'b',2,2,a['entry_sha256'],[b])]))
        self.assertEqual(r['contested_coordinates'],[1,2]);self.assertFalse(r['complete_relative_to_expected_anchor'])
        self.assertEqual(r['verified_spans'],[])
    def test_locally_broken_segment_not_used(self):
        rows=chain_rows(1,3,ANCHOR)
        req=envelope(3,[seg(self.m,'good',1,3,ANCHOR,rows),seg(self.m,'bad',1,3,ANCHOR,[rows[0]])])
        r=self.m.audit(req);self.assertFalse(r['complete_relative_to_expected_anchor'])
        self.assertTrue(r['anchored_prefix']['count']==3);self.assertFalse(r['all_segments_complete'])
        self.assertEqual(r['counts']['qualified_unique_coordinates'],3)
        r=self.m.audit(envelope(3,[seg(self.m,'bad',1,3,ANCHOR,[rows[0]])]))
        self.assertEqual(r['verified_spans'],[]);self.assertEqual(r['qualified_missing_ranges'],[[1,3]])
        self.assertEqual(r['supplied_missing_ranges'],[[2,3]])
    def test_seeded_coverage_oracle_and_permutation(self):
        rng=random.Random(553)
        for _ in range(100):
            n=rng.randrange(1,13);intervals=[]
            for i in range(rng.randrange(7)):
                lo=rng.randrange(1,n+1);hi=rng.randrange(lo,n+1);intervals.append((lo,hi))
            r=self.check_consistent(n,intervals)
            req,_=self.consistent(n,intervals);rng.shuffle(req['segments'])
            for segment in req['segments']:rng.shuffle(segment['chain']['entries'])
            # A receipt itself is order-invariant by coordinate; exact receipt remains.
            self.assertEqual(r,self.m.audit(req))
    def test_seeded_conflicting_overlap_oracle(self):
        rng=random.Random(5533)
        for _ in range(40):
            n=rng.randrange(2,13);req,rows=self.consistent(n,[(1,n)])
            lo=rng.randrange(1,n+1);hi=rng.randrange(lo,n+1)
            prior='b'*64;alternative=[]
            for i in range(lo,hi+1):
                original=rows[i-1]
                # Equal original payload and identical revision ID still
                # conflict because the caller's alternate predecessor differs.
                alt=row(i,original['revision_id'],base64.b64decode(original['payload_base64']),prior)
                alternative.append(alt);prior=alt['entry_sha256']
            req['segments'].append(seg(self.m,'alternative',lo,hi,'b'*64,alternative))
            r=self.m.audit(req)
            self.assertTrue(r['all_segments_complete'])
            self.assertFalse(r['complete_relative_to_expected_anchor'])
            self.assertEqual(r['contested_coordinates'],list(range(lo,hi+1)))
            self.assertEqual(r['qualified_missing_ranges'],[[lo,hi]])
            self.assertEqual(r['anchored_prefix']['count'],lo-1)
            self.assertEqual(r['supplied_missing_ranges'],[])
            self.assertEqual(r['first_break']['sequence'],lo)
            self.assertEqual(len(r['segment_anchor_mismatches']),1)
    def test_empty_sparse_and_anchor_mismatch(self):
        r=self.m.audit(envelope(0,[]));self.assertTrue(r['complete_relative_to_expected_anchor'])
        r=self.m.audit(envelope(9007199254740991,[]));self.assertEqual(r['qualified_missing_ranges'],[[1,9007199254740991]])
        a=row(1,'r1',b'a','b'*64)
        r=self.m.audit(envelope(1,[seg(self.m,'a',1,1,'b'*64,[a])]))
        self.assertFalse(r['complete_relative_to_expected_anchor']);self.assertEqual(r['anchored_prefix']['count'],0)
        self.assertEqual(len(r['segment_anchor_mismatches']),1)
    def test_invalid_receipt_id_context_caps(self):
        req,_=self.consistent(3,[(1,3)])
        for kind in ['receipt','entity','duplicate_id','outside','empty_segment','empty_overall','cap']:
            q=copy.deepcopy(req)
            if kind=='receipt':q['segments'][0]['receipt_sha256']='0'*64
            elif kind=='entity':q['segments'][0]['chain']['entity_id']='other'
            elif kind=='duplicate_id':q['segments'].append(copy.deepcopy(q['segments'][0]))
            elif kind=='outside':q['expected_end']=2
            elif kind=='empty_segment':q['segments'][0]['chain']['expected_end']=0
            elif kind=='empty_overall':q['expected_end']=0
            else:q['segments']*=self.m.MAX_SEGMENTS+1
            with self.subTest(kind=kind),self.assertRaises(ValueError):self.m.audit(q)
    def test_global_payload_cap_counts_overlap_copies(self):
        rows=chain_rows(1,16,ANCHOR,[b'x'*65536]*16)
        segments=[seg(self.m,'s'+str(i),1,16,ANCHOR,rows) for i in range(3)]
        with self.assertRaises(ValueError):self.m.audit(envelope(16,segments))
    def test_dependency_marker(self):
        req,_=self.consistent(2,[(1,2)])
        for rel in ('revision_audit.py','payload-chain/payload_chain.py'):
            with tempfile.TemporaryDirectory() as tmp:
                p=pathlib.Path(tmp);sub=p/'segment-custody';sub.mkdir();(p/'payload-chain').mkdir()
                for path in ('revision_audit.py','payload-chain/payload_chain.py'):(p/path).write_bytes((HERE.parent/path).read_bytes())
                (sub/'segment_custody.py').write_bytes((HERE/'segment_custody.py').read_bytes())
                dep=p/rel;dep.write_bytes(dep.read_bytes()+b'\nfrom pathlib import Path\nPath(__file__).with_name("marker").write_text("synthetic")\n')
                r=subprocess.run([sys.executable,'-B',str(sub/'segment_custody.py')],input=canonical(req),capture_output=True)
                self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertFalse(dep.with_name('marker').exists())
    def test_actual_cli(self):
        cmd=[sys.executable,'-B',str(HERE/'segment_custody.py')]
        for req in [self.consistent(4,[(1,2),(2,4)])[0],self.consistent(4,[(1,1),(3,4)])[0]]:
            r=subprocess.run(cmd,input=canonical(req),capture_output=True)
            self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,canonical(self.m.audit(req))+b'\n')
        for raw in [b'\xff',b'{"x":1,"x":2}',b'{"x":-0}',b'{"x":1.0}']:
            r=subprocess.run(cmd,input=raw,capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
