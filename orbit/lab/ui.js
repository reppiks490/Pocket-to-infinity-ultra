/* Mobile Atlas. User content enters the document only via text and form values. */
"use strict";
globalThis.LabUI=(()=>{
  const {need,readJSON,length}=PocketLab;
  const list=PocketLab.list(),index=new Map(list.map(x=>[x.name,x]));
  const panels=new Map(),supports=route=>index.has(route);
  const fmt=(n,places=2)=>n===null?"—":n.toLocaleString("en-US",{maximumFractionDigits:places});
  function seconds(n) {
    if(n<60) return fmt(n)+"s";
    if(n<3600) return fmt(n/60,1)+"m";
    if(n<86400) return fmt(n/3600,1)+"h";
    return fmt(n/86400,1)+"d";
  }
  function block(title) {
    const el=make("section",undefined,"lab-block");
    el.append(make("h3",title));
    return el;
  }
  function stats(cards) {
    const pane=make("div",undefined,"lab-stats");
    for(const [label,value,color=""] of cards) {
      const box=make("div",undefined,"lab-stat "+color);
      box.append(make("small",label),make("b",String(value)));
      pane.append(box);
    }
    return pane;
  }
  function bar(segments) {
    const wrapper=make("div",undefined,"lab-bar");
    wrapper.setAttribute("aria-hidden","true");
    for(const [value,style=""] of segments) {
      const el=make("span",undefined,style);
      el.style.width=(100*Math.max(0,Math.min(1,value)))+"%";
      wrapper.append(el);
    }
    return wrapper;
  }
  function heading(title,metric) {
    const el=make("div",undefined,"lab-heading");
    el.append(make("b",String(title)),make("span",String(metric)));
    return el;
  }
  function table(headers,rows) {
    const wrap=make("div",undefined,"lab-tabular"),tbl=make("table");
    const header=tbl.createTHead().insertRow();
    for(const h of headers) header.append(make("th",h));
    const body=tbl.createTBody();
    for(const row of rows) {
      const tr=body.insertRow();
      for(const v of row)tr.append(make("td",v===null?"—":String(v)));
    }
    wrap.append(tbl);
    return wrap;
  }
  function svg(tag,attributes) {
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attributes)) el.setAttribute(k,String(v));
    return el;
  }
  function download(filename,bytes,type) {
    const anchor=make("a"),url=URL.createObjectURL(new Blob([bytes],{type}));
    anchor.href=url;
    anchor.download=filename;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function invalidate(message="Run an analysis to see results.") {
    $("labTitle").textContent="Results";
    $("labOutput").replaceChildren();
    $("labJson").textContent=$("labTally").textContent="";
    $("labDownloads").hidden=true;
    for(const k of ["labReport","labResult","labWorkflow"]) $(k).onclick=null;
    $("labNotice").className="sub";
    $("labNotice").textContent=message;
  }
  function refused(e) {
    invalidate(e instanceof SyntaxError?"Check JSON syntax.":e instanceof Error?e.message:"Calculation failed.");
    $("labNotice").className="err";
    $("labNotice").scrollIntoView({block:"center"});
  }
  function render(title,flow,draw,info="") {
    invalidate();
    try {
      const output=PocketDevice.execute(flow), area=$("labOutput");
      if(draw) draw(area,output.result);
      else area.append(make("pre",stringify(output.result)));
      const steps=output.steps.length,checks=output.steps.reduce((s,x)=>s+x.checks,0);
      $("labNotice").textContent=[info,"Ran on this device."].filter(Boolean).join(" ");
      $("labTally").textContent=steps+" step"+(steps===1?"":"s")+" · "+checks+" checks";
      $("labTitle").textContent=title;
      $("labJson").textContent=stringify(output);
      $("labDownloads").hidden=false;
      $("labWorkflow").onclick=()=>download("pocket-workflow.json",JSON.stringify(flow)+"\n","application/json");
      $("labResult").onclick=()=>download("pocket-results.json",JSON.stringify(output)+"\n","application/json");
      $("labReport").onclick=()=>{
        const section=area.cloneNode(true);
        for(const el of section.querySelectorAll("button,select,input,textarea,.omit-print")) el.remove();
        const content=make("main");
        content.append(make("h1",title),make("p",$("labNotice").textContent),section,
          make("h2","Calculation record"),table(["Step","Route","Checks"],output.steps.map(s=>[s.id,s.route,s.checks])));
        const style=":root{--cyan:#87f1df;--rose:#ffb5ac;--lilac:#c0aaff;--line:#45506d;--muted:#c4cde3;--ink:white}body{font:16px/1.45 system-ui;background:#080b16;color:white;margin:24px auto;padding:0 16px;max-width:860px;overflow-wrap:anywhere}section{margin:12px 0}pre{white-space:pre-wrap}h3,p{margin:0}.sub,small{color:var(--muted)}";
        const raw='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>Pocket report</title><style>'+
          style+$("labStyle").textContent+'</style><body>'+content.outerHTML+'</body></html>';
        download("pocket-report.html",raw,"text/html;charset=utf-8");
      };
      if(matchMedia("(max-width:850px)").matches) {
        $("labTitle").focus({preventScroll:true});
        $("labTitle").scrollIntoView({block:"start"});
      }
    } catch(e) {refused(e);}
  }
  function panel(id) {
    if(!panels.has(id)) return;
    for(const [other,el] of panels) el.hidden=id!==other;
    for(const el of $("labChoices").querySelectorAll("[data-lab]"))
      el.setAttribute("aria-pressed",String(id===el.dataset.lab));
    invalidate();
  }
  for(const el of $("labChoices").querySelectorAll("[data-lab]")) {
    const id=el.dataset.lab,section=$("lab-"+id);
    panels.set(id,section);
    el.onclick=()=>panel(id);
    section.addEventListener("input",()=>invalidate("Inputs changed. Run again to refresh results."));
  }
  const drafts=new Map();
  let selected;
  function tool(name,reset=false) {
    if(selected && !reset) {
      const v=$("toolData").value;
      if(v===stringify(index.get(selected).example)) drafts.delete(selected);
      else {
        let total=v.length;
        for(const [k,text] of drafts) if(k!==selected) total+=text.length;
        if(total>2000000) {
          $("labTool").value=selected;
          refused(new Error("Drafts are full. Shorten the arguments or reset a draft before switching calculations."));
          return;
        }
        drafts.set(selected,v);
      }
    }
    if(reset) drafts.delete(name);
    selected=name;
    const current=index.get(name);
    $("labTool").value=name;
    $("toolPurpose").textContent=current.description;
    $("toolData").value=drafts.get(name)??stringify(current.example);
    $("toolSchema").textContent=stringify({inputs:current.input_schema,outputs:current.outputs});
    invalidate();
  }
  for(const info of list) $("labTool").add(new Option(info.name,info.name));
  tool(list[0].name);
  $("labTool").onchange=()=>tool($("labTool").value);
  $("toolSample").onclick=()=>tool($("labTool").value,true);
  $("toolRun").onclick=()=>{
    try{
      const route=$("labTool").value;
      const data=readJSON($("toolData").value);
      need(keysForTool(route,data),"Check required fields.");
      const args=Object.fromEntries(Object.keys(data).map(k=>[k,{$input:k}]));
      render(route,{inputs:data,steps:[{id:"calculation",route,args}],return:{$from:"calculation",path:[]}});
    } catch(e) {refused(e);}
  };
  function keysForTool(route,data) {
    return PocketLab.keys(data,index.get(route).input_schema.required);
  }
  function openTool(name) {
    panel("tools");
    tool(name);
    tab("lab");
    $("labTool").focus({preventScroll:true});
  }
  $("runHere").onclick=()=>{
    try {
      const input=readJSON(flow());
      tab("lab");
      render("Device workflow",input);
    } catch(e) {refused(e);}
  };
  return {fmt,seconds,block,stats,bar,heading,table,svg,download,invalidate,refused,render,openTool,supports};
})();
