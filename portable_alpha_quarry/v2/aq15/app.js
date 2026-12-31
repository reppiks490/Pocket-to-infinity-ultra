(function(){
"use strict";
const q=id=>document.getElementById(id);
let current=null;
function clear(){current=null;q("result").replaceChildren();q("download-json").disabled=true;q("download-csv").disabled=true;}
function cell(tag,text){const e=document.createElement(tag);e.textContent=text;return e;}
function calculate(event){
  event.preventDefault();clear();q("status").textContent="";
  try{
    const fields={title:q("title").value,quantities:q("quantities").value,costs:q("costs").value,batches:q("batches").value,fixed:q("fixed").value};
    current=ScenarioModel.model(ScenarioModel.parseInput(fields));
    const table=document.createElement("table"),cap=cell("caption",current.assumptions.title+" — computed scenarios (costs in integer cents)");
    table.append(cap);
    const header=document.createElement("thead"),tr=document.createElement("tr"),keys=Object.keys(current.rows[0]);
    keys.forEach(k=>{const th=cell("th",k.replaceAll("_"," "));th.scope="col";tr.append(th);});
    header.append(tr);table.append(header);
    const body=document.createElement("tbody");
    current.rows.forEach(row=>{const tr=document.createElement("tr");keys.forEach(k=>tr.append(cell("td",String(row[k]))));body.append(tr);});
    table.append(body);q("result").append(table);
    q("status").textContent=current.scenario_count+" scenarios calculated.";
    q("download-json").disabled=false;q("download-csv").disabled=false;
  }catch(e){q("status").textContent=e.message;}
}
function download(kind){
  if(!current)return;
  const body=kind==="json"?JSON.stringify(current,null,2)+"\n":ScenarioModel.toCSV(current);
  const url=URL.createObjectURL(new Blob([body],{type:kind==="json"?"application/json":"text/csv;charset=utf-8"}));
  const link=document.createElement("a");link.href=url;link.download="materials-scenarios."+kind;
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
q("scenario-form").addEventListener("submit",calculate);
q("scenario-form").addEventListener("input",()=>{clear();q("status").textContent="Inputs changed. Calculate again.";});
q("download-json").addEventListener("click",()=>download("json"));
q("download-csv").addEventListener("click",()=>download("csv"));
})();
