"""Independent artifact structure and literal readback tests, synthetic content only."""
from document_ops import OPERATIONS
import base64,csv,hashlib,io,json,random,re,sys,xml.etree.ElementTree as ET
from html.parser import HTMLParser
rng=random.Random(157);cases=[]
class Parser(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.tags=[];self.text=[];self.cells=[];self.cell=None
 def handle_starttag(self,tag,attrs):
  self.tags.append((tag,dict(attrs)))
  if tag in ('td','th'):self.cell=''
 def handle_data(self,data):
  self.text.append(data)
  if self.cell is not None:self.cell+=data
 def handle_endtag(self,tag):
  if tag in ('td','th'):self.cells.append(self.cell);self.cell=None
def add(route,a,check=None):
 status='EXECUTED' if check else 'REFUSED'
 try:x=OPERATIONS[route](a)
 except (ValueError,TypeError,KeyError,OverflowError):x=None
 assert (x is not None)==bool(check),(route,a,x)
 if x:
  raw=base64.b64decode(x['file']['base64'],validate=True);assert x['bytes']==len(raw) and x['sha256']==hashlib.sha256(raw).hexdigest()
  check(x,raw)
 cases.append({'route':route,'arguments':a,'status':status,'result':x})
def check_opml(x,raw,topics,title):
 root=ET.fromstring(raw);assert root.tag=='opml' and root.attrib=={'version':'2.0'} and root.find('head/title').text==title
 got=[]
 def walk(parent,d):
  for q in parent:
   assert q.tag=='outline' and set(q.attrib)=={'text'};got.append([d,q.attrib['text']]);walk(q,d+1)
 walk(root.find('body'),0);assert got==topics
 assert x['topics']==len(topics) and x['roots']==sum(d==0 for d,t in topics) and x['levels']==1+max(d for d,t in topics)
def htmlparser(raw):
 p=Parser();p.feed(raw.decode())
 assert not any(t in ('script','iframe','object','form','img','link','a') or any(k.startswith('on') for k in a) for t,a in p.tags)
 assert any(t=='meta' and a.get('http-equiv')=='Content-Security-Policy' and "default-src 'none'" in a.get('content','') for t,a in p.tags)
 return p
def check_slides(x,raw,title,slides):
 p=htmlparser(raw);assert p.text.count(title)>=2
 assert sum(t=='section' for t,a in p.tags)==len(slides) and sum(t=='li' for t,a in p.tags)==sum(len(s)-1 for s in slides)
 for row in slides:
  assert all(s in p.text for s in row)
 assert x['slides']==len(slides)+1 and x['bullets']==sum(len(s)-1 for s in slides)
def check_web(x,raw,headers,rows):
 p=htmlparser(raw);assert p.cells==headers+[str(v) if v is not None else '' for row in rows for v in row]
 assert all(a.get('scope')=='col' for t,a in p.tags if t=='th') and x['cells']==len(rows)*len(headers)
def check_rtf(x,raw,body):
 s=raw.decode('ascii');assert s.startswith(r'{\rtf1\ansi\uc1') and s.endswith('}') and x['paragraphs']==len(body)
 # Plain-content scanner: verify all emitted content controls only those fixed in the template.
 assert not re.search(r'(?<!\\)\\(?:object|field|pict|filetbl|htmltag)(?![A-Za-z])',s)
 # Check UTF-16 and literal delimiter escaping using independently decoded signed code units.
 assert s.count(r'\par ')==len(body)+1
 if any('🙂' in v for v in body):assert r'\u-10179?\u-8638?' in s
 if any('{' in v for v in body):assert r'\{' in s
def check_csv(x,raw,headers,rows,delim,bom):
 assert raw.startswith(b'\xef\xbb\xbf')==bom
 read=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),delimiter={'comma':',','semicolon':';','tab':'\t'}[delim]))
 expect=[headers]+[[str(v) if v is not None else '' for v in row] for row in rows]
 # Synthetic literal cells only, explicit known safe prefix mapping.
 expected_protected=0
 for row in expect:
  for i,v in enumerate(row):
   if v in ['=literal','+label','-label','@label','\tstart','＝label']:
    row[i]="'"+v;expected_protected+=1
 assert read==expect,(read,expect);assert x['protected']==expected_protected
samples=['Alpha','A & B','<literal>','Quote " text',"It's fine",'🙂','café','中文','{braces}','Back\\slash']
for i in range(80):
 topic=[[0,rng.choice(samples)],[1,rng.choice(samples)],[2,rng.choice(samples)],[0,rng.choice(samples)]];title=rng.choice(samples)
 add('doc.opml_create',{'topics':topic,'title':title},lambda x,raw:check_opml(x,raw,topic,title))
 slides=[[rng.choice(samples),rng.choice(samples),rng.choice(samples)],[rng.choice(samples),rng.choice(samples)]]
 add('doc.slide_deck',{'title':title,'slides':slides},lambda x,raw:check_slides(x,raw,title,slides))
 h=['Item','Quantity'];r=[[rng.choice(samples),rng.randint(-1000,1000)],[rng.choice(samples),None],[rng.choice(samples),True]]
 add('doc.web_table',{'title':title,'headers':h,'rows':r},lambda x,raw:check_web(x,raw,h,r))
 body=['Literal {braces} '+rng.choice(samples),'Unicode 🙂 café']
 add('doc.rtf_create',{'recipient':'Project','body':body,'sender':'Team','address':''},lambda x,raw:check_rtf(x,raw,body))
 r=[[rng.choice(['=literal','+label','-label','@label','\tstart','＝label']),rng.randint(-1000,1000)],[rng.choice(samples),None],[rng.choice(samples),True]]
 d=rng.choice(['comma','semicolon','tab']);bom=rng.choice([True,False])
 add('doc.delimited_file',{'headers':h,'rows':r,'delimiter':d,'bom':bom},lambda x,raw:check_csv(x,raw,h,r,d,bom))
for route,a in [
 ('doc.opml_create',{'topics':[[1,'bad']],'title':'x'}),('doc.opml_create',{'topics':[[0,'x'],[2,'bad']],'title':'x'}),('doc.opml_create',{'topics':[[0,'line\nbreak']],'title':'x'}),
 ('doc.rtf_create',{'recipient':'','body':['hi'],'sender':'Team','address':''}),('doc.rtf_create',{'recipient':'Team','body':[],'sender':'Project','address':''}),('doc.rtf_create',{'recipient':'Team','body':['x'*1001],'sender':'Project','address':''}),
 ('doc.slide_deck',{'title':'x','slides':[['heading']]}),('doc.slide_deck',{'title':'x','slides':[['heading','x'*61]]}),
 ('doc.web_table',{'title':'x','headers':['a','a'],'rows':[[1,2]]}),('doc.web_table',{'title':'x','headers':['a'],'rows':[[1.5]]}),('doc.web_table',{'title':'x','headers':['a'],'rows':[[1,2]]}),
 ('doc.delimited_file',{'headers':['a'],'rows':[[1]],'delimiter':'pipe','bom':False}),('doc.delimited_file',{'headers':['a'],'rows':[['\x00']],'delimiter':'comma','bom':False}),
 ]+[(r,{}) for r in OPERATIONS]:add(route,a)
if len(sys.argv)>1:open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
