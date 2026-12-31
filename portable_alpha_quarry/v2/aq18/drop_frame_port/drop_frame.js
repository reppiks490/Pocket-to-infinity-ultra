(function(root){
"use strict";
const MAX_BYTES=262144,RATES=Object.freeze({"30000/1001":[30n,2n],"60000/1001":[60n,4n]});
function fail(){throw Error("invalid_request");}
function parse(raw){
 if(typeof raw!=="string"||new TextEncoder().encode(raw).length>MAX_BYTES)fail();let i=0;
 const ws=()=>{while(i<raw.length&&/[ \r\n\t]/.test(raw[i]))i++;};
 function take(c){ws();if(raw[i++]!==c)fail();}
 function string(){ws();if(raw[i]!== '"')fail();const start=i++;while(i<raw.length){const c=raw[i++];if(c==='\\'){i++;continue;}if(c==='"'){try{return JSON.parse(raw.slice(start,i));}catch{fail();}}}fail();}
 function item(){ws();if(raw[i]==='"')return string();const re=/-?(?:0|[1-9][0-9]*)/y;re.lastIndex=i;const m=re.exec(raw);if(!m||m[0].length>18)fail();i=re.lastIndex;return BigInt(m[0]);}
 function array(){take('[');ws();const a=[];if(raw[i]===']'){i++;return a;}for(;;){if(a.length>=4096)fail();a.push(item());ws();if(raw[i]===']'){i++;return a;}take(',');}}
 const o=Object.create(null);take('{');for(;;){const k=string();if(Object.hasOwn(o,k)||!['rate','frames','labels'].includes(k))fail();take(':');o[k]=k==='rate'?string():array();ws();if(raw[i]==='}'){i++;break;}take(',');}ws();if(i!==raw.length||Object.keys(o).length!==2||!Object.hasOwn(o,'rate')||('frames' in o)===('labels' in o)||!Object.hasOwn(RATES,o.rate))fail();return o;
}
function start(m,n,d){return m*60n*n-d*(m-m/10n)+(m%10n?d:0n);}
function toIndex(label,n,d){if(typeof label!=="string")fail();const m=/^([0-9]{2}):([0-9]{2}):([0-9]{2});([0-9]{2})$/.exec(label);if(!m||label.length!==11)fail();const [h,mm,s,f]=m.slice(1).map(BigInt);if(h>=24n||mm>=60n||s>=60n||f>=n||(mm%10n&&s===0n&&f<d))fail();const min=h*60n+mm;return (min*60n+s)*n+f-d*(min-min/10n);}
function toLabel(index,n,d){if(typeof index!=="bigint"||index<0n||index>=start(1440n,n,d))fail();let lo=0n,hi=1440n;while(hi-lo>1n){const mid=(lo+hi)/2n;if(start(mid,n,d)<=index)lo=mid;else hi=mid;}const h=lo/60n,mm=lo%60n,within=index-start(lo,n,d)+(mm%10n?d:0n),s=within/n,f=within%n;const pad=x=>String(x).padStart(2,'0');return `${pad(h)}:${pad(mm)}:${pad(s)};${pad(f)}`;}
function convertJSON(raw){const o=parse(raw),[n,d]=RATES[o.rate],day=Number(start(1440n,n,d)),frames=Object.hasOwn(o,'frames'),vals=frames?o.frames:o.labels;if(!vals.length)fail();return {rate:o.rate,day_frames:day,items:vals.map(v=>{const idx=frames?v:toIndex(v,n,d),label=frames?toLabel(v,n,d):v;return {frame:Number(idx),label};})};}
const api={convertJSON,MAX_BYTES};if(typeof module==='object'&&module.exports)module.exports=api;else root.DropFrameRuntime=api;
})(globalThis);
