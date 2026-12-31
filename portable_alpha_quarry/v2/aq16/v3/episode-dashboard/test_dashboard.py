import copy,json,subprocess,sys,unittest,xml.etree.ElementTree as E,hashlib,tempfile,shutil
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent;EX=json.loads((P/'example.json').read_text());NS={'s':'http://www.w3.org/2000/svg'}
def call(q,raw=None,where=P):
 p=subprocess.run([sys.executable,'-B',str(where/'dashboard.py')],input=raw if raw is not None else json.dumps(q).encode(),capture_output=True,timeout=60)
 return p.returncode,json.loads(p.stdout)
def produce(kind,req):
 p=P/('pinned04' if kind=='constant' else 'pinned13')/('episodes.py' if kind=='constant' else 'linear_episodes.py')
 raw=json.dumps(req,separators=(',',':'))
 r=subprocess.run([sys.executable,'-B',str(p)],input=raw.encode(),capture_output=True)
 assert r.returncode==0,r.stdout
 return {'request_json':raw,'receipt_json':r.stdout.decode()}
class Test(unittest.TestCase):
 def report(self,q):
  rc,d=call(q);self.assertEqual(rc,0,d);return d
 def test_example_and_geometry(self):
  d=self.report(EX);a,b=d['panels'];self.assertEqual((a['unit'],b['unit']),('m','m3/s'))
  self.assertEqual((a['window_seconds'],b['window_seconds']),('60','2'))
  svg=E.fromstring(d['svg']);els=svg.findall('.//s:rect',NS)
  def rect(kind,category,x,y):return next(e for e in els if e.get('data-panel')==kind and e.get('data-category')==category and F(e.get('data-start'))==x and F(e.get('data-end'))==y)
  # Independent 600 px normalized scale + 120 origin.
  for k,cat,x,y,total in [('constant','qualified',F(15),F(33),60),('constant','nonqualifying',F(36),F(41),60),('constant','unknown',F(0),F(15),60),('constant','equality',F(33),F(36),60),('linear','nonqualifying',F(0),F(1,3),2),('linear','qualified',F(1),F(2),2)]:
   r=rect(k,cat,x,y);self.assertLessEqual(abs(F(r.get('x'))-(120+600*x/total)),F(1,10**6));self.assertLessEqual(abs(F(r.get('width'))-600*(y-x)/total),F(1,10**6))
  marks=svg.findall('.//s:line',NS);cross=[(F(z.get('data-offset')),F(z.get('x1'))) for z in marks if z.get('data-category')=='crossing']
  self.assertEqual(cross,[(F(1,3),F(220)),(F(1),F(420))])
  self.assertEqual(a['duration_rows'][0]['qualified_clipped_seconds'],'5')
  self.assertIn('clipped',d['html']);self.assertIn('1/3',d['text']);self.assertIn('m3/s',d['text'])
 def test_empty_panel(self):
  for field in ['constant','linear']:
   q=copy.deepcopy(EX);q[field]=None;d=self.report(q);self.assertEqual(next(p['status'] for p in d['panels'] if p['kind']==field),'unavailable');self.assertIn('Unavailable',d['text'])
  d=self.report({'constant':None,'linear':None});self.assertEqual([p['status'] for p in d['panels']],['unavailable']*2)
 def test_no_common_and_equality(self):
  q=copy.deepcopy(EX);r=json.loads(q['constant']['request_json']);r['paired_request']['left']['intervals']=[];q['constant']=produce('constant',r);d=self.report(q);a=d['panels'][0];self.assertEqual(a['summary']['common_seconds'],'0');self.assertEqual(a['spans']['unknown'],[['0','60']]);self.assertEqual(a['episodes'],[])
  r=json.loads(EX['linear']['request_json']);r['tolerance_m3_s']='0';r['casebook_request']['left']['features'][0]['properties']['value']='2';r['casebook_request']['left']['features'][1]['properties']['value']='2';q['linear']=produce('linear',r);d=self.report(q);self.assertEqual(d['panels'][1]['spans']['equality'],[['0','2']]);self.assertEqual(d['panels'][1]['summary']['equal_seconds'],'2')
 def test_isolated_equality(self):
  r=json.loads(EX['linear']['request_json']);r['tolerance_m3_s']='0';r['minimum_duration_seconds']='0.5'
  q={'constant':None,'linear':produce('linear',r)};d=self.report(q);p=d['panels'][1];self.assertEqual(p['crossings'],['2/3']);self.assertEqual(len(p['episodes']),2);self.assertFalse(p['episodes'][1]['start_included']);self.assertEqual(p['summary']['equal_seconds'],'0')
 def test_receipt_identity_refusal(self):
  for kind in ['constant','linear']:
   q=copy.deepcopy(EX);r=json.loads(q[kind]['receipt_json']);r['summary']['episode_count']+=1;q[kind]['receipt_json']=json.dumps(r);self.assertEqual(call(q)[0],2)
   q=copy.deepcopy(EX);q[kind]['receipt_json']=EX['linear' if kind=='constant' else 'constant']['receipt_json'];self.assertEqual(call(q)[0],2)
  for q in [{},{'constant':{},'linear':None},{'constant':{'request_json':'{}','receipt_json':'{}'},'linear':None}]:self.assertEqual(call(q)[0],2)
  self.assertEqual(call(None,b'{"constant":null,"constant":null,"linear":null}')[0],2)
 def test_pin_tamper(self):
  with tempfile.TemporaryDirectory() as t:
   dest=Path(t);shutil.copy(P/'dashboard.py',dest/'dashboard.py')
   for n in ['pinned04','pinned13']:shutil.copytree(P/n,dest/n)
   f=dest/'pinned04'/'episodes.py';f.write_bytes(f.read_bytes()+b'\n')
   self.assertEqual(call(EX,where=dest)[0],2)
   f.write_bytes((P/'pinned04'/'episodes.py').read_bytes())
   (dest/'pinned04'/'unexpected.txt').write_text('unexpected entry')
   self.assertEqual(call(EX,where=dest)[0],2)
 def test_bounds(self):
  # Bounded visual output even where upstream accepts larger bin arrays.
  r=json.loads(EX['constant']['request_json']);r['paired_request']['end']='1970-01-01T00:10:02Z';r['paired_request']['target_seconds']=1;r['paired_request']['rollup_seconds']=None
  q={'constant':produce('constant',r),'linear':None};self.assertEqual(call(q)[0],2)
  self.assertEqual(call(None,b' '*2000001)[0],2)
if __name__=='__main__':unittest.main()
