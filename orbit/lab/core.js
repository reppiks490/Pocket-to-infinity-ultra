/* Pocket calculation core. Identical source in Galaxy Atlas and Node.
 * This module has no I/O, dynamic imports, expression language or host hooks.
 */
"use strict";
globalThis.PocketLab = (() => {
  class Invalid extends Error {}
  function need(condition, message = "Check the supplied fields.") {
    if (!condition) throw new Invalid(message);
  }
  const table = new Map();
  const object = v => v !== null && typeof v === "object" && !Array.isArray(v);
  const length = v => new TextEncoder().encode(JSON.stringify(v)).length;
  const by = (a,b) => a < b ? -1 : a > b ? 1 : 0;
  function group(rows, key) {
    const result = new Map();
    for (const row of rows) {
      const id = key(row);
      if (!result.has(id)) result.set(id, []);
      result.get(id).push(row);
    }
    return result;
  }
  function quantile(values, p) {
    need(values.length && p >= 0 && p <= 1);
    const v = values.slice().sort((a,b) => a-b);
    const x = (v.length-1)*p, lo = Math.floor(x);
    return v[lo] + (x-lo)*(v[Math.ceil(x)]-v[lo]);
  }
  function sum(values) {
    // Neumaier compensation also handles the larger addend arriving last.
    let s = 0, c = 0;
    for (const v of values) {
      const t = s + v;
      c += Math.abs(s) >= Math.abs(v) ? (s-t)+v : (v-t)+s;
      s = t;
    }
    return s+c;
  }
  const mean = v => sum(v)/v.length;
  const finite = (v,lo=-1e12,hi=1e12) => Number.isFinite(v) && v>=lo && v<=hi;
  const integer = (v,lo,hi) => Number.isSafeInteger(v) && v>=lo && v<=hi;
  const label = (v,max=64) => typeof v==="string" && v.length>0 && v.length<=max &&
    v.trim()===v && !/[\u0000-\u001f\u007f-\u009f\ud800-\udfff]/u.test(v);
  function keys(v, fields) {
    return object(v) && Object.keys(v).length===fields.length && fields.every(k=>Object.hasOwn(v,k));
  }
  const schema = {
    int:(minimum,maximum)=>({type:"integer", minimum, maximum}),
    num:(minimum,maximum)=>({type:"number", minimum, maximum}),
    array:(items,minItems,maxItems)=>({type:"array",minItems,maxItems,items}),
    text:(maxLength=64,minLength=1)=>({type:"string",minLength,maxLength}),
    choose:(...values)=>({type:"string",enum:values}),
    object:properties=>({type:"object",properties,required:Object.keys(properties),additionalProperties:false}),
    bool:{type:"boolean"},
    nullable:s=>({...s,type:[s.type,"null"]})
  };
  function matches(type, v) {
    switch(type) {
      case "null": return v === null;
      case "integer": return Number.isSafeInteger(v);
      case "number": return Number.isFinite(v);
      case "object": return object(v);
      case "array": return Array.isArray(v);
      case "boolean": case "string": return typeof v===type;
      default: return false;
    }
  }
  function validate(s,v) {
    if (s.type) need([s.type].flat().some(t=>matches(t,v)), "Wrong field type.");
    if (s.enum) need(s.enum.includes(v), "Choose a listed option.");
    if (v===null) return;
    if (object(v) && s.properties) {
      need(keys(v,s.required), "Missing or unexpected fields.");
      for (const [k,prop] of Object.entries(s.properties)) validate(prop,v[k]);
    }
    if (Array.isArray(v)) {
      need(v.length >= (s.minItems ?? 0) && v.length <= (s.maxItems ?? 100000), "Wrong list length.");
      if (s.items) for (const row of v) validate(s.items,row);
    }
    if (typeof v === "string")
      need(v.length >= (s.minLength ?? 0) && v.length <= (s.maxLength ?? 524288), "Wrong text length.");
    if (typeof v === "number")
      need(finite(v,s.minimum ?? -Infinity, s.maximum ?? Infinity), "Number outside limits.");
  }
  function checkValue(v,depth=0) {
    need(depth<=28,"Value is nested too deeply.");
    if (typeof v==="string") need(!/[\ud800-\udfff]/u.test(v), "Invalid Unicode.");
    else if (typeof v==="number") need(Number.isFinite(v),"Undefined or overflowing result.");
    else if (Array.isArray(v)) for (const x of v) checkValue(x,depth+1);
    else if (object(v)) {
      for (const [k,x] of Object.entries(v)) {
        need(!/[\ud800-\udfff]/u.test(k),"Invalid Unicode key.");
        checkValue(x,depth+1);
      }
    } else need(v===null || typeof v==="boolean","Unsupported value.");
  }
  // Check object names before JSON.parse can discard earlier duplicate keys.
  function readJSON(text,max=524288) {
    need(typeof text==="string" && text.length<=max &&
      new TextEncoder().encode(text).length<=max, "Input exceeds the byte limit.");
    const stack=[];
    for (const match of text.matchAll(/"(?:\\[\s\S]|[^"\\])*"\s*:?|[[\]{}]/g)) {
      const t=match[0];
      if(t==="{"||t==="[") {
        need(stack.length<28,"JSON is nested too deeply.");
        stack.push(t==="{" ? new Set() : null);
      } else if (t==="}"||t==="]") stack.pop();
      else if (t.endsWith(":")) {
        const key=JSON.parse(t.slice(0,-1)), names=stack.at(-1);
        need(names && !names.has(key),"Duplicate object key.");
        names.add(key);
      }
    }
    const value = JSON.parse(text);
    checkValue(value);
    return value;
  }
  function define(name,description,properties,outputs,example,calculate) {
    need(/^[a-z][a-z0-9]*\.[a-z][a-z0-9_]+$/.test(name) && !table.has(name));
    const input_schema=schema.object(properties);
    validate(input_schema,example);
    table.set(name,{meta:{name,description,input_schema,outputs,example},calculate});
  }
  function run(name,args) {
    const item=table.get(name);
    need(item,"This calculation is unavailable on this device.");
    checkValue(args);
    need(length(args)<=524288,"Calculation input exceeds 512 KiB.");
    validate(item.meta.input_schema,args);
    const result=item.calculate(args);
    checkValue(result);
    const {outputs}=item.meta;
    need(keys(result,Object.keys(outputs)) && Object.keys(outputs).every(k=>
      [outputs[k]].flat().some(t=>matches(t,result[k]))),"Unexpected result shape.");
    need(length(result)<=4000000, "Result exceeds 4 MB.");
    return result;
  }
  const list=()=>JSON.parse(JSON.stringify([...table.values()].map(r=>r.meta)));
  return Object.freeze({need,by,group,sum,mean,quantile,keys,label,finite,integer,
    schema,define,list,run,Invalid,readJSON,checkValue,length,validate});
})();
