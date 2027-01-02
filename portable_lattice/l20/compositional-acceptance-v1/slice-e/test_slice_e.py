"""Synthetic fixed joined E CLI and independent handoff controls."""
import copy,hashlib,json,subprocess,sys,random,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).parent
CLI=HERE/'slice_e.py'
L10=ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py'
L12=ROOT/'portable_lattice/l12/roster-retention-bounds/retention_bounds.py'
L11=ROOT/'portable_lattice/l11/dependency-locked-split/dependency_locked.py'
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def h(v):return hashlib.sha256(canon(v)).hexdigest()
def call(p,q):
    return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if not isinstance(q,bytes) else q,capture_output=True,cwd=ROOT,timeout=60)
def report(p,q):
    r=call(p,q)
    if r.returncode:raise AssertionError(r.stdout+r.stderr)
    return json.loads(r.stdout)
def rec(i,e,s,inv=True):return dict(id=i,eligibility=e,invited=inv,response_status=s)
def sample():
    roster=['a','b','c','d'];waves=['w1','w2']
    joint=dict(coupled_request=dict(roster_ids=roster,waves=[dict(wave_id='w1',records=[rec('a','eligible','complete'),rec('b','unknown','partial'),rec('c','ineligible','none',False)]),dict(wave_id='w2',records=[rec('a','eligible','none'),rec('b','unknown','complete'),rec('c','eligible','partial')])],shared_unknown_ids=['b']),metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='change',op='>=',value='-1/2')])
    retention=dict(baseline_roster=roster,later_waves=waves,selected_waves=waves,records=[dict(id='a',wave='w1',eligible=True,observed=True),dict(id='c',wave='w1',eligible=False,observed=False),dict(id='a',wave='w2',eligible=True,observed=False),dict(id='c',wave='w2',eligible=True,observed=True)])
    partition=dict(records=[dict(record_id=i,group_id=g) for i,g in zip(roster,['g1','g2','g3','g4'])],salt='synthetic-fixture',partitions=[dict(partition='first',weight=1),dict(partition='second',weight=1)],edges_before=[],edges_after=[dict(left='g1',right='g2'),dict(left='g2',right='g3')])
    return dict(threshold=joint,retention=retention,partition=partition)
def bind(q):
    q=copy.deepcopy(q);q['upstream_receipts']=dict(threshold_sha256=h(report(L10,q['threshold'])),retention_sha256=h(report(L12,q['retention'])))
    return q
class SliceE(unittest.TestCase):
    def ok(self,q):
        p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);return json.loads(p.stdout)
    def bad(self,q):
        p=call(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_joined_actual_three_families(self):
        q=bind(sample());r=self.ok(q)
        self.assertEqual(r['status'],'conditional_preview_available')
        self.assertEqual(r['coverage']['executed_families'],['L10','L12','L11'])
        self.assertEqual(r['partition_preview'],report(L11,q['partition']))
        self.assertEqual(r['receipts']['threshold_sha256'],q['upstream_receipts']['threshold_sha256'])
        self.assertEqual(r['known_unknown_counts'][0],dict(wave='w1',known_eligible_observed=1,known_eligible_missing=0,known_ineligible=1,explicit_survey_unknown=1,survey_unreported=1))
        self.assertEqual(r['threshold']['satisfying_assignment_count'],2)
        self.assertFalse(r['actual_partition_change_performed'])
    def test_roster_and_wave_literal_mismatch(self):
        q=bind(sample());q['retention']['baseline_roster'].append('e');q['upstream_receipts']['retention_sha256']=h(report(L12,q['retention']));self.bad(q)
        q=bind(sample());q['retention']['selected_waves']=['w2'];q['upstream_receipts']['retention_sha256']=h(report(L12,q['retention']));self.bad(q)
    def test_contradictory_known_status(self):
        q=sample();q['retention']['records'][0]['observed']=False;self.bad(bind(q))
    def test_explicit_survey_unknown_not_known_retention(self):
        q=sample();q['retention']['records'].append(dict(id='b',wave='w1',eligible=True,observed=True));self.bad(bind(q))
    def test_survey_unreported_not_invented(self):
        q=sample();q['retention']['records'].append(dict(id='d',wave='w1',eligible=False,observed=False));self.bad(bind(q))
    def test_wrong_denominator_metric_refused(self):
        q=sample();q['threshold']['metric']='invited_eligible_nonexcluded_recorded_response';self.bad(bind(q))
    def test_stale_receipt(self):
        for k in ('threshold_sha256','retention_sha256'):
            q=bind(sample());q['upstream_receipts'][k]='0'*64;self.bad(q)
    def test_infeasible_withholds_consumer(self):
        q=sample();q['threshold']['constraints']=[dict(target='change',op='>',value='1')]
        r=self.ok(bind(q));self.assertEqual(r['status'],'threshold_infeasible');self.assertIsNone(r['partition_preview']);self.assertEqual(r['coverage']['executed_families'],['L10','L12'])
    def test_undefined_only_withholds_consumer(self):
        q=sample()
        for wave in q['threshold']['coupled_request']['waves']:wave['records']=[]
        q['threshold']['coupled_request']['shared_unknown_ids']=[];q['retention']['records']=[]
        r=self.ok(bind(q));self.assertEqual(r['status'],'threshold_undefined_only');self.assertIsNone(r['partition_preview']);self.assertEqual(r['threshold']['undefined_assignment_count'],1)
    def test_partition_literal_roster_mismatch(self):
        q=sample();q['partition']['records'][0]['record_id']='e';self.bad(bind(q))
    def test_duplicate_record_and_bad_transport(self):
        q=sample();q['partition']['records'].append(q['partition']['records'][0]);self.bad(bind(q))
        for wire in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}',b' '*(1024*1024+1)):self.bad(wire)
    def test_mixed_undefined_is_conditional(self):
        q=sample()
        for w in q['threshold']['coupled_request']['waves']:w['records']=[rec('b','unknown','complete')]
        # keep declared roster but restrict to 3 IDs to fit explicit completion cap
        q['threshold']['coupled_request']['roster_ids']=['a','b','c'];q['retention']['baseline_roster']=['a','b','c'];q['retention']['records']=[]
        q['partition']['records']=q['partition']['records'][:3]
        r=self.ok(bind(q));self.assertEqual(r['status'],'conditional_preview_available');self.assertEqual(r['threshold']['undefined_assignment_count'],1)
    def test_undefined_cells_bound(self):
        q=sample();q['threshold']['coupled_request']['roster_ids']=q['threshold']['coupled_request']['roster_ids']+['e','f','g'];q['retention']['baseline_roster']=q['retention']['baseline_roster']+['e','f','g']
        q['partition']['records'] += [dict(record_id=x,group_id=x) for x in ['e','f','g']]
        self.bad(bind(q))
    def test_seeded_compatible(self):
        rng=random.Random(20)
        for _ in range(20):
            q=sample();q['threshold']['constraints']=[dict(target='change',op='>=',value=rng.choice(['-1','-1/2','0','1/2','1']))]
            q['partition']['salt']=str(rng.randrange(1000))
            r=self.ok(bind(q));joint=report(L10,q['threshold']);self.assertEqual(r['threshold']['classification'],joint['classification'])
            if joint['classification']=='feasible':self.assertEqual(r['partition_preview'],report(L11,q['partition']))
            else:self.assertIsNone(r['partition_preview'])
    def test_infeasible_gate_does_not_activate_l11_audit(self):
        q=sample();q['threshold']['constraints']=[dict(target='change',op='>',value='1')]
        q['partition']['edges_after']=[dict(left='g1',right='not-a-declared-group')]
        r=self.ok(bind(q));self.assertEqual(r['status'],'threshold_infeasible');self.assertIsNone(r['partition_preview']);self.assertIsNone(r['receipts']['partition_sha256'])
        q['threshold']['constraints']=[dict(target='change',op='>=',value='-1')]
        self.bad(bind(q))
    def test_exact_transport_limit(self):
        raw=canon(bind(sample()));padded=raw+b' '*(1048576-len(raw))
        self.ok(padded);self.bad(padded+b' ')
if __name__=='__main__':unittest.main()
