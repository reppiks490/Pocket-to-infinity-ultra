/* Independent discrete occupancy and sequence enumeration oracles, no network. */
import assert from "node:assert/strict";
import "../orbit/lab/core.js";
import "../orbit/lab/process.js";
const {run,readJSON,Invalid,list}=PocketLab;
const descriptions=list().filter(d=>d.name.startsWith("process."));
const examples=Object.fromEntries(descriptions.map(d=>[d.name.slice(8),d.example]));
const call=(name,overrides={})=>run("process."+name,{...examples[name],...overrides});
const E=(task,start,end,row,resource=null,id="x")=>({case:id,task,start,end,row,resource});
let bad=0;
function refuse(fn){
  assert.throws(fn,Invalid);
  bad++;
}
assert.equal(descriptions.length,18);
for (const d of descriptions) {
  const args=structuredClone(d.example);
  const out=run(d.name,args);
  assert.deepEqual(args,d.example);
  assert.deepEqual(out,run(d.name,args));
  refuse(()=>run(d.name,{...args,unexpected:true}));
  refuse(()=>run(d.name,{}));
  refuse(()=>run(d.name,{...args,[Object.keys(args)[0]]:null}));
}
const sample=call("build_log");
assert.deepEqual(sample.events.map(e=>e.row),[0,3,4,7,1,6,2,5,8]);
assert.equal(call("variants").variant_count,3);
assert.equal(call("case_time").wait_seconds,15);
assert.equal(call("wait_hotspots").hotspots[0].total,8);
assert.deepEqual(call("transitions").edges.map(x=>x.count),[2,2,1,1]);
assert.equal(call("transitions").observations,6);
assert.equal(call("work_in_progress").peak,3);
assert.equal(call("resource_load").resources[0].overlap_seconds,2);
assert.equal(call("handover").changes,4);
assert.equal(call("rework").affected_cases,1);
assert.equal(call("funnel").completed,2);
assert.equal(call("align").total_cost,2);
assert.equal(call("first_deviation").conforming,1);
assert.equal(call("first_deviation",{model:call("discover_model").model}).conforming,3);
assert.equal(call("variant_shift").divergence_bits,1);
assert.equal(call("next_activity").support,2);
assert.equal(call("next_activity",{prefix:["Unknown"]}).status,"INSUFFICIENT_SUPPORT");
assert.equal(call("elapsed_target").risk_upper,2/3);
assert.equal(call("response_audit").on_time,1);
assert.equal(call("response_audit").late,1);
assert.equal(call("response_audit").missing,1);
const partial=call("elapsed_target",{as_of:4});
assert.equal(partial.unresolved,3);
assert.equal(partial.risk_lower,0);
assert.equal(partial.risk_upper,1);

const iso=rows=>call("build_log",{clock:"iso8601",table:{headers:examples.build_log.table.headers,rows}});
const instant="2024-02-29T21:30:00Z";
const same="2024-03-01T03:00:00+05:30";
const mixed=iso([["001","A",instant,same,null],["001","A",same,instant,null]]);
assert.equal(mixed.case_count,1);
assert.deepEqual(mixed.tied_start_rows,[[0,1]]);
assert.deepEqual(mixed.identical_event_rows,[[0,1]]);
assert.equal(mixed.events[0].start,mixed.events[1].end);
assert.equal(call("work_in_progress",{events:mixed.events}).average,null);
for(const s of ["2023-02-29T00:00:00Z","2024-02-30T00:00:00Z","2024-01-01T00:00:00",
  "2024-01-01T00:00:00+25:00","2024-01-01T00:00:00-00:00","2024-01-01T24:00:00Z","2024-01-01Z"])
  refuse(()=>iso([["x","A",s,s,null]]));
const log=rows=>call("build_log",{table:{headers:examples.build_log.table.headers,rows}});
for (const rows of [[],[["A",1,1,2,"resource"]],[["A","one",1.1,2,null]],[["X","x",2,1,"y"]],
    [["A","x",0,1,""]],[["A","x",0,1,null],[1,"x",2,3,null]],[[null,"x",0,1,"y"]],
    [["a","x",true,1,"y"]],[["a","x",0,1]],Array(129).fill(["x","A","0","2",null]),
    Array.from({length:257},(_,i)=>[String(i),"x",0,2,null])]) refuse(()=>log(rows));
const nested=[E("Outer",0,10,0),E("Inner",1,4,1),E("Next",12,13,2)];
assert.deepEqual(call("case_time",{events:nested}).cases[0],{case:"x",elapsed:13,active:11,
  overlap:3,wait:2,efficiency:11/13});
assert.equal(call("wait_hotspots",{events:nested}).gaps[0].from_row,0);
assert.equal(call("parallel_tasks",{events:nested}).pairs[0].seconds,3);
assert.equal(call("transitions",{events:nested}).edges.find(x=>x.from==="Outer").overlaps,1);
const pairs=call("response_audit",{events:[
  E("Review",0,0,0),E("Open",1,3,1),E("Open",3,4,2),E("Open",4,5,3),E("Review",4,4,4),
  E("Review",6,6,5),E("Open",10,11,6)],deadline:1,cutoff:11});
assert.deepEqual(pairs.pairs.map(x=>x.status),["on_time","late","missing","pending"]);
assert.deepEqual(pairs.unused_responses,[0]);
refuse(()=>call("case_time",{events:[nested[0],nested[0]]}));
refuse(()=>call("align",{model:{initial:"s",accepting:["t"],transitions:[]}}));
refuse(()=>call("align",{model:{initial:"s",accepting:["t"],transitions:[["s","a","t"],["s","a","s"]]}}));
refuse(()=>call("next_activity",{min_cases:0}));
refuse(()=>call("align",{remove_cost:true}));
refuse(()=>call("align",{insert_cost:0}));
refuse(()=>call("variant_shift",{split:-100}));
refuse(()=>call("elapsed_target",{as_of:-1}));
refuse(()=>readJSON('{"x":1,"\\u0078":2}'));
refuse(()=>readJSON('{"y": 1e999}'));
refuse(()=>readJSON('{"x":"\\udfff"}'));
assert.deepEqual(readJSON('{"x":["}","a\\\":",{"x":3}]}'),{x:["}",'a":',{x:3}]});

let seed=14957;
const draw=n=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed%n;};
let occupancy=0;
for(let j=0;j<200;j++){
  const events=Array.from({length:1+draw(30)},(_,i)=>{
    const start=draw(25);
    return E("task"+draw(5),start,start+draw(12),i,"group"+draw(2),"case"+draw(6));
  });
  const time=call("case_time",{events}),waiting=call("wait_hotspots",{events});
  const concurrent=call("work_in_progress",{events});
  const openCases=Array(40).fill(0);
  let idle=0;
  for(const row of time.cases) {
    const items=events.filter(e=>e.case===row.case);
    const start=Math.min(...items.map(x=>x.start)),end=Math.max(...items.map(x=>x.end));
    let active=0,overlap=0;
    for(let t=start;t<end;t++){
      openCases[t]++;
      const occupied=items.filter(e=>e.start<=t && t<e.end).length;
      active+=Number(occupied>0);overlap+=Math.max(0,occupied-1);
    }
    idle+=end-start-active;
    assert.deepEqual([row.elapsed,row.active,row.overlap],[end-start,active,overlap]);
  }
  assert.equal(waiting.wait_seconds,idle);
  assert.equal(time.wait_seconds,idle);
  assert.equal(concurrent.peak,Math.max(...openCases));
  assert.equal(concurrent.case_seconds,openCases.reduce((a,b)=>a+b));
  const busy=call("resource_load",{events});
  for(const x of busy.resources) {
    const v=Array.from({length:40},(_,t)=>events.filter(e=>e.resource===x.resource && e.start<=t && t<e.end).length);
    assert.equal(x.busy,v.filter(k=>k>0).length);
    assert.equal(x.overlap_seconds,v.filter(k=>k>1).length);
    assert.equal(x.peak,Math.max(...v));
  }
  occupancy++;
}

// Enumerate short words and price each against the log using a separate
// Needleman-Wunsch recurrence. No product-graph data structures are reused.
function distance(a,b,add,drop) {
  let prev=Array.from({length:b.length+1},(_,j)=>j*add);
  for(const t of a) {
    const row=[prev[0]+drop];
    for(let j=1;j<=b.length;j++)
      row.push(Math.min(row[j-1]+add,prev[j]+drop,t===b[j-1]?prev[j-1]:Infinity));
    prev=row;
  }
  return prev.at(-1);
}
const words=[[ ]];
for(let i=1;i<=6;i++)
  words.push(...words.filter(w=>w.length===i-1).flatMap(w=>["a","b"].map(x=>[...w,x])));
const languages=[
  {model:{initial:"s",accepting:["s"],transitions:[["s","a","s"]]},accept:w=>/^a*$/.test(w)},
  {model:{initial:"s",accepting:["t"],transitions:[["s","a","s"],["s","b","t"],["t","a","t"]]},
    accept:w=>/^a*ba*$/.test(w)},
  {model:{initial:"s",accepting:["u"],transitions:[["s","a","t"],["s","b","v"],["t","b","u"],["v","a","u"]]},
    accept:w=>w==="ab"||w==="ba"}
];
let alignments=0;
for(const {model,accept} of languages) {
  const candidates=words.filter(w=>accept(w.join("")));
  for(const path of words.filter(w=>w.length>0 && w.length<=5)) {
    const events=path.map((t,i)=>E(t,i,i+1,i));
    for(const [insert_cost,remove_cost] of [[1,1],[1,5],[4,1]]) {
      const result=call("align",{events,model,insert_cost,remove_cost}).alignments[0];
      const best=Math.min(...candidates.map(w=>distance(path,w,insert_cost,remove_cost)));
      assert.equal(result.cost,best);
      assert(accept(result.corrected.join("")));
      assert.deepEqual(result.steps.filter(x=>x.move!=="insert").map(x=>x.task),path);
      alignments++;
    }
  }
}
let membership=0;
for(let i=0;i<24;i++) {
  const seen=new Set(words.slice(1,15).filter(()=>draw(3)>0).map(w=>w.join("")));
  seen.add("a");
  let row=0;
  const events=[...seen].flatMap(w=>[...w].map((t,j)=>E(t,j,j+1,row++,null,w)));
  const {model}=call("discover_model",{events});
  for(const path of words.slice(1,31)) {
    const test=call("first_deviation",{events:path.map((t,j)=>E(t,j,j+1,j)),model});
    assert.equal(test.conforming,Number(seen.has(path.join(""))));
    membership++;
  }
}
console.log(JSON.stringify({routes:descriptions.length,refusals:bad,occupancy_oracles:occupancy,
  minimum_cost_oracles:alignments,language_checks:membership,seed:14957},null,2));
