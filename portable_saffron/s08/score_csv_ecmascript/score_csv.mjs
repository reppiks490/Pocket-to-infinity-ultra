// Inert CSV export from bounded synthetic parsed safe-integer data.
import {auditScoreCoverage} from './score_coverage.mjs';
const HEADER=['kind','id','status','weight','maximum','earned_type','earned_json','percent_exact','display_percent','meets_exact','meets_display','rounding_changes_threshold','detail_value'];
const METRICS=['total_items','observed_items','total_weight','observed_weight','weight_coverage','lower_percent','upper_percent','threshold_state'];
const SCORE=['percent_exact','threshold_exact','display_percent','meets_exact','meets_display','rounding_changes_threshold','mode','places'];
const ascii=s=>JSON.stringify(s).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
export function canonical(v){
 if(v===null)return 'null';
 if(typeof v==='string')return ascii(v);
 if(typeof v==='boolean')return String(v);
 if(typeof v==='number'){if(!Number.isSafeInteger(v)||Object.is(v,-0))throw new RangeError('safe integer canonical subset');return String(v)}
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 if(typeof v==='object'&&[Object.prototype,null].includes(Object.getPrototypeOf(v)))return '{'+Object.keys(v).sort().map(k=>ascii(k)+':'+canonical(v[k])).join(',')+'}';
 throw new RangeError('canonical subset');
}
const j=v=>'json:'+canonical(v);
const line=o=>HEADER.map(k=>o[k]==null?'':String(o[k]));
const quote=s=>/[",\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s;
async function digest(s){const bytes=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));return Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('')}
export async function exportCsv(req){
 const a=auditScoreCoverage(req);const s=a.summary,rows=[HEADER];
 for(const k of ['threshold_percent','places','mode'])rows.push(line({kind:'policy',id:k,detail_value:j(a.policy[k])}));
 for(const k of METRICS)rows.push(line({kind:'summary',id:k,detail_value:j(s[k])}));
 for(const k of SCORE)rows.push(line({kind:'observed_score',id:k,detail_value:j(s.observed_score?.[k]??null)}));
 rows.push(line({kind:'digest',detail_value:'sha256:'+await digest(canonical(a))}));
 for(const r of a.items){
  const o=r.observation,v=o?.earned;
  const t=o===undefined?'absent':!Object.hasOwn(o,'earned')?'missing':v===null?'null':typeof v==='string'?'text':typeof v==='boolean'?'boolean':'integer';
  const score=r.score??{};
  const fields={kind:'item',id:r.id,status:r.status,weight:r.weight,maximum:r.maximum,earned_type:t,earned_json:['absent','missing'].includes(t)?'':j(v)};
  for(const k of SCORE.slice(0,6).filter(k=>k!=='threshold_exact'))fields[k]=score[k];
  rows.push(line(fields));
 }
 return rows.map(r=>r.map(quote).join(',')+'\r\n').join('');
}
export async function verifyCsv(req,s){return typeof s==='string'&&s===await exportCsv(req)}
