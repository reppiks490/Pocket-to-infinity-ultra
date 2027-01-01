"""Bounded original vector artifacts adapted from reviewed v25 design contracts."""
import base64, math, re
from pocket_executor import Route, Refused, fields
D={"design.chart":"Generate a standalone SVG line, area, bar or scatter chart from supplied numeric samples, including zero in the domain and labeling exact sample extrema.","design.drawing":"Generate a standalone SVG layered drawing from bounded normalized point sequences and explicit stroke colors; no supplied markup."}
F={"design.chart":["kind","values","title","width","height","base_color"],"design.drawing":["width","height","background_color","title","strokes"]}
def need(v):
 if not v: raise Refused("Invalid bounded vector artifact input")
def num(v,l,h):
 need(type(v) in (int,float) and math.isfinite(v) and l<=v<=h);return v
def integer(v,l,h):
 num(v,l,h);need(v==int(v));return int(v)
def seq(v,l,h):need(type(v) is list and l<=len(v)<=h);return v
def text(v):
 need(type(v) is str and 1<=len(v)<=64 and all(32<=ord(c)<=0x10ffff and not (0x7f<=ord(c)<=0x9f or 0xd800<=ord(c)<=0xdfff or ord(c)&0xffff in (0xfffe,0xffff)) for c in v));return v
# Fixed XML entities; no user text enters element names, style or paths.
def esc(v):return v.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;').replace("'",'&apos;')
def color(v):need(type(v)is str and re.fullmatch(r'#[0-9a-fA-F]{6}',v) is not None);return v.lower()
def f(n):
 q=math.floor(n*1000+0.5);sgn='-' if q<0 else '';q=abs(q);return sgn+str(q//1000)+(('.'+str(q%1000).zfill(3).rstrip('0')) if q%1000 else '')
def art(name,w,h,title,body,bg,extra):
 title=esc(title);svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}"><title>{title}</title><rect width="100%" height="100%" fill="{bg}"/>{body}</svg>';b=svg.encode('utf-8');need(len(b)<=100000)
 return {'file':{'name':name,'mime':'image/svg+xml','base64':base64.b64encode(b).decode('ascii')},'bytes':len(b),**extra,'scope':'SUPPLIED_DATA_STATIC_SVG_ONLY'}
def chart(a):
 fields(a,F['design.chart']);k=a['kind'];need(k in ('line','area','bar','scatter'));v=[num(x,-1e9,1e9) for x in seq(a['values'],2,120)];w=integer(a['width'],480,1400);h=integer(a['height'],320,1000);t=text(a['title']);c=color(a['base_color']);n=len(v);lo=min(0,*v);hi=max(0,*v);
 if lo==hi:lo,hi=-1,1
 span=hi-lo;W=w-104;H=h-132
 x=lambda i: 74+(i+.5)*W/n if k=='bar' else 74+i*W/(n-1)
 y=lambda z:70+H-(z-lo)*H/span
 pts=[(x(i),y(z))for i,z in enumerate(v)];line=' '.join(f'{f(X)},{f(Y)}' for X,Y in pts)
 b=f'<text x="74" y="36" fill="#eef2ff" font-family="sans-serif" font-size="24">{esc(t)}</text><text x="74" y="56" fill="#aab7ce" font-family="sans-serif" font-size="12">{k.upper()} · {n} samples · zero baseline</text>'
 for i in range(5):
  Y=70+i*H/4;val=hi-i*(hi-lo)/4 if hi!=lo else 0
  b+=f'<line x1="74" x2="{w-30}" y1="{f(Y)}" y2="{f(Y)}" stroke="#35415d"/><text x="69" y="{f(Y+4)}" text-anchor="end" fill="#aab7ce" font-size="10">{f(val)}</text>'
 b+=f'<line x1="74" x2="{w-30}" y1="{f(y(0))}" y2="{f(y(0))}" stroke="#c9d7e9"/>'
 if k=='area':b+=f'<polygon points="{f(pts[0][0])},{f(y(0))} {line} {f(pts[-1][0])},{f(y(0))}" fill="{c}" fill-opacity="0.25"/>'
 if k in ('area','line'):b+=f'<polyline points="{line}" stroke="{c}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
 if k=='scatter':b+=''.join(f'<circle cx="{f(X)}" cy="{f(Y)}" r="4" fill="{c}"/>' for X,Y in pts)
 if k=='bar':
  bw=W/n*.65;b+=''.join(f'<rect x="{f(X-bw/2)}" y="{f(min(Y,y(0)))}" width="{f(bw)}" height="{f(abs(Y-y(0)))}" fill="{c}"/>' for X,Y in pts)
 return art('chart.svg',w,h,t,b,'#10172a',{'kind':k,'samples':n,'minimum':min(v),'maximum':max(v),'interpolation':'LINEAR'})
def drawing(a):
 fields(a,F['design.drawing']);w=integer(a['width'],320,1600);h=integer(a['height'],320,1600);t=text(a['title']);bg=color(a['background_color']);st=seq(a['strokes'],1,12)
 b=f'<text x="30" y="42" fill="#eef2ff" font-family="sans-serif" font-size="20">{esc(t)}</text>'
 for s in st:
  need(type(s)is dict and set(s)<=set(('points','color','weight','closed')) and set(('points','color','weight'))<=set(s));closed=s.get('closed',False);need(type(closed)is bool);c=color(s['color']);weight=num(s['weight'],1,24);pts=[]
  for p in seq(s['points'],2,80):
   fields(p,['x','y']);pts.append(f'{f(num(p["x"],0,1000)*w/1000)},{f(num(p["y"],0,1000)*h/1000)}')
  tag='polygon' if closed else 'polyline';fill=c if closed else 'none';points=' '.join(pts)
  b+=f'<{tag} points="{points}" fill="{fill}" fill-opacity="0.14" stroke="{c}" stroke-width="{f(weight)}" stroke-linecap="round" stroke-linejoin="round"/>'
 return art('drawing.svg',w,h,t,b,bg,{'strokes':len(st),'interpolation':'LINEAR'})
def compute(route,a):return chart(a) if route=='design.chart' else drawing(a)
def schema(route):
 N=lambda l,h:{'type':'number','minimum':l,'maximum':h};I=lambda l,h:{'type':'integer','minimum':l,'maximum':h};S=lambda l,h:{'type':'string','minLength':l,'maxLength':h};A=lambda v,l,h:{'type':'array','items':v,'minItems':l,'maxItems':h};O=lambda p,r=None:{'type':'object','properties':p,'required':list(p) if r is None else r,'additionalProperties':False};color={'type':'string','pattern':'^#[0-9a-fA-F]{6}$'}
 if route=='design.chart':return O({'kind':{'type':'string','enum':['line','area','bar','scatter']},'values':A(N(-1000000000,1000000000),2,120),'title':S(1,64),'width':I(480,1400),'height':I(320,1000),'base_color':color})
 return O({'width':I(320,1600),'height':I(320,1600),'background_color':color,'title':S(1,64),'strokes':A(O({'points':A(O({'x':N(0,1000),'y':N(0,1000)}),2,80),'color':color,'weight':N(1,24),'closed':{'type':'boolean'}},['points','color','weight']),1,12)})
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket v25 reviewed vector adaptation','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=schema(n)) for n,d in D.items()}
