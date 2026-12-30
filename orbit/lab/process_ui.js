"use strict";
(()=>{
  const {need,readJSON}=PocketLab;
  const {render,seconds,stats,heading,svg,bar,block,table,invalidate,refused,fmt}=LabUI;
  const sample=PocketLab.list().find(x=>x.name==="process.build_log").example;
  const model=PocketLab.list().find(x=>x.name==="process.align").example.model;
  const roles=[["case","Case ID"],["task","Activity"],["start","Start"],["end","Finish"],["resource","Resource"]];
  let parsed=null,version=0,lastMode="path";
  const drafts={path:"Open\nReview\nClose",model:stringify(model)};
  const fields=new Map();
  for(const [key,title] of roles) {
    const label=make("label",title),select=make("select");
    select.id="map-"+key;
    fields.set(key,select);
    label.append(select);
    $("logColumns").append(label);
  }
  function resetTable() {
    parsed=null;
    $("logRun").disabled=true;
    $("logColumns").hidden=true;
    $("logSource").textContent="Read the columns after editing the CSV.";
    invalidate();
  }
  function readColumns(from) {
    resetTable();
    try {
      const text=$("logText").value.replace(/^\uFEFF/,"");
      need(new TextEncoder().encode(text).length<=120000,"CSV exceeds 120 KB.");
      const value=parseCsv(text);
      need(value.headers.length>=4 && value.rows.length,"Supply a header and at least one event with four columns.");
      roles.forEach(([key],i)=>{
        const select=fields.get(key);
        select.replaceChildren();
        if(key==="resource") select.add(new Option("Unassigned",""));
        for(const col of value.headers) select.add(new Option(col,col));
        const accepted={case:["case","case_id","ticket","order"],task:["step","activity","task","event"],
          start:["start","started","begin"],end:["end","finish","finished"],resource:["resource","team","station"]};
        select.value=value.headers.find(c=>accepted[key].includes(c.toLowerCase())) ??
          (key==="resource"?"":value.headers[i]);
      });
      parsed=value;
      $("logColumns").hidden=false;
      $("logRun").disabled=false;
      $("logSource").textContent=from+" · "+value.rows.length+" events. Check the five roles.";
    } catch(e) { $("logSource").textContent=e.message; }
  }
  function restore() {
    ++version;
    $("logFile").value="";
    $("logText").value=[sample.table.headers,...sample.table.rows].map(row=>row.join(",")).join("\n");
    $("logClock").value="seconds";
    $("logMode").value=lastMode="path";
    drafts.path="Open\nReview\nClose";
    drafts.model=stringify(model);
    $("logExpected").value=drafts.path;
    $("logInsert").value=$("logRemove").value="1";
    displayMode();
    readColumns("Example");
  }
  $("logText").oninput=()=>{++version;resetTable();};
  $("logMap").onclick=()=>{++version;readColumns("Pasted CSV");};
  $("logSample").onclick=restore;
  $("logFile").onchange=async()=>{
    const file=$("logFile").files?.[0];
    if(!file)return;
    const current=++version;
    resetTable();
    $("logText").value="";
    try {
      need(file.size<=120000,"CSV exceeds 120 KB.");
      const value=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());
      if(current!==version)return;
      $("logText").value=value;
      readColumns("Local CSV");
    } catch(e) {
      if(current===version) $("logSource").textContent=e instanceof PocketLab.Invalid?e.message:"Choose a UTF-8 CSV.";
    }
  };
  function displayMode() {
    const value=$("logMode").value;
    if(lastMode!=="observe") drafts[lastMode]=$("logExpected").value;
    lastMode=value;
    $("expectedLabel").hidden=$("logCosts").hidden=value==="observe";
    $("expectedHint").textContent=value==="model"?"States and transitions":"Activities in order";
    $("logExpected").value=drafts[value]??"";
  }
  $("logMode").onchange=displayMode;
  function workflow() {
    need(parsed,"Read the CSV columns first.");
    const columns=Object.fromEntries([...fields].map(([k,v])=>[k,v.value||null]));
    const inputs={columns,table:{headers:parsed.headers,rows:parsed.rows.map(r=>r.map(x=>x===""?null:x))},
      clock:$("logClock").value};
    const mode=$("logMode").value;
    if(mode==="observe")return {...deviceRecipes.process_observe,inputs};
    if(mode==="model") inputs.model=readJSON($("logExpected").value,120000);
    else {
      const tasks=$("logExpected").value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
      need(tasks.length>0 && tasks.length<=128,"Enter 1–128 expected activities.");
      inputs.model={initial:"q0",accepting:["q"+tasks.length],transitions:tasks.map((x,i)=>["q"+i,x,"q"+(i+1)])};
    }
    inputs.insert_cost=Number($("logInsert").value);
    inputs.remove_cost=Number($("logRemove").value);
    return {...deviceRecipes.process_review,inputs};
  }
  function chart(queue) {
    const chart=block("Open cases over time"), data=queue.timeline;
    chart.append(heading("Peak "+queue.peak,"Average "+fmt(queue.average)));
    if(!data.length){chart.append(make("small","All cases have zero duration."));return chart;}
    const start=data[0].start,span=queue.window_seconds;
    const plot=svg("svg",{viewBox:"0 0 480 115",role:"img","aria-label":"Open cases from first start to last completion, peak "+queue.peak,class:"lab-chart"});
    let d="M0 110";
    for(const e of data) {
      const y=110-100*e.count/queue.peak;
      d+="V"+y+"H"+(480*(e.end-start)/span);
    }
    plot.append(svg("path",{d:d+"V110Z",fill:"#49c5bf",opacity:".18"}),
       svg("path",{d,stroke:"#87f1df","stroke-width":"2.3",fill:"none"}));
    chart.append(plot,heading("0s",seconds(span)),make("small","Intervals run from each case’s first start to its last finish."));
    return chart;
  }
  function draw(root,r) {
    const total=r.paths.case_count,elapsed=r.time.elapsed.total;
    root.append(stats([["Cases",total],["Median cycle",seconds(r.time.elapsed.median)],
      ["Idle time",elapsed?fmt(100*r.time.wait_seconds/elapsed,1)+"%":"—","lilac"],
      ["Paths",r.paths.variant_count,"lilac"]]));
    const warnings=[];
    if(r.tied_start_rows.length)warnings.push(r.tied_start_rows.length+" start ties use source row order");
    if(r.identical_event_rows.length)warnings.push(r.identical_event_rows.length+" groups of identical events retained");
    if(warnings.length) root.append(make("p",warnings.join(" · "),"err"));
    const summary=block("Where time went");
    summary.append(heading("Across all cases",seconds(elapsed)));
    if(elapsed)summary.append(bar([[r.time.active_seconds/elapsed],[r.time.wait_seconds/elapsed,"wait"]]));
    const legend=make("div",undefined,"lab-legend");
    legend.append(make("b",seconds(r.time.active_seconds)+" active"),make("i",seconds(r.time.wait_seconds)+" waiting"));
    summary.append(legend);
    if(r.idle.hotspots.length) {
      for(const x of r.idle.hotspots.slice(0,5)) {
        summary.append(heading(x.from+" → "+x.to,seconds(x.total)+" · "+fmt(100*x.share,1)+"% of idle time"),
          bar([[x.share,"wait"]]));
      }
      summary.append(make("small","Each wait starts at the last completion before an idle gap. Times refer to observed intervals."));
    } else summary.append(make("small","There are no uncovered intervals between events."));
    root.append(summary);
    const deviations=block(r.repair?"Check a case":"Inspect a case");
    if(r.repair) deviations.append(heading(r.first.conforming+" of "+total+" follow the model",
      r.repair.inserts+" missing · "+r.repair.removals+" extra"));
    const selector=make("select"),detail=make("div"),label=make("label","Case","omit-print");
    selector.id="logCase";
    const rows=r.time.cases;
    for(const [i,x] of rows.entries()) selector.add(new Option(x.case+" · "+seconds(x.elapsed),String(i)));
    label.append(selector);
    function select() {
      const i=Number(selector.value),x=rows[i];
      detail.replaceChildren(heading(x.case,seconds(x.active)+" active · "+seconds(x.wait)+" waiting"));
      if(r.repair) {
        const a=r.repair.alignments[i];
        detail.append(make("p","Minimum edit cost "+a.cost+" · Source rows start at 0","lab-caption"));
        for(const step of a.steps) {
          const el=make("div",undefined,"lab-move "+step.move);
          el.append(make("span",step.move),make("b",step.task),make("span",step.row===null?"suggested":"row "+step.row));
          detail.append(el);
        }
      } else detail.append(make("p",r.paths.variants.find(v=>v.cases.includes(x.case)).path.join(" → ")));
    }
    selector.onchange=select;
    if(r.repair)selector.value=String(Math.max(0,r.repair.alignments.findIndex(x=>x.cost)));
    select();
    deviations.append(label,detail,make("small","Ordered by start time. A proposed edit explains the difference and leaves the source log intact."));
    root.append(deviations,chart(r.queue));
    const paths=block("Common paths");
    for(const v of r.paths.variants.slice(0,6)) paths.append(heading(v.path.join(" → "),v.count+" ×"),bar([[v.share]]));
    paths.append(make("small",r.visits.affected_cases+" cases revisit an activity. Repeated steps used "+seconds(r.visits.repeat_seconds)+" of service time."));
    root.append(paths);
    if(r.resources.resources.length) {
      const busy=block("Resource overlap");
      busy.append(table(["Resource","Busy","Peak","Overlap"],r.resources.resources.map(x=>
        [x.resource,seconds(x.busy),x.peak,seconds(x.overlap_seconds)])));
      busy.append(make("small","Overlap counts time with at least two simultaneous records. Capacity depends on what the resource represents."));
      root.append(busy);
    }
  }
  $("logRun").onclick=()=>{
    try{render("Event log review",workflow(),draw,$("logSource").textContent.split(" · ")[0]+".");}
    catch(e){refused(e);}
  };
  restore();
})();
