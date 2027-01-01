// Pure synthetic parsed-value score coverage. No DOM, network or arbitrary dispatch.
import {rational,fractionText,threshold,policy,summarizeRatio} from './score_round.mjs';
function require(ok,message){if(!ok)throw new RangeError(message)}
const record=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&[Object.prototype,null].includes(Object.getPrototypeOf(x));
const keys=(x,names)=>record(x)&&Object.keys(x).sort().join(',')===names;
const id=x=>typeof x==='string'&&x.trim()===x&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(x);
const integer=(x,lo,hi)=>Number.isSafeInteger(x)&&x>=lo&&x<=hi;
const own=(x,k)=>Object.hasOwn(x,k);
const blank=s=>/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/.test(s)&&!/\ufeff/.test(s);
const add=(a,b)=>rational(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
function boundPercent(q){if(q){let [n,d]=rational(q[0]*100n,q[1]);require(n<10n**1000n&&d<10n**1000n,'exact aggregate exceeds 1000-digit bound')}}
export function auditScoreCoverage(a){
 require(keys(a,'items,mode,observations,places,threshold_percent'),'coverage schema');
 const [tn,td]=threshold(a.threshold_percent);policy(a.places,a.mode);
 require(Array.isArray(a.items)&&a.items.length<=500&&Array.isArray(a.observations)&&a.observations.length<=500,'item limit');
 const declared=new Map(),observed=new Map();
 for(const i of a.items){require(keys(i,'id,maximum,weight')&&id(i.id)&&!declared.has(i.id),'item identity');require(integer(i.maximum,1,1e12)&&integer(i.weight,1,1e9),'point/weight bounds');declared.set(i.id,i)}
 for(const o of a.observations){
  require((keys(o,'id')||keys(o,'earned,id'))&&id(o.id)&&declared.has(o.id)&&!observed.has(o.id),'observation schema/id');
  if(own(o,'earned')){const v=o.earned;require(v===null||['boolean','string','number'].includes(typeof v),'scalar only');if(typeof v==='number')require(Number.isFinite(v),'nonfinite');if(typeof v==='string')require([...v].length<=128,'text limit')}
  observed.set(o.id,o);
 }
 let ow=0,total=0,known=[0n,1n],count=0;const items=[];
 for(const k of [...declared.keys()].sort()){
  const {weight:w,maximum:m}=declared.get(k);total+=w;const r={id:k,maximum:m,weight:w,score:null};let status;
  if(!observed.has(k))status='absent';else{
   const o=observed.get(k);r.observation={...o};
   if(!own(o,'earned'))status='missing';
   else if(o.earned===null)status='null';
   else if(typeof o.earned==='string'&&blank(o.earned))status='blank';
   else if(integer(o.earned,0,m)){status='observed';ow+=w;count++;known=add(known,rational(BigInt(o.earned)*BigInt(w),BigInt(m)));r.score=summarizeRatio(BigInt(o.earned),BigInt(m),a.threshold_percent,a.places,a.mode)}
   else status='invalid';
  }
  r.status=status;items.push(r);
 }
 const lower=total?rational(known[0],known[1]*BigInt(total)):null;
 const upper=total?rational(known[0]+known[1]*BigInt(total-ow),known[1]*BigInt(total)):null;
 const actual=ow?rational(known[0],known[1]*BigInt(ow)):null;
 for(const q of [lower,upper,actual])boundPercent(q);
 const meets=q=>q[0]*100n*td>=tn*q[1];
 const state=!total?'no_items':meets(lower)?'guaranteed_meets':!meets(upper)?'guaranteed_below':'unresolved';
 return {policy:{threshold_percent:fractionText(tn,td),places:a.places,mode:a.mode},summary:{total_items:items.length,observed_items:count,total_weight:total,observed_weight:ow,weight_coverage:total?fractionText(BigInt(ow),BigInt(total)):null,observed_score:actual?summarizeRatio(...actual,a.threshold_percent,a.places,a.mode):null,lower_percent:lower?fractionText(lower[0]*100n,lower[1]):null,upper_percent:upper?fractionText(upper[0]*100n,upper[1]):null,threshold_state:state},items};
}
