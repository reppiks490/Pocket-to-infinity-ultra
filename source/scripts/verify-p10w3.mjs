import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import worker from '../dist/server/index.js';
const email='p10-test@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};
async function call(operation,route,args,auth=true){let req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'p10','oai-authenticated-user-email':email}:{},body:JSON.stringify({id:1,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})});let r=await(await worker.fetch(req,env,{})).json();return JSON.parse(r.result.content[0].text)}
const A='data.asof_lookup',L='data.group_lag',C='data.interval_coverage',cases=[],neg=[];const add=(r,a,x)=>cases.push([r,a,x]);
const group=x=>JSON.stringify([typeof x,x]);const mkA=(left,right,tolerance)=>({left,right,tolerance,group_keys:['g'],left_time:'t',right_time:'t'});
for(let seed=0;seed<5;seed++){
 let left=Array.from({length:36},(_,i)=>({g:[1,true,'1','b'][i%4],t:(i*13+seed*7)%29})),right=Array.from({length:24},(_,i)=>({g:[1,true,'1','b'][i%4],t:Math.floor(i/4)*5})).reverse();let tolerance=seed*2;
 let matches=left.map((r,i)=>{let candidates=right.map((y,j)=>[y,j]).filter(([y])=>group(y.g)===group(r.g)&&y.t<=r.t&&r.t-y.t<=tolerance).sort((a,b)=>b[0].t-a[0].t);return {left_index:i,right_index:candidates[0]?.[1]??null,distance:candidates.length?r.t-candidates[0][0].t:null}}),matched=matches.filter(x=>x.right_index!==null).length;add(A,mkA(left,right,tolerance),{matches,matched,unmatched:left.length-matched})
}
add(A,mkA([{g:'a',t:0}],[{g:'a',t:1}],100),{matches:[{left_index:0,right_index:null,distance:null}],matched:0,unmatched:1});
add(A,mkA([],[],0),{matches:[],matched:0,unmatched:0});
const rows=[{g:true,t:4,v:'a'},{g:1,t:3,v:'b'},{g:true,t:1,v:null},{g:true,t:3},{g:true,t:2,v:0},{g:1,t:2,v:'z'}];
for(let offset=1;offset<=4;offset++){let expected=rows.map((r,i)=>{let prior=rows.map((x,j)=>[x,j]).filter(([x])=>group(x.g)===group(r.g)&&x.t<r.t).sort((a,b)=>b[0].t-a[0].t)[offset-1],missing=!prior||!Object.hasOwn(prior[0],'v');return {row:i,prior_index:prior?.[1]??null,prior_value:missing?null:prior[0].v,prior_missing:missing}});add(L,{rows,group_keys:['g'],order:'t',value:'v',offset},{rows:expected})}
const intervals=[{g:true,s:1,e:3},{g:1,s:1,e:4},{g:true,s:3,e:4},{g:true,s:7,e:9},{g:true,s:8,e:10}];
add(C,{rows:intervals,group_keys:['g'],start:'s',end:'e'},{groups:[{group:[true],covered:[[1,4],[7,10]],gaps:[[4,7]],covered_duration:6,gap_duration:3},{group:[1],covered:[[1,4]],gaps:[],covered_duration:3,gap_duration:0}],boundary:'half_open'});
add(C,{rows:[],group_keys:['g'],start:'s',end:'e'},{groups:[],boundary:'half_open'});
for(const a of [mkA([], [{g:1,t:1},{g:1,t:1}],1),mkA([{g:null,t:0}],[],1),mkA([{g:'a',t:true}],[],1),mkA([],[],-1),mkA([],[],true),mkA([{g:'a'}],[],1)])neg.push([A,a]);
for(const a of [{rows:[{g:'a',t:1},{g:'a',t:1}],group_keys:['g'],order:'t',value:'v',offset:1},{rows,group_keys:['g'],order:'t',value:'v',offset:0},{rows,group_keys:['g'],order:'t',value:'v',offset:true},{rows,group_keys:['g'],order:'g',value:'v',offset:1},{rows,group_keys:['g'],order:'t',value:'v',offset:1.5}])neg.push([L,a]);
for(const rows of [[{g:1,s:2,e:2}],[{g:1,s:3,e:2}],[{g:1,s:true,e:2}],[{g:1,s:3}],[{g:null,s:1,e:2}]])neg.push([C,{rows,group_keys:['g'],start:'s',end:'e'}]);
const py=JSON.parse(execFileSync('python',['-c',`import json,sys;sys.path.insert(0,'execution-bridge');from pocket_executor import Executor;e=Executor(); print(json.dumps([e.run(r,a,'execute') for r,a in json.load(sys.stdin)]))`],{input:JSON.stringify([...cases.map(c=>c.slice(0,2)),...neg]),encoding:'utf8'}));
for(let i=0;i<cases.length;i++){let [r,a,x]=cases[i],w=await call('execute',r,a);assert.equal(w.status,'EXECUTED',JSON.stringify(w));assert.deepEqual(w.result,x);assert.equal(py[i].status,'EXECUTED');assert.deepEqual(py[i].result,x);assert.equal((await call('plan',r,a)).status,'READY_TO_TEST');assert.equal((await call('execute',r,a,false)).status,'REFUSED')}
for(let i=0;i<neg.length;i++){let [r,a]=neg[i];assert.equal((await call('execute',r,a)).status,'REFUSED',r);assert.equal(py[cases.length+i].status,'REFUSED',r)}
console.log(JSON.stringify({reference_parity:cases.length,negative_both:neg.length,owner_refusals:cases.length}));
