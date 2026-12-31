// Independent literal-label and daily coverage oracle for the fixed #428 receipt.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const raw=fs.readFileSync(process.argv[2]);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
assert.equal(sha(raw),'cef4ee6bbdf5746e7c3077133aea9a7a0a3cb7da7687f9b5700064c387a1f37f');
const r=JSON.parse(raw),a=r.input;
const asDay=s=>Date.parse(s+'T00:00:00Z')/86400000;
const day0=asDay(a.start),day1=asDay(a.end);
const totals=Object.fromEntries(a.spans.map(x=>[x.id,0]));
let covered=0,overlap=0,assignments=0;
for(let d=day0;d<day1;d++){
  const active=a.spans.filter(x=>asDay(x.start)<=d&&d<asDay(x.end));
  covered+=Number(active.length>0);overlap+=Number(active.length>1);assignments+=active.length;
  for(const x of active)totals[x.id]++;
}
assert.deepEqual(totals,r.label_totals);assert.equal(covered,r.covered_days);
assert.equal(overlap,r.overlap_days);assert.equal(assignments,r.assignment_days);
assert.equal(new Set(a.spans.map(x=>x.id)).size,8);
assert.equal(new Set(a.spans.map(x=>x.id.normalize('NFC'))).size,7);
const lines=['label,literal_codepoints,utf8_bytes,assignment_days',...a.spans.map(x=>[x.id,[...x.id].length,Buffer.byteLength(x.id),totals[x.id]].join(','))];
const csv=Buffer.from(lines.join('\r\n')+'\r\n','utf8');
assert.equal(sha(csv),r.worksheet_sha256);
const bad=Buffer.from(['label,literal_codepoints,utf8_bytes,assignment_days',...a.spans.map(x=>[x.id,x.id.length,Buffer.byteLength(x.id),totals[x.id]].join(','))].join('\r\n')+'\r\n','utf8');
assert.notEqual(sha(bad),r.worksheet_sha256);
console.log(JSON.stringify({schema:'saffron-js-literal-coverage-oracle-v1',node:process.version,unicode:process.versions.unicode,source_receipt_sha256:sha(raw),source_receipt_ref:'8dda168c91ac42ad7bd9c89461e7aded9c2a95a5',totals,covered,overlap,assignments,worksheet_sha256:sha(csv),literal_count:8,nfc_count:7,wrong_utf16_worksheet_sha256:sha(bad),grade:'actual independent Node data-only oracle; not installed host parity'},null,2));
