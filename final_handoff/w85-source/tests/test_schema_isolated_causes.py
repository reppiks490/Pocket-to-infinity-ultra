import unittest
import schema_compatibility as c
from test_schema_compatibility import f,contract
class IsolatedCauses(unittest.TestCase):
    def test_multiple_destination_failures_do_not_mask_specific_cause(self):
        a={'count':f('number',True,True),'old':f('string',False),'optional':f('boolean',False)}
        b={'count':f('integer',True,False),'optional':f('boolean',True),'new':f('string',True)}
        r=c.compare(contract(a),contract(b),'a'*40,'b'*40)['request']
        expected={'NULLABILITY_NARROWED':'NULL_NOT_ALLOWED','TYPE_NARROWED_OR_CHANGED':'TYPE_MISMATCH','FIELD_REMOVED':'UNKNOWN_FIELD','FIELD_BECAME_REQUIRED':'MISSING_FIELD','REQUIRED_FIELD_ADDED':'MISSING_FIELD'}
        self.assertEqual(len(r['issues']),5)
        for i in r['issues']:
            self.assertEqual(i['isolation_status'],'CAUSE_ISOLATED')
            self.assertEqual(i['isolated_destination_reason'],expected[i['kind']])
            self.assertEqual(len(i['isolated_schema_sha256']),64)
        self.assertTrue(any(i['destination_reason']!=i['isolated_destination_reason'] for i in r['issues']))
        self.assertEqual(r['isolated_cause_count'],5)
    def test_empty_and_max_fields_cannot_fake_isolation(self):
        a={'only':f()};b={'new':f(required=False)}
        r=c.compare(contract(a),contract(b),'a'*40,'b'*40)['request']
        self.assertEqual(r['issues'][0]['isolation_status'],'ISOLATION_UNAVAILABLE_SCHEMA_LIMIT')
        self.assertIsNone(r['issues'][0]['isolated_destination_reason'])
        a={f'k{i}':f(required=False) for i in range(128)};b=dict(a);b.pop('k0');b['new']=f()
        r=c.compare(contract(a),contract(b),'a'*40,'b'*40)['request']
        added=next(i for i in r['issues'] if i['kind']=='REQUIRED_FIELD_ADDED')
        self.assertEqual(added['isolation_status'],'ISOLATION_UNAVAILABLE_SCHEMA_LIMIT')
        self.assertEqual(r['unisolated_cause_count'],1)
    def test_result_direction_and_ordinary_witness_unchanged(self):
        old=contract(res={'n':f('integer')});new=contract(res={'n':f('number')})
        r=c.compare(old,new,'a'*40,'b'*40)['result']
        i=r['issues'][0]
        self.assertEqual(i['isolated_destination_reason'],'TYPE_MISMATCH')
        self.assertEqual(r['isolated_cause_count'],1)
        self.assertEqual(r['direction'],'new_result_to_old_consumer')
