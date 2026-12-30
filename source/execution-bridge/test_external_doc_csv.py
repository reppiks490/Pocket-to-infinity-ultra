"""Independent stdlib reference for adapted v25 document matrix operations."""
import base64,csv,io,hashlib,unittest
from pocket_executor import Executor
from workflow import run_workflow
PARSES=[
 ('',[]),('1,2\r\n3\r\n',[['1','2'],['3']]),('\ufeffa,a\n1,2',[['a','a'],['1','2']]),
 ('"a""b","c\nd"\r\n//,\n',[['a"b','c\nd'],['//','']]),('\n',[['']]),('a\n\n',[['a'],['']]),
 ('"",\r\n',[['','']]),('é,😀\r\n" space ",x',[['é','😀'],[' space ','x']]),('a\rb\r',[['a'],['b']]),('a,',[['a','']]),
]
MATRICES=[
 [['1','2'],['3']],[['',''],['']],[['say "hi"','line\nnext','a,b'],['é','😀']],
 [[' space ','trailing '],[' leading','x']], [['one']], [['a','a'],['1','2','3']],
]
BAD_PARSE=[{'csv':'a,"unfinished'},{'csv':'a"b'},{'csv':'"closed"x'},{'csv':','.join(['x']*257)},{'csv':'x'*16001},{'csv':1},{'csv':'a','extra':1}]
BAD_WRITE=[{'rows':[]},{'rows':[[]]},{'rows':[['x',1]]},{'rows':[['x']*257]},{'rows':[['x'*16001]]},{'rows':'x'},{'rows':[['a']],'extra':1}]
def view(r):return {'status':r['status'],'result':r.get('result')}
def workflow_view(r):return {'status':r['status'],'outputs':r.get('outputs'),'states':[(s['id'],s['receipt']['status']) for s in r.get('steps',[])]}
def workflow_fixture():
 return ([{'id':'parse','route':'doc.csv_parse','arguments':{'csv':'a,b\r\n1\r\n'}},{'id':'write','route':'doc.csv_write','arguments':{'rows':{'$ref':'parse','path':'/rows'}}}], [{'name':'matrix','step':'parse','path':'/rows'},{'name':'file','step':'write','path':'/file'}])
class ExternalCsv(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network forbidden'))
 def call(self,r,args):return self.e.run(r,args,'execute')
 def test_parse_matrix(self):
  for text,want in PARSES:
   r=self.call('doc.csv_parse',{'csv':text});self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['result'],{'rows':want,'rowCount':len(want),'columnCounts':[len(x) for x in want]})
   if text not in ('\n','a\n\n'):self.assertEqual(want,list(csv.reader(io.StringIO(text.lstrip('\ufeff'),newline=''),strict=True)))
 def test_artifact_roundtrip(self):
  for m in MATRICES:
   r=self.call('doc.csv_write',{'rows':m});self.assertEqual(r['status'],'EXECUTED');artifact=r['result']['file'];self.assertEqual((artifact['name'],artifact['mime']),('table.csv','text/csv;charset=utf-8'))
   raw=base64.b64decode(artifact['base64'],validate=True);self.assertTrue(raw.endswith(b'\r\n'));self.assertEqual(list(csv.reader(io.StringIO(raw.decode(),newline=''),strict=True)),m)
   self.assertEqual(self.call('doc.csv_parse',{'csv':raw.decode()})['result']['rows'],m)
 def test_negative(self):
  for args in BAD_PARSE:self.assertEqual(self.call('doc.csv_parse',args)['status'],'REFUSED')
  for args in BAD_WRITE:self.assertEqual(self.call('doc.csv_write',args)['status'],'REFUSED')
 def test_declared_and_workflow(self):
  self.assertEqual(self.e.describe('doc.csv_parse')['input_schema']['required'],['csv']);self.assertEqual(self.e.describe('doc.csv_write')['input_schema']['required'],['rows'])
  s,o=workflow_fixture();p=run_workflow(self.e,s,'plan',{'outputs':o});self.assertEqual(p['status'],'WORKFLOW_PLANNED');self.assertFalse(p['attempted'])
  r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual(r['status'],'WORKFLOW_EXECUTED');self.assertEqual(r['outputs'][0]['value'],[['a','b'],['1']]);self.assertEqual(base64.b64decode(r['outputs'][1]['value']['base64']),b'a,b\r\n1\r\n')
if __name__=='__main__':unittest.main()
