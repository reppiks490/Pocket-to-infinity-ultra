"""Adversarial CLI tests with independent multiset oracle."""
import hashlib,json,os,random,subprocess,sys,unittest,tempfile,shutil,py_compile
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('resolution_preview.py')
OLD=ROOT/'portable_lattice/l02/three-way/three_way.py'
def c(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def h(v):return hashlib.sha256(c(v).encode()).hexdigest()
def invoke(script, req):
    env=dict(os.environ,PYTHONPATH=str(ROOT),PYTHONDONTWRITEBYTECODE='1')
    return subprocess.run([sys.executable,'-B',str(script)],input=(c(req).encode() if not isinstance(req,bytes) else req),cwd=ROOT,env=env,capture_output=True,timeout=60)
def grouped(rows,keys):
    out=defaultdict(Counter)
    for row in rows:out[c([row[k] for k in keys])][c(row)]+=1
    return out
def flatten(counter):return [json.loads(token) for token in sorted(counter) for _ in range(counter[token])]
def snapshots(base,left,right):return dict(base=base,left=left,right=right,key_fields=['id'])
def bound(s,choice='left'):
    p=invoke(OLD,s)
    if p.returncode:raise AssertionError(p.stderr)
    r=json.loads(p.stdout)
    return dict(s,snapshot_sha256={k:h(sorted(s[k],key=c)) for k in ('base','left','right')},receipt_sha256=h(r),
        choices=[dict(key_sha256=g['key_sha256'],group_sha256=h(g),choice=choice) for g in r['groups'] if g['status']=='conflict'])
def sample():
    return snapshots([{'id':1,'v':'old'},{'id':1,'v':'dup'},{'id':True,'v':None},{'id':1.0,'v':0},{'id':-0.0},{'id':0.0}],
        [{'id':1,'v':'l'},{'id':1,'v':'l'},{'id':True,'v':None},{'id':1.0,'v':1},{'id':-0.0},{'id':0.0}],
        [{'id':1,'v':'r'},{'id':True},{'id':1.0,'v':0},{'id':-0.0},{'id':0.0},{'id':'1'}])
def oracle(req,orig):
    snapshots=[grouped(req[k],req['key_fields']) for k in ('base','left','right')]
    choices={x['key_sha256']:x['choice'] for x in req['choices']}
    result=Counter()
    for key in sorted(set().union(*(set(g) for g in snapshots))):
        b,l,r=[g.get(key,Counter()) for g in snapshots]
        if l==r: use=l
        elif l==b: use=r
        elif r==b:use=l
        else:use={'base':b,'left':l,'right':r}[choices[h(json.loads(key))]]
        result.update(use)
    return flatten(result)
class Resolver(unittest.TestCase):
    def ok(self,r):
        p=invoke(CLI,r);self.assertEqual(p.returncode,0,p.stderr.decode());self.assertFalse(p.stderr);return json.loads(p.stdout)
    def bad(self,r):
        p=invoke(CLI,r);self.assertEqual(p.returncode,2,p.stderr.decode());self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_exact_explicit_choices(self):
        s=sample()
        for side in ('base','left','right'):
            q=bound(s,side);r=self.ok(q)
            self.assertEqual(c(r['merged_rows']),c(oracle(q,None)))
            self.assertEqual(r['resolved_conflicts'],1)
            for proof in r['merged_verification'].values():self.assertTrue(proof['inverse_verified'])
    def test_missing_duplicate_extra(self):
        for mode in ('missing','duplicate','extra'):
            q=bound(sample())
            if mode=='missing':q['choices']=[]
            elif mode=='duplicate':q['choices']*=2
            else:q['choices'].append(dict(key_sha256='0'*64,group_sha256='1'*64,choice='left'))
            self.bad(q)
    def test_tampered_receipt(self):
        q=bound(sample());q['receipt_sha256']='0'*64;self.bad(q)
    def test_stale_snapshot(self):
        q=bound(sample());q['left'][0]['v']='changed';self.bad(q)
    def test_stale_group_with_current_snapshot_and_receipt(self):
        q=bound(sample());new=sample();new['left'][0]['v']='changed'
        t=bound(new);t['choices']=q['choices'];self.bad(t)
    def test_group_hash_and_unknown_choice_refusal(self):
        for field,val in [('group_sha256','0'*64),('choice','auto')]:
            q=bound(sample());q['choices'][0][field]=val;self.bad(q)
    def test_order_independence(self):
        q=bound(sample());r=self.ok(q);q['left'].reverse();q['base'].reverse();self.assertEqual(c(r),c(self.ok(q)))
    def test_nonconflict_and_empty(self):
        for s in (snapshots([],[],[]),snapshots([{'id':1}],[{'id':1,'v':2}],[{'id':1}])):
            q=bound(s);r=self.ok(q);self.assertEqual(c(r['merged_rows']),c(oracle(q,None)));self.assertEqual(r['resolved_conflicts'],0)
    def test_random_oracle(self):
        rng=random.Random(20261231);ids=[1,True,1.0,'1',-0.0,0.0]
        for _ in range(50):
            sides=[[{'id':i,'v':rng.choice([None,False,0,-0.0,'a','b'])} for i in ids for _ in range(rng.randrange(3))] for j in range(3)]
            q=bound(snapshots(*sides));r=self.ok(q);self.assertEqual(c(r['merged_rows']),c(oracle(q,None)))
    def test_strict_transport(self):
        for raw in (b'{"base":[],"base":[]}',b'{"a":NaN}',b'\xff',b'[]',b' '*((4*1024*1024)+1)):
            self.bad(raw)
    def test_exact_transport_limit(self):
        raw=c(bound(snapshots([],[],[]))).encode();self.ok(raw+b' '*(4*1024*1024-len(raw)));self.bad(raw+b' '*(4*1024*1024+1-len(raw)))
    def test_record_limit(self):
        s=snapshots([{'id':1}]*1000,[{'id':1}]*1000,[{'id':1}]*1000)
        q=bound(s);self.assertEqual(len(self.ok(q)['merged_rows']),1000)
        q['base'].append({'id':1});self.bad(q)
    def test_delete_modify_explicit_choice(self):
        s=snapshots([{'id':1,'v':0}],[],[{'id':1,'v':2}])
        for choice,want in [('left',[]),('right',s['right']),('base',s['base'])]:
            q=bound(s,choice);self.assertEqual(c(self.ok(q)['merged_rows']),c(want))
    def test_dependency_tamper_refuses_before_import(self):
        with tempfile.TemporaryDirectory(prefix='l02-resolution-tamper-') as d:
            t=Path(d)
            for relative in ('portable_lattice/l02/multiset_delta.py','portable_lattice/l02/replay/replay_delta.py','portable_lattice/l02/three-way/three_way.py','portable_lattice/l02/resolution-preview/resolution_preview.py'):
                p=t/relative;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,p)
            marker=t/'marker'
            dep=t/'portable_lattice/l02/multiset_delta.py'
            # A harmless, specifically authored marker would run only if an
            # incorrect implementation imported before checking the hash.
            dep.write_bytes(dep.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            p=subprocess.run([sys.executable,'-I','-B',str(t/'portable_lattice/l02/resolution-preview/resolution_preview.py')],input=b'{}',cwd=t,capture_output=True,timeout=30)
            self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertFalse(marker.exists());self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_merge_result_limit_after_all_conflicts_resolved(self):
        s=snapshots([{'id':0,'v':0}],[{'id':0,'v':1}]+[{'id':i} for i in range(1,601)],[{'id':0,'v':2}]+[{'id':i} for i in range(601,1201)])
        self.bad(bound(s))
    def test_composite_typed_identity(self):
        s=sample()
        for side in ('base','left','right'):
            for row in s[side]:row['tag']='雪'
        s['key_fields']=['tag','id'];q=bound(s);r=self.ok(q);self.assertEqual(c(r['merged_rows']),c(oracle(q,None)))
    def copy_fixture(self,t):
        for relative in ('portable_lattice/l02/multiset_delta.py','portable_lattice/l02/replay/replay_delta.py','portable_lattice/l02/three-way/three_way.py','portable_lattice/l02/resolution-preview/resolution_preview.py'):
            p=t/relative;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,p)
        return t/'portable_lattice/l02/resolution-preview/resolution_preview.py'
    def test_shadow_package_never_activated(self):
        q=bound(sample());raw=c(q).encode()
        expected=self.ok(q)
        with tempfile.TemporaryDirectory(prefix='l02-resolution-shadow-') as d:
            t=Path(d);cli=self.copy_fixture(t);marker=t/'marker'
            # Namespace package shadow from caller search path is authored
            # deliberately and may not execute at all.
            shadow=t/'shadow'/'portable_lattice';shadow.mkdir(parents=True)
            (shadow/'__init__.py').write_text('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n')
            env=dict(os.environ,PYTHONPATH=str(shadow.parent),PYTHONDONTWRITEBYTECODE='1')
            p=subprocess.run([sys.executable,'-B',str(cli)],input=raw,cwd=t,capture_output=True,env=env,timeout=30)
            self.assertFalse(marker.exists())
            self.assertEqual((p.returncode,p.stderr),(0,b''))
            self.assertEqual(c(json.loads(p.stdout)),c(expected))
    def test_unchecked_pyc_cache_never_activated(self):
        q=bound(sample());raw=c(q).encode()
        expected=self.ok(q)
        with tempfile.TemporaryDirectory(prefix='l02-resolution-pyc-') as d:
            t=Path(d);cli=self.copy_fixture(t);marker=t/'marker';src=t/'portable_lattice/l02/multiset_delta.py'
            # Compile only a specifically authored harmless marker into an
            # unchecked-hash cache, while source bytes remain exact.
            author=t/'benign.py';author.write_text('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n')
            import importlib.util
            cache=Path(importlib.util.cache_from_source(str(src)));cache.parent.mkdir()
            py_compile.compile(str(author),cfile=str(cache),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
            p=subprocess.run([sys.executable,'-I','-B',str(cli)],input=raw,cwd=t,capture_output=True,timeout=30)
            self.assertFalse(marker.exists())
            self.assertEqual((p.returncode,p.stderr),(0,b''))
            self.assertEqual(c(json.loads(p.stdout)),c(expected))
    def test_preflight_missing_and_same_length_mismatch(self):
        q=bound(sample());raw=c(q).encode()
        for mode in ('missing','same_length'):
            with tempfile.TemporaryDirectory(prefix='l02-resolution-preflight-') as d:
                t=Path(d);cli=self.copy_fixture(t);src=t/'portable_lattice/l02/three-way/three_way.py'
                if mode=='missing':src.unlink()
                else:
                    b=src.read_bytes();src.write_bytes(b.replace(b'Fixed offline',b'fixed offline',1));self.assertEqual(len(src.read_bytes()),len(b));self.assertNotEqual(src.read_bytes(),b)
                p=subprocess.run([sys.executable,'-I','-B',str(cli)],input=raw,cwd=t,capture_output=True,timeout=30)
                self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
