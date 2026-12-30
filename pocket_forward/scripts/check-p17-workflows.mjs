/* Actual generated-browser computations in a deterministic isolated DOM event harness.
   No real browser, no visual verification. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {performance} from 'node:perf_hooks';
import {TextEncoder} from 'node:util';
const raw=fs.readFileSync('build-galaxy/Pocket-Galaxy.html','utf8');
const scriptStart=raw.indexOf('<script>',raw.indexOf('</script>')+9);assert.ok(scriptStart>=0);
const shipped=raw.slice(scriptStart+8,raw.lastIndexOf('</script>'));
const computation=shipped.slice(0,shipped.indexOf('function createGalaxy'));
const app=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):shipped;
function extract(start,end){let a=app.indexOf(start),b=app.indexOf(end,a+1);assert.ok(a>=0&&b>a,'Missing '+start);return app.slice(a,b)}
class Element {
 constructor(tag,txt,cls){this.tag=tag;this.textContent=txt??'';this.className=cls??'';this.children=[];this.attrs={};this.dataset={};this.hidden=false;this.disabled=false;this.isConnected=true;this.value='';}
 append(...elements){this.children.push(...elements)}
 after(e){this.afterElement=e}
 setAttribute(k,v){this.attrs[k]=String(v)}
 removeAttribute(k){delete this.attrs[k]}
 focus(){this.focused=true}
 select(){this.selected=true}
 addEventListener(){}
 scrollIntoView(){this.scrolled=true}
 remove(){this.isConnected=false}
}
const node=(tag,txt,cls)=>new Element(tag,txt,cls),remoteReads=[];
let copied='';
const ctx=vm.createContext({TextEncoder,performance,console,node,document:{},navigator:{clipboard:{writeText:async text=>{copied=text}}},location:{assign:()=>{throw Error('Unexpected navigation')}},setTimeout:()=>0,fetch:async (...args)=>{remoteReads.push(args);throw Error('Unexpected remote dispatch')}});
const pieces=[extract('function bookmarkKey(', 'function paintMotion('),extract('function normalizeGalaxySearch(', 'function filter('),extract('function link(el,','function copyBtn('),extract('const runnerDrafts=', 'function info('),extract('async function localCompute(', 'const snapshot=')];
vm.runInContext(computation+'\nconst hub="https://pocket-to-infinity.orange-cake-1541.chatgpt.site",desktop=false,token="unused"; const items=[{kind:"local",row:["local","math.summary"]},{kind:"local",row:["local","forecast.holt"]}]; const counts={};\n'+pieces.join('\n')+'\nthis.ui={runner,parseRunnerInput,itemLink,matchesLink,bookmarkKey,readSavedKeys,readLegacyIds,rememberDraft,readDraft,draftKey,rankGalaxy};',ctx);
const {runner,parseRunnerInput,itemLink,matchesLink,bookmarkKey,readSavedKeys,readLegacyIds,rememberDraft,readDraft,draftKey,rankGalaxy}=ctx.ui;
const flatten=e=>[e,...e.children.flatMap(flatten)];
const find=(desc,fn)=>{const r=flatten(desc).find(fn);assert.ok(r,'Control missing');return r};
const btn=(desc,name)=>find(desc,e=>e.tag==='button'&&e.textContent===name);
const build=(kind,route,example)=>{let desc=node('div');runner({kind,row:[kind,route,'','',example]},desc);return {desc,input:find(desc,e=>e.className==='runner-input'),status:find(desc,e=>e.className==='runner-status'),output:find(desc,e=>e.className==='runner-result')}};
const l=build('local','math.summary',{values:[1,2,3]});
const edit=(l,value)=>{l.input.value=value;l.input.oninput()};
edit(l,'{"values":[1,2,6]}');btn(l.desc,'Format JSON').onclick();
assert.deepEqual(JSON.parse(l.input.value),{values:[1,2,6]});
btn(l.desc,'Check input').onclick();assert.match(l.status.textContent,/Input valid/);
await btn(l.desc,'Run locally').onclick();assert.equal(JSON.parse(l.output.textContent).mean,3);assert.equal(l.output.hidden,false);
const copyControl=btn(l.desc,'Copy result');assert.equal(copyControl.disabled,false);
await copyControl.onclick();assert.equal(JSON.parse(copied).mean,3);
edit(l,'{"values":[true]}');assert.equal(l.output.hidden,true);assert.equal(copyControl.disabled,true);
btn(l.desc,'Check input').onclick();assert.match(l.status.textContent,/invalid or refused/i);assert.equal(l.input.attrs['aria-invalid'],'true');
btn(l.desc,'Reset example').onclick();assert.deepEqual(JSON.parse(l.input.value),{values:[1,2,3]});assert.ok(!('aria-invalid' in l.input.attrs));
// A draft is scoped to one exact route and one page lifetime. Closing/reopening
// should not run anything or claim that an earlier result remains valid.
edit(l,'{"values":[4,8,12]}');
let reopened=build('local','math.summary',{values:[1,2,3]});
assert.equal(reopened.input.value,'{"values":[4,8,12]}');
assert.equal(reopened.output.hidden,true);
assert.match(reopened.status.textContent,/Draft restored/);
let separate=build('local','forecast.holt',{values:[3,5,7,9],alpha:.5,beta:.4,horizon:3});
assert.equal(JSON.parse(separate.input.value).values[0],3);
btn(reopened.desc,'Reset example').onclick();
assert.deepEqual(JSON.parse(build('local','math.summary',{values:[1,2,3]}).input.value),{values:[1,2,3]});
const rejected=['null','[1]','{"x":1e309}','{"bad":','{"v":"'+('🪐'.repeat(9000))+'"}'];
for(const text of rejected)assert.throws(()=>parseRunnerInput(text));
const f=build('local','forecast.holt',{values:[3,5,7,9],alpha:.5,beta:.4,horizon:3});
await btn(f.desc,'Run locally').onclick();assert.deepEqual(JSON.parse(f.output.textContent).forecast,[11,13,15]);
const remote=build('remote','github.repository',{repo:'openai/openai-python'});
btn(remote.desc,'Check input').onclick();assert.match(remote.status.textContent,/JSON is valid.*provider schema/);
await btn(remote.desc,'Copy for AI').onclick();assert.match(copied,/"route":"github.repository"/);assert.match(copied,/"operation":"plan"/);assert.ok(!copied.includes('"operation":"execute"'));assert.equal(remoteReads.length,0);
assert.ok(btn(remote.desc,'Get desktop plugin'));assert.ok(!flatten(remote.desc).some(e=>e.textContent==='Run public query'));
const r={id:'PTI-00001',row:['local','math.summary'],run:true}, moved={...r,id:'PTI-00181'};
assert.equal(itemLink(r),itemLink(moved));assert.ok(matchesLink(moved,'#route=math.summary'));assert.ok(matchesLink(r,'#PTI-00001'));assert.ok(!matchesLink(moved,'#PTI-00001'));assert.ok(!matchesLink(moved,'#route=%ZZ'));
assert.match(fs.readFileSync('galaxy/index.html','utf8'),/id="clearQuery".*aria-label="Clear search"/);assert.match(fs.readFileSync('galaxy/index.html','utf8'),/id="matchKinds" role="status"/);
assert.match(fs.readFileSync('galaxy/style.css','utf8'),/\.runner-toolbar button,\.runner-actions button\{min-height:44px\}/);assert.match(fs.readFileSync('galaxy/style.css','utf8'),/\.runner-input,\.runner-copy\{font-size:16px/);
assert.equal(bookmarkKey(r),bookmarkKey(moved));
assert.notEqual(bookmarkKey({run:true,row:['local','math.summary']}),bookmarkKey({run:true,row:['local','math.rank']}));
const ra={run:false,row:['skill','example','one','same-source','a']},rb={run:false,row:['skill','example','two','same-source','b']};
assert.notEqual(bookmarkKey(ra),bookmarkKey(rb));
assert.equal(bookmarkKey(ra),bookmarkKey({...ra,id:'PTI-00200'}));
assert.deepEqual([...readSavedKeys(JSON.stringify([bookmarkKey(r),'PTI-00001',bookmarkKey(ra),{bad:true}]))],[bookmarkKey(r),bookmarkKey(ra)]);
assert.deepEqual([...readLegacyIds(JSON.stringify(['PTI-00001','PTI-00001','route:math.summary']))],['PTI-00001']);
assert.equal(readSavedKeys('invalid').size,0);
assert.equal(readSavedKeys(JSON.stringify(Array.from({length:300},(_,i)=>'route:'+i))).size,256);
assert.ok(fs.readFileSync('galaxy/app.js','utf8').includes("localStorage.setItem('pocketStarsV2'"));
assert.match(fs.readFileSync('galaxy/index.html','utf8'),/legacyStarsNotice/);
// The buffer is bounded by entry count and bytes. Over-limit edits remove
// the prior draft so reopening cannot silently restore stale content.
rememberDraft('local:old','draft','example');
for(let i=0;i<25;i++)rememberDraft('local:test-'+i,'draft-'+i,'example');
assert.equal(readDraft('local:old'),null);
assert.equal(readDraft('local:test-24'),'draft-24');
rememberDraft('local:test-24','🪐'.repeat(9000),'example');
assert.equal(readDraft('local:test-24'),null);
assert.notEqual(draftKey({kind:'remote',row:['remote','math.summary']}),draftKey({kind:'local',row:['local','math.summary']}));
console.log('P17 per-route ephemeral draft restore, reset, scope, no old result, 24-entry LRU and byte limit PASS');
console.log('P17 stable bookmark identities, bounded storage and explicit legacy index preservation PASS');
console.log('P17 functional DOM harness: actual generated browser math.summary and Holt, format/check/reset/copy, 5 malformed inputs, remote no-dispatch, stable route links, mobile-control declarations PASS');

// Use the actual generated v17 corpus and exact search function.
const catalog=JSON.parse(fs.readFileSync("build-galaxy/catalog.json","utf8"));
const rows=catalog.rows.map((row,i)=>{
 const [kind,route,description,source]=row,run=kind==="local"||kind==="remote";
 const title=s=>s.replace(/[_.]/g," ").replace(/^./,x=>x.toUpperCase());
 const name=run?(kind==="remote"?source+" · ":"")+title(route.split(".").slice(1).join(" ")):route;
 return {i,id:"PTI-"+String(i+1).padStart(5,"0"),row,kind,run,name,rank:100,text:[name,route,source,description].join(" ").toLowerCase()}
});
const runs=rows.filter(x=>x.run);
assert.equal(runs.length,720);
for(const x of runs){
 const route=x.row[1],r=rankGalaxy(rows,"route:"+route);
 assert.equal(r.length,1);assert.equal(r[0].row[1],route);
 assert.equal(rankGalaxy(rows,route)[0].row[1],route);
 assert.equal(rankGalaxy(rows.filter(t=>!t.run),route,rows).length,0)
}
assert.equal(rankGalaxy(rows,"route:graph.fake_unknown").length,0);
assert.equal(rankGalaxy(rows,"math summary")[0].row[1],"math.summary");
assert.equal(rankGalaxy(rows,"shortest_path")[0].row[1],"graph.shortest_path");
assert.equal(rankGalaxy(rows,"ｍａｔｈ ｓｕｍｍａｒｙ")[0].row[1],"math.summary");
assert.equal(rankGalaxy(rows,rows[200].id)[0].id,rows[200].id);
assert.equal(rankGalaxy(rows,"...").length,0);
const malformed=['{"values":[1],"values":[2]}','{"values":[1],"\\u0076alues":[2]}','{"x":"\\ud800"}','{"\\udfff":1}','{"x":'+'['.repeat(65)+'0'+']'.repeat(65)+'}'];
for(const x of malformed)assert.throws(()=>parseRunnerInput(x));
assert.equal(parseRunnerInput('{"text":"\\ud83d\\ude00"}').text,"😀");
const shape=build("local","math.summary",{values:[1,3]});
assert.ok(flatten(shape.desc).some(e=>e.textContent==="values · array"));
await btn(shape.desc,"Copy input").onclick();assert.deepEqual(JSON.parse(copied),{values:[1,3]});
await btn(shape.desc,"Copy for AI").onclick();assert.match(copied,/"operation":"plan"/);
console.log("P17 v4 live generated catalog",rows.length,"rows, all",runs.length,"exact route search pairs; filtered exclusion, Unicode/separators, strict duplicate/Unicode/depth parser, sample shape, safe input/plan copying PASS");
