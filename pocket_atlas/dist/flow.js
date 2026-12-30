'use strict';
// A project is a small directed acyclic graph. Links refer to stable step IDs, never to displayed indices.
const Flow=(()=>{
  const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
  const own=(v,k)=>v!=null&&Object.hasOwn(v,k);
  const numeric=v=>typeof v==='number'&&Number.isFinite(v);
  const numberLike=v=>numeric(v)||typeof v==='string'&&/^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(v.trim())&&Number.isFinite(Number(v));
  const clone=x=>JSON.parse(JSON.stringify(x));
  const ensure=(v,msg)=>{if(!v)throw Error(msg)};
  const numbers=v=>Array.isArray(v)&&!!v.length&&v.every(numeric);
  const records=v=>Array.isArray(v)&&!!v.length&&v.every(object);
  const types={
    'mix.data':['Table input','Load data from a mission or supply your own rows.',{rows:[{month:'Jan',value:14},{month:'Feb',value:22},{month:'Mar',value:18},{month:'Apr',value:26}],source:'My table'},0],
    'mix.list':['Number series','Start with your own sequence of numbers.',{values:[15,16,19,17,21,22,19,24,29,26,28,32]},2],
    'mix.text':['Text input','Paste a document to examine with other tools.',{text:'Pocket to Infinity'},13],
    'mix.pair':['Blend two series','Combine matching positions in two lists.',{x:[2,5,7],y:[3,2,4],operation:'Add'},11],
    'mix.clip':['Split for validation','Keep the last few values separate to check a forecast.',{values:[1,5,4,7,10,13,14,16,18],holdout:3},1],
    'mix.scale':['Scale and offset','Convert units or adjust a whole series.',{values:[1,3,5,7,9],factor:1.8,offset:32},12],
    'mix.filter':['Filter numbers','Keep values inside a range, including its limits.',{values:[1,4,7,9,12,26],minimum:2,maximum:10},7],
    'mix.merge':['Zip into a table','Combine matching positions as columns of a new table.',{x:[1,2,3],y:[12,16,19]},6],
    'mix.lines':['Join text','Combine lines or the contents of a column into one document.',{lines:['Pocket','to','Infinity'],separator:' '},15],
    'mix.scalar':['Calculate','Combine two results with arithmetic.',{a:24,b:12,operation:'Divide'},14],
    'mix.compare':['Compare series','Rescale two series to a shared 0–1 chart and measure their Pearson correlation.',{x:[4,6,5,9],y:[120,130,135,149]},5],
    'mix.clean':['Convert numeric columns','Convert a CSV table’s numeric columns to numbers for sorting or grouping.',{rows:[{area:'North',cost:'7'},{area:'East',cost:'13'}]},8],
    'mix.bundle':['Collect results','Collect two outputs together in a portable JSON object.',{first:{},second:{}},9],
    'mix.peaks':['Peak frequencies','Match peaks to a frequency axis and sort from strongest to weakest.',{frequency_hz:[0,10,20,30,40],indices:[1,3],heights:[.75,.4]},10]
  };
  const native=Object.entries(types).map(([id,[name,description,ex,body]])=>({id,name,description,raw:id,row:['mix',id,description,'Studio',ex],kind:'mix',topic:'Studio',type:'Studio tool',isLocal:true,caption:'Run locally',body,symbol:'mix',search:(name+' '+description+' '+id).toLowerCase()}));
  let byId,byRaw;
  function init(){
    byId=new Map([...view.items,...native].map(x=>[x.id,x]));
    byRaw=new Map([...view.items.filter(x=>x.isLocal||x.isPublic),...native].map(x=>[x.raw,x]));
  }
  const find=k=>byId.get(k)||byRaw.get(k);
  const mode=t=>t.isLocal?'local':t.isPublic&&Providers.has(t.raw)?'online':'manual';
  const defaults=t=>mode(t)==='manual'?{brief:'',result:''}:clone(t.row[4]);
  const make=(tool,values={},id='s1',links={})=>({id,tool:tool.id,values:{...defaults(tool),...clone(values)},links:clone(links)});
  function project(name,nodes=[],key=''){
    return {format:'Pocket Studio',version:1,name:named(name),key,nodes};
  }
  const named=name=>String(name||'Untitled combination').slice(0,85);
  function validate(v){
    ensure(object(v)&&v.format==='Pocket Studio'&&v.version===1&&Array.isArray(v.nodes),'Choose a Pocket Studio project file.');
    ensure(v.nodes.length<=32,'A project can have up to 32 steps.');
    const ids=new Set(),nodes=[];
    for(const n of v.nodes){
      ensure(object(n)&&object(n.values)&&object(n.links)&&typeof n.id==='string'&&/^s\d{1,6}$/.test(n.id)&&!ids.has(n.id),'Invalid step in this file.');
      const t=find(n.tool);ensure(t,'A tool from this project is missing from this edition.');
      const def=defaults(t);
      ensure(Object.keys(n.values).every(k=>own(def,k))&&Object.keys(n.links).every(k=>own(def,k)),'Input names do not match '+t.name+'.');
      for(const port of Object.values(n.links)){
        ensure(object(port)&&ids.has(port.node)&&Array.isArray(port.path)&&port.path.length<=5&&port.path.every(s=>typeof s==='string'&&s.length<=512)&&
          (port.column==null||typeof port.column==='string')&&(port.input==null||typeof port.input==='boolean'),'A connection is broken. Connect each tool to an earlier step.');
      }
      for(const [k,d] of Object.entries(def)){
        const item=n.values[k];
        if(typeof d==='string'&&k!=='equals')ensure(item===undefined||typeof item==='string','A text input is invalid.');
        if(Array.isArray(d))ensure(item===undefined||Array.isArray(item),'A list input is invalid.');
        if(typeof d==='number')ensure(item===undefined||numeric(item),'A numeric input is invalid.');
      }
      ids.add(n.id);nodes.push(make(t,n.values,n.id,n.links));
    }
    return project(v.name,nodes,/^p[\da-z-]{1,48}$/.test(v.key)?v.key:'');
  }
  function shape(v){
    if(numbers(v))return 'numbers';
    if(records(v))return 'rows';
    if(Array.isArray(v))return v.length&&v.every(Array.isArray)?'matrix':v.length&&v.every(x=>typeof x==='string')?'strings':'list';
    return object(v)?'object':typeof v;
  }
  // Offer ordinary fields, table columns and the entire upstream object. No eval or path expressions.
  function ports(node,output,input){
    const result=[];
    function add(value,path,column,isInput){
      const ref={node:node.id,path};
      if(column!=null)ref.column=column;
      if(isInput)ref.input=true;
      const key=column??path.at(-1)??'result';
      const label=(isInput?'Input · ':'')+(column!=null?'Column · '+column:path.length?path.join(' › ').replaceAll('_',' '):Array.isArray(value)?'Results':'Entire result');
      result.push({ref,key,label,shape:shape(value),value});
    }
    function inspect(value,path,isInput=false){
      if(value==null)return;
      if(!path.length&&object(value)){
        for(const k of Object.keys(value).slice(0,80))inspect(value[k],[k],isInput);
      }
      if(records(value)){
        for(const k of Object.keys(value[0]).slice(0,40)){
          const col=value.map(r=>own(r,k)?r[k]:null);
          if(col.some(x=>x==null||typeof x==='object'))continue;
          add(col.every(numberLike)?col.map(Number):col,path,k,isInput);
        }
      }
      if(!isInput||path.length)add(value,path,null,isInput);
      if(object(value)&&path.length===1){
        for(const k of Object.keys(value).slice(0,25))inspect(value[k],[path[0],k],isInput);
      }
    }
    inspect(output,[]);
    if(input)inspect(input,[],true);
    return result;
  }
  function read(result,ref){
    ensure(result?.ok,'Run the connected step first.');
    let v=ref.input?result.input:result.output;
    for(const s of ref.path){ensure(own(v,s),'A connected field is missing. Choose another output.');v=v[s]}
    if(ref.column!=null){
      ensure(records(v)&&v.every(r=>own(r,ref.column)),'Choose an available column from the source table.');
      const col=v.map(r=>r[ref.column]);
      v=col.every(numberLike)?col.map(Number):col;
    }
    return v;
  }
  function matches(t,k,p){
    const example=defaults(t)[k],type=shape(example);
    if(t.raw==='mix.bundle'||['data.json_diff','data.json_pointer'].includes(t.raw)&&k!=='pointer'||k==='equals'||(k==='brief'&&mode(t)==='manual'))return true;
    if(k==='result'&&mode(t)==='manual')return false;
    if(k==='items'&&t.raw==='data.deduplicate')return Array.isArray(p.value);
    if(k==='text'&&p.shape==='strings')return true;
    if(type==='list')return Array.isArray(p.value);
    return type===p.shape;
  }
  function score(t,k,p){
    if(!matches(t,k,p))return -1;
    let s=2;
    if(['values','rows','text','items','counts','brief','first','x','y','a','left','lines','actual','points'].includes(k))s+=6;
    if(p.key===k)s+=11;
    if(p.shape==='numbers'||p.shape==='rows')s+=5;
    if(['values','value','sums','forecast','amplitude','temperatures','magnitudes','mean','text','output','downloads'].includes(p.key))s+=3;
    if(['year','years','index','id','frequency_hz','indices','edges'].includes(p.key)&&p.key!==k)s-=2;
    if(p.ref.input)s-=12;
    if(!p.ref.path.length&&['brief','first','second','value','left','right'].includes(k))s+=9;
    return Math.max(s,0);
  }
  function wire(t,available,skipInputs=true){
    const links={},fields=Object.keys(defaults(t)),used=new Set();
    if(mode(t)==='online')return links;
    let firstSeries=null;
    const pair=fields.includes('x')&&fields.includes('y');
    const knownPair=pair&&[['years','values'],['magnitudes','depths'],['frequency_hz','amplitude']].map(names=>names.map(key=>available.find(p=>!p.ref.input&&p.key===key&&p.shape==='numbers'&&p.ref.column==null))).find(([x,y])=>x&&y&&x.value.length===y.value.length);
    if(knownPair){links.x=knownPair[0].ref;links.y=knownPair[1].ref}
    for(const k of fields){
      if(links[k])continue;
      if(['window','lags','alpha','beta','period','horizon','threshold','limit','spacing','start','end','operation','separator','factor','offset','new','old','source','result','holdout','key','keys','sample_hz','kind','columns','group','column','n','q','minimum','maximum','kernel','edges'].includes(k))continue;
      let best=-1,pick;
      for(const p of available){
        if((skipInputs&&p.ref.input)||used.has(p))continue;
        if(firstSeries&&p.shape==='numbers'&&(firstSeries.length!==p.value.length||firstSeries.every((v,i)=>v===p.value[i])))continue;
        const s=score(t,k,p);
        if(s>best){best=s;pick=p}
      }
      if(best>=0){links[k]=pick.ref;used.add(pick);if(pick.shape==='numbers')firstSeries=pick.value}
    }
    return links;
  }
  function resolve(n,results){
    const t=find(n.tool),data={...n.values};
    for(const [k,ref] of Object.entries(n.links)){
      const value=read(results.get(ref.node),ref);
      if(k==='text'&&Array.isArray(value)&&value.every(s=>typeof s==='string'))data[k]=value.join('\n');
      else if(k==='brief'&&mode(t)==='manual')data[k]=typeof value==='string'?value:JSON.stringify(value,null,2);
      else data[k]=value;
    }
    return data;
  }
  function arith(a,b,op){
    ensure(numeric(a)&&numeric(b),'Use two numbers.');
    if(op==='Divide')ensure(b!==0,'Cannot divide by zero.');
    const res=op==='Add'?a+b:op==='Subtract'?a-b:op==='Multiply'?a*b:op==='Average'?(a+b)/2:op==='Divide'?a/b:NaN;
    ensure(numeric(res),'Check the operation and values.');return res;
  }
  async function transform(raw,a){
    const {x,y,values:v,rows}=a;
    if(['mix.merge','mix.pair','mix.compare'].includes(raw))ensure(numbers(x)&&numbers(y)&&x.length===y.length,'Both series need the same number of values. Connect aligned observations in the same order.');
    if(['mix.list','mix.clip','mix.scale','mix.filter'].includes(raw))ensure(numbers(v)&&v.length<=5000,'Enter between 1 and 5,000 finite numbers.');
    if(['mix.data','mix.clean'].includes(raw))ensure(records(rows)&&rows.length<=2000,'Enter 1 to 2,000 objects in a JSON array.');
    switch(raw){
      case 'mix.data':return {rows,source:a.source};
      case 'mix.list':return {values:v};
      case 'mix.text':return {text:a.text};
      case 'mix.clean':{
        const cols=Object.keys(rows[0]).filter(k=>rows.every(r=>own(r,k)&&numberLike(r[k])));
        return {rows:rows.map(r=>Object.fromEntries(Object.entries(r).map(([k,v])=>[k,cols.includes(k)?Number(v):v]))),converted:cols};
      }
      case 'mix.pair':return {values:x.map((v,i)=>arith(v,y[i],a.operation))};
      case 'mix.scalar':return {value:arith(a.a,a.b,a.operation)};
      case 'mix.clip':{
        ensure(Number.isInteger(a.holdout)&&a.holdout>=1&&a.holdout<=v.length-2,'Leave at least two training values and one test value.');
        return {training:v.slice(0,-a.holdout),actual:v.slice(-a.holdout),horizon:a.holdout};
      }
      case 'mix.scale':return {values:v.map(t=>arith(arith(t,a.factor,'Multiply'),a.offset,'Add'))};
      case 'mix.filter':{
        ensure(a.minimum<=a.maximum,'The minimum must be smaller than or equal to the maximum.');
        const values=v.filter(t=>t>=a.minimum&&t<=a.maximum);
        return {values,kept:values.length,excluded:v.length-values.length};
      }
      case 'mix.merge':return {rows:x.map((v,i)=>({x:v,y:y[i]}))};
      case 'mix.lines':ensure(Array.isArray(a.lines),'Choose a list of lines.');return {text:a.lines.join(a.separator)};
      case 'mix.bundle':return a;
      case 'mix.compare':{
        const correlation=await Compute.run('math.correlation',{x,y});
        const l=(await Compute.run('math.normalize',{values:x})).normalized,r=(await Compute.run('math.normalize',{values:y})).normalized;
        return {...correlation,left:l,right:r};
      }
      case 'mix.peaks':{
        ensure(numbers(a.frequency_hz)&&Array.isArray(a.indices)&&Array.isArray(a.heights)&&a.indices.length===a.heights.length,'Use the frequency axis and matching peak indices and heights.');
        const peaks=a.indices.map((k,i)=>{ensure(Number.isInteger(k)&&numeric(a.frequency_hz[k]),'Peak index is outside the frequency axis.');return {hz:a.frequency_hz[k],amplitude:a.heights[i]}});
        return {rows:peaks.sort((a,b)=>b.amplitude-a.amplitude),count:peaks.length};
      }
      default:throw Error('Choose a Studio tool.');
    }
  }
  async function local(t,input){
    if(t.kind==='mix')return transform(t.raw,input);
    return Compute.run(t.raw,input);
  }
  const ref=(id,field,column)=>({node:'s'+id,path:field?[field]:[],...(column!=null?{column}:{})});
  function recipe(name,list){
    return project(name,list.map(([tool,values={},links={}],i)=>make(find(tool),values,'s'+(i+1),Object.fromEntries(Object.entries(links).map(([key,parts])=>[key,ref(...parts)])))));
  }
  return {init,find,defaults,make,native,named,project,recipe,clone,mode,ports,wire,score,matches,resolve,local,validate,numbers,records,shape,read,object,ref};
})();
