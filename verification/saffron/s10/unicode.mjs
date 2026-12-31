import assert from 'node:assert/strict';
import {OPERATIONS as ops} from './transform_ops.mjs';
const points=['\u0065\u0301','\u00e9','\u05d0','\u0627','\u96ea','\uE000','\u{1F680}','\u{1F469}\u200d\u{1F4BB}','\u{1F469}','\u0065','\u200F']; 
const expected=[9,0,1,2,3,10,4,5,8,7,6];
const cases=[];
function check(id,route,args,expect,extract=x=>x){let actual;try{actual=extract(ops[route](args))}catch(e){actual={refused:String(e.message)}}
cases.push({caseId:id,route,args,expected:expect,actual,result:JSON.stringify(actual)===JSON.stringify(expect)?'PASS':'FAIL'})}
const table={headers:['text'],rows:points.map(s=>[s])};
const keys=direction=>[{field:'text',type:'text',direction,nulls:'last'}];
check('unicode-code-point-ascending','table.sort_stable',{table,keys:keys('asc')},expected,r=>r.source_indices);
check('unicode-code-point-descending','table.sort_stable',{table,keys:keys('desc')},[...expected].reverse(),r=>r.source_indices);
check('normalization-distinct-exact','table.filter_conditions',{table,conditions:[{field:'text',op:'eq',value:'\u00e9'}],combine:'all'},[1],r=>r.source_indices);
check('bidi-plaintext-preservation','table.filter_conditions',{table,conditions:[{field:'text',op:'eq',value:'\u200F'}],combine:'all'},['\u200F'],r=>r.table.rows.map(x=>x[0]));
check('ZWJ-grapheme-not-split','table.filter_conditions',{table,conditions:[{field:'text',op:'eq',value:'\u{1F469}\u200d\u{1F4BB}'}],combine:'all'},[points[7]],r=>r.table.rows.map(x=>x[0]));
check('400-supplementary-codepoints-allowed','table.sort_stable',{table:{headers:['text'],rows:[['\u{1F680}'.repeat(400)]]},keys:keys('asc')},1,r=>r.row_count);
check('401-supplementary-codepoints-refused','table.sort_stable',{table:{headers:['text'],rows:[['\u{1F680}'.repeat(401)]]},keys:keys('asc')},{refused:'invalid bounded table operation'});
check('header-NEL-whitespace-refused','table.key_quality',{table:{headers:['\u0085name'],rows:[['x']]},key_columns:['\u0085name'],required_columns:[]},{refused:'invalid bounded table operation'});
const naive=points.map((_,i)=>i).sort((a,b)=>points[a]<points[b]?-1:points[a]>points[b]?1:0);
assert.notDeepEqual(naive,expected);assert.equal(points[0].normalize('NFC'),points[1]);assert.notEqual(points[0],points[1]);
console.log(JSON.stringify({base:'69ca61a43e267439fd10e0c803a3908a2ca6eb5f',target:'c82e38d9b5b976b38fca0665f783cb708780a651',blob:'4864fb288f6e99c8bd9609c85c42ba9108af8c00',node:process.version,unicode:process.versions.unicode,caseCount:cases.length,pass:cases.filter(c=>c.result==='PASS').length,fail:cases.filter(c=>c.result==='FAIL').length,naiveUtf16SortDifferent:true,normalizationChangesIdentity:true,cases},null,2));
if(cases.some(c=>c.result==='FAIL'))process.exitCode=1;
