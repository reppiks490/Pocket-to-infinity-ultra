import sys,json,base64,hashlib,io,zipfile
from xml.etree import ElementTree as ET
from pathlib import Path
from docx import Document
sys.path.insert(0,str(Path(__file__).resolve().parent))
from astral_office_web_ops import OPERATIONS
cases=[]
def check(route,args,verify):
 r=OPERATIONS[route](args)
 raw=base64.b64decode(r['file']['base64'],validate=True);assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==3;assert all(i.compress_type==0 and i.date_time==(2000,1,1,0,0,0) for i in z.infolist())
  for n in z.namelist():
   if n!='mimetype':
    tree=ET.fromstring(z.read(n));assert not any(x.attrib.get('TargetMode')=='External' for x in tree.iter())
  verify(z,raw,r)
 cases.append({'route':route,'arguments':args,'status':'EXECUTED','result':r})
def norm(s):return s.replace('\r\n','\n').replace('\r','\n')
def docx(t,p,author=''):
 def verify(z,raw,r):
  assert set(z.namelist())=={'_rels/.rels','word/document.xml','[Content_Types].xml'}
  assert r['title']==t and r['paragraphs']==len(p)
  d=Document(io.BytesIO(raw));assert [v.text for v in d.paragraphs]==[t]+([author] if author else [])+[norm(x) for x in p]
  assert d.paragraphs[0].runs[0].bold and d.paragraphs[0].runs[0].font.size.pt==24
 check('doc.docx_create',{'title':t,'paragraphs':p,'author':author},verify)
def odt(sections):
 xns='{urn:oasis:names:tc:opendocument:xmlns:text:1.0}';ons='{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'
 def text(x):
  out=x.text or ''
  for c in x:
   if c.tag==xns+'s':out+=' '*int(c.attrib[xns+'c'])
   elif c.tag==xns+'tab':out+='\t'
   else:raise AssertionError(c.tag)
   out+=c.tail or ''
  return out
 def verify(z,raw,r):
  assert z.namelist()==['mimetype','META-INF/manifest.xml','content.xml'];assert z.read('mimetype')==b'application/vnd.oasis.opendocument.text'
  tree=ET.fromstring(z.read('content.xml'));items=tree.find(ons+'body').find(ons+'text')
  expected=[];count=0
  for k,v in sections.items():
   expected.append(('h',k))
   for p in norm(v).split('\n'):expected.append(('p',p));count+=1
  assert [(x.tag.split('}')[-1],text(x)) for x in items]==expected
  assert r['sections']==len(sections) and r['paragraphs']==count
 check('doc.odt_create',{'sections':sections},verify)
samples=['Café & <notes> 🌱','研究資料','مرحبا بالعالم','A  B','Leading  spaces  ','A\tB','Line 1\nLine 2','Line 1\r\nLine 2','Line 1\rLine 2','Quote " and apostrophe \'']
for i in range(200):
 s=samples[i%len(samples)];docx('Report '+str(i),[s,'Second paragraph '+str(i)],'Editorial team' if i%2 else '')
 odt({'Section '+str(i):s,'Results':'  sample '+str(i)+'\tend  '})
docx('Max paragraphs',['Sample '+str(x) for x in range(64)])
docx('Long title '+'x'*109,['a'*1200])
odt({'Section '+str(i):'Text' for i in range(32)})
odt({'Lines':'\n'.join('x' for _ in range(128))})
bad=[
('doc.docx_create',{'title':'','paragraphs':['x'],'author':''}),('doc.docx_create',{'title':'x'*121,'paragraphs':['x'],'author':''}),('doc.docx_create',{'title':'a\n','paragraphs':['x'],'author':''}),('doc.docx_create',{'title':'a','paragraphs':[],'author':''}),('doc.docx_create',{'title':'a','paragraphs':[''],'author':''}),('doc.docx_create',{'title':'a','paragraphs':['x\0'],'author':''}),('doc.docx_create',{'title':'a','paragraphs':['x'*1201],'author':''}),('doc.docx_create',{'title':'a','paragraphs':['x']*65,'author':''}),('doc.docx_create',{'title':'a','paragraphs':['x'*1000]*9,'author':''}),('doc.docx_create',{'title':'a','paragraphs':['x\n'*129],'author':''}),('doc.docx_create',{'title':'a','paragraphs':['x'],'author':'','unexpected':1}),
('doc.odt_create',{'sections':{}}),('doc.odt_create',{'sections':[]}),('doc.odt_create',{'sections':{'1':'x'}}),('doc.odt_create',{'sections':{'a':'x'*2001}}),('doc.odt_create',{'sections':{'a':'x\n'*129}}),('doc.odt_create',{'sections':{'a':'\0'}}),('doc.odt_create',{'sections':{'a':2}}),('doc.odt_create',{'sections':{str(x)+' section':'x' for x in range(33)}}),('doc.odt_create',{'sections':{'a':'x'},'extra':1})]
for route,a in bad:
 try:OPERATIONS[route](a)
 except ValueError:pass
 else:raise AssertionError((route,'not refused'))
 cases.append({'route':route,'arguments':a,'status':'REFUSED'})
Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/office-cases.json').write_text(json.dumps(cases,ensure_ascii=False))
print({'positive':len(cases)-len(bad),'refused':len(bad),'actual_docx_reader':True,'odt_xml_readback':True})
