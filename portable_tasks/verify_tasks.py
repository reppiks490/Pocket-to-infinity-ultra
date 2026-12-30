"""Three fixed end-to-end synthetic tasks via one reviewed local MCP session."""
import argparse,base64,csv,hashlib,io,json,math,os,pathlib,queue,subprocess,sys,tempfile,threading,zipfile
import xml.etree.ElementTree as ET
from docx import Document
from openpyxl import load_workbook
from PIL import Image

ROOT=pathlib.Path(__file__).resolve().parents[1]
GATEWAY=ROOT/'portable_unified/unified.py'
REQUIRED=frozenset({
 'exchange.jsonl_create','exchange.jsonl_read','ultra.logistics.replenish',
 'ultra.validation.point','pocket_native_workbook_chart','doc.xlsx_read','doc.delimited_file',
 'pocket_native_pdf','ultra.synthesis.from_intervals','ultra.synthesis.paule_mandel',
 'pocket_native_plot_forest','pocket_native_docx','doc.odt_create','doc.odt_read',
 'ultra.stroke.smooth','ultra.stroke.inspect','ultra.stroke.sample',
 'pocket_native_drawing','pocket_native_png_audit','pocket_native_png_compare'
})
MAX_RESPONSE=6_000_000
def digest(b):return hashlib.sha256(b).hexdigest()
def data_hash(x):return digest(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())
def check(x,label):
    if not x:raise AssertionError(label)
def near(a,b):return math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
def b64(s):return base64.b64decode(s,validate=True)

class Client:
    def __init__(self,work,env=None):
        self.id=0;self.calls=[];self.refusals=[];self.names=set()
        self.process=subprocess.Popen([sys.executable,'-I','-B',str(GATEWAY),'mcp'],cwd=work,
            env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        self.lines=queue.Queue(maxsize=1)
        self.reader=threading.Thread(target=self.read,daemon=True);self.reader.start()
    def read(self):
        try:
            while True:
                line=self.process.stdout.readline(MAX_RESPONSE+1)
                self.lines.put(line)
                if not line or len(line)>MAX_RESPONSE:return
        except OSError:return
    def send(self,msg):
        self.process.stdin.write(json.dumps(msg,ensure_ascii=False,allow_nan=False).encode()+b'\n')
        self.process.stdin.flush()
    def request(self,method,params):
        self.id+=1;self.send({'jsonrpc':'2.0','id':self.id,'method':method,'params':params})
        try:line=self.lines.get(timeout=55)
        except queue.Empty:raise RuntimeError('Local MCP reply timed out') from None
        check(0<len(line)<=MAX_RESPONSE,'reply size or unexpected EOF')
        r=json.loads(line);check(r.get('id')==self.id and r.get('jsonrpc')=='2.0','reply identity');return r
    def initialize(self):
        r=self.request('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'pocket-fixed-task-check','version':'1'}})
        check(r['result']['serverInfo']['name']=='pocket-ultra-unified','server identity')
        self.send({'jsonrpc':'2.0','method':'notifications/initialized'})
        actual=self.request('tools/list',{})['result']['tools']
        expected=[r for records in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in records]
        check(actual==expected,'exact descriptor set')
        self.names={r['name'] for r in actual}
        check(REQUIRED<=self.names and len(self.names)==len(expected),'required tool inventory')
    def take(self,n,args):
        check(n in REQUIRED and n in self.names,'fixed task route')
        r=self.request('tools/call',{'name':n,'arguments':args})
        check('result' in r and r['result']['isError'] is False,('tool refused',n,r.get('error')))
        value=json.loads(r['result']['content'][0]['text'])
        check(type(value) is dict,'result must be an object')
        self.calls.append({'name':n,'input_sha256':data_hash(args),'output_sha256':data_hash(value)})
        if n.startswith('ultra.'):
            check(value.get('route')==n and value.get('validated_output') is True and len(value.get('result_sha256',''))==64,'validated original result')
            return value['output']
        return value
    def reject(self,n,args,code=None):
        r=self.request('tools/call',{'name':n,'arguments':args})
        check('error' in r and (code is None or r['error']['code']==code),('expected refusal',n,r.get('error')))
        self.refusals.append({'name':n,'code':r['error']['code']})
    def close(self):
        try:self.process.stdin.close();self.process.wait(timeout=5)
        except (BrokenPipeError,subprocess.TimeoutExpired):
            self.process.terminate()
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=5)
        finally:self.process.stdout.close()

def raw(d,style):
    if style=='design':s,h,k=d['data_base64'],d['sha256'],d['bytes']
    elif style=='file':s,h,k=d['file']['base64'],d['sha256'],d['bytes']
    else:raise ValueError('unknown artifact shape')
    blob=b64(s);check(len(blob)==k and digest(blob)==h,'artifact bytes and digest')
    return blob

def safe_zip(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        check(z.testzip() is None,'ZIP CRC')
        check(not any('externalLink' in n or 'vbaProject' in n for n in z.namelist()),'no macro or external links')
        for name in z.namelist():
            if name.endswith('.rels'):
                check(all(x.get('TargetMode')!='External' for x in ET.fromstring(z.read(name))),'external relationship')

def svg(blob):
    check(b'<!DOCTYPE' not in blob and b'<!ENTITY' not in blob,'safe static SVG')
    root=ET.fromstring(blob);check(root.tag=='{http://www.w3.org/2000/svg}svg','SVG root')
    for e in root.iter():
        check(not e.tag.endswith(('script','foreignObject')) and all(not k.lower().startswith('on') and 'href' not in k.lower() and 'url(' not in v.lower() for k,v in e.attrib.items()),'static SVG elements')
    return root

def inventory(c,work,art):
    vendors=[{'name':'Vendor A','fee':2,'bands':[{'minimum':1,'maximum':4,'price':4}]},
             {'name':'Vendor B','fee':5,'bands':[{'minimum':2,'maximum':6,'price':3}]}]
    exported=c.take('exchange.jsonl_create',{'rows':vendors})
    text=raw(exported,'file');art['inventory-input.jsonl']=text
    parsed=c.take('exchange.jsonl_read',{'text':text.decode()})
    check(parsed['rows']==vendors and not parsed['incompleteLines'],'JSONL -> exact vendor records')
    plan=c.take('ultra.logistics.replenish',{'vendors':[{k:v for k,v in row.items() if k!='name'} for row in parsed['rows']],'demand':7})
    # Enumerate a distinct tiny exact search (not imported from the optimizer).
    feasible=[(2+4*x+5+3*(7-x),x,7-x) for x in range(1,5) if 2<=7-x<=6]
    cost,x,y=min(feasible)
    check(plan['orders']==[x,y] and plan['costs']==[6,23] and plan['total']==cost==29,'minimum purchase plan')
    actual=[1,5]
    point=c.take('ultra.validation.point',{'actual':actual,'predicted':plan['orders']})
    check(point['errors']==[0,-1] and near(point['mae'],.5) and near(point['wape'],1/6),'actual minus plan discrepancy')
    names=[row['name'] for row in parsed['rows']]
    chart=c.take('pocket_native_workbook_chart',{'title':'Inventory plan','categories':names,'series':[{'name':'Planned','values':plan['orders']},{'name':'Actual','values':actual}]})
    xlsx=raw(chart,'design');safe_zip(xlsx);art['inventory.xlsx']=xlsx
    w=load_workbook(io.BytesIO(xlsx));s=w.active
    check([[s.cell(r,col).value for col in range(1,4)] for r in (2,3)]==[['Vendor A',1,1],['Vendor B',6,5]] and len(s._charts)==1,'independent XLSX cells and chart')
    w.close()
    replay=c.take('doc.xlsx_read',{'data':chart['data_base64']})
    check(replay['rows']==[['Vendor A',1,1],['Vendor B',6,5]] and replay['formula_count']==0,'MCP XLSX output chained to reader')
    csvout=c.take('doc.delimited_file',{'headers':['Vendor','Planned','Actual','Cost'],'rows':[[n,p,a,k] for n,p,a,k in zip(names,plan['orders'],actual,plan['costs'])]})
    blob=raw(csvout,'file');art['inventory.csv']=blob
    check(list(csv.reader(io.StringIO(blob.decode())))==[['Vendor','Planned','Actual','Cost'],['Vendor A','1','1','6'],['Vendor B','6','5','23']],'independent CSV readback')
    line=f"Minimum cost: {plan['total']}. Planned: {sum(plan['orders'])}. Delivered: {sum(actual)}."
    pdf=c.take('pocket_native_pdf',{'title':'Inventory plan report','sections':[{'heading':'Summary','paragraphs':[line,f"Mean absolute error: {point['mae']:.2f}."]}]})
    b=raw(pdf,'design');check(b.startswith(b'%PDF-'),'PDF signature');art['inventory-report.pdf']=b
    p=work/'check-inventory.pdf';p.write_bytes(b)
    out=subprocess.run(['pdftotext',str(p),'-'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15).stdout.decode()
    check(line in out and 'Mean absolute error: 0.50.' in out,'independent PDF text')
    c.reject('ultra.logistics.replenish',{'vendors':[{'fee':1,'bands':[{'minimum':1,'maximum':2,'price':1}]}],'demand':3})
    return {'orders':plan['orders'],'costs':plan['costs'],'total':plan['total'],'delivered':sum(actual),'mae':point['mae'],'wape':round(point['wape'],12),'xlsx_rows':replay['rows']}

def research(c,art):
    z=1.959963984532054
    bounds=[{'label':f'Course {i+1}','low':e-z,'high':e+z} for i,e in enumerate([0,2,4])]
    normalized=c.take('ultra.synthesis.from_intervals',{'studies':bounds,'scale':'additive'})
    studies=normalized['studies']
    check(all(near(s['se'],1) and near(s['effect'],2*i) for i,s in enumerate(studies)),'independent interval inversion')
    estimate=c.take('ultra.synthesis.paule_mandel',{'studies':studies})
    check(near(estimate['effect'],2) and near(estimate['tau2'],3) and near(estimate['se'],math.sqrt(4/3)) and near(estimate['q'],2),'independent synthesis expectation')
    items=[{'label':s['label'],'estimate':s['effect'],'low':b['low'],'high':b['high']} for s,b in zip(studies,bounds)]
    items.append({'label':'Pooled estimate','estimate':estimate['effect'],'low':estimate['ci95'][0],'high':estimate['ci95'][1]})
    plot=c.take('pocket_native_plot_forest',{'title':'Synthetic course results','reference':0,'items':items})
    blob=raw(plot,'file');root=svg(blob);art['research-forest.svg']=blob
    check(plot['crossing']==2 and all(x in {e.text for e in root.iter()} for x in ['Course 1','Course 2','Course 3','Pooled estimate']),'forest labels and interval crossings')
    summary=f"Pooled: {estimate['effect']:.2f}; variance: {estimate['tau2']:.2f}; SE: {estimate['se']:.4f}."
    doc=c.take('pocket_native_docx',{'title':'Synthetic methods report','sections':[{'heading':'Results','paragraphs':[summary,'Synthetic values only; not a real study.']}]})
    b=raw(doc,'design');safe_zip(b);art['research-report.docx']=b
    check(summary in [p.text for p in Document(io.BytesIO(b)).paragraphs],'independent DOCX readback')
    # The smaller exchange reader has a separate input limit; prove it refuses
    # this genuine file rather than pretending all artifact outputs compose.
    check(len(doc['data_base64'])>32768,'generated DOCX exceeds bounded reader input')
    c.reject('doc.docx_read',{'data':doc['data_base64']},-32602)
    odt=c.take('doc.odt_create',{'sections':{'Results':summary,'Limitations':'Synthetic values only; not a real study.'}})
    blob=raw(odt,'file');safe_zip(blob);art['research-report.odt']=blob
    parsed=c.take('doc.odt_read',{'data':odt['file']['base64']})
    check(parsed['headings']==['Limitations','Results'] and parsed['paragraphs']==['Limitations','Synthetic values only; not a real study.','Results',summary],'MCP ODT round trip; canonical map heading order')
    c.reject('ultra.synthesis.from_intervals',{'studies':[{'label':'A','low':0,'high':2},{'label':'B','low':1,'high':2}],'scale':'ratio'})
    return {'effect':round(estimate['effect'],12),'variance':round(estimate['tau2'],12),'se':round(estimate['se'],12),'crossings':plot['crossing'],'report':summary}

def artwork(c,art):
    design=c.take('ultra.stroke.smooth',{'points':[[0,0],[3,4],[6,0]],'tension':0})
    metric=c.take('ultra.stroke.inspect',{'curve':design['curve']})
    check(near(metric['length'],10) and metric['bounds']==[0,0,6,4],'independent triangle polyline length and bounds')
    samples=c.take('ultra.stroke.sample',{'curve':design['curve'],'intervals':4})
    expected=[[0,0],[1.5,2],[3,4],[4.5,2],[6,0]]
    check(near(samples['step'],2.5) and all(near(x,y) for a,b in zip(samples['points'],expected) for x,y in zip(a,b)) and len(samples['points'])==5,'independent equal-distance positions')
    points=[{'x':round(200+100*x,6),'y':round(200+100*y,6)} for x,y in samples['points']]
    args={'width':480,'height':320,'background_color':'#10172a','title':'Mountain line study','strokes':[{'points':points,'weight':12,'color':'#31d5ab','closed':False}]}
    d=c.take('pocket_native_drawing',args)
    e=c.take('pocket_native_drawing',dict(args,strokes=[dict(args['strokes'][0],color='#ef8250')]))
    for key,render in [('mountain',d),('mountain-alt',e)]:
        s,p=b64(render['svg_base64']),b64(render['png_base64'])
        check(digest(s)==render['svg_sha256'] and digest(p)==render['png_sha256'],'raster output hashes')
        root=svg(s);check(root.get('aria-label')==args['title'],'drawing title')
        with Image.open(io.BytesIO(p)) as im:
            im.load();check(im.size==(480,320),'PNG dimensions')
            check(len(im.convert('RGB').getcolors(im.width*im.height))>4,'actual nontrivial drawn pixels')
        art[key+'.svg']=s;art[key+'.png']=p
    audit=c.take('pocket_native_png_audit',{'png_base64':d['png_base64']})
    check(audit['pixels']==480*320 and audit['file_sha256']==digest(art['mountain.png']),'MCP PNG audit matches actual file')
    same=c.take('pocket_native_png_compare',{'left_png_base64':d['png_base64'],'right_png_base64':d['png_base64']})
    different=c.take('pocket_native_png_compare',{'left_png_base64':d['png_base64'],'right_png_base64':e['png_base64']})
    with Image.open(io.BytesIO(art['mountain.png'])) as l,Image.open(io.BytesIO(art['mountain-alt.png'])) as r:
        lb,rb=l.convert('RGBA').tobytes(),r.convert('RGBA').tobytes()
        count=sum(lb[i:i+4]!=rb[i:i+4] for i in range(0,len(lb),4))
    check(same['pixel_identical'] and same['different_pixels']==0 and different['different_pixels']==count and count>0,'independent exact pixel difference')
    larger=c.take('pocket_native_drawing',dict(args,width=640,height=400))
    # Renderer supports this larger image; bounded audit intentionally does not.
    check(larger['width']==640 and larger['height']==400 and digest(b64(larger['png_base64']))==larger['png_sha256'],'larger renderer artifact')
    c.reject('pocket_native_png_audit',{'png_base64':larger['png_base64']},-32602)
    c.reject('ultra.stroke.inspect',{'curve':'M0 0 A1 1 0 0 1 1 1'})
    return {'length':round(metric['length'],9),'samples':points,'png_dimensions':[480,320],'different_pixels':count}

def run(export=False):
    with tempfile.TemporaryDirectory(prefix='pocket-fixed-tasks-') as tmp:
        work=pathlib.Path(tmp);art={};c=Client(work)
        try:
            c.initialize();a=inventory(c,work,art);b=research(c,art);d=artwork(c,art)
            c.reject('unregistered.route',{})
            check(c.request('ping',{})['result']=={},'gateway still alive')
            check({x['name'] for x in c.calls}==REQUIRED,'all fixed task routes executed')
            actual_calls=c.calls;refusals=c.refusals
        finally:c.close()
        # Do not modify the machine environment: new subprocess sees an empty directory on PATH.
        empty=work/'empty-path';empty.mkdir()
        env={'PATH':str(empty),'HOME':str(work),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':str(work)}
        missing=Client(work,env)
        try:
            missing.initialize()
            missing.reject('ultra.stroke.inspect',{'curve':'M0 0 L3 4'},-32001)
            recovered=missing.take('exchange.jsonl_create',{'rows':[{'status':'local Python still available'}]})
            check(json.loads(raw(recovered,'file'))=={'status':'local Python still available'},'unaffected backend still works')
            check(missing.request('ping',{})['result']=={},'missing dependency did not kill gateway')
        finally:missing.close()
        receipt={'scope':'Fixed synthetic tasks, one normal local stdio MCP; separate missing-Node control. No AI model comparison, remote actions or provider calls.',
         'entrypoints':len(c.names),'distinct_task_routes':len(REQUIRED),'successful_calls':len(actual_calls),'missing_dependency_recovery_calls':len(missing.calls),'refusals':len(refusals)+len(missing.refusals),
         'tasks':{'inventory':a,'research':b,'artwork':d},'calls':actual_calls,'refusal_controls':refusals+missing.refusals,
         'artifacts':{name:{'bytes':len(raw),'sha256':digest(raw)} for name,raw in art.items()}}
        if export:
            out=pathlib.Path.cwd()/'pocket-task-results';out.mkdir()
            for name,b in art.items():
                with (out/name).open('xb') as f:f.write(b)
            with (out/'receipt.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2);f.write('\n')
        return receipt
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--export',action='store_true',help='Write verified example artifacts into new pocket-task-results directory; never overwrite.')
    print(json.dumps(run(parser.parse_args().export),indent=2))
