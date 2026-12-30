function astralIcalPlan(route,a,need){
 const trim=s=>s.replace(/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/gu,'');
 let count=0;
 const txt=s=>{need(typeof s==='string'&&Array.from(s).length>=1&&Array.from(s).length<=160&&trim(s)&&!/[ \t]*[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029\ufffe\uffff]/u.test(s)&&Array.from(s).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff}));count+=Array.from(s).length;need(count<=10000);return trim(s.replace(/\r\n?/g,'\n')).replace(/\\/g,'\\\\').replace(/;/g,'\\;').replace(/,/g,'\\,').replace(/\n/g,'\\n')};
 const utc=s=>{need(typeof s==='string'&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/.test(s)&&!s.startsWith('0000'));let ms=Date.parse(s);need(Number.isFinite(ms)&&new Date(ms).toISOString().replace('.000Z','Z')===s);return [s.replace(/[-:]/g,''),ms]};
 const stamp=utc(a.stamp)[0],records=[];
 if(route==='doc.ics_events'){
  need(Array.isArray(a.events)&&a.events.length>=1&&a.events.length<=128);let seconds=0;
  for(const r of a.events){need(Array.isArray(r)&&(r.length===3||r.length===4));let title=txt(r[0]),[start,s]=utc(r[1]),[end,e]=utc(r[2]);need(e>s);seconds+=(e-s)/1000;let entry=['SUMMARY:'+title,'DTSTART:'+start,'DTEND:'+end];if(r.length===4)entry.push('LOCATION:'+txt(r[3]));records.push(entry)}
  return {kind:'VEVENT',records,stamp,name:'events.ics',meta:{events:records.length,totalMinutes:seconds/60}};
 }
 if(route==='doc.ics_tasks'){
  need(Array.isArray(a.tasks)&&a.tasks.length>=1&&a.tasks.length<=128);let pending=0;
  for(const r of a.tasks){need(Array.isArray(r)&&r.length===4&&typeof r[1]==='string'&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(r[1])&&Number.isSafeInteger(r[2])&&r[2]>=1&&r[2]<=9&&typeof r[3]==='boolean');let due=utc(r[1]+'T00:00:00Z')[0].slice(0,8);records.push(['SUMMARY:'+txt(r[0]),'DUE;VALUE=DATE:'+due,'PRIORITY:'+r[2],'STATUS:'+(r[3]?'COMPLETED':'NEEDS-ACTION')]);pending+=Number(!r[3])}
  return {kind:'VTODO',records,stamp,name:'tasks.ics',meta:{tasks:records.length,pending}};
 }
 need(false);
}
async function astralIcalArtifact(plan){
 const encoder=new TextEncoder(),hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
 const lines=['BEGIN:VCALENDAR','PRODID:-//Pocket//Calendar 1.0//EN','VERSION:2.0','CALSCALE:GREGORIAN'];
 for(let i=0;i<plan.records.length;i++){const r=plan.records[i],uid=(await hash(JSON.stringify([plan.kind,r,i]))).slice(0,32)+'@pocket.invalid';lines.push('BEGIN:'+plan.kind,'UID:'+uid,'DTSTAMP:'+plan.stamp,...r,'END:'+plan.kind)}
 lines.push('END:VCALENDAR');
 const folded=[];for(const line of lines){let current='',length=0;for(const c of line){const n=encoder.encode(c).length;if(length+n>75){folded.push(current);current=' ';length=1}current+=c;length+=n}folded.push(current)}
 const data=folded.join('\r\n')+'\r\n',raw=encoder.encode(data);if(raw.length===0||raw.length>85000)throw new Error('Calendar file exceeds bound');
 let buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));
 return {...plan.meta,file:{name:plan.name,mime:'text/calendar',base64:btoa(buf)},bytes:raw.length,sha256:await hash(data)};
}
const fields={'doc.ics_events':['events','stamp'],'doc.ics_tasks':['tasks','stamp']};
export async function execute(route,a){
 const need=x=>{if(!x)throw Error('Invalid bounded calendar artifact input')};
 need(Object.hasOwn(fields,route)&&a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).length===fields[route].length&&fields[route].every(k=>Object.hasOwn(a,k)));
 return astralIcalArtifact(astralIcalPlan(route,a,need));
}
