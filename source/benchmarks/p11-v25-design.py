import base64, json, math, random, xml.etree.ElementTree as ET
from pocket_executor import Executor
from workflow import run_workflow
rng=random.Random(819);e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('no network')));ex=json.load(open('galaxy/examples.json'));C='design.chart';D='design.drawing';ns={'s':'http://www.w3.org/2000/svg'};cases=[];bad=[];work=[]
allowed={'svg','title','rect','text','line','polygon','polyline','circle'}
def xmlcheck(route,a,r):
 b=base64.b64decode(r['file']['base64'],validate=True);assert len(b)==r['bytes']<=100000 and r['file']['mime']=='image/svg+xml';root=ET.fromstring(b);assert root.attrib['aria-label']==a['title'] and root.find('s:title',ns).text==a['title'];assert root.attrib['width']==str(a['width']) and root.attrib['height']==str(a['height']);assert all(z.tag.split('}')[-1] in allowed and all(not k.lower().startswith('on') and 'href' not in k.lower() for k in z.attrib) for z in root.iter());return root,b
def near(v,w):assert abs(float(v)-w)<=.000501,(v,w)
def case(route,a):
 z=e.run(route,a,'execute');assert z['status']=='EXECUTED',z;v=z['result'];root,b=xmlcheck(route,a,v)
 if route==C:
  n=len(a['values']);lo=min(0,*a['values']);hi=max(0,*a['values']);lo,hi=(-1,1) if lo==hi else (lo,hi);W=a['width']-104;H=a['height']-132;ys=[70+H*(hi-k)/(hi-lo) for k in a['values']];zero=70+H*hi/(hi-lo);assert v['minimum']==min(a['values']) and v['maximum']==max(a['values']) and v['samples']==n
  near(root.findall('s:line',ns)[-1].attrib['y1'],zero)
  if a['kind'] in ('line','area'):
   pts=[tuple(map(float,p.split(',')))for p in root.find('s:polyline',ns).attrib['points'].split()];assert len(pts)==n
   for i,(x,y) in enumerate(pts):near(x,74+W*i/(n-1));near(y,ys[i])
   if a['kind']=='area':p=root.find('s:polygon',ns).attrib['points'].split();assert len(p)==n+2;near(p[0].split(',')[1],zero);near(p[-1].split(',')[1],zero)
  elif a['kind']=='scatter':
   marks=root.findall('s:circle',ns);assert len(marks)==n
   for i,m in enumerate(marks):near(m.attrib['cx'],74+W*i/(n-1));near(m.attrib['cy'],ys[i])
  else:
   marks=root.findall('s:rect',ns)[1:];assert len(marks)==n
   for i,m in enumerate(marks):near(m.attrib['x'],74+(i+.5)*W/n-W/n*.325);near(m.attrib['y'],min(ys[i],zero));near(m.attrib['height'],abs(ys[i]-zero));near(m.attrib['width'],W/n*.65)
 else:
  marks=[m for m in root if m.tag.split('}')[-1] in ('polyline','polygon')];assert len(marks)==len(a['strokes'])==v['strokes']
  for m,s in zip(marks,a['strokes']):
   assert m.tag.endswith('polygon' if s.get('closed') else 'polyline') and m.attrib['stroke']==s['color'].lower();near(m.attrib['stroke-width'],s['weight']);pts=m.attrib['points'].split();assert len(pts)==len(s['points'])
   for p,xy in zip(pts,s['points']):x,y=p.split(',');near(x,xy['x']*a['width']/1000);near(y,xy['y']*a['height']/1000)
 cases.append({'route':route,'args':a,'expected':v});return b
for k in ('line','area','bar','scatter'):
 for v in [[0,0],[-3,0,9],[-4,-1], [5,9],[-1e9,1e9]]+[[rng.randrange(-100,100)for _ in range(rng.randrange(2,15))]for _ in range(5)]:case(C,{**ex[C],'kind':k,'values':v,'title':'<&"\'🚀>'})
for _ in range(20):
 a={**ex[D],'title':'<script>bad</script> & 🚀','strokes':[{'points':[{'x':rng.randrange(1001),'y':rng.randrange(1001)}for _ in range(rng.randrange(2,10))],'color':'#AB1234','weight':rng.randrange(1,25),'closed':bool(rng.randrange(2))}for _ in range(rng.randrange(1,5))]};case(D,a)
for r in [C,D]:case(r,ex[r])
case(C,{**ex[C],'values':list(range(120))});case(D,{**ex[D],'strokes':[{'points':[{'x':i*10,'y':i*10}for i in range(80)],'color':'#ab1234','weight':24}]*12})
for r,k,v in [(C,'kind','<script>'),(C,'values',[]),(C,'values',[True,1]),(C,'base_color','url(x)'),(C,'title','a\x01b'),(C,'width',1401),(C,'title','x'*65),(D,'strokes',[]),(D,'background_color','#fff'),(D,'strokes',[{'points':[{'x':0,'y':0},{'x':1001,'y':4}],'color':'#abcdef','weight':1}]),(D,'strokes',[{'points':[{'x':0,'y':0},{'x':0,'y':4}],'color':'#abcdef','weight':1,'closed':'false'}]),(D,'strokes',[{'points':[{'x':0,'y':0},{'x':0,'y':4}],'color':'#abcdef','weight':1,'markup':'<script>'}])]:
 a={**ex[r],k:v};z=e.run(r,a,'execute');assert z['status']=='REFUSED',z;bad.append({'route':r,'args':a})
for route in [C,D]:
 a=ex[route];steps=[{'id':'artifact','route':route,'arguments':a}];ctl={'outputs':[{'name':'svg','step':'artifact','path':'/file'},{'name':'bytes','step':'artifact','path':'/bytes'}]};z=run_workflow(e,steps,'execute',ctl);assert z['status']=='WORKFLOW_EXECUTED';want=e.run(route,a,'execute')['result'];assert z['outputs'][0]['value']==want['file'];work.append({'steps':steps,'controls':ctl,'outputs':z['outputs']})
print(json.dumps({'cases':cases,'controls':bad,'workflows':work,'summary':{'valid':len(cases),'invalid':len(bad),'workflows':len(work)}},ensure_ascii=False,indent=2))
