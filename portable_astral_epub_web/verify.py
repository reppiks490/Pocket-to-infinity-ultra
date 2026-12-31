import sys,json,base64,hashlib,io,zipfile
from xml.etree import ElementTree as ET
from pathlib import Path
from astral_epub_web_ops import book
cases=[];route='doc.epub_create'
X='{http://www.w3.org/1999/xhtml}';O='{http://www.idpf.org/2007/opf}';D='{http://purl.org/dc/elements/1.1/}';C='{urn:oasis:names:tc:opendocument:xmlns:container}'
def norm(s):return s.replace('\r\n','\n').replace('\r','\n')
def check(t,c,author=''):
 args={'title':t,'chapters':c,'author':author};r=book(args)
 raw=base64.b64decode(r['file']['base64'],validate=True);assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=[f'c{i}.xhtml' for i in range(1,len(c)+1)]
  assert z.namelist()==['mimetype','META-INF/container.xml']+names+['nav.xhtml','book.opf']
  assert z.testzip() is None and all(i.compress_type==0 and i.date_time==(2000,1,1,0,0,0) and not i.extra for i in z.infolist())
  assert z.infolist()[0].header_offset==0 and z.read('mimetype')==b'application/epub+zip'
  container=ET.fromstring(z.read('META-INF/container.xml'));assert container.find(C+'rootfiles').find(C+'rootfile').attrib['full-path']=='book.opf'
  opf=ET.fromstring(z.read('book.opf'));m=opf.find(O+'metadata');assert opf.attrib['version']=='3.0' and opf.attrib['unique-identifier']=='uid'
  assert m.find(D+'title').text==t and m.find(D+'language').text=='en'
  assert (m.find(D+'creator').text if m.find(D+'creator') is not None else '')==author
  expected_uid=hashlib.sha256(json.dumps([t,author,[[h,norm(b)] for h,b in c]],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
  assert m.find(D+'identifier').text==expected_uid
  assert [v.attrib['href'] for v in opf.find(O+'manifest')]==['nav.xhtml']+names
  assert [v.attrib['idref'] for v in opf.find(O+'spine')]==[f'c{i}' for i in range(1,len(c)+1)]
  nav=ET.fromstring(z.read('nav.xhtml'));assert [(a.attrib['href'],a.text) for a in nav.iter(X+'a')]==[(n,h) for n,(h,_) in zip(names,c)]
  for n,(h,b) in zip(names,c):
   root=ET.fromstring(z.read(n));assert root.find(X+'head').find(X+'title').text==h
   body=root.find(X+'body');assert [(x.tag,x.text or '') for x in body]==[(X+'h1',h)]+[(X+'p',line) for line in norm(b).split('\n')]
   assert not any(x.tag in (X+'script',X+'iframe',X+'img',X+'a') for x in root.iter())
 assert r['chapters']==len(c) and r['first']==c[0][0]
 cases.append({'route':route,'arguments':args,'status':'EXECUTED','result':r})
samples=['Café & <notes> 🌱','研究資料','مرحبا بالعالم','  A  B  ','A\tB','Line 1\n\nLine 2','Line 1\r\nLine 2','Line 1\rLine 2','Quote " and apostrophe \'','<script>literal text</script>','Line\u2028separator','𐀀 & text']
for i in range(400):
 s=samples[i%len(samples)];check('Book '+str(i),[['Chapter '+str(i),s],['Results','Sample '+str(i)]],'Editor' if i%2 else '')
check('x'*120,[['chapter','b'*2000]])
check('Full contents',[[f'Part {i}','Hello'] for i in range(24)])
check('Lines',[['Part','\n'.join(['x']*128)]])
bad=[
{'title':'','chapters':[['a','b']],'author':''},
{'title':'x'*121,'chapters':[['a','b']],'author':''},
{'title':'a\n','chapters':[['a','b']],'author':''},
{'title':'x','chapters':[],'author':''},
{'title':'x','chapters':[['a','b']]*25,'author':''},
{'title':'x','chapters':[['a','']],'author':''},
{'title':'x','chapters':[['a\n','b']],'author':''},
{'title':'x','chapters':[['a','b\0']],'author':''},
{'title':'x','chapters':[['a','b'*2001]],'author':''},
{'title':'x','chapters':[['a','b'*2000]]*5,'author':''},
{'title':'x','chapters':[['a','x\n'*129]],'author':''},
{'title':'x','chapters':[['a','b','c']],'author':''},
{'title':'x','chapters':[['a',2]],'author':''},
{'title':'x','chapters':[['a','b']],'author':2},
{'title':'x','chapters':[['a','b']],'author':'x\t'},
{'title':'x','chapters':[['a','b']],'author':'','extra':1},
{'title':'x','chapters':[['a','b']]},
{'title':'x','chapters':{'a':'b'},'author':''},
{'title':'x','chapters':[['a','b\uffff']],'author':''},
]
for a in bad:
 try:book(a)
 except ValueError:pass
 else:raise AssertionError(('not refused',a))
 cases.append({'route':route,'arguments':a,'status':'REFUSED'})
Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/epub-cases.json').write_text(json.dumps(cases,ensure_ascii=False))
print({'positive':len(cases)-len(bad),'refused':len(bad),'actual_zip_xml_readback':True})
