#!/usr/bin/env node
// Exact local JSON adapter for the existing Pocket unified MCP gateway.
import {catalog,dispatch,plan} from './core.mjs'
import {strictJSON} from './strict.mjs'
import {reportDocument} from './document.mjs'

const MAX_INPUT=500_000
const MAX_OUTPUT=4_000_000
const fail=()=>{process.stderr.write('Signal operation refused or unavailable.\n');process.exitCode=2}

try{
 const [mode,name,...extra]=process.argv.slice(2)
 if(mode!=='call'||extra.length!==0||!(name==='lab.document'||catalog.some(tool=>tool.id===name)))throw Error()
 const chunks=[]
 let bytes=0
 for await(const part of process.stdin){
  bytes+=part.length
  if(bytes>MAX_INPUT)throw Error()
  chunks.push(part)
 }
 const args=strictJSON(Buffer.concat(chunks).toString('utf8'))
 let result
 if(name==='lab.document'){
  plan('lab.report',args)
  result=reportDocument(await dispatch('lab.report',args))
 }else result=(await dispatch(name,args)).result
 const output=JSON.stringify(result)
 if(Buffer.byteLength(output)>MAX_OUTPUT)throw Error()
 process.stdout.write(output+'\n')
}catch{fail()}
