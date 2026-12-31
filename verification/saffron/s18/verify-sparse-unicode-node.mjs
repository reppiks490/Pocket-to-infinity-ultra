import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const raw=fs.readFileSync('sparse-unicode-caps-result.json');
const pin='0768486ab26ab827e53eb879df2dfc7f0594d6fd31b5a9c2721b6cc516b61f40';assert.equal(sha(raw),pin);
const data=JSON.parse(raw);const cases=data.cases.map(c=>{
const s=c.input_spec.unit.repeat(c.input_spec.repeat)+c.input_spec.suffix;
const limit=c.input_spec.target==='label'?128:1024;
const actual={codepoints:Array.from(s).length,utf8_bytes:Buffer.byteLength(s,'utf8'),accept:Array.from(s).length<=limit};
const expected={codepoints:c.codepoints,utf8_bytes:c.utf8_bytes,accept:c.status==='PASS'};
assert.deepEqual(actual,expected);
if(actual.accept)assert.equal(sha(Buffer.from(s,'utf8')),c.actual.text.sha256);
return {id:c.id,input_spec:c.input_spec,expected,actual,utf16_units:s.length,utf16_length_wrong_accept:s.length<=limit,status:'REPLAY_PASS'};
});
assert(cases.some(c=>c.expected.accept!==c.utf16_length_wrong_accept));
console.log(JSON.stringify({prior_receipt_ref:'543e92826b7cc2c23750aa696fd39dff7021c7a7',prior_receipt_sha256:pin,node:process.version,cases,countercontrol:'UTF-16 code-unit cap instead of codepoints detected',scope:'Node arithmetic/Unicode oracle against prior Python sparse candidate results; same eight cases, not native/web binding or actual JS sparse codec'},null,2));
