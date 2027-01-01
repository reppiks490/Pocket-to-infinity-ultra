import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {canonical,exportCsv,verifyCsv} from './score_csv.mjs';
const sample=JSON.parse(readFileSync('example.json','utf8'));
const expected=readFileSync('example.csv','utf8');
test('exact Python byte parity',async()=>{assert.equal(await exportCsv(sample),expected);assert.equal(await verifyCsv(sample,expected),true)});
test('canonical Unicode and control escaping',()=>{assert.equal(canonical({z:'雪,e\u0301🙂\r\n"x"\u007f',a:null}),'{"a":null,"z":"\\u96ea,e\\u0301\\ud83d\\ude42\\r\\n\\"x\\"\\u007f"}')});
test('changed bytes and unsupported number refusal',async()=>{assert.equal(await verifyCsv(sample,expected.replace('json:0','json:1')),false);assert.equal(await verifyCsv(sample,expected.replaceAll('\r\n','\n')),false);const a=structuredClone(sample);a.observations[0].earned=0.5;await assert.rejects(exportCsv(a),RangeError);a.observations[0].earned=2**53;await assert.rejects(exportCsv(a),RangeError)});
