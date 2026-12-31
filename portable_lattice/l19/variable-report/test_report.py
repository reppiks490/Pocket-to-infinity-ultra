import json,subprocess,sys,unittest,hashlib
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree
P=Path(__file__).parent;ROOT=P.parents[2]
def cli(raw):
    return subprocess.run([sys.executable,'-B',str(P/'report.py')],input=raw,capture_output=True,cwd=ROOT,env=dict(__import__('os').environ,PYTHONPATH=str(ROOT)))
def req():return json.loads((P/'example.json').read_bytes())
class Parse(HTMLParser):
    def __init__(self):super().__init__();self.tags=[];self.text=[];self.rows=[];self.row=None;self.cell=False
    def handle_starttag(self,t,a):
        self.tags.append((t,dict(a)))
        if t=='tr':self.row=[]
        if t in ('td','th') and self.row is not None:self.cell=True;self.row.append('')
    def handle_endtag(self,t):
        if t in ('td','th'):self.cell=False
        if t=='tr':self.rows.append(self.row);self.row=None
    def handle_data(self,s):
        self.text.append(s)
        if self.cell:self.row[-1]+=s
class TestReport(unittest.TestCase):
    def run_request(self,q):
        p=cli(json.dumps(q).encode());self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
    def test_math_and_accessibility(self):
        r=self.run_request(req());m=r['machine'];g=m['grid'];c=m['capacity']
        self.assertEqual(g['counts']['union']+g['counts']['uncovered'],g['counts']['expected'])
        self.assertEqual(c['durations']['known']+c['durations']['unknown'],c['durations']['window'])
        self.assertEqual(c['unit_time']['known_demand'],'36');self.assertEqual(c['unit_time']['unknown_demand'],'4')
        self.assertEqual(c['unit_time']['overload'],'18')
        self.assertEqual(c['unit_time']['unused'],'3')
        self.assertEqual(c['durations']['known'],9)
        x=Parse();x.feed(r['html'])
        tags=[t for t,a in x.tags];self.assertGreaterEqual(tags.count('caption'),3);self.assertIn('h1',tags)
        self.assertTrue(all(a.get('scope') in ('row','col') for t,a in x.tags if t=='th'))
        self.assertNotIn('script',tags);self.assertNotIn('a',tags)
        self.assertIn(['Unknown capacity duration','1'],x.rows)
        self.assertIn(['Unknown demand-unit-time','4'],x.rows)
        self.assertIn(['[3, 4)','Unknown','unknown','4','4','Unavailable','Unavailable'],x.rows)
        self.assertIn('Unknown capacity duration: 1',r['text'])
        for svg in r['svg']:
            root=ElementTree.fromstring(svg)
            self.assertEqual(root.attrib['role'],'img');self.assertTrue(root.attrib['aria-labelledby'])
            ns={'s':'http://www.w3.org/2000/svg'}
            self.assertIsNotNone(root.find('s:title',ns));self.assertIsNotNone(root.find('s:desc',ns))
            self.assertTrue(root.findall('s:text',ns));self.assertTrue(root.findall('s:rect',ns))
            self.assertIn(svg,r['html'])
        for k in ('html','text'):self.assertEqual(r['hashes'][k],hashlib.sha256(r[k].encode()).hexdigest())
    def test_escape(self):
        q=req();q['grid']['sources'][0]['source_id']='<script>evil</script> & "x"\x00'
        r=self.run_request(q);self.assertNotIn('<script>',r['html']);self.assertIn('&lt;script&gt;',r['html']);self.assertNotIn('\x00',r['html']);self.assertNotIn('\x00',r['text'])
        x=Parse();x.feed(r['html']);self.assertTrue(any('<script>evil</script>' in s for s in x.text))
    def test_zero(self):
        q=req();q['grid']['end']=q['grid']['start'];q['capacity']=dict(window=[0,0],intervals=[],schedule=[])
        r=self.run_request(q);self.assertIsNone(r['machine']['grid']['union_fraction']);self.assertIsNone(r['machine']['capacity']['known_fraction'])
        self.assertIn('Unavailable (zero expected buckets)',r['text']);self.assertIn('Unavailable (zero duration)',r['text'])
    def test_invalid(self):
        q=req();cases=[dict(q,extra=1),dict(q,grid={}),dict(q,capacity={}),dict(q,capacity=dict(q['capacity'],schedule=[dict(start=0,end=10,capacity=1),dict(start=1,end=2,capacity=0)])),dict(q,grid=dict(q['grid'],sources=q['grid']['sources']*20))]
        for raw in [json.dumps(x).encode() for x in cases]+[b'\xff',b'{"grid":{},"grid":{},"capacity":{}}',b'{"grid":1.0,"capacity":{}}',b' '*1048577]:
            p=cli(raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_fixture(self):
        p=cli((P/'example.json').read_bytes());self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
