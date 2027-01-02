"""Actual contract-evolution CLI and independent per-row transition oracle."""
import base64,copy,hashlib,json,random,subprocess,sys,tempfile,unittest,shutil
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[3];CLI=Path(__file__).with_name('contract_evolution.py')
A=ROOT/'portable_lattice/l13/contract-check/contract_check.py'
Q=ROOT/'portable_lattice/l16/quarantine.py'
def c(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
def h(v):return hashlib.sha256(c(v)).hexdigest()
def wire(rows):return b''.join(c(r)+b'\n' for r in rows)
def call(p,raw):
    return subprocess.run([sys.executable,'-I','-B',str(p)],input=raw if isinstance(raw,bytes) else c(raw),cwd=ROOT,capture_output=True,timeout=60)
def report(p,q):
    x=call(p,q)
    if x.returncode:raise AssertionError(x.stdout+x.stderr)
    return json.loads(x.stdout)
def f(name,types=('integer',),required=True,nullable=False):return dict(name=name,types=list(types),required=required,nullable=nullable)
def contract(fields,unknown='reject'):return dict(fields=fields,unknown_fields=unknown)
def bind(raw,old,new):
    q=report(Q,raw)
    common=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=hashlib.sha256(raw).hexdigest(),accepted_sha256=h(q['accepted']))
    return dict(common,old_contract=old,new_contract=new,receipt_sha256=dict(old=h(report(A,dict(common,contract=old))),new=h(report(A,dict(common,contract=new)))))
def kind(v):return {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def issues(r,c):
    declared={d['name']:d for d in c['fields']};bad=set()
    for n,d in declared.items():
        if n not in r:
            if d['required']:bad.add((n,'missing_required'))
        elif r[n] is None:
            if not d['nullable']:bad.add((n,'null_disallowed'))
        elif kind(r[n]) not in d['types']:bad.add((n,'type_disallowed'))
    if c['unknown_fields']=='reject':bad.update((n,'unknown_field') for n in r if n not in declared)
    return bad
def oracle(rows,old,new):
    transitions=Counter();events=Counter();changed=0
    for r in rows:
        o,n=issues(r,old),issues(r,new)
        transitions['both_conform' if not o and not n else 'gained_conformity' if o and not n else 'lost_conformity' if not o and n else 'both_invalid']+=1
        changed+=o!=n
        for k in o|n:
            if k in o:events[k+('old',)]+=1
            if k in n:events[k+('new',)]+=1
            events[k+(('persisted' if k in o and k in n else 'resolved' if k in o else 'introduced'),)]+=1
    return transitions,events,changed
class Evolution(unittest.TestCase):
    def ok(self,q):
        x=call(CLI,q);self.assertEqual((x.returncode,x.stderr),(0,b''),x.stderr);return json.loads(x.stdout)
    def bad(self,q):
        x=call(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout);self.assertEqual(json.loads(x.stderr)['error']['code'],'INVALID_INPUT')
    def check(self,rows,old,new):
        r=self.ok(bind(wire(rows),old,new));trans,events,changed=oracle(rows,old,new)
        self.assertEqual(r['row_transitions'],{k:trans[k] for k in ('both_conform','gained_conformity','lost_conformity','both_invalid')})
        self.assertEqual(r['changed_violation_rows'],changed)
        actual=Counter()
        for x in r['rule_contributions']:
            for y in x['reasons']:
                for k in ('old','new','persisted','resolved','introduced'):
                    if y[k]:actual[x['field'],y['reason'],k]=y[k]
        self.assertEqual(actual,events)
        self.assertTrue(r['same_accepted_data_verified']);self.assertNotIn('record',r)
        return r
    def test_equal_valid_margins_opposite_rows(self):
        r=self.check([{'x':1},{'x':True}],contract([f('x')]),contract([f('x',('boolean',))]))
        self.assertEqual((r['row_transitions']['gained_conformity'],r['row_transitions']['lost_conformity']),(1,1))
    def test_both_invalid_changed_reason(self):
        old=contract([f('x'),f('y',required=False)])
        new=contract([f('x',nullable=True),f('y')])
        r=self.check([{'x':None}],old,new);self.assertEqual(r['row_transitions']['both_invalid'],1);self.assertEqual(r['changed_violation_rows'],1)
    def test_declaration_and_unknown_changes(self):
        old=contract([f('x'),f('gone',required=False)],'allow')
        new=contract([f('x',('boolean','integer')),f('new',required=False)],'reject')
        r=self.check([{'x':True,'extra':None},{'x':0}],old,new)
        changes={x['field']:x['rule_change'] for x in r['rule_contributions']}
        self.assertEqual(changes,{'extra':'unknown_policy_changed','gone':'declaration_removed','new':'declaration_added','x':'declaration_changed'})
    def test_order_of_types_not_semantic_change(self):
        old=contract([f('x',('integer','boolean'))]);new=contract([f('x',('boolean','integer'))])
        r=self.check([{'x':True}],old,new);self.assertEqual(r['rule_contributions'][0]['rule_change'],'unchanged')
    def test_absent_null_real_bool_and_unicode(self):
        self.check([{}, {'é':None},{'é':1.0},{'é':True},{'é':1,'e\u0301':0}],contract([f('é')]),contract([f('é',('real',),False,True)],'allow'))
    def test_quarantine_bound_same_physical_ordinals(self):
        raw=b'{"x":1}\r\ninvalid\n{"x":true}\n\xff\n{"x":2}'
        r=self.ok(bind(raw,contract([f('x')]),contract([f('x',('boolean',))])))
        self.assertEqual(r['counts'],dict(lines=5,accepted_rows=3,rejected_lines=2))
        self.assertEqual([x['line'] for x in r['transition_witnesses']],[1,3,5]);self.assertEqual([x['line'] for x in r['quarantine_witnesses']],[2,4])
        self.assertFalse(r['old_source_conforms']);self.assertFalse(r['new_source_conforms'])
    def test_no_accepted_and_all_rejected(self):
        for raw in (b'',b'error\n'):
            r=self.ok(bind(raw,contract([f('x')]),contract([f('x',('boolean',))])))
            self.assertEqual(sum(r['row_transitions'].values()),0);self.assertIsNone(r['old_accepted_conform']);self.assertIsNone(r['new_accepted_conform'])
    def test_same_data_and_receipt_tamper(self):
        base=bind(wire([{'x':1}]),contract([f('x')]),contract([f('x',('boolean',))]))
        for k in ('source_sha256','accepted_sha256'):
            q=copy.deepcopy(base);q[k]='0'*64;self.bad(q)
        for k in ('old','new'):
            q=copy.deepcopy(base);q['receipt_sha256'][k]='0'*64;self.bad(q)
    def test_stale_contract_digest(self):
        q=bind(wire([{'x':1}]),contract([f('x')]),contract([f('x',('boolean',))]))
        q['new_contract']['fields'][0]['types']=['integer'];self.bad(q)
    def test_witness_cap_and_full_counts(self):
        r=self.check([{'x':1}]*100,contract([f('x')]),contract([f('x',('boolean',))]))
        self.assertEqual((len(r['transition_witnesses']),r['transition_witnesses_omitted']),(64,36));self.assertEqual(r['row_transitions']['lost_conformity'],100)
    def test_quarantine_cap(self):
        r=self.ok(bind(b'bad\n'*80+b'{"x":1}',contract([f('x')]),contract([f('x')])))
        self.assertEqual((len(r['quarantine_witnesses']),r['quarantine_witnesses_omitted']),(64,16))
    def test_row_and_wire_caps(self):
        old=contract([f('x')]);new=contract([f('x',('boolean',))])
        self.check([{'x':1}]*1000,old,new)
        base=bind(b'',old,new);raw=c(base)
        self.ok(raw+b' '*(4*1024*1024-len(raw)));self.bad(raw+b' '*(4*1024*1024+1-len(raw)))
    def test_malformed_transport_and_contract(self):
        q=bind(b'',contract([f('x')]),contract([f('x')]));q['new_contract']['fields'][0]['required']=1;self.bad(q)
        for raw in (b'[]',b'\xff',b'{"a":1,"a":2}',b'{"a":NaN}'):self.bad(raw)
    def test_seeded_oracle(self):
        rng=random.Random(20261231);vals=[None,False,1,1.0,-0.0,'1']
        for _ in range(30):
            rows=[{k:rng.choice(vals) for k in ('x','y','z') if rng.randrange(2)} for j in range(rng.randrange(8))]
            old=contract([f('x',('integer',),True,False),f('y',('boolean','real'),False,True)],rng.choice(['allow','reject']))
            new=contract([f('x',('string',),False,True),f('z',('integer','real'),True,False)],rng.choice(['allow','reject']))
            self.check(rows,old,new)
    def test_dependency_tamper_preflight(self):
        q=bind(wire([{'x':1}]),contract([f('x')]),contract([f('x')]))
        with tempfile.TemporaryDirectory(prefix='l13-evolution-tamper-') as d:
            t=Path(d)
            for n in ('portable_lattice/l01/schema_drift.py','portable_lattice/l06/missingness.py','portable_lattice/l16/quarantine.py','portable_lattice/l13/contract-check/contract_check.py','portable_lattice/l13/contract-evolution/contract_evolution.py'):
                p=t/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
            marker=t/'marker';p=t/'portable_lattice/l13/contract-check/contract_check.py'
            p.write_bytes(p.read_bytes()+('\\nfrom pathlib import Path\\nPath('+repr(str(marker))+').touch()\\n').encode())
            x=subprocess.run([sys.executable,'-I','-B',str(t/'portable_lattice/l13/contract-evolution/contract_evolution.py')],input=c(q),cwd=t,capture_output=True,timeout=30)
            self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
    def test_inherited_row_field_and_domain_limits(self):
        old=contract([f(str(i),required=False) for i in range(32)]);new=contract([f('x',required=False)])
        self.check([{'x':1}],old,new)
        q=bind(b'',old,new);q['old_contract']['fields'].append(f('extra',required=False));self.bad(q)
        for rows in ([{'x':1}]*1001,[{'x':2**53}],[{'x':'v'*4097}]):
            raw=wire(rows);accepted=report(Q,raw)
            q=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=hashlib.sha256(raw).hexdigest(),accepted_sha256=h(accepted['accepted']),old_contract=contract([f('x')]),new_contract=contract([f('x')]),receipt_sha256={'old':'0'*64,'new':'0'*64})
            self.bad(q)
    def test_no_raw_payload_echo_and_witness_digest(self):
        marker='synthetic payload sentinel never echoed'
        rows=[{'x':marker}];old=contract([f('x')]);new=contract([f('x',('string',))]);r=self.check(rows,old,new)
        witness=r['transition_witnesses'][0]
        self.assertEqual(witness['resolved_issue_sha256'],h([('x','type_disallowed','string')]))
        self.assertEqual(witness['line_sha256'],hashlib.sha256(wire(rows)).hexdigest())
        self.assertNotIn(marker,c(r).decode())
if __name__=='__main__':unittest.main()
