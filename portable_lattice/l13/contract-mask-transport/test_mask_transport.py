import base64,copy,json,pathlib,random,unittest,sys,subprocess,importlib.util,tempfile,shutil
from collections import Counter
D=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('mask_transport',D/'mask_transport.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def field(name,required=True):return dict(name=name,types=['integer'],required=required,nullable=False)
def rule(name,f):return dict(name=name,field=f,reason='missing_required',observed_kind='absent')
def req(rows,old=None,new=None,rules=None,raw=None):
    if raw is None:raw=b''.join(M.C.canon(r)+b'\n' for r in rows)
    old=old or dict(fields=[field('x'),field('y',False),field('r')],unknown_fields='allow')
    new=new or dict(fields=[field('x',False),field('y'),field('r')],unknown_fields='allow')
    rules=rules or {'old':[rule('old_x','x')],'new':[rule('new_y','y')]}
    q=M.C.A.l16.quarantine(raw);common=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=M.C.rawsha(raw),accepted_sha256=M.C.sha(q['accepted']))
    ep=dict(common,old_contract=old,new_contract=new,receipt_sha256={})
    cps={}
    for side,c in [('old',old),('new',new)]:
        a=M.C.A.audit(dict(common,contract=c));ep['receipt_sha256'][side]=M.C.sha(a)
        cps[side]=M.C.audit(dict(common,contract=c,receipt_sha256=M.C.sha(a),rules=rules[side]))
    b=M.B.audit(ep)
    return dict(evolution=ep,evolution_sha256=M.C.sha(b),rules=rules,diagnosis_sha256={s:M.C.sha(c) for s,c in cps.items()})
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(D/'mask_transport.py')],input=M.C.canon(q),capture_output=True)
def transport(r):return {(x['old_mask'],x['old_has_other_violations'],x['new_mask'],x['new_has_other_violations']):x['accepted_rows'] for x in r['occupied_cells']}
class Tests(unittest.TestCase):
    def test_falsifier(self):
        diag=M.audit(req([{}, {}, {'x':1,'y':1},{'x':2,'y':2}]))
        cross=M.audit(req([{'x':1},{'x':2},{'y':1},{'y':2}]))
        self.assertEqual(diag['row_transitions'],cross['row_transitions'])
        self.assertEqual(diag['row_transitions']['both_invalid'],4)
        self.assertEqual(transport(diag),{(0,True,0,True):2,(1,True,1,True):2})
        self.assertEqual(transport(cross),{(0,True,1,True):2,(1,True,0,True):2})
    def test_seeded(self):
        rng=random.Random(20261231)
        for _ in range(100):
            rows=[{k:1 for k in ('x','y','r') if rng.randrange(2)} for i in range(rng.randrange(1,20))]
            r=M.audit(req(rows));expected=Counter((int('x' not in x),'r' not in x,int('y' not in x),'r' not in x) for x in rows)
            self.assertEqual(transport(r),expected)
    def test_quarantine_empty(self):
        r=M.audit(req([],raw=b'\xff\n{}\n\n'))
        self.assertEqual(r['counts']['accepted_rows'],1);self.assertEqual(r['counts']['rejected_lines'],2)
        self.assertEqual(r['occupied_cells'][0]['first_witness']['line'],2)
        r=M.audit(req([],raw=b''));self.assertEqual(r['occupied_cells'],[])
    def test_name_conflict(self):
        q=req([{}],rules={'old':[rule('same','x')],'new':[rule('same','y')]})
        self.assertEqual(cli(q).returncode,2)
    def test_common_rule_and_named_residual(self):
        q=req([{}, {'x':1,'y':1}],rules={'old':[rule('shared','r'),rule('x','x')],'new':[rule('shared','r'),rule('y','y')]})
        r=M.audit(q);self.assertEqual(r['shared_rule_names'],['shared'])
        self.assertEqual(transport(r),{(1,False,1,False):1,(3,False,3,False):1})
    def test_refuse_pins(self):
        for key in ('evolution_sha256','diagnosis_sha256'):
            q=req([{}]);q[key]='0'*64 if key=='evolution_sha256' else {'old':'0'*64,'new':'0'*64}
            r=cli(q);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for raw in (b'{"x":1,"x":2}',b'\xff',b'{}',b' '*(M.MAX_WIRE+1)):
            r=subprocess.run([sys.executable,'-I','-B',str(D/'mask_transport.py')],input=raw,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_cli(self):
        q=req([{}, {'x':1}]);r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.C.canon(M.audit(q))+b'\n')
    def test_six_dependency_markers(self):
        for rel,_,_ in M.PINS:
            with tempfile.TemporaryDirectory() as tmp:
                root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice')
                target=root/rel;marker=root/'marker';target.write_text("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n")
                r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l13/contract-mask-transport/mask_transport.py')],input=b'{}',capture_output=True)
                self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(marker.exists())
    def test_sparse_bound(self):
        rows=[{f'f{i}':1 for i in range(8) if mask&(1<<i)} for mask in range(256)]
        old=dict(fields=[field(f'f{i}') for i in range(8)]+[field('a',False)],unknown_fields='allow')
        new=dict(fields=[field(f'f{i}') for i in range(8)]+[field('b',False)],unknown_fields='allow')
        rules={s:[rule(f'r{i}',f'f{i}') for i in range(8)] for s in ('old','new')}
        r=M.audit(req(rows,old,new,rules));self.assertEqual(r['occupied_cell_count'],256)
        self.assertTrue(all(c['old_mask']==c['new_mask'] for c in r['occupied_cells']))
        self.assertEqual(sum(c['accepted_rows'] for c in r['occupied_cells']),256)
    def test_distinct_and_payload(self):
        old=dict(fields=[field('x')],unknown_fields='allow')
        q=req([{}],old,old,{'old':[rule('x','x')],'new':[rule('x','x')]})
        self.assertEqual(cli(q).returncode,2)
        r=M.audit(req([{'secret':'VALUE_SECRET'},{}]))
        self.assertNotIn('VALUE_SECRET',json.dumps(r));self.assertFalse(r['raw_payload_disclosed'])
    def test_typed_unknown_residual(self):
        old=dict(fields=[field('x')],unknown_fields='reject')
        new=dict(fields=[field('x'),field('y')],unknown_fields='reject')
        q=req([{'x':True,'y':None},{'x':1.0,'y':1},{}],old,new,{'old':[dict(name='boolx',field='x',reason='type_disallowed',observed_kind='boolean')],'new':[dict(name='boolx',field='x',reason='type_disallowed',observed_kind='boolean')]})
        r=M.audit(q);self.assertEqual(r['counts']['accepted_rows'],3);self.assertEqual(r['shared_rule_names'],['boolx'])
        self.assertEqual(r['violation_totals']['old'],5);self.assertEqual(r['violation_totals']['new'],5)
if __name__=='__main__':unittest.main()
