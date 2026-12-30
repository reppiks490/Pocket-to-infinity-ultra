'use strict';
// RFC-style incremental CSV. Rows are consumed in place. Retained state scales
// with column count and the current record, including quoted multiline cells.
async function profileCsv(file, onProgress=()=>{}, signal){
 const reader=file.stream().getReader(), decoder=new TextDecoder('utf-8',{fatal:true});
 const MAX_FIELD=1048576,MAX_RECORD=4194304,MAX_COLUMNS=1024;
 let state='start', field='', row=[], cols, count=0, consumed=0, lf=false, lastPaint=0,recordChars=0,cancellation;
 const checkAbort=()=>{if(signal?.aborted)throw Error('Analysis cancelled.')};
 function cancelReader(){return cancellation??=(reader.cancel().catch(()=>{}))}
 const onAbort=()=>{void cancelReader()};
 signal?.addEventListener('abort',onAbort,{once:true});
 function append(ch){if(field.length>=MAX_FIELD)throw Error('CSV field exceeds character limit.');field+=ch}
 function add(){
  if(row.length>=MAX_COLUMNS)throw Error('CSV column count exceeds limit.');
  if(cols&&row.length>=cols.length)throw Error('Record '+(count+2)+' has too many fields. Expected '+cols.length+'.');
  row.push(field);field='';state='start'
 }
 function finish(){
  add();
  if(!cols){
   if(row.some(s=>!s.trim())||new Set(row).size!==row.length)throw Error('Use unique, nonempty column names.');
   cols=row.map(column=>({column,missing:0,text:0,numeric:0,origin:0,mean:0,m2:0,scale:0,min:Infinity,max:-Infinity}));
  }else{
   if(row.length!==cols.length)throw Error('Record '+(count+2)+' has '+row.length+' fields. Expected '+cols.length+'.');
   count++;
   for(let i=0;i<cols.length;i++){
    const c=cols[i],raw=row[i].trim();
    if(!raw){c.missing++;continue}
    const x=Number(raw);
    if(!Number.isFinite(x)||!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(raw)){c.text++;continue}
    // Center on the first numeric value before scaling deviations.
    // Scaling x itself loses small spreads on a large constant offset.
    // Subtract first when finite; opposite extremes may need normalized
    // subtraction to avoid overflowing the difference.
    if(!c.numeric)c.origin=x;
    const d=x-c.origin,finite=Number.isFinite(d),magnitude=finite?Math.abs(d):Math.max(Math.abs(x),Math.abs(c.origin));
    if(magnitude>c.scale){const ratio=c.scale/magnitude;c.mean*=ratio;c.m2*=ratio*ratio;c.scale=magnitude}
    const z=c.scale?(finite?d/c.scale:x/c.scale-c.origin/c.scale):0,delta=z-c.mean;
    c.numeric++;c.mean+=delta/c.numeric;c.m2+=delta*(z-c.mean);
    c.min=Math.min(c.min,x);c.max=Math.max(c.max,x);
   }
  }
  row=[];recordChars=0;
 }
 function chunk(s){
  for(let i=0;i<s.length;i++){
   const ch=s[i];
   if(lf){lf=false;if(ch==='\n')continue}
   if(++recordChars>MAX_RECORD)throw Error('CSV record exceeds character limit.');
   if(state==='quoted'){if(ch==='"')state='after';else append(ch);continue}
   if(ch==='"'&&state==='after'){append(ch);state='quoted';continue}
   if(ch==='"'&&state==='start'){state='quoted';continue}
   if(ch===','){add();continue}
   if(ch==='\n'||ch==='\r'){finish();lf=ch==='\r';continue}
   if(ch==='"'||state==='after')throw Error('Check quotes in record '+(count+2)+'.');
   append(ch);state='bare';
  }
 }
 try{
  for(;;){
   checkAbort();
   const {done,value}=await reader.read();checkAbort();
   if(done)break;
   chunk(decoder.decode(value,{stream:true}));consumed+=value.byteLength;
   if(performance.now()-lastPaint>80){
    onProgress(consumed/file.size,count);lastPaint=performance.now();await new Promise(resolve=>setTimeout(resolve,0))
   }
  }
  checkAbort();chunk(decoder.decode());if(state==='quoted')throw Error('Unclosed quote in record '+(count+2)+'.');
  if(row.length||state!=='start')finish();
  if(!count)throw Error('Add data below the column headings.');
  onProgress(1,count);checkAbort();
  return cols.map(c=>{
   let mean=null,sd=null;
   if(c.numeric){
    const direct=c.origin+c.mean*c.scale;
    // The intermediate shift can overflow even though a convex average
    // of finite values cannot; use a scaled sum in that case.
    const recovered=Number.isFinite(direct)?direct:(c.origin/c.scale+c.mean)*c.scale;
    mean=Math.max(c.min,Math.min(c.max,recovered));
    // Population SD cannot exceed the maximum absolute observation.
    sd=Math.min(Math.max(Math.abs(c.min),Math.abs(c.max)),Math.sqrt(Math.max(0,c.m2/c.numeric))*c.scale);
   }
   return {column:c.column,records:count,missing:c.missing,text:c.text,numeric:c.numeric,
    minimum:c.numeric?c.min:null,maximum:c.numeric?c.max:null,mean,standard_deviation:sd};
  });
 }finally{signal?.removeEventListener('abort',onAbort);void cancelReader();reader.releaseLock()}
}
