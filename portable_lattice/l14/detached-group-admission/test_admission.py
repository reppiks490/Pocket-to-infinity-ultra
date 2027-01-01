import copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;I=P.parent/'inert_table.py';B=P.parent/'multi-range-proof'/'multi_range.py';G=P.parent/'proof-partition'/'proof_partition.py';H=P/'detached_group_admission.py'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(enc(x)).hexdigest()
def run(p,q,ok=True):
    if p==G:
        assert hashlib.sha256(p.read_bytes()).hexdigest()=='b5db87f570703960ffadfd07a37640b8969e09ee5f774b7aee6663db2938333d'
    r=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else enc(q),capture_output=True,timeout=30)
    if ok:
        assert r.returncode==0,r.stderr;return json.loads(r.stdout)
    assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def ranges(xs):
    out=[]
    for x in sorted(xs):
        if out and out[-1]['end']==x:out[-1]['end']=x+1
        else:out.append(dict(start=x,end=x+1))
    return out
def make(rows,parent,groups,residual,nom=0):
    bundle=run(I,dict(operation='encode',table=dict(headers=['a','b'],rows=rows)))
    tokens=[x.split(',') for x in bundle['transport'].strip().split('\n')];p=run(B,dict(operation='prove',bundle=bundle,ranges=ranges(parent)))
    b=dict(proof=p,expected_root=p['root_sha256'],header_tokens=tokens[0],selected_rows=[tokens[i+1] for i in sorted(parent)])
    br=run(B,dict(operation='verify',**b))
    g=dict(parent_request=b,parent_receipt_sha256=sha(br),groups=[dict(group_id='g'+str(j),ranges=ranges(x)) for j,x in enumerate(groups)],residual_ranges=ranges(residual))
    report=run(G,g);selected=groups[nom]
    q=dict(partition_report=report,partition_receipt_sha256=sha(report),expected_root=p['root_sha256'],
           expected_parent_proof_sha256=sha(p),expected_parent_receipt_sha256=sha(br),expected_parent_ranges=ranges(parent),
           expected_residual_ranges=ranges(residual),expected_group_ordinal=nom,expected_group_ranges=ranges(selected),
           header_tokens=tokens[0],selected_rows=[tokens[i+1] for i in sorted(selected)])
    return q,bundle,tokens
def oracle(q,out):
    parent={i for r in q['expected_parent_ranges'] for i in range(r['start'],r['end'])}
    residual={i for r in q['expected_residual_ranges'] for i in range(r['start'],r['end'])}
    selected={i for r in q['expected_group_ranges'] for i in range(r['start'],r['end'])}
    assert out['parent_declared_selected_count']==len(parent)
    assert out['nominated_group_verified_count']==len(selected)
    assert out['parent_other_groups_unverified_count']==len(parent-residual-selected)
    assert out['parent_residual_unverified_count']==len(residual)
    assert out['original_all_other_rows_not_verified_count']==q['partition_report']['original_row_count']-len(selected)
    assert out['partition_execution_recomputed'] is False and out['parent_membership_reverified'] is False
class Tests(unittest.TestCase):
    def test_falsifier(self):
        q,b,t=make([['same',-0.0]]*5,[0,2,4],[[0],[4]],[2])
        z=run(H,q);oracle(q,z)
        self.assertEqual(z['nominated_group_verified_count'],1)
        self.assertEqual(z['parent_residual_unverified_count'],1)
        a=copy.deepcopy(q);r=a['partition_report'];r['groups'].reverse()
        # Even if group proof valid for another position, caller's expected
        # ordinal+range remain unchanged; exact label ordinal also checked.
        for i,g in enumerate(r['groups']):g['group_ordinal']=i
        a['partition_receipt_sha256']=sha(r);run(H,a,False)
    def test_full(self):
        q,b,t=make([[True,0],[False,1],[None,''],['x',-0.0]],[0,1,2,3],[[0,3],[1,2]],[],1)
        r=run(H,q);oracle(q,r)
        self.assertEqual(r['parent_other_groups_unverified_count'],2)
        self.assertFalse(r['entire_parent_membership_reverified'])
    def test_seeded(self):
        rng=random.Random(1408)
        for _ in range(12):
            n=rng.randint(3,9);rows=[[rng.choice([True,1,1.0,None,'=literal']),rng.choice([-0.0,0.0,'',0])] for i in range(n)]
            p=sorted(rng.sample(range(n),rng.randint(2,n)));g=[p[::2],p[1::2]]
            q,b,t=make(rows,p,g,[],rng.randrange(2));oracle(q,run(H,q))
    def test_structural_tamper(self):
        q,b,t=make([['same',0]]*5,[0,2,4],[[0],[4]],[2])
        for change in [lambda r:r.update(residual_ranges=[]),lambda r:r.update(covered_membership_rows=3),lambda r:r['groups'][1].update(membership_rows=True),lambda r:r['groups'][1].update(proof_sha256='0'*64),lambda r:r.update(original_hidden_row_count=0)]:
            z=copy.deepcopy(q);change(z['partition_report']);z['partition_receipt_sha256']=sha(z['partition_report']);run(H,z,False)
        # Other group is a genuine correct B membership but not the selected
        # expected group, so caller can never change group via proof swap.
        z=copy.deepcopy(q);z['expected_group_ordinal']=1;run(H,z,False)
    def test_refusal(self):
        q,b,t=make([['x',0],['y',1]], [0,1],[[0],[1]],[])
        for change in [lambda x:x.update(partition_receipt_sha256='0'*64),lambda x:x.update(expected_root='0'*64),lambda x:x.update(expected_parent_proof_sha256='0'*64),lambda x:x.update(expected_group_ranges=ranges([1])),lambda x:x['selected_rows'][0].__setitem__(0,'L14_Im8i'),lambda x:x.update(expected_group_ordinal=True),lambda x:x.update(expected_parent_ranges=[])]:
            z=copy.deepcopy(q);change(z);run(H,z,False)
        for raw in [b'{"x":1,"x":2}',b'\xff',b' '*(1024*1024+1)]:run(H,raw,False)
    def test_detached_without_G(self):
        q,b,t=make([['same',0]]*5,[0,2,4],[[0],[4]],[2]);expected=run(H,q);oracle(q,expected)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l14'
            for src in (I,B,P.parent/'range-proof'/'range_proof.py',H):
                path=d/src.relative_to(P.parent);path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,path)
            self.assertFalse((d/'proof-partition').exists())
            self.assertEqual(run(d/P.name/H.name,q),expected)
    def test_actual_1000_rows_eight_groups(self):
        p=list(range(1000));groups=[list(range(i*125,(i+1)*125)) for i in range(8)]
        q,b,t=make([['x',0]]*1000,p,groups,[],7)
        z=run(H,q);oracle(q,z)
        self.assertEqual(z['nominated_group_verified_count'],125)
        self.assertEqual(z['parent_other_groups_unverified_count'],875)
        raw=enc(q);self.assertEqual(run(H,raw+b' '*(1024*1024-len(raw))),z)
    def test_dependency(self):
        q,b,t=make([['x',0],['y',1]],[0,1],[[0],[1]],[]);expected=run(H,q)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l14';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';cli=d/P.name/H.name
            self.assertEqual(run(cli,q),expected)
            for path in ['multi-range-proof/multi_range.py','range-proof/range_proof.py','inert_table.py']:
                v=d/path;pristine=v.read_bytes()
                v.write_bytes(pristine+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
                run(cli,q,False);self.assertFalse(marker.exists())
                v.write_bytes(pristine);self.assertEqual(run(cli,q),expected)
if __name__=='__main__':unittest.main()
