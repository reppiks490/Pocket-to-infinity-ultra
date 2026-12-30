"""Independent HTML/CSP artifact verification, no network."""
import base64,hashlib,json,sys,unittest,pathlib
from html.parser import HTMLParser
from jsonschema import Draft7Validator
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'execution-bridge'))
from pocket_executor import Executor
EX=json.loads((ROOT/'galaxy/examples.json').read_text());ROUTES=('site.landing_portfolio','site.quiz','site.dashboard')
POS=[(r,EX[r]) for r in ROUTES]
POS.extend([('site.landing_portfolio',{**EX[ROUTES[0]],'title':'A < B & "notes" 😀','sections':[{'title':'<Notes> & data','body':'Plain text café — λ'}],'theme':'clay'}),('site.landing_portfolio',{**EX[ROUTES[0]],'theme':'grove','sections':[{'title':'Work','body':'Details'}]*6}),('site.quiz',{'title':'Unicode Ω','intro':'A < B & C','questions':[{'prompt':'Two options?','choices':['First','Second'],'correct_index':0},{'prompt':'Three choices','choices':['A','B','C'],'correct_index':2,'explanation':'C is a label.'}]}),('site.quiz',{**EX[ROUTES[1]],'questions':[{'prompt':'Choose one','choices':['A','B'],'correct_index':1,'explanation':''}]*12}),('site.dashboard',{'title':'Project <report> & notes','intro':'Values are supplied.','rows':[{'name':'Long emoji 😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀😀','category':'Text','value':0},{'name':'B','category':'Text','value':1000000},{'name':'C','category':'Data','value':331111}]}),('site.dashboard',{**EX[ROUTES[2]],'rows':[{'name':'Example','category':'Test','value':i} for i in range(40)]})])
BAD=[(r,{}) for r in ROUTES]+[('site.landing_portfolio',{**EX[ROUTES[0]],'theme':'custom'}),('site.landing_portfolio',{**EX[ROUTES[0]],'sections':[]}),('site.landing_portfolio',{**EX[ROUTES[0]],'title':' '}),('site.landing_portfolio',{**EX[ROUTES[0]],'sections':[{'title':'A','body':'B','url':'https://example.test'}]}),('site.quiz',{**EX[ROUTES[1]],'questions':[{'prompt':'A','choices':['one','two'],'correct_index':2}]}),('site.quiz',{**EX[ROUTES[1]],'questions':[{'prompt':'A','choices':['one'],'correct_index':0}]}),('site.quiz',{**EX[ROUTES[1]],'questions':[{'prompt':'A','choices':['one','two'],'correct_index':True}]}),('site.quiz',{**EX[ROUTES[1]],'questions':[{'prompt':'A','choices':['one','two'],'correct_index':0,'explanation':None}]}),('site.dashboard',{**EX[ROUTES[2]],'rows':[{'name':'A','category':'B','value':-1}]}),('site.dashboard',{**EX[ROUTES[2]],'rows':[{'name':'A','category':'B','value':.5}]}),('site.dashboard',{**EX[ROUTES[2]],'rows':[{'name':'A','category':'B','value':1000001}]}),('site.dashboard',{**EX[ROUTES[2]],'rows':[{'name':'A','category':'B','value':True}]}),('site.dashboard',{**EX[ROUTES[2]],'rows':[{'name':'A','category':'B','value':1}]*41})]
class Inspect(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.policy=None;self.tags=[];self.scripts=[];self.styles=[];self.active=None;self.text=[]
 def handle_starttag(self,tag,attrs):
  self.tags.append(tag);a=dict(attrs)
  assert not any(k.startswith('on') or k in ('src','srcset','action','style') for k,_ in attrs)
  if 'href' in a:assert a['href'].startswith('#')
  if tag=='meta' and a.get('http-equiv')=='Content-Security-Policy':self.policy=a['content']
  if tag in ('script','style'):self.active=tag
 def handle_endtag(self,tag):
  if self.active==tag:self.active=None
 def handle_data(self,d):
  if self.active=='script':self.scripts.append(d)
  elif self.active=='style':self.styles.append(d)
  else:self.text.append(d)
def inspect(r,result,a):
 raw=base64.b64decode(result['file']['base64'],validate=True);assert len(raw)==result['bytes'] and result['file']['mime']=='text/html';parser=Inspect();parser.feed(raw.decode())
 assert parser.policy and "default-src 'none'" in parser.policy and "connect-src 'none'" in parser.policy and "form-action 'none'" in parser.policy
 assert len(parser.styles)==1 and len(parser.scripts)==(0 if r==ROUTES[0] else 1)
 sha=lambda x:base64.b64encode(hashlib.sha256(x.encode()).digest()).decode()
 assert "style-src 'sha256-"+sha(parser.styles[0])+"'" in parser.policy
 if parser.scripts:assert "script-src 'sha256-"+sha(parser.scripts[0])+"'" in parser.policy
 else:assert "script-src 'none'" in parser.policy
 assert a['title'] in parser.text
 if r==ROUTES[0]:assert all(q['title'] in parser.text and q['body'] in parser.text for q in a['sections'])
 if r==ROUTES[1]:assert all(choice in parser.text for q in a['questions'] for choice in q['choices'])
 if r==ROUTES[2]:assert parser.tags.count('rect')==len(a['rows']) and all(q['name'] in parser.text for q in a['rows'])
 return hashlib.sha256(raw).hexdigest()
class Cases(unittest.TestCase):
 def test_local(self):
  e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError('network forbidden')))
  for r,a in POS:
   with self.subTest(r=r,a=a):
    schema=e.describe(r)['input_schema'];Draft7Validator.check_schema(schema);self.assertTrue(Draft7Validator(schema).is_valid(a));self.assertEqual(e.run(r,a,'plan')['status'],'READY_TO_TEST')
    v=e.run(r,a,'execute');self.assertEqual(v['status'],'EXECUTED');inspect(r,v['result'],a);self.assertEqual(v['result'],e.run(r,a,'execute')['result'])
  for r,a in BAD:
   with self.subTest(r=r,a=a):self.assertEqual(e.run(r,a,'plan')['status'],'REFUSED')
if __name__=='__main__':unittest.main()
