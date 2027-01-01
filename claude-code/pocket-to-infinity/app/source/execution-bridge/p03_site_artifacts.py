"""Local deterministic HTML artifacts; no remote deployment or user code."""
import base64,math
from pocket_executor import fields,Refused
STYLE='*{box-sizing:border-box}body{margin:0;color:#163044;background:#edf3f5;font-family:system-ui,-apple-system,sans-serif;line-height:1.6}main{max-width:960px;margin:auto;padding:clamp(18px,5vw,56px)}h1{font-size:clamp(2rem,6vw,4rem);letter-spacing:-.05em;line-height:1.05;margin:.6em 0}h2{letter-spacing:-.02em}p{white-space:pre-wrap}header{background:#fff;border:1px solid #d4e0e5;border-radius:24px;padding:clamp(18px,4vw,36px)}.eyebrow{font-size:.74rem;letter-spacing:.18em;text-transform:uppercase;color:#0e6671;font-weight:800}.theme-ocean{--accent:#0e6671;--shade:#e0f2f3}.theme-clay{--accent:#974429;--shade:#fff1e9}.theme-grove{--accent:#345c44;--shade:#e8f3ea}.theme-ocean,.theme-clay,.theme-grove{background:var(--shade)}.theme-ocean .eyebrow,.theme-clay .eyebrow,.theme-grove .eyebrow{color:var(--accent)}nav{display:flex;gap:16px;flex-wrap:wrap;margin:12px 0}nav a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:.25em}section.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:14px;margin:24px 0}.card,fieldset,.table-card{border:1px solid #d4e0e5;background:#fff;border-radius:18px;padding:20px;min-width:0;margin:16px 0}.card{margin:0}.ordinal{color:#0e6671;font-weight:700;font-size:.85rem}button{font:inherit;font-weight:700;background:#163044;color:white;padding:12px 18px;border:0;border-radius:12px;cursor:pointer}button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #d17a00;outline-offset:3px}label{display:flex;align-items:flex-start;gap:10px;padding:8px 0;cursor:pointer}input{width:20px;height:20px;flex:none}legend{font-weight:700}output{display:block;margin:14px 0;color:#0e6671;font-weight:700}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:10px;border-bottom:1px solid #d4e0e5}th button{padding:6px 12px;border-radius:8px}.table-card{overflow-x:auto}svg{width:100%;height:auto}.bar{fill:#0e6671}.label{font:14px system-ui;fill:#163044}.metric{display:inline-block;background:#fff;border:1px solid #d4e0e5;border-radius:16px;padding:16px;margin:8px 8px 8px 0;font-weight:700}footer{font-size:.86rem;color:#536f7d;margin-top:32px}@media(max-width:600px){main{padding:16px}th,td{padding:8px}fieldset,.table-card{padding:12px}}'
QUIZ_SCRIPT="const grade=document.getElementById('grade');grade.addEventListener('click',()=>{let score=0,answered=0;const qs=Array.from(document.querySelectorAll('fieldset'));for(const q of qs){const choice=q.querySelector('input:checked');const explanation=q.querySelector('.explanation');if(explanation)explanation.hidden=!choice;if(choice){answered++;if(Number(choice.value)===Number(q.dataset.correct))score++;}}document.getElementById('result').textContent=answered+' of '+qs.length+' answered; '+score+' correct.';});"
DASH_SCRIPT="const table=document.getElementById('summary-table');const headers=Array.from(table.querySelectorAll('th'));let prior=-1,ascending=true;for(const button of table.querySelectorAll('th button')){button.addEventListener('click',()=>{const index=Number(button.dataset.column);ascending=prior===index?!ascending:true;prior=index;const rows=Array.from(table.tBodies[0].rows);rows.sort((a,b)=>{const x=a.cells[index].textContent,y=b.cells[index].textContent;const v=index===2?Number(x)-Number(y):x.localeCompare(y,'en');return ascending?v:-v;});for(const row of rows)table.tBodies[0].append(row);for(const h of headers)h.removeAttribute('aria-sort');headers[index].setAttribute('aria-sort',ascending?'ascending':'descending');});}"
STYLE_SHA='We4BPsdYBwHsjKJ7fB6lSPNIs/OwSba4hOUGjhTnAqE='
QUIZ_SHA='k3wcoo0ly/RrzuUXmdZJe3sClPWIwhxyaW6beTUBaOE='
DASH_SHA='gScCO7yI77X80jNQQLr/HWxTbG517bGUGFdv/sa3Wc0='
NAMES=frozenset(('site.landing_portfolio','site.quiz','site.dashboard'))
def require(ok):
 if not ok:raise Refused('Invalid site artifact fields, type or bounds')
def text(v,cap,lo=1):
 require(isinstance(v,str) and lo<=len(v)<=cap and (lo==0 or bool(v.strip())) and not any(ord(c) in range(0,9) or ord(c) in (11,12,127) or 14<=ord(c)<=31 or 0xD800<=ord(c)<=0xDFFF for c in v));return v
def esc(v):return ''.join({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}.get(c,c) for c in v)
def arr(v,lo,hi):require(isinstance(v,list) and lo<=len(v)<=hi);return v
def integer(v,lo,hi):require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi and int(v)==v);return int(v)
def artifact(name,title,body,theme='',script='',script_sha=''):
 policy="default-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'; connect-src 'none'; img-src 'none'; font-src 'none'; media-src 'none'; frame-src 'none'; script-src "+("'sha256-"+script_sha+"'" if script else "'none'")+"; script-src-attr 'none'; style-src 'sha256-"+STYLE_SHA+"'; style-src-attr 'none'"
 h='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="'+policy+'"><meta name="referrer" content="no-referrer"><title>'+esc(title)+'</title><style>'+STYLE+'</style></head><body'+(' class="theme-'+theme+'"' if theme else '')+'><main>'+body+'<footer>Local, self-contained artifact. No external resources or uploads.</footer></main>'+('<script>'+script+'</script>' if script else '')+'</body></html>'
 raw=h.encode('utf-8');require(len(raw)<=160000);return {'file':{'name':name,'mime':'text/html','base64':base64.b64encode(raw).decode('ascii')},'bytes':len(raw)}
def compute(route,args,spec):
 a=fields(args,spec);title=text(a['title'],72 if route=='site.landing_portfolio' else 80)
 if route=='site.landing_portfolio':
  theme=a['theme'];require(theme in ('ocean','clay','grove'));eyebrow=text(a['eyebrow'],48);headline=text(a['headline'],120);summary=text(a['summary'],520);cards=[]
  for i,item in enumerate(arr(a['sections'],1,6),1):
   q=fields(item,('title','body'));name=text(q['title'],64);desc=text(q['body'],600);cards.append(f'<article class="card"><span class="ordinal">{i:02d}</span><h2>{esc(name)}</h2><p>{esc(desc)}</p></article>')
  body='<nav aria-label="Page sections"><a href="#top">Home</a><a href="#details">Selected work</a></nav><header id="top"><div class="eyebrow">'+esc(eyebrow)+'</div><h1>'+esc(headline)+'</h1><p>'+esc(summary)+'</p></header><section class="cards" id="details" aria-label="Selected work">'+''.join(cards)+'</section>'
  return artifact('portfolio.html',title,body,theme)
 intro=text(a['intro'],360)
 if route=='site.quiz':
  blocks=[]
  for i,item in enumerate(arr(a['questions'],1,12)):
   q=fields(item,('prompt','choices','correct_index'),('explanation',));prompt=text(q['prompt'],240);choices=[text(c,120) for c in arr(q['choices'],2,5)];correct=integer(q['correct_index'],0,len(choices)-1);exp=text(q.get('explanation',''),280,0)
   options=''.join(f'<label><input type="radio" name="q{i}" value="{j}"><span>{esc(c)}</span></label>' for j,c in enumerate(choices))
   blocks.append(f'<fieldset data-correct="{correct}"><legend>{i+1}. {esc(prompt)}</legend>{options}'+('<p class="explanation" hidden>'+esc(exp)+'</p>' if exp else '')+'</fieldset>')
  body='<header><div class="eyebrow">Knowledge check</div><h1>'+esc(title)+'</h1><p>'+esc(intro)+'</p></header><section aria-label="Quiz questions">'+''.join(blocks)+'</section><button id="grade" type="button">Check my answers</button><output id="result" aria-live="polite"></output>'
  return artifact('offline-quiz.html',title,body,script=QUIZ_SCRIPT,script_sha=QUIZ_SHA)
 rows=[]
 for item in arr(a['rows'],1,40):
  q=fields(item,('name','category','value'));rows.append((text(q['name'],64),text(q['category'],48),integer(q['value'],0,1000000)))
 maximum=max(1,*(v for _,_,v in rows));height=len(rows)*36+12;bars=[];table=[]
 for i,(name,category,v) in enumerate(rows):
  y=i*36+10;w=v*360//maximum
  bars.append(f'<text class="label" x="0" y="{y+14}">{esc(name[:20])}</text><rect class="bar" x="180" y="{y}" width="{w}" height="20" rx="4"/><text class="label" x="{190+w}" y="{y+14}">{v}</text>')
  table.append(f'<tr><td>{esc(name)}</td><td>{esc(category)}</td><td>{v}</td></tr>')
 headers=''.join(f'<th scope="col"><button type="button" data-column="{i}">{v}</button></th>' for i,v in enumerate(('Name','Category','Value')))
 body='<header><div class="eyebrow">Offline data view</div><h1>'+esc(title)+'</h1><p>'+esc(intro)+'</p></header>'+f'<div class="metric">{len(rows)} records</div><div class="metric">Total {sum(v for _,_,v in rows)}</div><section class="card"><h2>Values</h2><svg role="img" aria-label="Bar chart of supplied values" viewBox="0 0 620 {height}">'+''.join(bars)+'</svg></section><section class="table-card"><h2>Details</h2><table id="summary-table"><thead><tr>'+headers+'</tr></thead><tbody>'+''.join(table)+'</tbody></table></section>'
 return artifact('offline-dashboard.html',title,body,script=DASH_SCRIPT,script_sha=DASH_SHA)
def input_schema(route,example):
 def st(cap,lo=1):return dict(type='string',minLength=lo,maxLength=cap,**({'pattern':r'\S'} if lo else {}))
 def ob(props,req=None):return dict(type='object',properties=props,required=list(props) if req is None else req,additionalProperties=False)
 def ar(items,lo,hi):return dict(type='array',minItems=lo,maxItems=hi,items=items)
 if route=='site.landing_portfolio':return ob({'title':st(72),'eyebrow':st(48),'headline':st(120),'summary':st(520),'theme':{'type':'string','enum':['ocean','clay','grove']},'sections':ar(ob({'title':st(64),'body':st(600)}),1,6)})
 if route=='site.quiz':return ob({'title':st(80),'intro':st(360),'questions':ar(ob({'prompt':st(240),'choices':ar(st(120),2,5),'correct_index':{'type':'integer','minimum':0,'maximum':4},'explanation':st(280,0)},['prompt','choices','correct_index']),1,12)})
 return ob({'title':st(80),'intro':st(360),'rows':ar(ob({'name':st(64),'category':st(48),'value':{'type':'integer','minimum':0,'maximum':1000000}}),1,40)})
