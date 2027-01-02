import copy,unittest
from unittest.mock import patch
from test_review_workflow import fixture
import review_variants as v
import review_workflow as w
import route_policy_proof as p
import intent_retrieval as intent

def inputs():
    f=fixture();f.pop('query');f['queries']=['summarize table','fixture.table_summary'];return f
class Variants(unittest.TestCase):
    def test_exact_positive(self):
        f=inputs();r=v.capture(**f)
        self.assertEqual(r['result']['status'],'PLAN_ONLY')
        self.assertEqual(r['result']['plan'],p.build_plan(f['context'],f['request'],f['raw'],f['schema']))
        self.assertEqual(r['result']['consistent_descriptor_id'],1)
        self.assertFalse(r['execution_authorized']);self.assertFalse(r['invocation_authorized'])
        self.assertEqual(v.verify(r,**f)['status'],'REPLAY_MATCHED')
        self.assertIn('Plan: recomputed plan-only shape',v.summary(r,**f))
    def test_consensus_refusal_does_not_call_policy(self):
        for alternative,reason in [('other','VARIANT_DISAGREEMENT'),('unknown task','VARIANT_ABSTENTION')]:
            f=inputs();f['queries'][1]=alternative
            with patch.object(p,'build_plan',side_effect=AssertionError('must not plan')) as mocked:
                r=v.capture(**f)['result'];mocked.assert_not_called()
            self.assertEqual(r['reason'],reason);self.assertIsNone(r['plan']);self.assertIsNone(r['consistent_descriptor_id'])
    def test_stale_pins_and_denied_context_do_not_promote(self):
        for mode in ('stale','permission','coverage','wire'):
            f=inputs()
            if mode=='stale':f['expected_pins']['descriptor_sha256']='e'*64
            if mode=='permission':f['context']['permission']='unknown'
            if mode=='coverage':f['expected_pins']['coverage_sha256']='d'*64
            if mode=='wire':f['raw']='{"count":true}'
            r=v.capture(**f);self.assertEqual(r['result']['status'],'REVIEW')
            self.assertIsNone(r['result']['plan']);self.assertIsNone(r['result']['consistent_descriptor_id'])
            self.assertEqual(v.verify(r,**f)['status'],'REPLAY_MATCHED')
            self.assertIn('Plan: none',v.summary(r,**f))
    def test_query_order_and_context_mutations_refuse(self):
        f=inputs();r=v.capture(**f)
        for key,val in [('queries',list(reversed(f['queries']))),('raw',f['raw'].encode()),('raw','{"count":2}')]:
            c=copy.deepcopy(f);c[key]=val
            self.assertEqual(v.verify(r,**c)['status'],'REFUSED')
            self.assertIn('Plan: none',v.summary(r,**c))
    def test_receipt_forgery_hides_plan(self):
        f=inputs();r=v.capture(**f)
        bads=[dict(r,result_sha256='f'*64),dict(r,execution_authorized=True),dict(r,result=dict(r['result'],consistent_descriptor_id=2))]
        for bad in bads:
            self.assertEqual(v.verify(bad,**f)['status'],'REFUSED')
            self.assertIn('Candidate ID (advisory): none',v.summary(bad,**f))
    def test_validate_before_work_and_full_context_rebind(self):
        f=inputs()
        for queries in (['summarize table'],['x','x'],['ok',None],['a']*33):
            c=dict(f,queries=queries)
            with patch.object(w,'review',side_effect=AssertionError('should not review')) as review:
                with self.assertRaises(ValueError):v.capture(**c)
                review.assert_not_called()
        original=w.review
        def mutate(**kwargs):
            result=original(**kwargs);kwargs['request']['nonce']='d'*32;return result
        with patch.object(w,'review',side_effect=mutate):
            with self.assertRaises(ValueError):v.capture(**f)
    def test_hidden_coverage_conflict_still_refuses(self):
        import coverage_matrix as coverage
        f=inputs();f['coverage_rows'].append({'id':3,'kind':'local','name':'fixture.table_summary','state':'bound_declaration','receipt_group':None})
        h=coverage.report(f['coverage_rows'],f['source_commit'])['source_bound_sha256'];f['expected_pins']['coverage_sha256']=h
        f['context']['snapshot_sha256']=f['request']['snapshot_sha256']=h
        with patch.object(p,'build_plan',side_effect=AssertionError('must not plan')):
            r=v.capture(**f)['result']
        self.assertEqual(r['reason'],'COVERAGE_REVIEW_REQUIRED');self.assertIsNone(r['plan'])
    def test_exact_plan_consensus_matches_individual_reviews(self):
        f=inputs();f['queries'].append('synthetic table summary')
        r=v.capture(**f)['result']
        expected=[w.review(query=q,**{k:x for k,x in f.items() if k!='queries'}) for q in f['queries']]
        self.assertTrue(all(x['status']=='PLAN_ONLY' and x['plan']==r['plan'] and x['selected_id']==r['consistent_descriptor_id'] for x in expected))
