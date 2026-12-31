"""Fixed synthetic contract CLI tests and independent row oracle."""
import base64,hashlib,json,os,random,subprocess,sys,tempfile,unittest,shutil
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[3];CLI=Path(__file__).with_name('contract_check.py')
Q=ROOT/'portable_lattice/l16/quarantine.py'
def c(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def h(v):return hashlib.sha256(c(v).encode()).hexdigest()
def wire(rows):return b''.join(c(r).encode()+b'\n' for r in rows)
def invoke(script,raw):
    return subprocess.run([sys.executable,'-I','-B',str(script)],input=raw,cwd=ROOT,capture_output=True,timeout=60)
def bind(raw,fields,unknown='reject'):
    q=invoke(Q,raw)
    if q.returncode:raise AssertionError(q.stderr+q.stdout)
    r=json.loads(q.stdout)
    return dict(source_base64=base64.b64encode(raw).decode(),source_sha256=hashlib.sha256(raw).hexdigest(),accepted_sha256=h(r['accepted']),contract=dict(fields=fields,unknown_fields=unknown))
def field(name,types=('integer',),required=True,nullable=False):return dict(name=name,types=list(types),required=required,nullable=nullable)
def kind(v):return {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def oracle(rows,fields,unknown):
    d={f['name']:f for f in fields};cnt=Counter();badrows=0
    for r in rows:
        bad=[]
        for n,f in d.items():
            if n not in r:
                if f['required']:bad.append((n,'missing_required'))
            elif r[n] is None:
                if not f['nullable']:bad.append((n,'null_disallowed'))
            elif kind(r[n]) not in f['types']:bad.append((n,'type_disallowed'))
        if unknown=='reject':
            bad.extend((n,'unknown_field') for n in r if n not in d)
        cnt.update(bad);badrows+=bool(bad)
    return badrows,cnt
class Contract(unittest.TestCase):
    def ok(self,q):
        p=invoke(CLI,c(q).encode() if not isinstance(q,bytes) else q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);return json.loads(p.stdout)
    def bad(self,q):
        p=invoke(CLI,c(q).encode() if not isinstance(q,bytes) else q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def check(self,rows,fields,unknown='reject'):
        r=self.ok(bind(wire(rows),fields,unknown));bad,cnt=oracle(rows,fields,unknown)
        self.assertEqual(r['counts']['invalid_accepted_rows'],bad)
        self.assertEqual(r['counts']['valid_accepted_rows'],len(rows)-bad)
        self.assertEqual(r['counts']['violations'],sum(cnt.values()))
        actual=Counter({(x['field'],reason):n for x in r['violation_table'] for reason,n in x['violations'].items() if n})
        self.assertEqual(actual,cnt)
        self.assertEqual(r['accepted_rows_conform'],not bad if rows else None)
        self.assertTrue(r['producer_count_agreement'])
        return r
    def test_equal_availability_margins_opposite_validity(self):
        f=[field('x')]
        a=self.check([{'x':1},{'x':2}],f);b=self.check([{'x':True},{'x':1.0}],f)
        self.assertEqual(a['producer_receipts']['l06_sha256'],b['producer_receipts']['l06_sha256'])
        self.assertTrue(a['accepted_rows_conform']);self.assertFalse(b['accepted_rows_conform'])
    def test_equal_type_and_missingness_margins_different_row_validity(self):
        f=[field('x'),field('y')]
        a=self.check([{'x':1,'y':'bad'},{'x':'bad','y':1}],f)
        b=self.check([{'x':1,'y':1},{'x':'bad','y':'bad'}],f)
        self.assertEqual(a['producer_receipts'],b['producer_receipts'])
        self.assertEqual((a['counts']['valid_accepted_rows'],b['counts']['valid_accepted_rows']),(0,1))
    def test_bool_int_real_absent_null_optional(self):
        f=[field('x'),field('y',('boolean','real'),False,True)]
        self.check([{}, {'x':None,'y':None}, {'x':True,'y':1}, {'x':0,'y':False},{'x':1.0,'y':-0.0}],f)
    def test_unknown_policies(self):
        for u in ('allow','reject'):self.check([{'x':1,'extra':None},{'x':2,'extra':True}], [field('x')],u)
    def test_quarantine_physical_ordinals(self):
        raw=b'{"x":1}\r\ninvalid\n{"x":true}\n\xff\n{"x":2}'
        q=bind(raw,[field('x')]);r=self.ok(q)
        self.assertEqual(r['counts'],dict(lines=5,accepted_rows=3,rejected_lines=2,valid_accepted_rows=2,invalid_accepted_rows=1,violations=1))
        self.assertEqual(r['violation_witnesses'][0]['line'],3);self.assertEqual([x['line'] for x in r['quarantine_witnesses']],[2,4]);self.assertFalse(r['supplied_source_conforms'])
    def test_empty_and_all_rejected(self):
        a=self.ok(bind(b'',[field('x')]))
        self.assertIsNone(a['accepted_rows_conform']);self.assertIsNone(a['supplied_source_conforms'])
        b=self.ok(bind(b'bad\n',[field('x')]))
        self.assertIsNone(b['accepted_rows_conform']);self.assertFalse(b['supplied_source_conforms'])
    def test_forged_accepted_and_source_hash(self):
        for k in ('source_sha256','accepted_sha256'):
            q=bind(wire([{'x':1}]),[field('x')]);q[k]='0'*64;self.bad(q)
    def test_malformed_contracts(self):
        for f in ([],[field('x'),field('x')],[field('x',())],[field('x',('null',))],[field('x',('integer','integer'))],[dict(field('x'),required=1)],[dict(field('x'),bad=True)],[field('x'*129)],[field('')]):
            self.bad(bind(b'',f))
        self.bad(bind(b'',[field('x')],'guess'))
    def test_unicode_literal_distinct(self):
        self.check([{'é':1,'e\u0301':False,'<x>':1}], [field('é'),field('e\u0301',('boolean',)),field('<x>')])
    def test_accepted_outside_l01_l06_domain_refused(self):
        for row in ({'x':2**53},{'x':'a'*4097},{'z'*129:0}):self.bad(bind(wire([row]),[field('x')]))
    def test_witness_cap(self):
        rows=[{'x':False}]*80
        r=self.check(rows,[field('x')]);self.assertEqual(len(r['violation_witnesses']),64);self.assertEqual(r['violation_witnesses_omitted'],16)
    def test_caps(self):
        self.check([{'x':1}]*1000,[field('x')])
        self.bad(bind(wire([{'x':1}]*1001),[field('x')]))
        self.bad(bind(b'',[field(str(i)) for i in range(33)]))
        self.bad(b' '*((4*1024*1024)+1))
    def test_seeded_oracle(self):
        rng=random.Random(20261231);values=[None,False,True,1,1.0,-0.0,'z']
        for _ in range(40):
            rows=[{k:rng.choice(values) for k in ('x','y','z') if rng.randrange(2)} for _ in range(rng.randrange(9))]
            self.check(rows,[field('x',('integer','real')),field('y',('boolean',),False,True)],rng.choice(['allow','reject']))
    def test_transport_refusals(self):
        for raw in (b'{"source_sha256":0,"source_sha256":1}',b'\xff',b'[]',b'{"x":NaN}'):self.bad(raw)
        q=bind(b'',[field('x')]);q['source_base64']='====';self.bad(q)
    def test_exact_wire_boundary(self):
        raw=c(bind(b'',[field('x')])).encode();padded=raw+b' '*(4*1024*1024-len(raw))
        self.ok(padded);self.bad(padded+b' ')
    def test_quarantine_witness_cap_and_duplicate_keys(self):
        raw=b'{"x":1,"x":2}\n'*80+b'{"x":1}\n'
        r=self.ok(bind(raw,[field('x')]))
        self.assertEqual(r['quarantine_reasons'],{'duplicate_key':80})
        self.assertEqual(len(r['quarantine_witnesses']),64);self.assertEqual(r['quarantine_witnesses_omitted'],16)
        self.assertTrue(r['accepted_rows_conform']);self.assertFalse(r['supplied_source_conforms'])
    def test_html_semantic_rows_and_escaping(self):
        malicious='<script>alert(1)</script>'
        r=self.check([{malicious:False,'x':1}], [field(malicious),field('x')])
        class Parser(HTMLParser):
            def __init__(self):super().__init__();self.tags=Counter();self.row_scope=0;self.col_scope=0
            def handle_starttag(self,tag,attrs):
                self.tags[tag]+=1
                if tag=='th' and ('scope','row') in attrs:self.row_scope+=1
                if tag=='th' and ('scope','col') in attrs:self.col_scope+=1
        p=Parser();p.feed(r['violation_table_html'])
        self.assertEqual((p.tags['table'],p.tags['caption'],p.tags['script'],p.row_scope,p.col_scope),(1,1,0,2,10))
        self.assertIn('&lt;script&gt;',r['violation_table_html'])
        self.assertEqual(hashlib.sha256(r['violation_table_html'].encode()).hexdigest(),r['violation_table_html_sha256'])
    def test_preactivation_dependency_tamper(self):
        q=bind(wire([{'x':1}]),[field('x')]);raw=c(q).encode()
        with tempfile.TemporaryDirectory(prefix='l13-contract-tamper-') as d:
            t=Path(d)
            for n in ('portable_lattice/l01/schema_drift.py','portable_lattice/l06/missingness.py','portable_lattice/l16/quarantine.py','portable_lattice/l13/contract-check/contract_check.py'):
                p=t/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
            marker=t/'marker';f=t/'portable_lattice/l16/quarantine.py'
            f.write_bytes(f.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            p=subprocess.run([sys.executable,'-I','-B',str(t/'portable_lattice/l13/contract-check/contract_check.py')],input=raw,capture_output=True,cwd=t,timeout=30)
            self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertFalse(marker.exists())
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
