(function(root){
"use strict";
function need(ok){if(!ok)throw new Error("Invalid scenario assumptions.");}
function axes(v,min,max){
  need(Array.isArray(v)&&v.length>0&&v.length<=30&&v.every(x=>Number.isSafeInteger(x)&&x>=min&&x<=max)&&new Set(v).size===v.length);
  return v;
}
function model(q){
  need(q!==null&&typeof q==="object"&&!Array.isArray(q)&&Object.keys(q).sort().join(",")==="batches,fixed_cost_cents,quantities,title,unit_cost_cents");
  const title=q.title;
  need(typeof title==="string"&&[...title].length>=1&&[...title].length<=100&&title===title.trim()&&![...title].some(c=>c!==" "&&/[\p{C}\p{Z}]/u.test(c)));
  const quantities=axes(q.quantities,1,100000),costs=axes(q.unit_cost_cents,0,10000000),batches=axes(q.batches,1,1000),fixed=q.fixed_cost_cents;
  need(Number.isSafeInteger(fixed)&&fixed>=0&&fixed<=100000000&&quantities.length*costs.length*batches.length<=500);
  const rows=[];
  for(const qty of quantities)for(const cost of costs)for(const batch of batches){
    const units=qty*batch,variable=units*cost,total=variable+fixed;
    need(Number.isSafeInteger(total)&&total<=999999999999999);
    rows.push({scenario:rows.length+1,quantity_per_batch:qty,unit_cost_cents:cost,batches:batch,fixed_cost_cents:fixed,total_units:units,variable_cost_cents:variable,total_cost_cents:total});
  }
  return {assumptions:q,rows,scenario_count:rows.length,cost_unit:"integer cents"};
}
function parseList(raw,label){
  const words=raw.trim().split(",").map(s=>s.trim());
  if(words.some(s=>!/^(0|[1-9][0-9]*)$/.test(s)))throw new Error(label+" must contain comma-separated nonnegative whole numbers.");
  return words.map(s=>Number(s));
}
function parseInput(fields){
  if(!/^(0|[1-9][0-9]*)$/.test(fields.fixed.trim()))throw new Error("Fixed cost must be a nonnegative whole number of cents.");
  return {title:fields.title,quantities:parseList(fields.quantities,"Quantities"),unit_cost_cents:parseList(fields.costs,"Unit costs"),batches:parseList(fields.batches,"Batches"),fixed_cost_cents:Number(fields.fixed.trim())};
}
function toCSV(result){
  const columns=Object.keys(result.rows[0]);
  return columns.join(",")+"\r\n"+result.rows.map(row=>columns.map(k=>String(row[k])).join(",")).join("\r\n")+"\r\n";
}
const api={model,parseInput,toCSV};
if(typeof module==="object"&&module.exports)module.exports=api;
else root.ScenarioModel=api;
})(typeof globalThis!=="undefined"?globalThis:this);
