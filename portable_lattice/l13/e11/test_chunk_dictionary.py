import copy
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from portable_lattice.l01.chunks.schema_chunks import produce
from portable_lattice.l13.e11 import chunk_dictionary as cd

ROOT=Path(__file__).resolve().parents[3]
def metadata(name,*,kind='mixed',desc='Synthetic field',required=False,**extra):
    return {'name':name,'type':kind,'description':desc,'required':required,**extra}
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()
def sample():
    b1=[{'temperature':None,'old':'private-looking-value','<tag>':0},{'temperature':0}]
    a1=[{'temperature':False,'new':''},{'temperature':None,'<tag>':True}]
    b2=[{}, {'temperature':1.0,'<tag>':None}]
    a2=[{'new':0},{},{'temperature':5,'new':None}]
    return {'expected_chunk_ids':['a','b'],'receipts':[produce('a',b1,a1),produce('b',b2,a2)],
            'before_fields':[metadata('temperature',kind='integer',required=True),metadata('<tag>',desc='<script> & "literal"'),metadata('never'),metadata('old')],
            'after_fields':[metadata('temperature',kind='number',unit=''),metadata('<tag>',desc='<script> & "literal"'),metadata('never'),metadata('new')]}
def projection(r,side):return {x['column']:x for x in r['projection'][side]}
def fields(r):return {x['field']:x for x in r['dictionary_delta']['fields']}

class E11Tests(unittest.TestCase):
    def test_count_projection_and_declaration_status(self):
        s=sample();before=copy.deepcopy(s);r=cd.report(s)
        self.assertEqual(s,before)
        b,a=projection(r,'before'),projection(r,'after')
        self.assertEqual(b['temperature'],{'column':'temperature','denominator':4,'absent':1,'null':1,'observed':2,'unobserved':2,'observation_state':'observed_in_supplied_rows'})
        self.assertEqual(a['temperature'],{'column':'temperature','denominator':5,'absent':2,'null':1,'observed':2,'unobserved':3,'observation_state':'observed_in_supplied_rows'})
        self.assertEqual(b['never']['absent'],4);self.assertEqual(a['never']['absent'],5)
        self.assertEqual(a['never']['observation_state'],'all_absent_in_supplied_rows')
        f=fields(r);self.assertEqual(f['old']['status'],'removed');self.assertEqual(f['new']['status'],'introduced')
        self.assertEqual(f['old']['observed_metrics']['absent']['after']['availability'],'field_unavailable')
        self.assertEqual(f['temperature']['declared_changed_fields'],['type','unit','required'])
        self.assertEqual(f['temperature']['observed_metrics']['absent']['direction'],'increased')
        self.assertEqual(r['dictionary_delta']['counts'],{'common':3,'introduced':1,'removed':1})
        self.assertNotIn('private-looking-value',json.dumps(r))

    def test_escaping_and_exact_receipts(self):
        s=sample();r=cd.report(s);d=r['dictionary_delta']
        self.assertIn('&lt;script&gt; &amp; &quot;literal&quot;',d['html'])
        self.assertNotIn('<script>',d['html']);self.assertIn('<script> & "literal"',d['text'])
        self.assertIn('<th scope="row">',d['html']);self.assertIn('<caption>',d['html'])
        self.assertEqual(d['html_sha256'],hashlib.sha256(d['html'].encode()).hexdigest())
        self.assertEqual(r['receipts']['dictionary_delta_output_sha256'],digest(d))
        self.assertEqual(r['receipts']['input_sha256'],digest(s))

    def test_zero_rows_vs_undeclared_field(self):
        s={'expected_chunk_ids':['x'],'receipts':[produce('x',[],[{'new':None}])],
           'before_fields':[metadata('old'),metadata('shared')],'after_fields':[metadata('new'),metadata('shared')]}
        r=cd.report(s);f=fields(r);b=projection(r,'before');a=projection(r,'after')
        self.assertEqual(b['old']['observation_state'],'no_rows')
        self.assertEqual(f['old']['observed_metrics']['absent']['before']['availability'],'no_rows')
        self.assertEqual(f['old']['observed_metrics']['absent']['after']['availability'],'field_unavailable')
        self.assertEqual(a['shared']['observation_state'],'all_absent_in_supplied_rows')
        self.assertEqual(a['new']['null'],1)
        self.assertIsNone(f['shared']['observed_required_before'])
        self.assertIs(f['new']['observed_required_after'],True)

    def test_zero_both_sides(self):
        s={'expected_chunk_ids':['x'],'receipts':[produce('x',[],[])],
           'before_fields':[metadata('x')],'after_fields':[metadata('x')]}
        r=cd.report(s);self.assertEqual(projection(r,'before')['x']['observation_state'],'no_rows')
        self.assertEqual(fields(r)['x']['observed_metrics']['null']['direction'],'unavailable')
        self.assertEqual(r['counts']['rows_before'],0)

    def test_side_specific_observed_declaration_gate(self):
        for side,name in [('before_fields','old'),('after_fields','new'),('before_fields','temperature')]:
            s=sample();s[side]=[x for x in s[side] if x['name']!=name]
            with self.subTest(side=side,name=name),patch.object(cd,'_delta') as delta:
                with self.assertRaises(ValueError):cd.report(s)
                delta.assert_not_called()

    def test_inventory_and_digest_gates(self):
        for how in ('missing','duplicate','unknown','tamper'):
            s=sample()
            if how=='missing':s['receipts'].pop()
            if how=='duplicate':s['expected_chunk_ids']=['a','a']
            if how=='unknown':s['expected_chunk_ids']=['a','c']
            if how=='tamper':s['receipts'][0]['rows_before']+=1
            with self.subTest(how=how),patch.object(cd,'_delta') as delta:
                with self.assertRaises(ValueError):cd.report(s)
                delta.assert_not_called()

    def test_receipt_conservation_gate_even_if_rehashed(self):
        s=sample();p=s['receipts'][0];p['fields'][0]['before']['absent']+=1
        p['receipt_sha256']=digest({k:v for k,v in p.items() if k!='receipt_sha256'})
        with patch.object(cd,'_delta') as d:
            with self.assertRaises(ValueError):cd.report(s)
            d.assert_not_called()

    def test_metadata_gate(self):
        for bad in ([],[metadata('x'),metadata('x')],[metadata('x',required=1)],[metadata('x',desc='\n')],[metadata('x',kind='')],[metadata('x',unit='\ud800')]):
            s=sample();s['before_fields']=bad
            with self.subTest(bad=repr(bad)),patch.object(cd,'_delta') as delta:
                with self.assertRaises(ValueError):cd.report(s)
                delta.assert_not_called()

    def test_merge_receipt_invariant_gate(self):
        s=sample();merged=cd._merge(s['expected_chunk_ids'],s['receipts'])
        merged['result']['fields'][0]['before']['null']+=1
        merged['result_sha256']=digest(merged['result'])
        with patch.object(cd,'_merge',return_value=merged),patch.object(cd,'_delta') as delta:
            with self.assertRaises(RuntimeError):cd.report(s)
            delta.assert_not_called()

    def test_delta_invariant_gate(self):
        s=sample()
        with patch.object(cd,'_delta',return_value={'fields':[]}):
            with self.assertRaises(RuntimeError):cd.report(s)

    def test_independent_small_chunk_counts(self):
        # 3 states (absent, null, observed) × two declared chunks × both sides.
        options=({}, {'x':None}, {'x':False})
        for b1,b2,a1,a2 in itertools.product(range(3),repeat=4):
            s={'expected_chunk_ids':['a','b'],'receipts':[produce('a',[options[b1]],[options[a1]]),produce('b',[options[b2]],[options[a2]])],
               'before_fields':[metadata('x')],'after_fields':[metadata('x')]}
            r=cd.report(s)
            for side,states in [('before',[b1,b2]),('after',[a1,a2])]:
                x=projection(r,side)['x']
                self.assertEqual((x['absent'],x['null'],x['observed']),(states.count(0),states.count(1),states.count(2)))

    def test_null_only_observed_field_requires_declaration(self):
        s={'expected_chunk_ids':['a'],'receipts':[produce('a',[{'null-only':None}],[])],
           'before_fields':[metadata('other')],'after_fields':[metadata('other')]}
        with patch.object(cd,'_delta') as delta:
            with self.assertRaises(ValueError):cd.report(s)
            delta.assert_not_called()

    def test_declared_never_seen_removed_is_not_available_after(self):
        s={'expected_chunk_ids':['a'],'receipts':[produce('a',[{}],[{}])],
           'before_fields':[metadata('shared'),metadata('never')],'after_fields':[metadata('shared')]}
        r=cd.report(s);f=fields(r)['never']
        self.assertEqual(f['status'],'removed')
        self.assertEqual(f['observed_metrics']['absent']['before']['fraction'],{'numerator':1,'denominator':1})
        self.assertEqual(f['observed_metrics']['absent']['after']['availability'],'field_unavailable')

    def test_chunk_and_aggregate_boundaries(self):
        ids=[f'c{i:02}' for i in range(32)]
        s={'expected_chunk_ids':ids,'receipts':[produce(k,[{}]*31,[{'x':False}]*31) for k in ids],
           'before_fields':[metadata('x')],'after_fields':[metadata('x')]}
        r=cd.report(s);self.assertEqual(r['counts']['chunks'],32)
        self.assertEqual(r['counts']['rows_before'],992)
        self.assertEqual(projection(r,'after')['x']['observed'],992)
        r0=produce(ids[0],[{}]*39,[{'x':False}]*39);s['receipts'][0]=r0
        r=cd.report(s);self.assertEqual(r['counts']['rows_after'],1000)
        s['receipts'][0]=produce(ids[0],[{}]*40,[{'x':False}]*40)
        with patch.object(cd,'_delta') as delta:
            with self.assertRaises(ValueError):cd.report(s)
            delta.assert_not_called()
        s['expected_chunk_ids'].append('extra')
        with self.assertRaises(ValueError):cd.report(s)

    def test_receipt_ids_not_disjointness_or_authenticity_proof(self):
        same=[{'x':0}]
        s={'expected_chunk_ids':['a','b'],'receipts':[produce('a',same,same),produce('b',same,same)],
           'before_fields':[metadata('x')],'after_fields':[metadata('x')]}
        r=cd.report(s)
        self.assertEqual(r['counts']['rows_before'],2)
        for key in ('disjointness_verified','source_completeness_verified','receipt_authenticity_verified'):
            self.assertIs(r[key],False)

    def test_chunk_inventory_permutation(self):
        s=sample();r=cd.report(s);s['expected_chunk_ids'].reverse();s['receipts'].reverse();q=cd.report(s)
        self.assertEqual(r['dictionary_delta'],q['dictionary_delta'])
        self.assertEqual(r['projection'],q['projection'])
        self.assertEqual(r['receipts']['merge_output_sha256'],q['receipts']['merge_output_sha256'])
        self.assertNotEqual(r['receipts']['input_sha256'],q['receipts']['input_sha256'])

    def test_cli_invalid_transport(self):
        def call(data):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l13.e11.chunk_dictionary'],cwd=ROOT,input=data,capture_output=True)
        p=call(json.dumps(sample()).encode())
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),cd.report(sample()))
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":1.0}',b'\xff',b' '*(cd.MAX_INPUT_BYTES+1)):
            p=call(raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'');self.assertIn(b'INVALID_INPUT',p.stderr)

if __name__=='__main__':unittest.main()
