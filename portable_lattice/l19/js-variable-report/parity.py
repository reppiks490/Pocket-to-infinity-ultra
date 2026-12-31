PINS={'portable_lattice/l03/grid_coverage.py': 'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868', 'portable_lattice/l03/multi/multi_coverage.py': 'c180188565a044cec1936d03f91def85a7de630bbf5e877599a57b7535ea4535', 'portable_lattice/l09/capacity/capacity_audit.py': '134fe399714d9d82e322d87cdec3501ad63b519e1291ddef4198493f954b7fc5', 'portable_lattice/l09/interval_ledger.py': '8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309', 'portable_lattice/l09/variable-capacity/variable.py': 'b77abebcf633cdb32b84fab39e2afb0a4fbe8f5e48b9e29265d273821c380535', 'portable_lattice/l19/variable-report/report.py': 'c8e9a032f862837b764be40e02fe0b334a66b9f43eb70baec9fc805b322315b5', 'portable_lattice/l03/js-coverage/grid.mjs': 'ab9e1237c82a6174c35e2f9aefdf6b8547f296195a529ddc22a5501832b7da0f', 'portable_lattice/l09/js-variable-capacity/variable.mjs': 'f9bab6126ff0706f55300ae5584c7c034ac8b29da1ef3964330297478364dfe6'}
import hashlib,json,random,subprocess,sys,shutil,os
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
class Tables(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tables=[];self.cell=None;self.row=None;self.active=None
    def handle_starttag(self,tag,attrs):
        assert tag not in ('script','a','iframe','object','embed','link','form')
        assert all(not k.lower().startswith('on') and k not in ('src','href') for k,v in attrs)
        if tag=='table':self.active={'caption':'','headers':[],'rows':[]}
        if tag=='tr':self.row=[]
        if tag in ('caption','td','th'):self.cell='';self.kind=tag
    def handle_data(self,data):
        if self.cell is not None:self.cell+=data
    def handle_endtag(self,tag):
        if tag=='caption':self.active['caption']=self.cell;self.cell=None
        elif tag in ('td','th'):self.row.append(self.cell);self.cell=None
        elif tag=='tr':
            if not self.active['headers']:self.active['headers']=self.row
            else:self.active['rows'].append(self.row)
        elif tag=='table':self.tables.append(self.active);self.active=None
def inspect(x):
    p=Tables();p.feed(x['html']);p.close();assert p.tables==x['tables']
    for t in x['tables']:
        assert '\n'.join([t['caption'],'\t'.join(t['headers']),*['\t'.join(r) for r in t['rows']]]) in x['text']
    for k in ('html','text'):assert x['hashes'][k]==sha(x[k].encode())
    assert x['hashes']['machine']==sha(canon(x['machine']))
    assert x['machine']['combined_score'] is None
    return len(p.tables),sum(len(t['rows']) for t in p.tables)
def projection(p):
    m=p['machine'];m.pop('source_pins');m['grid'].pop('receipt_sha256');m['capacity'].pop('receipt_sha256');return m
def run():
    for n,h in PINS.items():
        p=ROOT/n;assert p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h
    node=shutil.which('node');assert node
    def cli(raw):
        py=subprocess.run([sys.executable,'-B',str(ROOT/'portable_lattice/l19/variable-report/report.py')],cwd=ROOT,input=raw,capture_output=True,timeout=20,env={'PATH':os.defpath,'PYTHONPATH':str(ROOT)})
        js=subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=20)
        return py,js
    def ts(i):return '2026-01-01T00:00:%02dZ'%i
    sample=json.loads((HERE/'example.json').read_text());cases=[sample,
       {'grid':{'start':ts(0),'end':ts(0),'step_seconds':1,'sources':[{'source_id':'<script> & "\n\x00😀','observations':[]}]},'capacity':{'window':[0,0],'intervals':[],'schedule':[]}},
       {'grid':{'start':ts(0),'end':ts(2),'step_seconds':1,'sources':[{'source_id':'x','observations':[ts(0)]}]},'capacity':{'window':[-2147483648,2147483647],'intervals':[{'id':'x','start':-2147483648,'end':2147483647,'weight':2147483647}],'schedule':[]}}]
    rng=random.Random(192026)
    for i in range(128):
        end=rng.randrange(0,20);sources=[{'source_id':f'{i}-{j}-雪<>&\n','observations':[ts(rng.randrange(0,23)) for _ in range(rng.randrange(20))]} for j in range(1+rng.randrange(4))]
        intervals=[]
        for j in range(rng.randrange(12)):
            a,b=sorted([rng.randrange(-3,25),rng.randrange(-3,25)]);intervals.append(dict(id=f'i{j}',start=a,end=b,weight=rng.randrange(5)))
        schedule=[dict(start=t,end=t+1,capacity=rng.randrange(6)) for t in range(end) if rng.randrange(3)]
        cases.append({'grid':dict(start=ts(0),end=ts(end),step_seconds=rng.randrange(1,5),sources=sources),'capacity':dict(window=[0,end],intervals=intervals,schedule=schedule)})
    records=[];nt=nr=0
    for i,req in enumerate(cases):
        raw=canon(req);p,j=cli(raw);assert p.returncode==j.returncode==0 and not p.stderr and not j.stderr,(i,p.stderr,j.stderr)
        a,b=json.loads(p.stdout),json.loads(j.stdout);assert projection(a)==b['machine'],i
        t,r=inspect(b);nt+=t;nr+=r
        records.append({'case':i,'input_sha256':sha(raw),'python_stdout_sha256':sha(p.stdout),'node_stdout_sha256':sha(j.stdout),'machine_projection_sha256':sha(canon(b['machine']))})
    bad=[b'{"x":1.0}',b'{"x":1,"x":2}',b'\xff',b' '*1048577,canon({'grid':{},'capacity':{}})]
    for raw in bad:
        p,j=cli(raw);assert p.returncode==j.returncode==2 and not p.stdout and not j.stdout and p.stderr==j.stderr
    return {'status':'PASS','actual_both_cli_positive_cases':len(cases),'generated_cases':128,'negative_matching_refusals':len(bad),'independent_html_text_tables':nt,'independent_rows':nr,'cases':records}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
