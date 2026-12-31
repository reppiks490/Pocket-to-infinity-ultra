import sys,json,base64,hashlib,calendar,datetime,subprocess,re
from html.parser import HTMLParser
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from astral_print_web_ops import OPERATIONS
cases=[]
def check(route,args,independent):
 r=OPERATIONS[route](args)
 raw=base64.b64decode(r['file']['base64'],validate=True);assert hashlib.sha256(raw).hexdigest()==r['sha256'] and len(raw)==r['bytes']
 independent(raw,r);cases.append({'route':route,'arguments':args,'status':'EXECUTED','result':r})
class CalendarParser(HTMLParser):
 def __init__(self):super().__init__();self.data=[];self.row=None;self.cell=None;self.script=False;self.body=False
 def handle_starttag(self,t,attrs):
  if t=='tbody':self.body=True
  if t in ('script','iframe','object','img','a'):self.script=True
  if self.body and t=='tr':self.row=[]
  if self.body and t=='td':self.cell=''
 def handle_endtag(self,t):
  if self.body and t=='td':self.row.append(self.cell);self.cell=None
  if self.body and t=='tr':self.data.append(self.row);self.row=None
  if t=='tbody':self.body=False
 def handle_data(self,s):
  if self.cell is not None:self.cell+=s
def month(y,m,notes):
 def verify(raw,r):
  q=CalendarParser();q.feed(raw.decode());assert not q.script
  start=datetime.date(y,m,1);days=(datetime.date(y,m,calendar.monthrange(y,m)[1])-start).days+1
  expected=['']*start.weekday()+[str(i)+notes.get(str(i),'') for i in range(1,days+1)];expected+=['']*((-len(expected))%7)
  assert r['days']==days and r['weeks']==len(expected)//7
  assert [x for row in q.data for x in row]==expected and all(len(row)==7 for row in q.data)
 check('print.month',{'year':y,'month':m,'events':notes},verify)
for y in [1,4,99,100,400,1582,1600,1700,1800,1899,1900,1999,2000,2024,2026,2099,2100,2400,9999]:
 for m in range(1,13):
  mo=calendar.monthrange(y,m)[1];month(y,m,{'1':'& <b>literal</b> 🌱',str(mo):"review's end"})
def pdf(t,p,expected_pages=None,expected_lines=None,contains=None):
 def verify(raw,r):
  x=int(re.search(rb'startxref\n(\d+)',raw).group(1));assert raw[x:x+4]==b'xref'
  rows=raw[x:].splitlines();total=int(rows[1].split()[1]);assert total==4+2*r['pages']
  for i,row in enumerate(rows[3:2+total],1):
   off=int(row[:10]);assert raw[off:].startswith(f'{i} 0 obj\n'.encode())
  for m in re.finditer(rb'<< /Length (\d+) >>\nstream\n',raw):assert raw[m.end()+int(m.group(1)):].startswith(b'endstream')
  out=subprocess.run(['pdftotext','-','-'],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout.decode('utf-8')
  assert out.count('\x0c')==r['pages'] and t in out
  if contains is not None:assert contains in out,(contains,out)
  if expected_pages is not None:assert r['pages']==expected_pages
  if expected_lines is not None:assert r['lines']==expected_lines
 check('doc.pdf_create',{'title':t,'paragraphs':p},verify)
for i in range(100):
 t='Report '+str(i);v='Research café € “quoted” '+str(i);pdf(t,[v],1,1,v)
for i in range(1,87):
 p=['\n'.join(['line '+str(j) for j in range(i)])];pdf('Page boundaries',p,(i+42)//43,i,'line 0')
pdf('Wrapping',['word '*50],1,4,'word word')
pdf('Literal syntax',['Research (x) /Name [test]'],1,1,'Research (x) /Name [test]')
pdf('Long tokens',['a'*156],1,2,'a'*78)
bad=[
('print.month',{'year':0,'month':1,'events':{}}),('print.month',{'year':True,'month':1,'events':{}}),('print.month',{'year':1900,'month':2,'events':{'29':'x'}}),('print.month',{'year':2000,'month':13,'events':{}}),('print.month',{'year':2024,'month':2,'events':{'01':'x'}}),('print.month',{'year':2024,'month':2,'events':{'1':'x'*61}}),('print.month',{'year':2024,'month':2,'events':{'1':'a\n'}}),('print.month',{'year':2024,'month':2,'events':[]}),('print.month',{'year':2024,'month':2,'events':{'1':3}}),
('doc.pdf_create',{'title':'','paragraphs':['abc']}),('doc.pdf_create',{'title':'x'*43,'paragraphs':['abc']}),('doc.pdf_create',{'title':'Emoji','paragraphs':['🌱']}),('doc.pdf_create',{'title':'Bad\nTitle','paragraphs':['abc']}),('doc.pdf_create',{'title':'Report','paragraphs':[]}),('doc.pdf_create',{'title':'Report','paragraphs':['a\r']}),('doc.pdf_create',{'title':'Report','paragraphs':['a'*2001]}),('doc.pdf_create',{'title':'Report','paragraphs':[('x\n'*900)+'x',('x\n'*200)+'x']}),('doc.pdf_create',{'title':'Report','paragraphs':['abc'],'extra':1})]
for route,a in bad:
 try:OPERATIONS[route](a)
 except ValueError:pass
 else:raise AssertionError((route,'not refused'))
 cases.append({'route':route,'arguments':a,'status':'REFUSED'})
Path(sys.argv[1] if len(sys.argv)>1 else 'print-cases.json').write_text(json.dumps(cases,ensure_ascii=False))
print({'positive':len(cases)-len(bad),'refused':len(bad),'independent_pdf_reader':True,'html_parser':True})
