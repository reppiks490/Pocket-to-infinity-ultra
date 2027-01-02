import copy,hashlib,json,os,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BIN=ROOT/'admit.py'
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def desc(v):return {'state':'missing' if v=='__missing__' else 'null' if v is None else 'value','value':None if v=='__missing__' else v}
def req():
    rows=[{'row':False,'col':'c','value':0},{'row':0,'col':'c','value':None},{'row':False,'col':'c'},{'col':None,'value':False},{'row':None,'value':'x'}]
    x=[desc(False),desc(0),desc('__missing__'),desc(None)];y=[desc('c'),desc(None),desc('__missing__')]
    def o(i):return dict(source_index=i,**desc(rows[i].get('value','__missing__')))
    cells=[dict(row=0,column=0,status='collision',observations=[o(0),o(2)]),dict(row=1,column=0,status='unique',observations=[o(1)]),dict(row=2,column=1,status='unique',observations=[o(3)]),dict(row=3,column=2,status='unique',observations=[o(4)])]
    q=dict(row_axis=x,column_axis=y,cells=cells,source_rows=5,row_field='row',column_field='col',value_field='value')
    return q,rows
def make(p,cols):return dict(projection=p,projection_sha256=hashlib.sha256(wire(p)).hexdigest(),columns=cols)
def run(q,raw=None):
    return subprocess.run([sys.executable,'-I','-B',str(BIN)],input=wire(q) if raw is None else raw,capture_output=True,cwd=ROOT,timeout=30)
def success(q):
    r=run(q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
class Admission(unittest.TestCase):
    def test_projected_scope(self):
        p,rows=req();o=success(make(p,['excluded','value','row','col']))
        self.assertEqual(o['admitted_columns'],['value','row','col'])
        self.assertEqual(o['withheld_columns'],['excluded']);self.assertFalse(o['full_original_scope_verified'])
        self.assertEqual(o['report']['row_count'],5)
        for c in o['report']['column_counts']:
            k=c['column'];self.assertEqual((c['absent'],c['null'],c['observed']),(sum(k not in r for r in rows),sum(k in r and r[k] is None for r in rows),sum(k in r and r[k] is not None for r in rows)))
        self.assertNotIn('records',o)
    def test_no_columns_admitted(self):
        p,_=req();o=success(make(p,['excluded']));self.assertIsNone(o['report']);self.assertEqual(o['withheld_columns'],['excluded'])
    def test_empty(self):
        p=dict(row_axis=[],column_axis=[],cells=[],source_rows=0,row_field='row',column_field='col',value_field='value')
        o=success(make(p,['row','excluded']));self.assertEqual(o['report']['column_counts'][0]['denominator'],0);self.assertEqual(o['withheld_columns'],['excluded'])
    def test_wrong_pin(self):
        p,_=req();q=make(p,['row']);q['projection_sha256']='0'*64;r=run(q);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_bad_indices(self):
        p,_=req();p['cells'][0]['observations'][0]['source_index']=1;r=run(make(p,['row']));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_bad_columns(self):
        p,_=req()
        for cols in [[],['row','row'],['x'*129],['\ud800'],list(map(str,range(33)))]:
            with self.subTest(cols=repr(cols)):r=run(make(p,cols));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_duplicate_key(self):
        p,_=req();raw=wire(make(p,['row']));r=run(None,raw[:-1]+b',"columns":["row"]}');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_digest_label_binding(self):
        p,_=req();q=make(p,['row']);q['projection']['row_field']='other';r=run(q);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_independent_all_ordered_subsets(self):
        p,rows=req();cols=['row','col','value','excluded']
        for mask in range(1,16):
            q=[c for j,c in enumerate(cols) if mask>>j&1];o=success(make(p,q));a=[c for c in q if c!='excluded'];self.assertEqual(o['admitted_columns'],a)
            if not a:self.assertIsNone(o['report']);continue
            for pair in o['report']['pairs']:
                def state(r,k):return 'MISSING' if k not in r else 'NULL' if r[k] is None else 'OBSERVED'
                for s,ts in pair['states'].items():
                    for t,n in ts.items():self.assertEqual(n,sum(state(x,pair['left'])==s and state(x,pair['right'])==t for x in rows))
    def test_size(self):
        r=run(None,b' '*1048577);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
