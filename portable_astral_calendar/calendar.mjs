function astralCalendarCompute(route,a,need){
 const D=86400000;
 const full=(s,re)=>typeof s==='string'&&re.test(s);
 const date=s=>{need(full(s,/^[0-9]{4}-[0-9]{2}-[0-9]{2}(?![\s\S])/));let [y,m,d]=s.split('-').map(Number);need(y>=1&&m>=1&&m<=12&&d>=1&&d<=31);let t=new Date(0);t.setUTCFullYear(y,m-1,d);need(t.getUTCFullYear()===y&&t.getUTCMonth()===m-1&&t.getUTCDate()===d);return t.getTime()};
 const iso=t=>{let d=new Date(t);need(d.getUTCFullYear()>=1&&d.getUTCFullYear()<=9999);return d.toISOString().slice(0,10)};
 const strings=(v,n=512,limit=80)=>{need(Array.isArray(v)&&v.length<=n&&v.every(s=>typeof s==='string'&&Array.from(s).length<=limit&&Array.from(s).every(c=>{let p=c.codePointAt(0);return p>=32&&(p<0xd800||p>=0xe000)})));return v};
 const maxday=(y,m)=>{if(!(y>=1&&m>=1&&m<=12))return 0;return [31,(y%4===0&&(y%100!==0||y%400===0))?29:28,31,30,31,30,31,31,30,31,30,31][m-1]};
 if(route==='calendar.excel_dates'){
  need(Array.isArray(a.serials)&&a.serials.length<=512&&[1900,1904].includes(a.system)&&a.serials.every(x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<2900000));
  const base=date(a.system===1900?'1899-12-31':'1904-01-01'),dates=[],fictitious=[];
  for(const [i,x] of a.serials.entries()){let n=x*D,b=Math.floor(n),r=n-b,ms=b+(r>0.5||(r===0.5&&b%2===1)?1:0),d=Math.floor(ms/D);
   if(a.system===1900&&d===60){dates.push(null);fictitious.push(i)}else{let t=base+ms-(a.system===1900&&d>60?D:0);iso(t);dates.push(new Date(t).toISOString().slice(0,-1))}}
  return {dates,fictitious};
 }
 if(route==='calendar.date_ambiguity'){
  const g={ambiguous:[],dayFirstOnly:[],monthFirstOnly:[],invalid:[],same:[]};
  strings(a.samples,512,24).forEach((s,i)=>{const m=/^([0-9]{1,2})\/([0-9]{1,2})\/([0-9]{4})(?![\s\S])/.exec(s);if(!m){g.invalid.push(i);return}let [d,b,y]=m.slice(1).map(Number);let df=d>=1&&d<=maxday(y,b),mf=b>=1&&b<=maxday(y,d);g[df&&mf?(d===b?'same':'ambiguous'):df?'dayFirstOnly':mf?'monthFirstOnly':'invalid'].push(i)});return g;
 }
 if(route==='calendar.date_runs'){
  const v=strings(a.dates,512,10).map(date),u=[...new Set(v)].sort((a,b)=>a-b),runs=[];
  u.forEach((d,i)=>{if(!i||d-u[i-1]>D)runs.push([iso(d),iso(d),1]);else{runs.at(-1)[1]=iso(d);runs.at(-1)[2]++}});
  return {runs,duplicates:v.length-u.length,longest:Math.max(0,...runs.map(x=>x[2]))};
 }
 if(route==='calendar.retail_445'){
  need(typeof a.extra_week==='boolean');const origin=date(a.start),n=(date(a.day)-origin)/D;need(n>=0&&n<(a.extra_week?371:364));const week=Math.floor(n/7);let first=0;
  for(let i=0;i<12;i++){const len=[4,4,5][i%3];if(week<first+len||i===11)return {week:week+1,period:i+1,quarter:Math.floor(i/3)+1,weekOfPeriod:week-first+1,periodStart:iso(origin+7*first*D)};first+=len}
 }
 if(route==='calendar.rotation'){
  const origin=date(a.anchor),p=strings(a.pattern,64);need(p.length>0&&p.every(x=>x.length>0));const phase=strings(a.dates,512,10).map(s=>{let n=(date(s)-origin)/D;return ((n%p.length)+p.length)%p.length}),shifts=phase.map(i=>p[i]),counts=Object.create(null);for(let s of shifts)counts[s]=(counts[s]??0)+1;return {shifts,phase,counts};
 }
 if(route==='calendar.duration'){
  need(typeof a.duration==='string'&&a.duration.length<=60);const m=/^(-?)P(?:([0-9]{1,6})W|(?:([0-9]{1,6})D)?(?:T(?:([0-9]{1,6})H)?(?:([0-9]{1,6})M)?(?:([0-9]{1,6}(?:\.[0-9]{1,6})?)S)?)?)(?![\s\S])/.exec(a.duration);need(m&&m.slice(2).some(x=>x!==undefined)&&!a.duration.endsWith('T'));let [w,d,h,mm,s]=m.slice(2).map(x=>Number(x||0)),n=(((7*w+d)*24+h)*60+mm)*60+s;return {seconds:n===0?0:m[1]?-n:n};
 }
 need(false);
}

export function execute(route,args){ const keys={"calendar.excel_dates":["serials","system"],"calendar.date_ambiguity":["samples"],"calendar.date_runs":["dates"],"calendar.retail_445":["start","day","extra_week"],"calendar.rotation":["anchor","pattern","dates"],"calendar.duration":["duration"]}[route]; const need=x=>{if(!x)throw Error("Invalid bounded calendar input")};need(keys&&args&&typeof args==="object"&&!Array.isArray(args)&&Object.keys(args).length===keys.length&&keys.every(k=>Object.hasOwn(args,k)));return astralCalendarCompute(route,args,need);}
