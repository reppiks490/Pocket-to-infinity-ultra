import {abort,bytes,canonical,clean,dangerous,hash,json,object,own,parse,requireThat,size,why} from './contracts.mjs';
import {resultFile} from './portal.mjs';

const unitNames={
  mile:'mi',miles:'mi',kilometer:'km',kilometers:'km',kilometres:'km',kilometre:'km',meter:'m',meters:'m',
  metre:'m',metres:'m',pounds:'lb',lbs:'lb',pound:'lb',grams:'g',kilograms:'kg',kilos:'kg',
  inch:'in',inches:'in',feet:'ft',foot:'ft',celsius:'C',fahrenheit:'F',kelvin:'K',c:'C',f:'F',k:'K',
  liter:'L',liters:'L',litres:'L',ml:'mL',seconds:'s',hours:'h',minutes:'min',kph:'km/h'
};
const asUnit=k=>own(unitNames,k.toLowerCase())?unitNames[k.toLowerCase()]:k;
const ready=(name,args)=>({status:'ready',name,args,permissions:['offline']});
const blocked=(message,status='unavailable')=>({status,message,attempted:false});
const unavailable=/\b(send|publish|trade|buy|sell|delete|upload|install|connect|charge|order|book a|email to|post to|pay|transfer funds|execute shell|open account|download from|enter password|live prices?|weather|exchange rate|currency conversion|convert currency)\b/i;
const scalar=/[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/.source;
const numberList=new RegExp('^'+scalar+'(?:(?:\\s*[,;]\\s*|\\s+)'+scalar+')*$');
const conversion=new RegExp('^(?:convert\\s+)?('+scalar+')\\s*°?([a-zA-Z0-9/_]+)\\s+(?:to|in|into)\\s+°?([a-zA-Z0-9/_]+)$','i');

export async function planText(api,q,context={}) {
  requireThat(typeof q==='string' && q.trim().length>0 && size(q)<=64512,'REQUEST','Enter a task, tool name or question.');
  const raw=q.trim(),id=/^((?:[a-z][\w-]*\.)+[\w-]+)(?:\s+([\s\S]+))?$/i.exec(raw);
  if(id){
    const name=id[1].toLowerCase(),tool=api.catalog.get(name);
    if(!tool) return blocked('No installed tool has that exact name. Check the spelling or search the library.');
    if(!tool.available) return blocked('That route needs a connection and permission. No external request was sent.');
    if(!id[2])return {status:'inputs',name,attempted:false};
    const args=parse(id[2]);
    requireThat(object(args),'INPUT','Put named arguments inside a JSON object.');
    return ready(name,args);
  }
  const intro=raw.replace(/^(?:(?:can|could|would) you\s+)?(?:please\s+)?/i,'');
  const text=intro.replace(/[?!.]$/,'').trim();
  let m;
  if((m=/^(?:make |create |save |export )?(?:a |an )?(pdf|docx|word document|word|text metrics|word count|count words)\s*:\s*([\s\S]+)$/i.exec(intro))){
    const content=m[2].trim();
    if(!content) return blocked('Supply the document text.','needs_input');
    if(/metrics|count/i.test(m[1]))return ready('text.metrics',{text:content});
    const parts=content.split(/\s*(?:\r?\n|\|)\s*/).filter(Boolean);
    const heading=parts.length>1?parts.shift():'Pocket notes';
    return ready(/pdf/i.test(m[1])?'doc.pdf_create':'doc.docx_create',{title:heading,paragraphs:parts});
  }
  if(unavailable.test(text)) return blocked('This offline edition cannot carry out that action. You can prepare files here without sending them.');
  if((m=/^(?:(?:what(?:'s| is)|calculate|give me|compute|find|get|show|summarize)\s+)?(?:the\s+)?(average|mean|median|minimum|maximum|standard deviation|summary|summarize|stats|statistics|[0-9]+(?:st|nd|rd|th)? percentile)(?:\s+(?:for|of|these|the|numbers))*[\s:=]+(.+)$/i.exec(text))){
    const values=m[2].replace(/\s*,?\s+and\s+/ig,',').replace(/^\[|\]$/g,'').trim();
    if(!numberList.test(values))return blocked('Use only numbers separated by spaces or commas. Do not include thousands separators.','needs_input');
    const list=values.split(/[,;\s]+/).map(Number);
    if(!list.every(Number.isFinite) || list.length>4096)return blocked('Choose up to 4,096 finite values.','needs_input');
    const quantile=/percentile/i.test(m[1]);
    if(quantile && parseInt(m[1],10)>100)return blocked('A percentile is between 0 and 100.','needs_input');
    return quantile?ready('math.quantile',{values:list,q:parseInt(m[1],10)/100}):ready('math.summary',{values:list});
  }
  if((m=conversion.exec(text)))return ready('units.convert',{value:Number(m[1]),from_unit:asUnit(m[2]),to_unit:asUnit(m[3])});
  if((m=/^(?:look up|lookup|search|identify|show)\s+(?:object\s+)?(?:the\s+)?((?:m|hyg|ngc|messier|hip|hr|ic)\s*\d+[a-z]?|[\p{L} '-]+(?:galaxy|nebula|cluster))$/iu.exec(text)))
    return ready('field.object_search',{query:m[1]});
  if((m=/^(?:convert |make |turn )?(?:this |a )?csv (?:to|into) (?:an? )?(?:excel|xlsx|workbook)(?: file)?\s*:\s*([\s\S]+)$/i.exec(intro)))
    return ready('workflow.csv_excel',{text:m[1]});
  if(/\b(?:sunrise|sunset|dawn|dusk|golden|blue hour|twilight|distance|how far|km between|route|itinerary|moon|observe|see |star|sky|astronom|altitude|local time|utc|visible|chart for|clock|galaxies|planisphere|meeting hours|find vega|darkest)\b/i.test(text)){
    const p=await api.fieldPlan(text,context);
    if(p.status==='ready') return ready(p.name,p.arguments);
    if(p.message)return blocked(p.message,p.status==='unavailable'?'unavailable':'needs_input');
  }
  const options=api.catalog.search(text,6);
  return {status:options.length?'choose':'unavailable',options,message:options.length?
    'Choose a tool and check its inputs.':'No local match. Search by exact tool name or try a more specific task.',attempted:false};
}

const nameOK=s=>typeof s==='string' && /^[a-z][a-z0-9_]{0,30}$/.test(s) && !dangerous(s);
const ref=(record,path)=>{
  requireThat(typeof path==='string' && /^[a-zA-Z][\w]*(\.[\w]+){0,6}$/.test(path),'REF','Use an earlier step and a dotted path.');
  let current=record;
  for(const k of path.split('.')) {
    requireThat(!dangerous(k) && (object(current)||Array.isArray(current)) && own(current,k),'REF','Missing earlier result field '+k+'.');
    current=current[k];
  }
  return current;
};
function bind(input,values,dry=false){
  if(Array.isArray(input))return input.map(v=>bind(v,values,dry));
  if(!object(input))return input;
  const tags=Object.keys(input).filter(k=>k.startsWith('$'));
  if(!tags.length)return Object.fromEntries(Object.entries(input).map(([k,v])=>[k,bind(v,values,dry)]));
  const op=tags[0],path=input[op];
  requireThat(tags.length===1 && ['$ref','$column','$rows'].includes(op) &&
    typeof path==='string' && /^([a-z][a-z0-9_]{0,30})(\.[\w]+){0,6}$/.test(path) &&
    path.split('.').every(v=>!dangerous(v)) && own(values,path.split('.')[0]),'REF','Only earlier successful steps may be referenced.');
  const keys=input.keys;
  requireThat(op==='$ref'?Object.keys(input).length===1: Object.keys(input).length===2 && Array.isArray(keys) &&
    keys.length>=1 && keys.length<32 && (op!=='$column'||keys.length===1) &&
    keys.every(k=>typeof k==='string' && /^[a-zA-Z][\w]*(\.\w+){0,3}$/.test(k) && k.split('.').every(v=>!dangerous(v))),
    'REF','Select one or more named columns.');
  if(dry)return null;
  const prev=ref(values,path);
  if(op==='$ref')return prev;
  requireThat(Array.isArray(prev) && prev.length>0 && prev.length<=1000,'EMPTY','No compatible rows were returned. Try a different date or less restrictive filters.');
  return prev.map(row=>{
    const picked=keys.map(k=>ref(row,k));
    requireThat(picked.every(v=>typeof v==='string'||typeof v==='boolean'||Number.isFinite(v)||v===null),'REF','Use scalar columns.');
    return op==='$column'?picked[0]:picked.map(v=>v??'');
  });
}
export async function planFlow(api,given){
  const spec=clean(given,61440);
  requireThat(object(spec) && Object.keys(spec).every(k=>['steps','keep'].includes(k)) && Array.isArray(spec.steps) &&
    spec.steps.length>=1 && spec.steps.length<=8,'FLOW','Use one to eight named local steps.');
  const done={},outline=[];
  for(const step of spec.steps){
    requireThat(object(step) && Object.keys(step).sort().join(',')==='args,id,name' && nameOK(step.id) && !own(done,step.id) &&
      object(step.args) && api.catalog.get(step.name)?.available,'FLOW','Use unique step IDs and available local tools.');
    bind(step.args,done,true);done[step.id]=true;
    outline.push({id:step.id,name:step.name});
  }
  const keep=spec.keep??[spec.steps.at(-1).id];
  requireThat(Array.isArray(keep)&&keep.length>0&&keep.length<=8&&new Set(keep).size===keep.length &&
    keep.every(id=>nameOK(id)&&own(done,id)),'FLOW','Select distinct results from this workflow.');
  const review=await hash(canonical({schema:'pocket.home.flow/1',spec}));
  return {status:'planned',attempted:false,permissions:['offline'],review,outline,keep};
}
export async function executeFlow(api,given,review,live=()=>true) {
  const spec=clean(given,61440),plan=await planFlow(api,spec),results={},receipts=[];
  requireThat(plan.review===review,'REVIEW','Review this exact workflow before running. Inputs changed.');
  let bytesUsed=0;
  const start=performance.now();
  for(const step of spec.steps){
    const ok=()=>requireThat(live() && performance.now()-start<120000,'CANCELLED','Workflow interrupted. No partial download was created.');
    try {
      ok();
      const args=bind(step.args,results);
      const r=await api.run(step.name,args);
      ok();
      requireThat(r.ok && r.name===step.name && r.receipt.externalCalls===0 &&
        await hash(canonical({name:r.name,args}))===r.receipt.inputSha256 &&
        await hash(canonical(r.result))===r.receipt.outputSha256,'INTEGRITY','Step result changed after execution.');
      bytesUsed+=size(JSON.stringify(r.result));
      requireThat(bytesUsed<8388608,'OUTPUT','Reduce the number or size of outputs.');
      results[step.id]=r.result;
      receipts.push({id:step.id,name:step.name,...r.receipt});
    }catch(e){
      const err=new Error('Step '+step.id+' · '+why(e));
      err.code=e.code||'FAILED';err.failedStep=step.id;err.completed=receipts.map(s=>s.id);throw err;
    }
  }
  requireThat(live(),'CANCELLED','Workflow stopped.');
  return {status:'executed',ok:true,review,receipts,results:Object.fromEntries(plan.keep.map(id=>[id,results[id]]))};
}

export const recipes=[
  {id:'night',name:'Night at the observatory',detail:'Finder chart, sky guide and object workbook',glyph:'star',
    sample:{place:'New York',at:'2026-01-10T04:30:00Z',target:'M42'}},
  {id:'days',name:'Daylight study',detail:'A solar almanac, summary and Excel workbook',glyph:'sun',
    sample:{place:'Reykjavík',date:'2026-05-01',days:30}},
  {id:'trip',name:'Across time zones',detail:'World map, GeoJSON and local arrival sheet',glyph:'globe',
    sample:{from:'Tokyo',to:'Seattle',depart:'2026-06-21T08:00Z',speedKph:880}}
];
export function recipe(id,args){
  const preset=recipes.find(r=>r.id===id);
  requireThat(preset && object(args) && Object.keys(preset.sample).sort().join()===Object.keys(args).sort().join(),
    'PRESET','Use all displayed fields for this workflow.');
  const step=(id,name,args)=>({id,name,args});
  if(id==='days') return {steps:[
    step('calendar','field.light_almanac',args),
    step('daylight','math.summary',{values:{$column:'calendar.rows',keys:['daylightMinutes']}}),
    step('workbook','workflow.csv_excel',{text:{$ref:'calendar.file.content'}})
  ],keep:['calendar','daylight','workbook']};
  if(id==='night'){
    const {place,at,target}=args;
    return {steps:[
      step('frame','field.finder_chart',{place,at,target,diameterDeg:12}),
      step('sky','field.star_chart',{place,at,target}),
      step('objects','field.visible_objects',{place,at,limit:50,category:'deep',maxMagnitude:10,minAltitude:10}),
      step('workbook','doc.xlsx_create',{headers:['Catalog','Name','Type','Constellation','V magnitude','Altitude (deg)','True azimuth (deg)'],
        rows:{$rows:'objects.objects',keys:['name','label','category','constellation','magnitudeV','altitudeDeg','azimuthDeg']}})
    ],keep:['frame','sky','objects','workbook']};
  }
  const {from,to,depart,speedKph}=args,places=[from,to];
  return {steps:[
    step('journey','field.journey',{places,depart,speedKph}),
    step('map','field.route_map',{places,at:depart}),
    step('geometry','field.route_geojson',{places}),
    step('workbook','doc.xlsx_create',{headers:['Place','Time zone','Arrival UTC','Local arrival','Sun altitude (deg)'],
      rows:{$rows:'journey.stops',keys:['name','zone','arrive.utc','arrive.local','sunAltitudeDeg']}})
  ],keep:['journey','map','geometry','workbook']};
}
