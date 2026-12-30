import {VERSION,Fault,demand,checkTree,own,plain,validate,S} from './core.mjs';
import {routes} from './catalog.mjs';
import {suggest,planRequest} from './intent.mjs';
import {makePlaces} from './places.mjs';
import {makeSky} from './sky.mjs';
import {extendSky} from './observatory.mjs';
import {canonical,sha} from './outputs.mjs';

const utf8=new TextEncoder();
export const MAX_BYTES=516096;
const fits=(obj,size)=>utf8.encode(JSON.stringify(obj)).length<=size;
export function safeError(error) {
  if(error instanceof Fault) return error.json();
  return {code:'INTERNAL',message:'Unable to verify this calculation. No external action was taken.'};
}
export function parseJSON(text) {
  demand(typeof text==='string' && utf8.encode(text).length<=MAX_BYTES,'BOUNDS','Input is too large.');
  try {
    // Native JSON decoding establishes grammar first. A linear string scan then
    // detects duplicate names after escape decoding, including nested objects.
    const obj=JSON.parse(text);
    const stack=[];
    for(let i=0;i<text.length;i++) {
      const c=text[i];
      if(c==='{') stack.push(new Set());
      else if(c==='}') stack.pop();
      else if(c==='"') {
        const start=i;
        for(i++;i<text.length && text[i]!=='"';i++) if(text[i]==='\\') i++;
        let j=i+1;
        while(/[\t \r\n]/.test(text[j]??'')) j++;
        if(text[j]===':') {
          const key=JSON.parse(text.slice(start,i+1)),set=stack.at(-1);
          demand(!set.has(key),'DUPLICATE_FIELD','Use unique property names.');
          set.add(key);
        }
      }
    }
    checkTree(obj,35000,true);
    return obj;
  } catch(e) {
    if(e instanceof Fault) throw e;
    throw new Fault('JSON','Use one valid UTF-8 JSON object.');
  }
}

function substitute(template,values) {
  if(Array.isArray(template)) return template.map(v=>substitute(v,values));
  if(!plain(template)) return template;
  if(own(template,'$table')) {
    demand(Object.keys(template).length===1,'REFERENCE','Use a single table reference.');
    const t=substitute({$ref:template.$table},values);
    demand(plain(t) && Array.isArray(t.headers) && t.headers.length>0 && t.headers.length<=40 &&
      t.headers.every(v=>typeof v==='string') && Array.isArray(t.rows) && t.rows.length<=1000 &&
      t.rows.every(r=>Array.isArray(r) && r.length===t.headers.length),'REFERENCE','Expected a rectangular table with headers.');
    return [t.headers,...t.rows];
  }
  if(own(template,'$column')) {
    const k=template.key;
    demand(Object.keys(template).length===2 && typeof k==='string' && /^[a-zA-Z]\w{0,63}$/.test(k) &&
      !['constructor','prototype'].includes(k),'REFERENCE','Select one named column.');
    const rows=substitute({$ref:template.$column},values);
    demand(Array.isArray(rows) && rows.length<=2000 && rows.every(r=>plain(r) && own(r,k) &&
      ['string','number','boolean'].includes(typeof r[k])),'REFERENCE','Expected records with a shared scalar column.');
    return rows.map(r=>r[k]);
  }
  if(own(template,'$ref')) {
    const ref=template.$ref;
    demand(Object.keys(template).length===1 && typeof ref==='string' &&
      /^[A-Za-z][A-Za-z0-9_]{0,31}(?:\.(?:[A-Za-z][\w]{0,63}|\d{1,5})){0,8}$/.test(ref),
      'REFERENCE','Use a prior step label and an optional dotted output path.');
    const [id,...path]=ref.split('.');
    demand(values.has(id),'REFERENCE','Only successful earlier steps can be used as inputs.');
    let v=values.get(id);
    for (const key of path) {
      demand(!['constructor','prototype','__proto__'].includes(key) && (plain(v) || Array.isArray(v)) &&
        own(v,key),'REFERENCE','That result field is unavailable.');
      v=v[key];
    }
    return v;
  }
  return Object.fromEntries(Object.entries(template).map(([k,v])=>[k,substitute(v,values)]));
}
const pipeline=S.obj({steps:S.list(S.obj({id:S.text(32),name:S.text(64),
  arguments:{type:'object',additionalProperties:true}}),1,8)},
  {returns:S.list(S.text(32),1,8)});
export async function chain(plan,invoke) {
  checkTree(plan,30000,true,MAX_BYTES);
  demand(fits(plan,MAX_BYTES),'BOUNDS','Reduce the workflow size.');
  validate(pipeline,plan);
  const values=new Map(),receipts=[];
  const ids=plan.steps.map(s=>s.id);
  demand(ids.every(id=>/^[A-Za-z][A-Za-z0-9_]*$/.test(id) && !['constructor','prototype'].includes(id)) &&
    new Set(ids).size===ids.length,'STEP_ID','Choose distinct alphanumeric step labels starting with a letter.');
  const wanted=plan.returns??[ids.at(-1)];
  demand(new Set(wanted).size===wanted.length && wanted.every(i=>ids.includes(i)),
    'RETURNS','Choose distinct existing step labels for the outputs.');
  let bytes=0;
  for(const step of plan.steps) {
    try {
      const args=substitute(step.arguments,values);
      checkTree(args,35000,true,MAX_BYTES);
      demand(fits(args,MAX_BYTES),'BOUNDS','Workflow step input exceeds the operation limit.');
      const expected=await sha(canonical({name:step.name,input:args}));
      const record=await invoke(step.name,args);
      demand(record?.ok && record.name===step.name && record.receipt?.externalActions===0 &&
        record.receipt.inputSha256===expected && plain(record.result),'RECEIPT','Step identity or inputs did not match.');
      checkTree(record.result,500000,true);
      demand(record.receipt.outputSha256===await sha(canonical(record.result)),
        'RECEIPT','Result integrity check failed. No downstream calculation ran.');
      bytes+=utf8.encode(JSON.stringify(record.result)).length;
      demand(bytes<=3000000,'OUTPUT_BOUNDS','Reduce workflow output size.');
      values.set(step.id,record.result);
      receipts.push({step:step.id,name:step.name,...record.receipt});
    } catch(e) {
      const err=safeError(e);
      throw new Fault('STEP_FAILED','A workflow step failed. Later steps did not run.',
        {step:step.id,cause:err,completed:receipts.map(r=>r.step)});
    }
  }
  return {ok:true,receipts,results:Object.fromEntries(wanted.map(k=>[k,values.get(k)]))};
}

export function createAtlas(data) {
  const world=makePlaces(data.places),sky=extendSky(makeSky(data.sky),data.observatory),byName=routes(world,sky,data.earth);
  const list=()=>Array.from(byName.values(),t=>t.descriptor);
  function get(name) {
    const tool=byName.get(name);
    demand(tool,'TOOL_MISSING','Unknown offline tool. Search or list the available names.');
    return {...tool.descriptor,group:tool.group,example:tool.example};
  }
  async function call(name,input) {
    const tool=byName.get(name);
    demand(tool,'TOOL_MISSING','Unknown offline tool. Search or list the available names.');
    checkTree(input,30000,false,MAX_BYTES);
    demand(fits(input,MAX_BYTES),'BOUNDS','Input exceeds the operation limit.');
    validate(tool.descriptor.inputSchema,input);
    const result=await tool.run(input);
    const targetKeys=['target','first','second'];
    if(!result.credit && targetKeys.some(k=>typeof input[k]==='string' &&
        (tool.group==='Sky'||tool.group==='Exports') && sky.target(input[k]).catalogSource)) result.credit=sky.credit;
    checkTree(result,180000,true);
    validate(tool.descriptor.outputSchema,result,'result');
    demand(fits(result,2300000),'OUTPUT_BOUNDS','Reduce the output size.');
    if(result.file) {
      const file=result.file;
      demand(file.bytes===utf8.encode(file.content).length && file.sha256===await sha(file.content),
        'ARTIFACT','The output file did not pass verification.');
    }
    const [inputHash,outputHash]=await Promise.all([sha(canonical({name,input})),sha(canonical(result))]);
    return {ok:true,name,result,receipt:{version:VERSION,scope:'offline',inputSha256:inputHash,outputSha256:outputHash,
      checked:['input','output','finite',...(result.file?['file_sha256']:[])],externalActions:0}};
  }
  function plan(text,context={}) {
    checkTree({text,context});
    return planRequest(text,context,world,sky,byName);
  }
  async function ask(text,context={}) {
    const action=plan(text,context);
    if(action.status!=='ready') return {ok:false,plan:action};
    return {...await call(action.name,action.arguments),plan:action};
  }
  function search(text,limit) {
    demand(typeof text==='string' && text.length>0 && text.length<=500,'REQUEST','Supply search terms.');
    return suggest(byName,text,limit);
  }
  return {world,sky,byName,list,get,search,plan,ask,call,flow:spec=>chain(spec,call)};
}
