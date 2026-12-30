#!/usr/bin/env node
import {saveOne,saveBundle,savePack} from './bundle.mjs';
import {fieldPack} from './lib/pack.mjs';
import {VERSION,Fault,demand,plain} from './lib/core.mjs';
import {parseJSON,MAX_BYTES,safeError} from './lib/engine.mjs';
import {loadAtlas,pins} from './runtime.mjs';
import {serve} from './protocol.mjs';

const help='Usage: node field.mjs [--pocket] list | get NAME | example NAME | doctor | search WORDS | ask QUESTION | plan QUESTION | call NAME | flow | pack --out DIR | mcp\n'+
  'For call, pack and flow, supply JSON on stdin. Ask and plan accept {"text":"...","context":{}} on stdin instead of words.\n'+
  'Use --out EXISTING_DIRECTORY for a single generated file or flow --out NEW_DIRECTORY for a complete bundle.';
async function input() {
  let length=0;
  const chunks=[];
  for await(const chunk of process.stdin) {
    length+=chunk.length;
    demand(length<=MAX_BYTES,'BOUNDS','Reduce the JSON input size.');
    chunks.push(chunk);
  }
  let source;
  try {source=new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(chunks));}
  catch {throw new Fault('JSON','Use UTF-8 JSON.');}
  return parseJSON(source);
}
async function main() {
  const args=process.argv.slice(2);
  if(!args.length || ['-h','--help','help'].includes(args[0])) {console.log(help);return;}
  const full=args[0]==='--pocket';
  if(full) args.shift();
  const mode=args.shift();
  let dir=null;
  if(args.length>=2 && args.at(-2)==='--out') {
    demand(['call','ask','example','flow','pack'].includes(mode),'USAGE','Use --out with call, ask, example, pack or flow.');
    dir=args.pop();args.pop();
  }
  const base=loadAtlas();
  let api=base,portable=null;
  if(full) {
    try {api=await (await import('./portable.mjs')).combine(base);}
    catch(e) {
      portable=safeError(e);
      if(!['mcp','doctor','list','pack','flow'].includes(mode) &&
          !(mode==='call' && base.byName.has(args[0])) && !['ask','plan','search','get','example'].includes(mode))
        throw new Fault('PORTABLE_UNAVAILABLE','The pinned optional gateway is unavailable. Field operations remain available.');
    }
  }
  let result;
  if(mode==='mcp' && !args.length) return serve(api);
  if(mode==='pack' && !args.length) {
    demand(dir,'DESTINATION','Supply --out with an existing directory to save the field ZIP.');
    console.log(JSON.stringify(savePack(dir,await fieldPack(base,await input()))));return;
  }
  if(mode==='list' && !args.length) result=api.list();
  else if(mode==='doctor' && !args.length) {
    const probe=await api.call('field.distance',{from:{lat:0,lon:0},to:{lat:0,lon:90}});
    demand(Math.abs(probe.result.km-10007.557221)<.001,'VERIFY','Reference computation failed.');
    result={version:VERSION,node:process.versions.node,icu:process.versions.icu,tz:process.versions.tz??null,
      locations:base.world.cities.length,stars:base.sky.items.length-9,field:base.list().length,
      catalogStars:base.sky.catalogSearch({category:'star',limit:1}).matches,
      deepSky:base.sky.catalogSearch({category:'deep',limit:1}).matches,
      indexedMessier:base.sky.catalogSearch({messierOnly:true,limit:1}).matches,
      portableRequested:full,portableAvailable:api.list().length-base.list().length,portableError:portable,
      portablePrerequisites:api.availability??null,
      pins,probe:'quarter equator',probeKm:probe.result.km,scope:'offline'};
  } else if(mode==='get' && args.length===1) result=api.get(args[0]);
  else if(mode==='example' && args.length===1) {
    const t=api.get(args[0]);
    demand(t.example,'EXAMPLE','No built-in field example for this name.');
    result=await api.call(t.name,t.example);
  } else if(mode==='call' && args.length===1) result=await api.call(args[0],await input());
  else if(mode==='flow' && !args.length) result=await api.flow(await input());
  else if(mode==='search' && args.length) result=api.search(args.join(' '));
  else if(['plan','ask'].includes(mode)) {
    const data=args.length?{text:args.join(' ')}:await input();
    demand(plain(data) && Object.keys(data).every(k=>k==='text'||k==='context'),'INPUT','Supply text and optional context.');
    result=await api[mode](data.text,data.context);
  } else throw new Fault('USAGE','Check the command with --help.');
  if(dir!==null) result=mode==='flow'?saveBundle(dir,result):saveOne(dir,result);
  console.log(JSON.stringify(result));
  if(result.ok===false) process.exitCode=3;
}
main().catch(e=>{console.log(JSON.stringify({ok:false,error:safeError(e)}));process.exitCode=2;});
