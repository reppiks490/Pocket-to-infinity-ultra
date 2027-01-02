import copy
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from portable_lattice.l07.e09 import crosswalk_impact as ci

ROOT=Path(__file__).resolve().parents[3]
def stage(source,target,pairs,version='chosen',mode='one_to_one'):
    return {'source_vocab':source,'target_vocab':target,'selected_version':version,'cardinality':mode,
            'edges':[{'source':a,'target':b,'version':version} for a,b in pairs]}

def sample():
    source=[True,1,1.0,'1','alias']
    middle=['a','b','c','d']
    target=[True,1,1.0,'1']
    return {'a_to_b':stage(source,middle,zip(source,middle+['d']),mode='many_to_one'),
            'b_to_c':stage(middle,target,zip(middle,target)),
            'children':[{'source':x,'payload':'private-looking-value'} for x in source],
            'source_field':'source','target_field':'code',
            'parents_before':[{'code':True},{'code':1},{'code':1},{'code':1.0}],
            'parents_after':[{'code':1},{'code':1.0},{'code':1.0},{'code':'1'}]}
def dig(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

class ImpactTests(unittest.TestCase):
    def test_typed_paths_and_transitions(self):
        inp=sample();before=copy.deepcopy(inp)
        r=ci.report(inp)
        self.assertEqual(inp,before)
        self.assertEqual(r['counts']['children'],5)
        self.assertEqual(r['counts']['changed'],5)
        self.assertEqual(r['matrix']['valid']['orphan'],1)
        self.assertEqual(r['matrix']['ambiguous']['valid'],1)
        self.assertEqual(r['matrix']['valid']['ambiguous'],1)
        self.assertEqual(r['matrix']['orphan']['valid'],2)
        self.assertEqual([w['source_type'] for w in r['child_witnesses']],['boolean','integer','real','string','string'])
        self.assertEqual([w['target_type'] for w in r['child_witnesses']],['boolean','integer','real','string','string'])
        wrappers=lambda s,m,t,ty: {'source':{'type':ty,'value':s},'middle':{'type':'string','value':m},'target':{'type':ty,'value':t}}
        expected=[dig(wrappers(s,m,t,ty)) for s,m,t,ty in zip([True,1,1.0,'1','alias'],['a','b','c','d','d'],[True,1,1.0,'1','1'],['boolean','integer','real','string','string'])]
        self.assertEqual([w['path_sha256'] for w in r['child_witnesses']],expected)
        self.assertEqual(r['receipts']['projected_children_sha256'],dig([{**row,'code':v} for row,v in zip(inp['children'],[True,1,1.0,'1','1'])]))
        self.assertNotIn('private-looking-value',json.dumps(r))

    def test_selected_version_only(self):
        inp=sample();inp['a_to_b']['edges'].append({'source':True,'target':'d','version':'old'})
        r=ci.report(inp)
        self.assertEqual(r['matrix'],ci.report(sample())['matrix'])
        self.assertEqual(r['selected_path_hashes'],ci.report(sample())['selected_path_hashes'])

    def test_empty_children_and_parent_snapshots(self):
        inp=sample();inp['children']=[];inp['parents_before']=[];inp['parents_after']=[]
        r=ci.report(inp)
        self.assertEqual(r['counts'],{'children':0,'changed':0,'unchanged':0})
        self.assertEqual(r['child_witnesses'],[])
        self.assertEqual(sum(sum(v.values()) for v in r['matrix'].values()),0)

    def test_missing_null_unmapped_and_collision_no_impact(self):
        for row in ({},{'source':None},{'source':'unknown'},{'source':True,'code':None}):
            with self.subTest(row=row):
                s=sample();s['children']=[row]
                with patch.object(ci,'_impact') as impact:
                    with self.assertRaises(ValueError):ci.report(s)
                    impact.assert_not_called()

    def test_invalid_selected_stage_no_impact(self):
        for change in ('missing_version','missing_edge','duplicate_edge','mismatch'):
            s=sample()
            if change=='missing_version':s['a_to_b']['selected_version']='missing'
            if change=='missing_edge':s['a_to_b']['edges'].pop()
            if change=='duplicate_edge':s['a_to_b']['edges'].append(s['a_to_b']['edges'][0])
            if change=='mismatch':s['b_to_c']['source_vocab'][0]='unmatched'
            with self.subTest(change=change),patch.object(ci,'_impact') as impact:
                with self.assertRaises(ValueError):ci.report(s)
                impact.assert_not_called()

    def test_all_real_zero_and_integer_boundary_refused_before_impact(self):
        for bad in (0.0,-0.0,2**53,-2**53):
            for at in ('source_vocab','edge','child_source','child_payload','parent_key','parent_payload'):
                s=sample()
                if at=='source_vocab':s['a_to_b']['source_vocab'][0]=bad
                if at=='edge':s['a_to_b']['edges'][0]['target']=bad
                if at=='child_source':s['children'][0]['source']=bad
                if at=='child_payload':s['children'][0]['payload']=bad
                if at=='parent_key':s['parents_before'][0]['code']=bad
                if at=='parent_payload':s['parents_after'][0]['payload']=bad
                with self.subTest(bad=repr(bad),at=at),patch.object(ci,'_impact') as impact:
                    with self.assertRaises(ValueError):ci.report(s)
                    impact.assert_not_called()

    def test_integer_zero_and_exact_integer_bound(self):
        s={'a_to_b':stage([0,2**53-1,-(2**53-1)],['x','y','z'],[(0,'x'),(2**53-1,'y'),(-(2**53-1),'z')]),
           'b_to_c':stage(['x','y','z'],[0,2**53-1,-(2**53-1)],[('x',0),('y',2**53-1),('z',-(2**53-1))]),
           'children':[{'source':v} for v in [0,2**53-1,-(2**53-1)]],
           'source_field':'source','target_field':'code','parents_before':[{'code':0}],'parents_after':[{'code':2**53-1}]}
        r=ci.report(s)
        self.assertEqual(r['counts']['changed'],2)
        self.assertEqual(r['matrix']['orphan']['orphan'],1)

    def test_parent_unknown_missing_null_no_impact(self):
        for p in ({},{'code':None},{'code':'unknown'}):
            s=sample();s['parents_before']=[p]
            with self.subTest(p=p), patch.object(ci,'_impact') as impact:
                with self.assertRaises(ValueError):ci.report(s)
                impact.assert_not_called()

    def test_row_limits_and_flatness(self):
        for mutate in (lambda s:s['children'][0].update({'payload':{}}),
                       lambda s:s['children'][0].update({f'p{i}':i for i in range(63)}),
                       lambda s:s.update(children=[{'source':True}]*1001),
                       lambda s:s.update(parents_before=[{'code':True}]*1001)):
            s=sample();mutate(s)
            with patch.object(ci,'_impact') as impact:
                with self.assertRaises(ValueError):ci.report(s)
                impact.assert_not_called()

    def test_invalid_field_names(self):
        for name in ('',' ','source','x'*257,'\ud800'):
            s=sample();s['target_field']=name
            with patch.object(ci,'_impact') as impact:
                with self.assertRaises(ValueError):ci.report(s)
                impact.assert_not_called()

    def test_integrity_gate_composition_receipt(self):
        s=sample();original=ci._compose(s['a_to_b'],s['b_to_c'])
        original['witnesses'][0]['target']['value']='false-path'
        with patch.object(ci,'_compose',return_value=original),patch.object(ci,'_impact') as impact:
            with self.assertRaises(RuntimeError):ci.report(s)
            impact.assert_not_called()

    def test_integrity_gate_impact_receipt(self):
        s=sample()
        with patch.object(ci,'_impact',return_value={'matrix':{}}):
            with self.assertRaises(RuntimeError):ci.report(s)

    def test_independent_small_enumeration(self):
        s={'a_to_b':stage([True,1],['a','b'],[(True,'a'),(1,'b')]),'b_to_c':stage(['a','b'],[True,1],[('a',True),('b',1)]),
           'children':[{'source':True},{'source':1}],'source_field':'source','target_field':'code'}
        states=('orphan','valid','ambiguous')
        for b0,b1,a0,a1 in itertools.product(range(3),repeat=4):
            s['parents_before']=[{'code':True}]*b0+[{'code':1}]*b1
            s['parents_after']=[{'code':True}]*a0+[{'code':1}]*a1
            result=ci.report(s);matrix={x:{y:0 for y in ci.STATES} for x in ci.STATES}
            for b,a in ((b0,a0),(b1,a1)):matrix[states[b]][states[a]]+=1
            self.assertEqual(result['matrix'],matrix)

    def test_canonical_input_budget_no_impact(self):
        s=sample();s['children']=[{'source':True,'payload':'x'*1200} for _ in range(1000)]
        with patch.object(ci,'_impact') as impact:
            with self.assertRaises(ValueError):ci.report(s)
            impact.assert_not_called()

    def test_source_mutation_gate(self):
        s=sample();actual=ci._compose(s['a_to_b'],s['b_to_c'])
        def mutate(a,b):
            a['edges'].append({'source':'historical','target':'unlisted','version':'old'})
            return actual
        with patch.object(ci,'_compose',side_effect=mutate),patch.object(ci,'_impact') as impact:
            with self.assertRaises(RuntimeError):ci.report(s)
            impact.assert_not_called()

    def test_cli_and_no_partial_stdout(self):
        def invoke(data):
            return subprocess.run([sys.executable,'-B','-m','portable_lattice.l07.e09.crosswalk_impact'],cwd=ROOT,input=data,capture_output=True)
        p=invoke(json.dumps(sample()).encode());self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),ci.report(sample()))
        bad=(b'{"a_to_b":1,"a_to_b":2}',b'{"x":NaN}',b'{"x":1e999}',b' '* (ci.MAX_INPUT_BYTES+1),b'\xff')
        for inp in bad:
            p=invoke(inp);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'');self.assertIn(b'INVALID_INPUT',p.stderr)

if __name__=='__main__':unittest.main()
