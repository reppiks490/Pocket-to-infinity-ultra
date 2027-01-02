import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {catalog,dispatch} from '../core.mjs'
const read=name=>JSON.parse(readFileSync(new URL('../'+name,import.meta.url),'utf8'))
const metadata=read('manifest.json')
const {examples}=read('evidence/examples.json')
assert.equal(metadata.permission,'local-compute')
assert.deepEqual(metadata.tools,JSON.parse(JSON.stringify(catalog.map(d=>({...d,kind:d.id==='lab.report'?'workflow':'operation'})))))
assert.equal(examples.length,catalog.length)
for(const [i,d] of catalog.entries()){
 const proof=examples[i]
 assert.equal(proof.id,d.id)
 const fresh=(await dispatch(d.id,d.example)).receipt
 assert.equal(fresh.inputHash,proof.inputHash)
 if(process.argv.includes('--exact'))assert.deepEqual(fresh,proof)
}
console.log('Manifest and '+examples.length+' recorded '+(process.argv.includes('--exact')?'input/output':'input')+' digests match')
