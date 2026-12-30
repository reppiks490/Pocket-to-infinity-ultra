import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const BASE={id:'KSZ039',name:'Shawnee',type:'forecast',state:'KS',effectiveDate:'2024-01-01T00:00:00+00:00',expirationDate:null,timeZone:['America/Chicago']};
const periods=[{number:1,name:'Today',detailedForecast:'Partly sunny.'},{number:2,name:'Tonight',detailedForecast:'Mostly clear.'}];
const meta=x=>({properties:x}),forecast=(x,zone)=>({properties:{periods:x,...(zone===undefined?{}:{zone})}});
const cases=[
 ['nws.zone_metadata',meta(BASE),BASE],
 ...['id','name','type'].map(k=>['nws.zone_metadata',meta(Object.fromEntries(Object.entries(BASE).filter(([f])=>f!==k))),null]),
 ...[{...BASE,id:'KSZ040'},{...BASE,name:'   '},{...BASE,type:'county'}].map(x=>['nws.zone_metadata',meta(x),null]),
 ['nws.zone_forecast',forecast(periods,'https://api.weather.gov/zones/forecast/KSZ039'),periods],
 ['nws.zone_forecast',forecast(periods),periods],
 ...[[],[{number:1,name:'Today'}],[{...periods[0],number:true}],[{...periods[0],number:0}],[{...periods[0],name:' '}],[{...periods[0],detailedForecast:null}],[periods[0],{...periods[1],number:1}]].map(x=>['nws.zone_forecast',forecast(x),null]),
 ['nws.zone_forecast',forecast(periods,'https://api.weather.gov/zones/forecast/KSZ040'),null]
];
let clock=Date.now(),calls=0,fixture,route;const now=Date.now,old=globalThis.fetch;Date.now=()=>clock;globalThis.fetch=async(url,opts)=>{calls++;assert.equal(url,'https://api.weather.gov/zones/forecast/KSZ039'+(route==='nws.zone_forecast'?'/forecast':''));assert.equal(opts.method,'GET');return new Response(JSON.stringify(fixture),{headers:{'content-type':'application/json'}})};
try{
 for(let i=0;i<cases.length;i++){let want;[route,fixture,want]=cases[i];clock+=6000;
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p13-test'},body:JSON.stringify({jsonrpc:'2.0',id:i,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:route==='nws.zone_forecast'?{zone:'KSZ039',limit:2}:{zone:'KSZ039'}}}})}),{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'},{});
 const out=JSON.parse((await r.json()).result.content[0].text);assert.equal(out.status,want?'EXECUTED':'PROVIDER_FAILED',JSON.stringify(out));if(want)assert.deepEqual(out.result.records,want);else assert.equal(out.result,undefined);
 }
 assert.equal(calls,cases.length);console.log(cases.length+' public NWS zone/period fixture controls PASS, 0 network, no retries');
}finally{Date.now=now;globalThis.fetch=old}
