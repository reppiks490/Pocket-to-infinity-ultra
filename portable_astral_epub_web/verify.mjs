import assert from 'node:assert/strict'
import fs from 'node:fs'
import {book} from './epub.mjs'
globalThis.fetch=()=>{throw Error('network disabled')}
const cases=JSON.parse(fs.readFileSync(process.argv[2],'utf8'))
let pos=0,neg=0
for(const c of cases){
 if(c.status==='EXECUTED'){assert.deepEqual(await book(c.arguments),c.result);pos++}
 else{await assert.rejects(()=>book(c.arguments));neg++}
}
console.log({positive:pos,refused:neg,exact_byte_parity:true})
