// Offline synthetic fixtures only. P20 to execute in isolated environment.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createContext,runInContext} from 'node:vm';
const read=n=>readFileSync(new URL('../dist/'+n,import.meta.url),'utf8');
const sampleText=read('provider-samples.js');
const samples=JSON.parse(sampleText.slice(sampleText.indexOf('{'),sampleText.lastIndexOf('}')+1));
const catalog=JSON.parse(read('catalog.json')).rows;
let raw=null,calls=0;
const ctx=createContext({PROVIDER_SAMPLES:samples,URL,URLSearchParams,TextDecoder,AbortController,DOMException,structuredClone,setTimeout,clearTimeout,
 fetch:async (url,opts)=>{calls++;assert.ok(['https://api.github.com','https://api.worldbank.org'].includes(new URL(url).origin));assert.equal(opts.method,'GET');assert.equal(opts.credentials,'omit');assert.equal(opts.redirect,'error');return new Response(JSON.stringify(raw),{headers:{'content-type':'application/json'}})}});
runInContext(read('providers.js'),ctx,{filename:'providers.js'});
const provider=runInContext('Providers',ctx);assert.equal(provider.routes.length,73);
for(const name of provider.routes){
 const row=catalog.find(r=>r[1]===name);
 assert.ok(row&&row[4],name);assert.equal(provider.url(name,row[4]),samples.examples[name].url,name);assert.ok(provider.sample(name,row[4]),name);
}
assert.equal(calls,0);
const prefix='https://github.com/pallets/flask/',sha='a'.repeat(40);
const repo={full_name:'Pallets/Flask',private:false,stargazers_count:0};
const issue={number:42,title:'Fixture issue',state:'open',html_url:prefix+'issues/42'};
const pr={number:42,title:'Fixture PR',state:'closed',html_url:prefix+'pull/42',head:{}};
const country={id:'USA',iso2Code:'US',name:'United States'};
const indicator={id:'NY.GDP.MKTP.CD',name:'GDP'};
const series={country:{id:'US',value:'United States'},countryiso3code:'USA',indicator:{id:'NY.GDP.MKTP.CD',value:'GDP'},date:'2024',value:0};
const cases=[
 ['github.repository',{repo:'pallets/flask'},repo,[{...repo,full_name:'wrong/project'},{...repo,private:true},{stargazers_count:0}]],
 ['github.commit',{repo:'pallets/flask',ref:'main'},{sha,html_url:prefix+'commit/'+sha},[{sha,html_url:'https://github.com/wrong/project/commit/'+sha},{sha:'not-commit',html_url:prefix+'commit/'+sha}]],
 ['github.pull_request',{repo:'pallets/flask',number:42},pr,[issue,{...pr,number:43},{...pr,html_url:'https://github.com/wrong/project/pull/42'}]],
 ['github.issue',{repo:'pallets/flask',number:42},issue,[{...issue,number:43},{...issue,html_url:'https://github.com/wrong/project/issues/42'}]],
 ['github.issue',{repo:'pallets/flask',number:42},{...pr,pull_request:{}},[]],
 ['worldbank.country',{country:'US'},[{},[country]],[[{},[{...country,id:'CAN',iso2Code:'CA'}]],[{},[{...country,name:''}]]]],
 ['worldbank.indicator',{indicator:'NY.GDP.MKTP.CD'},[{},[indicator]],[[{},[{...indicator,id:'WRONG'}]],[{},[{...indicator,name:''}]]]],
 ['worldbank.series',{country:'US',indicator:'NY.GDP.MKTP.CD',limit:5},[{},[series,{...series,date:'2025',value:null}]],[[{},[{...series,country:{id:'CA'},countryiso3code:'CAN'}]],[{},[{...series,indicator:{id:'WRONG'}}]],[{},[{...series,value:undefined}]],[{},[{...series,value:'0'}]]]]
];
let positives=0,negatives=0;
for(const [name,args,good,bad] of cases){raw=good;const out=await provider.run(name,args);assert.ok(out&&typeof out==='object',name);positives++;
 for(const wrong of bad){raw=wrong;await assert.rejects(()=>provider.run(name,args),/requested identity/,name);negatives++}}
const badRef='b'.repeat(40);raw={sha,html_url:prefix+'commit/'+sha};
await assert.rejects(()=>provider.run('github.commit',{repo:'pallets/flask',ref:badRef}),/requested identity/);negatives++;
assert.equal(calls,positives+negatives);
const resultSource=read('results.js');
assert.ok(resultSource.includes("if(allowPhotos){album.append(link(smallText(label,42),target,'out','image-entry'));continue;}"));
assert.ok(!resultSource.includes('thumb.src=allowPhotos?row.thumbnail'));
console.log(JSON.stringify({sampleURLs:73,positives,negatives,fixtureCalls:calls,physicalNetworkCalls:0,staticNASA:true}));
