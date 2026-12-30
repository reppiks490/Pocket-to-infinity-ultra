/* Atlas measurement desk. Source files and results live only in this page. */
"use strict";
(()=>{
  const refs=__LAB_REFERENCE__;
  const {need,finite,list}=PocketLab;
  const {render,stats,block,heading,table,svg,invalidate,refused}=LabUI;
  const samples=new Map(list().map(t=>[t.name,t.example]));
  const demo={id:"Lab sample",family:"polynomial",...samples.get("instrument.polynomial")};
  const examples=[demo,...refs];
  const families=[
    ["polynomial","Polynomial",[],[]],
    ["saturation","Saturation",["plateau","rate"],[10,.5]],
    ["gaussian","Gaussian",["area scale","width","center"],[10,2,4]],
    ["power","Power law",["scale","exponent"],[1,1]],
    ["attenuation","Attenuation",["rate","offset","linear"],[.1,.01,.02]],
    ["triple_decay","Three exponential decays",["a₁","rate₁","a₂","rate₂","a₃","rate₃"],[1,.5,2,2,3,4]],
    ["double_peak","Two peaks + decaying baseline",["base","rate","height₁","center₁","width₁","height₂","center₂","width₂"],
      [2,.1,4,3,1,5,8,1]],
    ["rational_cubic","Cubic rational function",["p₀","p₁","p₂","p₃","q₁","q₂","q₃"],[1,1,1,.1,.5,.1,.01]],
    ["logistic","Logistic",["low","high","midpoint","width"],[0,10,2,1]]
  ];
  for(const [name,title] of families)$("sciFamily").add(new Option(title,name));
  for(const e of examples)$("sciRef").add(new Option((e.certified?"NIST · ":"")+e.id+" · "+e.x.length+" points",e.id));
  let active=null,source=null,version=0;
  const current=()=>examples.find(e=>e.id===$("sciRef").value);
  function num(t) {
    const v=t.trim();
    need(/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(v) && Number.isFinite(Number(v)),
      "Fill each selected column with finite decimal values. Remove units and blank readings.");
    return Number(v);
  }
  function fmt(x,n=5){
    if(x===null)return "—";
    if(x===0)return "0";
    return Math.abs(x)<.001 || Math.abs(x)>=1e6 ? x.toExponential(n-1) : String(+x.toPrecision(n));
  }
  function clear(){
    source=null;active=null;
    $("sciRun").disabled=$("sciRecover").disabled=true;
    $("sciAlt").hidden=true;
    for(const k of ["sciX","sciY","sciW"])$(k).replaceChildren();
    $("sciSource").textContent="Read the columns after editing the CSV.";
    invalidate();
  }
  function setColumns(label,ref=null){
    clear();
    try{
      const text=$("sciText").value.replace(/^\uFEFF/,"");
      need(new TextEncoder().encode(text).length<=120000,"CSV exceeds 120 KB.");
      const data=parseCsv(text);
      need(data.headers.length>=2 && data.rows.length>=3,"Use a header and at least three paired readings.");
      const [x,y,w]=["sciX","sciY","sciW"].map($);
      w.add(new Option("Equal precision",""));
      for(const h of data.headers)for(const column of [x,y,w])column.add(new Option(h,h));
      const preferred=(regex,fallback)=>data.headers.find(h=>regex.test(h))??fallback;
      x.value=preferred(/^(x|input|level|time)$/i,data.headers[0]);
      y.value=preferred(/^(y|reading|response|output)$/i,data.headers.find(h=>h!==x.value));
      w.value=preferred(/^(weight|precision)$/i,"");
      source=data;active=ref;
      $("sciRun").disabled=$("sciRecover").disabled=false;
      $("sciSource").textContent=label+" · "+data.rows.length+" observations. Check the selected columns.";
    }catch(e){$("sciSource").textContent=e.message;}
  }
  function options(start){
    const [name,,names,fallback]=families.find(([key])=>key===$("sciFamily").value);
    const poly=name==="polynomial";
    $("sciInverse").hidden=$("sciDegreeLabel").hidden=!poly;
    $("sciInitialLabel").hidden=poly;
    $("sciAlt").hidden=!active?.starts || active.family!==name;
    $("sciHint").textContent="Start values · "+names.join(", ");
    $("sciInitial").value=(start??fallback).join(", ");
    invalidate();
  }
  function load(){
    version++;
    const ref=current();
    $("sciFile").value="";
    $("sciText").value="x,y\n"+ref.x.map((v,i)=>v+","+ref.y[i]).join("\n");
    $("sciFamily").value=ref.family;
    $("sciDegree").value=String(ref.degree??2);
    setColumns((ref.certified?"NIST StRD · ":"")+ref.id,ref);
    options(ref.starts?.[0]);
  }
  $("sciLoad").onclick=load;
  $("sciAlt").onclick=()=>options(active?.starts?.[1]);
  $("sciFamily").onchange=()=>options();
  $("sciText").oninput=()=>{version++;clear();};
  $("sciMap").onclick=()=>{version++;setColumns("Pasted data");};
  $("sciFile").onchange=async()=>{
    const file=$("sciFile").files?.[0];
    if(!file)return;
    const i=++version;
    clear();$("sciText").value="";
    try{
      need(file.size<=120000,"CSV exceeds 120 KB.");
      const value=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());
      if(i!==version)return;
      $("sciText").value=value;
      setColumns("Local CSV");
    } catch(e){
      if(i===version)$("sciSource").textContent=e instanceof PocketLab.Invalid?e.message:"Choose a UTF-8 CSV.";
    }
  };
  function job(inverse) {
    need(source,"Read columns before running.");
    const indices=["sciX","sciY","sciW"].map(k=>source.headers.indexOf($(k).value));
    const [u,v,w]=indices;
    need(u>=0 && v>=0 && new Set(indices).size===3,"Choose distinct columns for levels, readings and weights.");
    const column=j=>source.rows.map(row=>num(row[j]));
    const x=column(u),y=column(v),weights=w<0?[]:column(w),family=$("sciFamily").value;
    const inputs={x,y,weights},lo=Math.min(...x),hi=Math.max(...x);
    if(family==="polynomial")inputs.degree=Number($("sciDegree").value);
    else {
      need(!inverse && x.length<=600,"Use up to 600 pairs for a nonlinear response.");
      inputs.family=family;
      inputs.initial=$("sciInitial").value.split(",").map(num);
      inputs.max_iterations=400;
    }
    if(inverse) inputs.readings=$("sciReadings").value.split(",").map(num);
    else {
      inputs.levels=Array.from({length:121},(_,i)=>i===0?lo:i===120?hi:lo+(hi-lo)*i/120);
      inputs.confidence=Number($("sciConfidence").value);
    }
    const recipe=inverse?"calibration_unknown":family==="polynomial"?"calibration_curve":"nonlinear_response";
    const ref=active?.certified && active.family===family && active.degree===inputs.degree &&
      u===0 && v===1 && w<0?active:null;
    return {workflow:{...deviceRecipes[recipe],inputs},ref};
  }
  function plot(a,r,residual=false) {
    const {x,y}=a,curve=r.band.rows,lo=Math.min(...x),hi=Math.max(...x);
    const yy=residual?r.fit.residuals:y;
    let floor=Math.min(...yy),ceiling=Math.max(...yy);
    if(residual){
      const size=Math.max(Math.abs(floor),Math.abs(ceiling),1e-14);
      floor=-size;ceiling=size;
    }else for(const c of curve){
      floor=Math.min(floor,c.mean_interval[0]);
      ceiling=Math.max(ceiling,c.mean_interval[1]);
    }
    if(floor===ceiling){floor--;ceiling++;}
    const X=v=>10+460*(v-lo)/(hi-lo),Y=v=>12+164*(ceiling-v)/(ceiling-floor);
    const label=residual?"Difference between readings and fitted response":"Readings and fitted response with pointwise mean intervals";
    const panel=block(residual?"Residuals":"Response curve");
    const chart=svg("svg",{class:"lab-chart",viewBox:"0 0 480 188",role:"img","aria-label":label});
    for(const k of [0,1,2,3,4]){
      const pos=12+41*k;
      chart.append(svg("line",{x1:10,x2:470,y1:pos,y2:pos,stroke:residual && k===2?"#b7c4e5":"#303953","stroke-width":1}));
    }
    if(!residual){
      const points=f=>curve.map(c=>X(c.level)+","+Y(f(c)));
      const area=[...points(c=>c.mean_interval[0]),...points(c=>c.mean_interval[1]).reverse()];
      chart.append(svg("polygon",{points:area.join(" "),fill:"#8b7aff",opacity:".35"}));
      chart.append(svg("polyline",{points:points(c=>c.estimate).join(" "),stroke:"#87f1df",fill:"none","stroke-width":2.5}));
    }
    for(let i=0;i<x.length;i++)chart.append(svg("circle",{cx:X(x[i]),cy:Y(yy[i]),r:x.length>100?2.1:3.5,
      fill:residual?"#c0aaff":"#ffbb9e",opacity:".9"}));
    panel.append(heading("y range",fmt(floor,4)+" to "+fmt(ceiling,4)),chart,
      heading("x from "+fmt(lo,4),fmt(hi,4)));
    if(!residual){
      const legend=make("div",undefined,"lab-legend");
      legend.append(make("b","Fit"),make("i",Math.round(a.confidence*100)+"% mean interval"),make("span","● Observations"));
      const label=make("label","Inspect a level","omit-print");
      const slider=make("input");
      slider.type="range";slider.min="0";slider.max="120";slider.value="60";slider.id="sciLevel";
      slider.style.width="100%";
      label.append(slider);
      const detail=make("div");
      function show(){
        const c=curve[Number(slider.value)];
        const interval=v=>v.map(z=>fmt(z)).join(" to ");
        detail.replaceChildren(heading("At "+fmt(c.level),fmt(c.estimate)),
          heading("Mean",interval(c.mean_interval)),heading("One new reading",interval(c.observation_interval)));
        slider.setAttribute("aria-valuetext","Input "+fmt(c.level)+" predicts "+fmt(c.estimate));
      }
      slider.oninput=show;
      show();panel.append(legend,label,detail);
    }
    return panel;
  }

  function draw(root,r,a,reference){
    const f=r.fit,numbers=f.parameters??f.coefficients,names=f.names??numbers.map((_,i)=>"x^"+i);
    root.append(stats([["Pairs",a.x.length],["RMSE",fmt(f.rmse,4)],["Residual df",f.df,"lilac"],
      [f.parameters?"Iterations":"Degree",f.parameters?f.iterations:f.degree,"lilac"]]));
    if(r.inverse) {
      const unknown=block("Possible levels");
      for(const row of r.inverse.readings) {
        unknown.append(heading("Reading "+fmt(row.reading),row.status.replaceAll("_"," ").toLowerCase()));
        for(const x of row.candidates)unknown.append(heading("Level "+fmt(x.level,7),
          x.unstable?"Low sensitivity":"Slope "+fmt(x.slope)));
      }
      unknown.append(make("small","Inverse estimates are confined to the measured interval. Nearby roots may merge at numerical resolution."));
      root.append(unknown);
    }else root.append(plot(a,r));
    const parameters=block("Parameter estimates");
    const c=reference?.certified;
    const headers=["Term","Estimate","Std. error"];
    if(c)headers.push("NIST");
    const rows=numbers.map((v,i)=>{
      const row=[names[i],fmt(v,7),fmt(f.standard_errors[i],5)];
      if(c)row.push(fmt(c.parameters[i],7));
      return row;
    });
    if(f.formula)parameters.append(make("p",f.formula,"sub"));
    parameters.append(table(headers,rows),heading("Weighted squared error",fmt(f.sse,7)));
    if(c){
      const max=Math.max(...numbers.map((b,i)=>Math.abs((b-c.parameters[i])/c.parameters[i])));
      parameters.append(heading("Max relative difference",fmt(max,4)),
        make("small","NIST StRD · "+reference.id+". Certified coefficients enter this comparison only after fitting."));
    }
    if(f.initialization)parameters.append(heading("Starting method",f.initialization.replaceAll("_"," ").toLowerCase()));
    root.append(parameters);
    if(!r.inverse)root.append(plot(a,r,true));
    const checks=block("What to check");
    checks.append(heading("Stationarity",r.audit.stationary?"Passed":"Check the fit"));
    if(r.replicates){
      checks.append(heading("Lack of fit",r.replicates.p_upper===null?
        r.replicates.status.toLowerCase().replaceAll("_"," "):"p = "+fmt(r.replicates.p_upper,4)));
      const rows=r.influence.influential_rows;
      checks.append(heading("Cook distance > 4 / n",rows.length+" rows"));
      if(rows.length)checks.append(make("small","Zero-based rows to inspect: "+rows.slice(0,15).join(", ")+(rows.length>15?" …":"")));
      if(r.influence.undefined_deletions.length)checks.append(make("small","Removing certain rows leaves an unidentifiable model."));
    }
    if(r.band?.linearized) {
      if(r.band.high_correlation)checks.append(make("p","Strong correlation between parameters. Individual estimates may be unstable.","err"));
      checks.append(make("small","Intervals use a local linear approximation. A stationary fit may be a local optimum."));
    }
    for(const warning of f.warnings??[])checks.append(make("small",warning));
    if(r.band)checks.append(make("small","Pointwise intervals assume independent, approximately normal errors with variance inversely proportional to precision weight. New readings use unit weight."));
    root.append(checks);
  }
  function run(inverse) {
    try{
      const {workflow,ref}=job(inverse);
      render(inverse?"Recover input levels":"Measurement review",workflow,
        (root,r)=>draw(root,r,workflow.inputs,ref),ref?"NIST · "+ref.id+".":"");
    }catch(e){refused(e);}
  }
  $("sciRun").onclick=()=>run(false);
  $("sciRecover").onclick=()=>run(true);
  load();
})();
