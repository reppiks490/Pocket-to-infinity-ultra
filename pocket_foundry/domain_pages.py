"""Self-contained HTML artifacts. Templates treat all supplied strings as text."""
from html import escape
import json


_CSS = """
:root{font:16px/1.55 system-ui,sans-serif;color:#163f3b;background:#f6f5ed}
*{box-sizing:border-box}main{max-width:900px;margin:4vh auto;padding:clamp(12px,4vw,40px)}
h1{font-size:clamp(26px,5vw,44px);letter-spacing:-.04em;line-height:1.1;margin:.4em 0}
h1,td,th,legend,label{overflow-wrap:anywhere}small{font-weight:700;letter-spacing:.15em;color:#126659}
button,input,select{font:inherit}button{background:#08675e;color:white;border:0;border-radius:8px;
padding:8px 14px;cursor:pointer;margin:4px 4px 4px 0}button:hover{background:#154e49}
:focus-visible{outline:3px solid #ce6033;outline-offset:3px}button:disabled{opacity:.55}
input:not([type=radio]){padding:9px;width:100%;border:1px solid #afbeb6;border-radius:7px}label{display:block;margin:.6em 0}
fieldset,.panel{min-width:0;border-radius:16px;padding:18px;margin:16px 0;background:#fffefa;border:1px solid #ccdcd4}
legend{font-weight:700}output{display:block;font-weight:650;margin-top:12px}
.wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;text-align:left}
td,th{padding:10px;border-bottom:1px solid #ccdcd4;min-width:90px}th{color:#075950}
.kpi{font-size:2rem;letter-spacing:-.04em;display:block}meter{width:100%;accent-color:#08675e}
canvas{width:100%;border-radius:15px;display:block}.active{background:#ac4e2a}
"""
_HELPERS = """
'use strict';
const data=JSON.parse(document.getElementById('payload').textContent);
const byId=id=>document.getElementById(id);
function add(parent,tag,text){
 const node=document.createElement(tag);
 if(text!==undefined)node.textContent=text;
 parent.append(node);return node;
}
"""


def _page(name, title, label, content, data, script):
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>{escape(title)}</title><style>{_CSS}</style></head>
<body><main><small>POCKET / {label}</small><h1>{escape(title)}</h1>{content}</main>
<script id="payload" type="application/json">{payload}</script>
<script>{_HELPERS}{script}</script></body></html>"""
    return {"name": name + ".html", "mime": "text/html", "text": html}


def sales(title, group, metric, rows, total, count):
    content = f"""<section class="panel">Total {escape(metric)}<b class="kpi">{escape(total)}</b>
{count} records · {len(rows)} groups</section>
<div class="wrap"><table><thead><tr>
<th><button id="names">{escape(group)} ↕</button></th>
<th><button id="amount">{escape(metric)} ↕</button></th>
<th>Magnitude</th></tr></thead><tbody id="rows"></tbody></table></div>"""
    return _page("sales", title, "REPORT", content, rows, """
const scale=Math.max(1,...data.map(r=>Math.abs(r.value)));
let last='',ascending=false;
function sort(key){
 ascending=key===last?!ascending:key==='names';
 last=key;
 for(const k of ['names','amount']){
  const cell=byId(k).parentElement;
  if(k===key)cell.setAttribute('aria-sort',ascending?'ascending':'descending');
  else cell.removeAttribute('aria-sort');
 }
 data.sort((a,b)=>(ascending?1:-1)*(key==='names'?a.name.localeCompare(b.name):a.value-b.value));
 const body=byId('rows');body.replaceChildren();
 for(const r of data){
  const tr=add(body,'tr');add(tr,'td',r.name);add(tr,'td',r.exact);
  const bar=add(add(tr,'td'),'meter');bar.max=scale;bar.value=Math.abs(r.value);
  bar.setAttribute('aria-label','Magnitude '+r.exact);
 }
}
for(const k of ['names','amount'])byId(k).onclick=()=>sort(k);
sort('amount');
""")


def quiz(title, questions):
    return _page("quiz", title, "LESSON",
                 '<div id="questions"></div><button id="grade">Check answers</button><output id="score"></output>',
                 questions, """
const groups=data.map((item,i)=>{
 const group=add(byId('questions'),'fieldset');
 add(group,'legend',(i+1)+'. '+item.prompt);
 item.choices.forEach((text,n)=>{
  const label=add(group,'label'),input=add(label,'input');
  input.type='radio';input.name='question'+i;input.value=n;label.append(' '+text);
 });
 add(group,'output');
 return group;
});
function clearScore(){
 byId('score').textContent='';
 for(const g of groups)g.querySelector('output').textContent='';
}
byId('questions').onchange=clearScore;
byId('grade').onclick=()=>{
 let correct=0,answered=0;
 groups.forEach((group,i)=>{
  const pick=group.querySelector('input:checked');
  const ok=pick&&Number(pick.value)===data[i].correct_index;
  if(ok)correct++;if(pick)answered++;
  group.querySelector('output').textContent=ok?'Correct':pick?'Try again':'Unanswered';
 });
 byId('score').textContent=correct+' of '+groups.length+' correct · '+answered+' answered';
};
""")


def storyboard(title, scenes):
    return _page("storyboard", title, "MOTION",
                 """<canvas id="scene" width="960" height="510" aria-label="Animated mountain landscape"></canvas>
<output id="current"></output><input aria-label="Playhead" type="range" id="time" min="0" step=".01" value="0">
<button id="play">Play</button><button id="restart">Restart</button><div id="shots"></div>""",
                 scenes, """
const c=byId('scene').getContext('2d'),clock=byId('time'),play=byId('play');
const end=data[data.length-1].end;clock.max=end;
const palette=[['#804f72','#ffc080','#ffd67e'],['#187d9a','#f6eccc','#fff8cf'],['#141d46','#617198','#efecdf']];
let position=0,animation=0,previous=0;
const shots=data.map((item,i)=>{
 const btn=add(byId('shots'),'button',(i+1)+' · '+item.title+' ('+item.seconds+'s)');
 btn.onclick=()=>seek(item.start);return btn;
});
function draw(){
 const i=data.findIndex(s=>s.end>position),index=i<0?data.length-1:i;
 const shot=data[index],p=(position-shot.start)/shot.seconds;
 const colors=palette[index%palette.length],sky=c.createLinearGradient(0,0,0,510);
 sky.addColorStop(0,colors[0]);sky.addColorStop(1,colors[1]);c.fillStyle=sky;c.fillRect(0,0,960,510);
 c.fillStyle=colors[2];c.beginPath();
 c.arc(200+560*p,255-150*Math.sin(Math.PI*p),46,0,2*Math.PI);c.fill();
 for(let k=0;k<4;k++){
  c.fillStyle=['#44647e','#2b535e','#1c3f46','#0c2e34'][k];c.beginPath();c.moveTo(0,510);
  for(let x=0;x<=960;x+=4){
   const z=x+index*112+p*(k+1)*100;
   c.lineTo(x,245+k*54+35*Math.sin(z/93+k)+16*Math.cos(z/39)+6*Math.sin(z/15));
  }
  c.lineTo(960,510);c.fill();
 }
 c.fillStyle='white';c.font='bold 36px system-ui';c.fillText(shot.title,36,465,885);
 clock.value=position;shots.forEach((b,j)=>b.classList.toggle('active',index===j));
 byId('current').textContent=position.toFixed(1)+'s / '+end+'s · '+shot.title;
}
function pause(){cancelAnimationFrame(animation);animation=0;play.textContent='Play'}
function seek(x){pause();position=x;draw()}
function frame(now){
 position=Math.min(end,position+(now-previous)/1000);previous=now;draw();
 if(position<end)animation=requestAnimationFrame(frame);else pause();
}
play.onclick=()=>{
 if(animation){pause();return}
 if(position>=end)position=0;
 previous=performance.now();play.textContent='Pause';animation=requestAnimationFrame(frame);
};
byId('restart').onclick=()=>seek(0);
clock.oninput=()=>seek(Number(clock.value));draw();
""")


def app(title, fields):
    return _page("tracker", title, "WORKSPACE",
                 """<p>Keep up to 500 rows in this tab. Export before closing to save your work.</p>
<form id="entry" class="panel"><div id="fields"></div><button id="save">Add row</button>
<button id="cancel" type="button">Clear</button></form>
<button id="export">Export JSON</button><label>Import a matching JSON file to append rows
<input type="file" accept=".json,application/json" id="import"></label><output id="status"></output>
<div class="wrap"><table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table></div>""",
                 fields, """
let editing=-1;
const rows=[],statusLine=byId('status');
const inputs=data.map(field=>{
 add(byId('head'),'th',field);
 const input=add(add(byId('fields'),'label',field),'input');input.maxLength=300;return input;
});
add(byId('head'),'th','Actions');
function reset(){editing=-1;byId('entry').reset();byId('save').textContent='Add row'}
function render(){
 const table=byId('body');table.replaceChildren();statusLine.textContent=rows.length+' rows';
 rows.forEach((row,i)=>{
  const tr=add(table,'tr');for(const cell of row)add(tr,'td',cell);
  const actions=add(tr,'td');
  add(actions,'button','Edit').onclick=()=>{
   editing=i;inputs.forEach((x,j)=>x.value=row[j]);byId('save').textContent='Update row';inputs[0].focus();
  };
  add(actions,'button','Remove').onclick=()=>{rows.splice(i,1);reset();render()};
 });
}
byId('entry').onsubmit=e=>{
 e.preventDefault();const row=inputs.map(x=>x.value.trim());
 if(!row.some(Boolean)){statusLine.textContent='Enter at least one value.';return}
 if(editing>=0)rows[editing]=row;
 else if(rows.length<500)rows.push(row);
 else{statusLine.textContent='This tracker holds up to 500 rows.';return}
 reset();render();
};
byId('cancel').onclick=reset;
byId('export').onclick=()=>{
 const file=new Blob([JSON.stringify({fields:data,rows})],{type:'application/json'});
 const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download='tracker.json';a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
byId('import').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>12000000)throw Error();
  const x=JSON.parse(await file.text());
  if(JSON.stringify(x.fields)!==JSON.stringify(data)||!Array.isArray(x.rows)||rows.length+x.rows.length>500||
    !x.rows.every(r=>Array.isArray(r)&&r.length===data.length&&r.some(Boolean)&&
      r.every(v=>typeof v==='string'&&v.length<=300&&!/[\\r\\n]/.test(v))))throw Error();
  rows.push(...x.rows);render();
 }catch{statusLine.textContent='Import rejected. Check fields, cell lengths and row count.'}
 finally{e.target.value=''}
};
render();
""")
