import base64,hashlib,json,platform
from html.parser import HTMLParser
from xml.etree import ElementTree
from document_ops import OPERATIONS
class Extract(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[];self.open=None;self.meta=[]
    def handle_starttag(self,t,a):
        if t in ('title','h1','h2','th','td','li'):self.open=[t,'',dict(a)]
        if t=='meta': self.meta.append(dict(a))
    def handle_data(self,d):
        if self.open is not None:self.open[1]+=d
    def handle_endtag(self,t):
        if self.open is not None and t==self.open[0]: self.tags.append(self.open);self.open=None
def extract_html(raw):
    p=Extract();p.feed(raw.decode('utf-8'));p.close()
    return {'tags':p.tags,'meta':p.meta}
def extract_opml(raw):
    x=ElementTree.fromstring(raw)
    return {'title':x.findtext('./head/title'),'outline':[e.attrib['text'] for e in x.findall('.//outline')]}
cases=[]
def check(name,route,args,expect,extract):
    try:
        out=OPERATIONS[route](args);raw=base64.b64decode(out['file']['base64'],validate=True);actual=extract(raw)
        assert len(raw)==out['bytes'] and hashlib.sha256(raw).hexdigest()==out['sha256']
        cases.append(dict(caseId=name,route=route,args=args,expected=expect,actual=actual,bytes=len(raw),sha256=out['sha256'],result='PASS' if actual==expect else 'FAIL'))
    except ValueError:cases.append(dict(caseId=name,route=route,args=args,expected=expect,actual='refused',result='REFUSED_AS_EXPECTED' if expect=='refused' else 'FAIL'))
meta=[{'charset':'utf-8'},{'name':'viewport','content':'width=device-width, initial-scale=1'},{'http-equiv':'Content-Security-Policy','content':"default-src 'none'; style-src 'unsafe-inline'"}]
title='Café & résumé'
rows=[['e\u0301','x < y'],['雪',''],['\U0001f680',None]]
check('table-order-and-text','doc.web_table',{'title':title,'headers':['Label','Note'],'rows':rows},{'tags':[['title',title,{}],['h1',title,{}],['th','Label',{'scope':'col'}],['th','Note',{'scope':'col'}],['td','e\u0301',{}],['td','x < y',{}],['td','雪',{}],['td','',{}],['td','\U0001f680',{}],['td','',{}]],'meta':meta},extract_html)
check('ordered-slide-headings','doc.slide_deck',{'title':'Plan','slides':[['Étape 1','A & B'],['Étape 2','雪']]},{'tags':[['title','Plan',{}],['h1','Plan',{}],['h2','Étape 1',{}],['li','A & B',{}],['h2','Étape 2',{}],['li','雪',{}]],'meta':meta},extract_html)
check('outline-depth-order','doc.opml_create',{'title':title,'topics':[[0,'A & B'],[1,'雪'],[1,'e\u0301'],[0,'Final']]},{'title':title,'outline':['A & B','雪','e\u0301','Final']},extract_opml)
for name,args in [('duplicate-headers',{'title':title,'headers':['x','x'],'rows':[[1,2]]}),('truncated-row',{'title':title,'headers':['x','y'],'rows':[[1]]}),('empty-title',{'title':'','headers':['x'],'rows':[[1]]})]:check(name,'doc.web_table',args,'refused',extract_html)
check('skipped-outline-depth','doc.opml_create',{'title':'Plan','topics':[[0,'A'],[2,'C']]},'refused',extract_opml)
assert cases[0]['actual']['tags']!=list(reversed(cases[0]['expected']['tags']))
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetCommit='34fd8bfae81ca0920e88520ea5771e2483c74c80',targetBlob='74b01e5ee8423569306ef7664be66ecccd016dad',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),orderCountercontrol=True,cases=cases),indent=2,ensure_ascii=True))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
