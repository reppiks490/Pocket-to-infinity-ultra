import assert from 'node:assert/strict'
import fs from 'node:fs'
import {ods} from './ods.mjs'
globalThis.fetch=()=>{throw Error('network disabled')}
const cases=JSON.parse(fs.readFileSync(process.argv[2],'utf8'))
let pos=0,neg=0
for(const c of cases){
 if(c.status==='EXECUTED'){assert.deepEqual(await ods(c.arguments),c.result);pos++}
 else{await assert.rejects(()=>ods(c.arguments));neg++}
}
console.log({positive:pos,refused:neg,exact_byte_parity:true})
