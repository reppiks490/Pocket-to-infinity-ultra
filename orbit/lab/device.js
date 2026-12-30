/* The local browser runner accepts only registered PocketLab calculations.
 * External connectors and arbitrary program fragments cannot be selected.
 */
"use strict";
globalThis.PocketDevice = (() => {
  const {run,keys,need,length,integer,checkValue,validate}=PocketLab;
  const inventory=new Map(PocketLab.list().map(x=>[x.name,x]));
  const obj=v=>v!==null && typeof v==="object" && !Array.isArray(v);
  const own=(o,k)=>Object.hasOwn(o,k);
  function checkPath(path) {
    need(Array.isArray(path) && path.length<=12 && path.every(k=>typeof k==="string"?
      k.length>0 && k.length<=128 : integer(k,0,99999)),"Invalid result path.");
  }
  function pick(v,path) {
    for(const key of path) {
      need((Array.isArray(v) && Number.isSafeInteger(key) && key<v.length) ||
        (obj(v) && typeof key==="string" && own(v,key)), "Result field unavailable.");
      v=v[key];
    }
    return v;
  }
  function same(a,b) {
    if(a===b) return true;
    if(Array.isArray(a)) return Array.isArray(b) && a.length===b.length && a.every((v,i)=>same(v,b[i]));
    if(obj(a)) return keys(b,Object.keys(a)) && Object.keys(a).every(k=>same(a[k],b[k]));
    return false;
  }
  // On the first traversal, collect references without performing any calculation.
  function transform(root,inputs,entries,deps,outputs=null,limit=524288) {
    let budget=limit;
    function walk(x) {
      if(Array.isArray(x)) return x.map(walk);
      if(!obj(x)) return x;
      let v;
      if(own(x,"$from")) {
        need((keys(x,["$from","path"]) || keys(x,["$from","path","each"])) && entries.has(x.$from),
          "Unknown producer or invalid reference.");
        checkPath(x.path);
        if(own(x,"each")) checkPath(x.each);
        if(x.path.length) need(own(entries.get(x.$from).outputs,x.path[0]),"Unknown output field.");
        deps.add(x.$from);
        if(!outputs) return null;
        v=pick(outputs.get(x.$from),x.path);
        if(own(x,"each")) {
          need(Array.isArray(v) && v.length<=10000,"Expected a bounded list.");
          v=v.map(row=>pick(row,x.each));
        }
      } else if(own(x,"$input")) {
        need(keys(x,["$input"]) && typeof x.$input==="string" && own(inputs,x.$input),"Missing input.");
        v=inputs[x.$input];
      } else if(own(x,"$literal")) {
        need(keys(x,["$literal"]),"Invalid literal.");
        v=x.$literal;
      } else return Object.fromEntries(Object.entries(x).map(([k,t])=>[k,walk(t)]));
      budget-=length(v);
      need(budget>=0,"Expanded references exceed the size limit.");
      return v;
    }
    const result=walk(root);
    need(length(result)<=limit,"Expanded value is too large.");
    return result;
  }
  function compile(flow) {
    checkValue(flow);
    need((keys(flow,["steps","return"])||keys(flow,["steps","inputs","return"])) &&
      (!own(flow,"inputs") || obj(flow.inputs)) && Array.isArray(flow.steps) && integer(flow.steps.length,1,16) &&
      length(flow)<=500000,"Choose a workflow with 1–16 steps under 500 KB.");
    const inputs=flow.inputs??{},entries=new Map(),depends=new Map(),used=new Set();
    for (const step of flow.steps) {
      need((keys(step,["id","route","args"])||keys(step,["id","route","args","checks"])) &&
        typeof step.id==="string" && /^[A-Za-z][A-Za-z0-9_-]{0,39}$/.test(step.id) && !entries.has(step.id),
        "Check step names and fields.");
      need(inventory.has(step.route),"This workflow needs a calculation outside the device lab.");
      entries.set(step.id,inventory.get(step.route));
    }
    for (const {id,args,checks=[]} of flow.steps) {
      const deps=new Set(),entry=entries.get(id);
      need(keys(args,entry.input_schema.required) && Array.isArray(checks) && checks.length<=12,
        "Unexpected inputs or too many checks.");
      const fixed=transform(args,inputs,entries,deps);
      if(!deps.size) validate(entry.input_schema,fixed);
      for (const c of checks) {
        need(obj(c),"Invalid check.");
        checkPath(c.path);
        if(keys(c,["path","near","tolerance"])) {
          need(keys(c.near,["$from","path"]) && Number.isFinite(c.tolerance) && c.tolerance>=0 && c.tolerance<=1e6);
          transform(c.near,inputs,entries,deps);
        } else need(keys(c,["path","equals"]) || (keys(c,["path","min","max"]) &&
          Number.isFinite(c.min) && Number.isFinite(c.max) && c.min<=c.max),
          "Use equality, range or numeric cross-checks on this device.");
      }
      if(checks.length) used.add(id);
      depends.set(id,deps);
    }
    const selected=new Set();
    transform(flow.return,inputs,entries,selected,null,4000000);
    need(selected.size>0,"Return at least one step result.");
    for(const id of selected) used.add(id);
    for(const id of used) for(const other of depends.get(id)) used.add(other);
    need(used.size===entries.size,"Connect unused steps or select all results.");
    const done=new Set(),ordered=[];
    while(done.size<entries.size) {
      const ready=flow.steps.filter(r=>!done.has(r.id) && [...depends.get(r.id)].every(k=>done.has(k)));
      need(ready.length,"Cycle in workflow.");
      for(const r of ready) {
        ordered.push(r);
        done.add(r.id);
      }
    }
    return {inputs,ordered,entries};
  }
  function execute(flow) {
    const {inputs,ordered,entries}=compile(flow);
    const outputs=new Map(),receipts=[];
    let total=0;
    const start=performance.now();
    for(const {id,route,args,checks=[]} of ordered) {
      const values=transform(args,inputs,entries,new Set(),outputs);
      const result=run(route,values);
      for(const c of checks) {
        const value=pick(result,c.path);
        let ok=false;
        if(own(c,"equals")) ok=same(value,c.equals);
        else if(own(c,"near")) {
          const expected=pick(outputs.get(c.near.$from),c.near.path);
          ok=Number.isFinite(value) && Number.isFinite(expected) && Math.abs(value-expected)<=c.tolerance;
        } else ok=Number.isFinite(value) && value>=c.min && value<=c.max;
        need(ok,"A result check failed. No output released.");
      }
      const bytes=length(result);
      total+=bytes;
      need(total<=8000000,"Workflow result budget exceeded.");
      need(performance.now()-start<15000,"Calculation time limit exceeded.");
      outputs.set(id,result);
      receipts.push({id,route,checks:checks.length,bytes});
    }
    const result=transform(flow.return,inputs,entries,new Set(),outputs,4000000);
    return {status:"EXECUTED",permission:"local_compute",steps:receipts,result};
  }
  return Object.freeze({execute,compile});
})();
