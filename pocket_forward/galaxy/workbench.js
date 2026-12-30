// Self-contained browser edition. Only bundled computations can run here.
const browserLab = (() => {
 const check=(v,reason='Check the input type and range.')=>{if(!v)throw Error(reason)};
 const mean=x=>x.reduce((a,b)=>a+b,0)/x.length;
 const dist=x=>{let c=new Map();for(let v of x)c.set(v,1+(c.get(v)||0));return [...c.values()]};
 const pairs=a=>a.reduce((s,k)=>s+k*(k-1)/2,0);
 const entropy=a=>{let n=a.reduce((s,v)=>s+v,0);return a.reduce((s,v)=>s+v*Math.log2(n/v),0)/n};
 const paired=(x,y,n=1)=>check(x.length>=n&&x.length===y.length,'Use equally sized nonempty arrays.');
 function labels({labels:x,groups:y}){
   paired(x,y,2);return [dist(x),dist(y),dist(x.map((v,i)=>v+':'+y[i]))]
 }
 const sorted=v=>[...v].sort((a,b)=>a-b);
 function quantile(x,q){let p=q*(x.length-1),i=Math.floor(p);return x[i]+(p-i)*(x[Math.ceil(p)]-x[i])}
 const ops={
 ...measurements.tools,
 'ml.adjusted_rand':a=>{
    const [x,y,z]=labels(a).map(pairs),n=a.labels.length,expected=x*y/(n*(n-1)/2),m=(x+y)/2;
    return {ari:m===expected?1:(z-expected)/(m-expected),shared_pairs:z,expected_pairs:expected}
 },
 'ml.fowlkes_mallows':a=>{
    const [x,y,z]=labels(a).map(pairs);return {score:x*y?z/Math.sqrt(x*y):0,predicted_pairs:y}
 },
 'ml.v_measure':a=>{
    const [x,y,z]=labels(a).map(entropy),m=Math.max(0,x+y-z);
    return {v_measure:x+y?Math.min(1,2*m/(x+y)):1,homogeneity:x?Math.min(1,m/x):1,
      completeness:y?Math.min(1,m/y):1,mutual_information_bits:m}
 },
 'ml.log_cosh':({actual:x,predicted:y})=>{
    paired(x,y);return {loss:mean(x.map((v,i)=>{let d=Math.abs(v-y[i]);return d+Math.log1p(Math.exp(-2*d))-Math.LN2}))}
 },
 'ml.msle':({actual:x,predicted:y})=>{
    paired(x,y);check(Math.min(...x,...y)>=0);return {msle:mean(x.map((v,i)=>(Math.log1p(v)-Math.log1p(y[i]))**2))}
 },
 'ml.adjusted_r2':({actual:x,predicted:y,features:k})=>{
    paired(x,y);check(k>=0&&k<x.length-1&&Math.max(...x)>Math.min(...x));
    const m=mean(x), ratio=mean(x.map((v,i)=>(v-y[i])**2))/mean(x.map(v=>(v-m)**2));
    return {r2:1-ratio,adjusted_r2:1-ratio*(x.length-1)/(x.length-k-1)}
 },
 'distribution.bin_widths':({values})=>{
    check(values.length>=2);const x=sorted(values),m=mean(x);
    return {freedman_diaconis:2*(quantile(x,.75)-quantile(x,.25))/Math.cbrt(x.length),
        scott:Math.cbrt(24*Math.sqrt(Math.PI)/x.length)*Math.sqrt(mean(x.map(v=>(v-m)**2)))}
 },
 'distribution.quantile_cut':({values,bins})=>{
    check(bins>=2&&bins<=values.length);const a=sorted(values),edges=Array.from({length:bins+1},(_,i)=>{
      const n=i*(a.length-1),r=n%bins,l=(n-r)/bins;
      return r?a[l]+r/bins*(a[l+1]-a[l]):a[l]
    });
    check(new Set(edges).size===edges.length,'Duplicate quantiles. Try fewer bands.');
    return {edges,codes:values.map(x=>Math.max(0,edges.findIndex(v=>x<=v)-1))}
 },
 'distribution.relative_entropy':({observed:x,reference:y})=>{
    paired(x,y);const norm=a=>{const s=a.reduce((v,t)=>v+t);check(Math.min(...a)>=0&&s>0);return a.map(v=>v/s)};
    let p=norm(x),q=norm(y);check(p.every((v,i)=>!v||q[i]));
    return {bits:p.reduce((s,v,i)=>v?s+v*(Math.log2(v)-Math.log2(q[i])):s,0)}
 },
 'publishing.slug':({title,unicode_letters:u})=>{
    const label=u?title.normalize('NFKC'):title.normalize('NFKD').replace(/[^\x00-\x7f]/g,'');
    const slug=label.toLowerCase().replace(/[^\p{L}\p{N}_\s-]/gu,'').replace(/[-\s]+/g,'-').replace(/^[-_]+|[-_]+$/g,'');
    check(slug);return {slug}
 }
 };
 function valid(v,s){
   if(!s.type)return v===null||typeof v==='boolean'||typeof v==='string'||(Number.isFinite(v)&&Math.abs(v)<=1e12)||(Array.isArray(v)&&v.length<=512&&v.every(x=>valid(x,{})))||
     (v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).length<=512&&Object.keys(v).every(k=>!['__proto__','prototype','constructor','$ref'].includes(k)&&valid(v[k],{})));
   if(s.type==='array')return Array.isArray(v)&&v.length<=512&&v.every(x=>valid(x,s.items));
   if(s.type==='integer'||s.type==='number')return Number.isFinite(v)&&Math.abs(v)<=1e12&&(s.type==='number'||Number.isInteger(v));
   return typeof v===s.type
 }
 return (id,a,meta)=>{
   const s=meta.input_schema;
   check((Object.hasOwn(ops,id)||Object.hasOwn(localFiles,id))&&Object.keys(a).every(k=>Object.hasOwn(s.properties,k)&&valid(a[k],s.properties[k]))&&s.required.every(k=>Object.hasOwn(a,k)));
   if(Object.hasOwn(localFiles,id))return localFiles[id](a);
   const result=ops[id](a);
   check(Object.values(result).every(v=>typeof v!=='number'||Number.isFinite(v)));
   return result
 }
})();
const {rows,counts}=JSON.parse(document.getElementById('workbench-data').textContent);
const items=rows.map((row,i)=>({id:'PTI-'+String(i+1).padStart(5,'0'),kind:row[0],row,run:['local','remote'].includes(row[0]),description:row[2],text:row.join(' ').toLowerCase()}));
const extra=JSON.parse(document.getElementById('workbench-extra').textContent);
const tools=[...items.filter(x=>x.kind==='local').map(x=>({route:x.row[1],description:x.description,example_arguments:x.row[4]})),...extra];
const hex=async v=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(v)))),b=>b.toString(16).padStart(2,'0')).join('');
const recipe=JSON.parse(document.getElementById('workbench-recipe').textContent);
window.PocketOffline={tools,recipes:[recipe],async run(route,args){
 const t=performance.now(),meta=extra.find(x=>x.route===route);
 if(new TextEncoder().encode(JSON.stringify(args)).length>32768)throw Error('Input exceeds 32 KiB.');
 if(route===recipe.route){
   const text=args.steps?.[0]?.arguments?.text,sample=structuredClone(recipe.example_arguments);
   if(typeof text!=='string')throw Error('Choose CSV text.');
   sample.steps[0].arguments.text=text;
   if(JSON.stringify(args)!==JSON.stringify(sample))throw Error('In the browser edit only the CSV text, or run another tool by name.');
   const input=await this.run('data.csv_parse',{text});
   const output=await this.run('doc.xlsx_create',{headers:input.result.columns,rows:input.result.rows});
   return {route,status:'WORKFLOW_EXECUTED',attempted:true,runtime:'browser',steps:[{id:'table',receipt:input},{id:'export',receipt:output}]}
 }
 const result=meta?await browserLab(route,args,meta):await localCompute(route,args);
 if(new TextEncoder().encode(JSON.stringify(result,(_k,v)=>{if(typeof v==='number'&&!Number.isFinite(v))throw Error('Numeric overflow');return v})).length>2000000)throw Error('Output too large.');
 const hashes=crypto.subtle?{input_sha256:await hex(args),result_sha256:await hex(result)}:{};
 return {route,status:'EXECUTED',attempted:true,runtime:'browser',dependencies:measurements.modules[route]||[],...hashes,duration_ms:Math.round(performance.now()-t),result}
}};
