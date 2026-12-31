(function(){
"use strict";
const el=id=>document.getElementById(id);let current=null;
const fields=["start","end","expected","observed","count","null_count","missing_count","sum","mean","min","max","first","last"];
const sample='{"start":"1970-01-01T00:00:00Z","end":"1970-01-01T00:02:00Z","source_seconds":30,"target_seconds":60,"null_policy":"skip","missing_policy":"count","observations":[{"timestamp":"1970-01-01T00:00:30Z","value":0.1},{"timestamp":"1970-01-01T00:00:00Z","value":0.2}]}';
function reset(){current=null;el("summary").textContent="";el("preview").replaceChildren();el("export").disabled=true;}
function status(s){el("status").textContent=s;}
function cell(tag,s){const e=document.createElement(tag);e.textContent=s;return e;}
function calculate(e){e.preventDefault();reset();
 try{current=Workbench.calculate(el("request").value);const r=current.result,s=r.summary;
 el("summary").textContent=`Source: ${r.source_seconds}s; target: ${r.target_seconds}s. Expected ${s.expected}; observed ${s.observed}; valid ${s.count}; null ${s.null_count}; missing ${s.missing_count}. Exact sum ${s.output_sum}. All conservation checks passed.`;
 const table=document.createElement("table"),cap=cell("caption",`Showing ${current.preview.length} of ${r.bins.length} bins; JSON includes all bins. — means unavailable.`),head=document.createElement("thead"),tr=document.createElement("tr");
 table.append(cap);for(const key of fields){const th=cell("th",key.replaceAll("_"," "));th.scope="col";tr.append(th);}head.append(tr);table.append(head);
 const body=document.createElement("tbody");for(const b of current.preview){const row=document.createElement("tr");for(const k of fields)row.append(cell("td",b[k]===null?"—":String(b[k])));body.append(row);}table.append(body);el("preview").append(table);
 el("export").disabled=false;status("Calculation complete. Missing and null counts stay separate.");
 }catch(e){status("Request refused: "+e.message);}
}
el("request").value=sample;el("form").addEventListener("submit",calculate);
el("request").addEventListener("input",()=>{reset();status("Input changed; calculate again.");});
el("sample").addEventListener("click",()=>{el("request").value=sample;reset();status("Synthetic example restored; calculate again.");});
el("export").addEventListener("click",()=>{if(!current)return;const u=URL.createObjectURL(new Blob([current.json],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="utc-coarsening.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);});
})();
