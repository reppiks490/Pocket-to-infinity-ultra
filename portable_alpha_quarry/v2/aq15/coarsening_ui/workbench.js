(function(root){
"use strict";
const runtime=typeof module==="object"&&module.exports?require("./coarsening.js"):root.CoarseningRuntime;
const PREVIEW=200;
function calculate(raw){
 const result=runtime.aggregateJSON(raw);
 return {result,preview:result.bins.slice(0,PREVIEW),json:runtime.canonical(result)+"\n"};
}
const api={calculate,PREVIEW};
if(typeof module==="object"&&module.exports)module.exports=api;else root.Workbench=api;
})(globalThis);
