// Fixed local chart routes only; no network, external processes, or caller-selected paths.
import { createHash } from 'node:crypto';
import { register } from './packs/plot.mjs';
const operations = new Map();
register(op => operations.set('pocket_native_plot_' + op.id.split('.')[1], op));
const expected = ['forest','regression','slope','waterfall','pareto','calendar','radar','parallel'];
if (operations.size !== 8 || !expected.every(k => operations.has('pocket_native_plot_'+k))) throw Error('manifest mismatch');
const tools = [...operations].map(([name,op]) => ({name, description:op.title+' (static local SVG)', inputSchema:op.input}));
const maxInput = 32768, maxOutput = 500000;
function requireValid(value, schema) {
  const t=schema.type;
  if (t==='object') {
    if (!value || typeof value!=='object' || Array.isArray(value)) throw Error('object expected');
    if ((schema.required||[]).some(k=>!Object.hasOwn(value,k))) throw Error('required field missing');
    for (const [k,v] of Object.entries(value)) {
      if (!Object.hasOwn(schema.properties??{},k)) { if (schema.additionalProperties===false) throw Error('unknown field'); }
      else requireValid(v,schema.properties[k]);
    }
  } else if (t==='array') {
    if (!Array.isArray(value) || value.length<(schema.minItems??0) || value.length>(schema.maxItems??Infinity)) throw Error('array bounds');
    for(const v of value) requireValid(v,schema.items);
  } else if (t==='string') {
    if(typeof value!=='string'||[...value].length<(schema.minLength??0)||[...value].length>(schema.maxLength??Infinity)) throw Error('string bounds');
  } else if(t==='number'||t==='integer') {
    if(typeof value!=='number'||!Number.isFinite(value)||(t==='integer'&&!Number.isInteger(value))||value<(schema.minimum??-Infinity)||value>(schema.maximum??Infinity)) throw Error('numeric bounds');
  } else throw Error('unsupported schema');
}
function invoke(name,args){
  if(!operations.has(name)) throw Error('unknown chart');
  if(Buffer.byteLength(JSON.stringify(args))>maxInput) throw Error('input too large');
  const op=operations.get(name);
  requireValid(args,op.input);
  const result=op.run(args);
  if(!op.verify(result)||typeof result.file?.base64!=='string') throw Error('invalid output');
  const raw=Buffer.from(result.file.base64,'base64');
  if(raw.length>375000||raw.toString('base64')!==result.file.base64) throw Error('invalid output encoding');
  const text=raw.toString('utf8');
  if(!text.startsWith('<svg xmlns="http://www.w3.org/2000/svg"')||!text.endsWith('</svg>')) throw Error('SVG envelope');
  result.sha256=createHash('sha256').update(raw).digest('hex');result.bytes=raw.length;
  if(Buffer.byteLength(JSON.stringify(result))>maxOutput) throw Error('output too large');
  return result;
}
function reply(request){
  let id=request?.id??null;
  if(request?.jsonrpc!=='2.0'||typeof request.method!=='string') return {jsonrpc:'2.0',id,error:{code:-32600,message:'Invalid request'}};
  if(!Object.hasOwn(request,'id'))return null;
  try {
    let result;
    if(request.method==='initialize')result={protocolVersion:'2025-11-25',capabilities:{tools:{}},serverInfo:{name:'pocket-native-charts',version:'1.0.0'}};
    else if(request.method==='ping')result={};
    else if(request.method==='tools/list')result={tools};
    else if(request.method==='tools/call')result={content:[{type:'text',text:JSON.stringify(invoke(request.params?.name,request.params?.arguments))}]};
    else return {jsonrpc:'2.0',id,error:{code:-32601,message:'Method not found'}};
    return {jsonrpc:'2.0',id,result};
  }catch{ return {jsonrpc:'2.0',id,error:{code:-32602,message:'Invalid or unsupported chart input'}}; }
}
async function mcp(){
  let line=Buffer.alloc(0),overflow=false;
  for await(const chunk of process.stdin){
    let start=0;
    while(start<chunk.length){
      let next=chunk.indexOf(10,start),end=next<0?chunk.length:next;
      if(!overflow&&line.length+end-start<=maxInput+2048)line=Buffer.concat([line,chunk.subarray(start,end)]);
      else overflow=true;
      if(next<0)break;
      let response;
      try{response=overflow?{jsonrpc:'2.0',id:null,error:{code:-32600,message:'Request too large'}}:reply(JSON.parse(line.toString('utf8')));}
      catch{response={jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}};}
      if(response)process.stdout.write(JSON.stringify(response)+'\n');
      line=Buffer.alloc(0);overflow=false;start=next+1;
    }
  }
}
if(process.argv.length===3&&process.argv[2]==='mcp')await mcp();
else if(process.argv.length===3&&process.argv[2]==='list')console.log(JSON.stringify(tools));
else if(process.argv.length===4&&process.argv[2]==='call'){
 try{
  let data=Buffer.alloc(0);
  for await(const chunk of process.stdin){if(data.length+chunk.length>maxInput)throw Error('input too large');data=Buffer.concat([data,chunk]);}
  console.log(JSON.stringify(invoke(process.argv[3],JSON.parse(data.toString('utf8')))));
 }catch{console.error('Invalid or unsupported chart input');process.exitCode=2;}
}else{console.error('Use list, call NAME, or mcp');process.exitCode=2;}
