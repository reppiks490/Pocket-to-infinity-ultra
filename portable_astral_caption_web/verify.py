"""Independent known output and format readback tests for synthetic spoken-text cues."""
from astral_caption_web_ops import OPERATIONS
import base64,hashlib,html,json,random,re,sys
from fractions import Fraction
rng=random.Random(590)
cases=[]
def add(route,a,expect=None):
 status='REFUSED' if expect is None else 'EXECUTED'
 try:r=OPERATIONS[route](a)
 except (ValueError,TypeError,KeyError,OverflowError):r=None
 assert (r is None)==(expect is None),(route,a,r)
 if r is not None:
  if 'file' in r:
   raw=base64.b64decode(r['file']['base64'],validate=True)
   assert r['bytes']==len(raw) and r['sha256']==hashlib.sha256(raw).hexdigest()
   expect(r,raw.decode('utf-8'))
  else:assert r==expect,(route,a,r,expect)
 cases.append({'route':route,'arguments':a,'status':status,'result':r})
def stamp(t,sep=','):
 h,t=divmod(t,3600000);m,t=divmod(t,60000);s,t=divmod(t,1000)
 return '%02d:%02d:%02d%s%03d'%(h,m,s,sep,t)
def raw_srt(rows):
 return '\n\n'.join('%d\n%s --> %s\n%s'%(i,stamp(s),stamp(e),t) for i,(s,e,t) in enumerate(rows,1))+'\n'
def parse_artifact(raw,sep=',',align=None):
 if sep=='.':
  assert raw.startswith('WEBVTT\n\n');raw=raw[8:]
 out=[]
 for i,b in enumerate(raw.rstrip('\n').split('\n\n'),1):
  l=b.split('\n')
  if sep==',':assert l.pop(0)==str(i)
  timing=l.pop(0)
  if align:assert timing.endswith(' align:'+align);timing=timing[:-len(' align:'+align)]
  def ms(x):
   assert len(x)==12 and x[8]==sep
   h,m,s,f=map(int,re.split(r'[:,.]',x));return h*3600000+m*60000+s*1000+f
  s,e=map(ms,timing.split(' --> '));t='\n'.join(l)
  out.append([s,e,html.unescape(t) if sep=='.' else t])
 return out
def srt_check(r,raw,rows):
 assert r['file']['name']=='subtitles.srt' and r['file']['mime']=='application/x-subrip'
 assert parse_artifact(raw)==rows and r['count']==len(rows) and r['lastEndMs']==rows[-1][1]
def vtt_check(r,raw,rows,align):
 assert r['file']['name']=='track.vtt' and r['file']['mime']=='text/vtt'
 assert parse_artifact(raw,'.',align)==rows and r['firstTime']==stamp(rows[0][0],'.')
 assert '<' not in raw and '>' not in raw.replace('-->','')
def retime_check(r,raw,rows):
 srt_check(r,raw,rows);assert r['firstStartMs']==rows[0][0]
def audit_expected(rows,m,w,d):
 overlap=[i+1 for i,(s,e,t) in enumerate(rows) if any(p[1]>s for p in rows[:i])]
 brief=[i+1 for i,(s,e,t) in enumerate(rows) if e-s<d]
 fast=[i+1 for i,(s,e,t) in enumerate(rows) if Fraction(len(t),e-s)*1000>Fraction(m)]
 wide=[i+1 for i,(s,e,t) in enumerate(rows) if max(map(len,t.split('\n')))>w]
 return dict(overlap=overlap,brief=brief,longLine=wide,fast=fast,flagged=sorted(set(overlap+brief+wide+fast)))
for i in range(100):
 start=rng.randint(0,2000000);end=start+rng.randint(500,4000)
 rows=[[start,end,rng.choice(['First sentence','Café 🙂','One\nTwo','A & B'])],[end+rng.randint(-400,300),end+5000,'Next line']]
 base=raw_srt(rows)
 add('caption.srt_create',{'cues':rows},lambda r,raw:srt_check(r,raw,rows))
 add('caption.srt_read',{'text':('\ufeff'+base.replace('\n','\r\n')) if i%2 else base},dict(count=2,cues=rows,durationMs=max(x[1] for x in rows)-rows[0][0]))
 align=rng.choice(['start','end','center','left','right'])
 vrows=[[rows[0][0],rows[0][1],'Literal <sample> & text'],rows[1]]
 add('caption.webvtt',{'cues':vrows,'align':align},lambda r,raw:vtt_check(r,raw,vrows,align))
 scale=rng.choice([0.25,0.5,1,1.25,1.5,2]);off=rng.randint(0,500)
 rr=[[round(Fraction(s)*Fraction(scale))+off,round(Fraction(e)*Fraction(scale))+off,t] for s,e,t in rows]
 add('caption.retime',{'text':base,'offsetMs':off,'scale':scale},lambda r,raw:retime_check(r,raw,rr))
 m,w,d=rng.choice([8,12.5,18,25]),rng.randint(2,12),rng.randint(100,5000)
 add('caption.audit',{'cues':rows,'maxCps':m,'maxWidth':w,'minMs':d},audit_expected(rows,m,w,d))
for route,a in [
 ('caption.srt_create',{'cues':[[0,100,'<not literal>']]}),
 ('caption.srt_create',{'cues':[[0,100,'bad --> marker']]}),
 ('caption.srt_create',{'cues':[[20,30,'A'],[1,10,'B']]}),
 ('caption.srt_create',{'cues':[[0,1,'A']]*129}),
 ('caption.srt_read',{'text':'1\n00:99:00,000 --> 00:00:01,000\nBad'}),
 ('caption.srt_read',{'text':'not numbered\n00:00:00,000 --> 00:00:01,000\nA'}),
 ('caption.srt_read',{'text':'1\n00:00:00,000 --> 00:00:01,000\n\n'}),
 ('caption.webvtt',{'cues':[[0,10,'A']],'align':'unknown'}),
 ('caption.webvtt',{'cues':[[0,10,'\x00']],'align':'center'}),
 ('caption.retime',{'text':raw_srt([[0,1000,'A']]),'offsetMs':-1,'scale':1}),
 ('caption.retime',{'text':raw_srt([[0,1,'A']]),'offsetMs':0,'scale':0.01}),
 ('caption.retime',{'text':raw_srt([[0,1000,'A']]),'offsetMs':0,'scale':False}),
 ('caption.audit',{'cues':[[0,10,'A']],'maxCps':0,'maxWidth':4,'minMs':200}),
 ('caption.audit',{'cues':[[0,10,'A']],'maxCps':10,'maxWidth':0,'minMs':200})
 ]+[(r,{}) for r in OPERATIONS]:add(route,a)
if '--standalone' not in sys.argv:
 from pocket_executor import Executor
 e=Executor(http=lambda *a,**k:(_ for _ in ()).throw(AssertionError('network blocked')))
 for c in cases:
  r=e.run(c['route'],c['arguments'],'execute');assert r['status']==c['status'],(c,r)
  if c['status']=='EXECUTED':assert r['result']==c['result'],(c,r)
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
