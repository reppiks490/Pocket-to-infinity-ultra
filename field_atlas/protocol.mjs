/* Bounded single-message-per-line MCP transport. No stdout logging. */
import {once} from 'node:events';
import {VERSION,plain,own} from './lib/core.mjs';
import {safeError,parseJSON,MAX_BYTES} from './lib/engine.mjs';
import {canonical,sha} from './lib/outputs.mjs';

const fail=(id,code,message)=>({jsonrpc:'2.0',id,error:{code,message}});
const versions=['2024-11-05','2025-03-26','2025-06-18','2025-11-25'];
export function session(api) {
  let previous=null;
  const active=new Set(api.list().map(t=>t.name));
  return async function reply(req) {
    if(!plain(req) || req.jsonrpc!=='2.0' || typeof req.method!=='string') return fail(null,-32600,'Invalid request');
    if(!own(req,'id')) return null;
    const {id,method,params={}}=req;
    if(!(Number.isSafeInteger(id) || (typeof id==='string' && id.length<=128))) return fail(null,-32600,'Invalid identifier');
    if(!plain(params)) return fail(id,-32602,'Invalid parameters');
    const digest=await sha(canonical(req));
    if(previous?.digest===digest) return previous.reply;
    let result;
    if(method==='initialize') {
      result={protocolVersion:versions.includes(params.protocolVersion)?params.protocolVersion:versions.at(-1),
        capabilities:{tools:{}},serverInfo:{name:'pocket-field-atlas',version:VERSION}};
    } else if(method==='ping') result={};
    else if(method==='tools/list') {
      if(params.cursor!==undefined) return fail(id,-32602,'No cursor issued');
      result={tools:api.list()};
    } else if(method==='tools/call') {
      if(!active.has(params.name) || Object.keys(params).some(k=>!['name','arguments','_meta'].includes(k)))
        return fail(id,-32602,'Unknown tool or unsupported parameter');
      try {
        const value=await api.call(params.name,params.arguments===undefined?{}:params.arguments);
        result={content:[{type:'text',text:JSON.stringify(value.result)}],structuredContent:value.result,
          isError:false,_meta:{'pocket/receipt':value.receipt}};
      } catch(e) {
        result={isError:true,content:[{type:'text',text:JSON.stringify(safeError(e))}]};
      }
    } else return fail(id,-32601,'Unknown method');
    const reply={jsonrpc:'2.0',id,result};
    previous=Buffer.byteLength(JSON.stringify(reply))<=600000?{digest,reply}:null;
    return reply;
  };
}
async function send(out,value) {
  if(value!==null && !out.write(JSON.stringify(value)+'\n')) await once(out,'drain');
}
export async function serve(api,source=process.stdin,out=process.stdout) {
  let line=[],length=0,skipping=false;
  const decode=new TextDecoder('utf-8',{fatal:true}),reply=session(api);
  async function finish() {
    let value;
    if(skipping) value=fail(null,-32600,'Request size exceeds the limit');
    else {
      try {value=await reply(parseJSON(decode.decode(Buffer.concat(line,length))));}
      catch {value=fail(null,-32700,'Invalid JSON');}
    }
    line=[];length=0;skipping=false;
    await send(out,value);
  }
  for await(const chunk of source) {
    let start=0;
    while(start<chunk.length) {
      const pos=chunk.indexOf(10,start);
      const part=chunk.subarray(start,pos===-1?chunk.length:pos);
      if(!skipping) {
        length+=part.length;
        if(length>MAX_BYTES) {skipping=true;line=[];}
        else line.push(part);
      }
      if(pos===-1) break;
      await finish();
      start=pos+1;
    }
  }
  if(length || skipping) await finish();
}
