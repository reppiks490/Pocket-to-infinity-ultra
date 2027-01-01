import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {renderReport} from './render_report.mjs';
const a=JSON.parse(readFileSync('example.json','utf8'));
test('worked example',async()=>{const h=await renderReport(a);assert.match(h,/Synthetic score coverage/);assert.match(h,/sha256:[0-9a-f]{64}/);assert.match(h,/data-status="observed"/);assert.match(h,/data-status="absent"/);assert.doesNotMatch(h,/<script|<iframe|https?:\/\//);assert.equal(h,await renderReport(a))});
test('empty and escaped value',async()=>{const empty={...a,items:[],observations:[]};assert.match(await renderReport(empty),/No items declared/);const b=structuredClone(a);b.observations[0].earned='<b>&"';const h=await renderReport(b);assert.match(h,/&lt;b&gt;&amp;/);assert.doesNotMatch(h,/<b>&"/);assert.match(h,/data-status="invalid"/)});
test('refusal',async()=>{await assert.rejects(renderReport({...a,items:[a.items[0],a.items[0]]}),RangeError);const b=structuredClone(a);b.observations[0].earned=0.5;await assert.rejects(renderReport(b),RangeError)});
