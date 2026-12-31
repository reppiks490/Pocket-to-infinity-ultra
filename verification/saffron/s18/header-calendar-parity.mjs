import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {headerPaths,restoreHeaders} from './header-paths.mjs';
import {execute} from './calendar.mjs';
const hash=x=>createHash('sha256').update(x).digest('hex');
const raw10=readFileSync('unicode-header-result.json'),raw06=readFileSync('excel-boundaries-result.json');
const prior10=JSON.parse(raw10),prior06=JSON.parse(raw06),cases=[];
for(const c of prior10.cases){
 let input=c.args,actual,kind='embedded';
 try{
  if(!input){const carry=prior10.cases.find(x=>x.id==='carry_horizontal_missing').args;input=headerPaths(carry);input.columns[3].effective[0]='é';kind='reconstructed-exact-control-from-prior-test';actual=restoreHeaders(input);}
  else {const b=headerPaths(input);actual={columns:b.columns,restored:restoreHeaders(b)}}
 }catch{actual='refused'}
 const pass=isDeepStrictEqual(actual,c.expected)&&isDeepStrictEqual(actual,c.actual);
 cases.push({id:'S10/'+c.id,input,inputSha256:hash(JSON.stringify(input)),kind,expected:c.expected,python:c.actual,node:actual,pass});
}
for(const c of prior06.cases){
 const input={serials:c.serials??[c.input],system:c.system??1900};let actual;
 try{actual=execute('calendar.excel_dates',input)}catch{actual='refused'}
 const pass=isDeepStrictEqual(actual,c.expected)&&isDeepStrictEqual(actual,c.actual);
 cases.push({id:'S06/'+c.id,input,inputSha256:hash(JSON.stringify(input)),kind:c.serials?'embedded':'reconstructed-exact-control-from-prior-test',expected:c.expected,python:c.actual,node:actual,pass});
}
// Independently recorded manual expected NFC/NFD differs from normalized raw values.
const n=cases.find(x=>x.id==='S10/literal');const wrong=structuredClone(n.expected);wrong.columns[2].raw[0]=wrong.columns[2].raw[0].normalize('NFC');
if(isDeepStrictEqual(wrong,n.node))throw Error('negative control missed normalization');
console.log(JSON.stringify({test_base:'d91a6539ebf0a4c73fcc51429269d3f84ac058ee',node:process.version,python_receipts:[{pin:'df83c05c0f4b634fa5e27335db9c3113108319da',sha256:hash(raw10),python:prior10.python},{pin:'9b42b6ee6d6de7dd99d07b32981c44f896b370ab',sha256:hash(raw06),python:prior06.python}],targets:[{pin:'5281c5a12e0bdb9f7cf0f14b6123f32567d186c6',path:'portable_pepe/p04_header_paths/header-paths.mjs',sha256:hash(readFileSync('header-paths.mjs'))},{pin:'daefae5d82e2f06337748607a132e0c2f0482b16',path:'portable_astral_calendar/calendar.mjs',sha256:hash(readFileSync('calendar.mjs'))}],cases,passed:cases.filter(c=>c.pass).length,scope:'Node direct callable vs exact prior isolated Python receipts and independent expected. No browser/MCP registration or new unique input count.'},null,2));
if(cases.some(c=>!c.pass))process.exitCode=1;
