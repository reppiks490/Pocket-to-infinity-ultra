'use strict';
// All calculator routes work on supplied data in this tab. No provider requests.
const Compute = (() => {
  const fail=message=>{throw Error(message)};
  const check=(yes,message)=>{if(!yes)fail(message)};
  const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
  function list(v,min=0,max=1000){
    check(Array.isArray(v)&&v.length>=min&&v.length<=max,'Use a list with '+min+' to '+max+' entries.');
    return v;
  }
  function string(v){check(typeof v==='string','Enter text.');return v}
  function number(v,lo=-1e100,hi=1e100){
    check(Number.isFinite(v)&&v>=lo&&v<=hi,'Enter a finite number'+(lo===0?' of at least zero.':' within the allowed range.'));return v;
  }
  function integer(v,lo=1,hi=1000){
    check(Number.isSafeInteger(v)&&v>=lo&&v<=hi,'Use an integer from '+lo+' to '+hi+'.');return v;
  }
  function numbers(v,min=1,max=1000){return list(v,min,max).map(x=>number(x))}
  function aligned(x,y,min=1){
    numbers(x,min);numbers(y,min);check(x.length===y.length,'Both lists need the same number of values.');
  }
  function key(row,k){
    check(object(row)&&typeof k==='string'&&Object.hasOwn(row,k),'A row is missing the field “'+String(k).slice(0,60)+'”.');
    return row[k];
  }
  function canonical(v){
    if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
    if(object(v))return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
    return JSON.stringify(v);
  }
  const sum=xs=>xs.reduce((a,b)=>a+b,0);
  const mean=xs=>sum(xs)/xs.length;
  const dot=(x,y)=>sum(x.map((a,i)=>a*y[i]));
  function quantile(xs,q){
    number(q,0,1);const sorted=[...xs].sort((a,b)=>a-b);
    const j=(sorted.length-1)*q,i=Math.floor(j);
    return sorted[i]+(j-i)*(sorted[Math.ceil(j)]-sorted[i]);
  }
  function covariance(x,y){
    const a=mean(x),b=mean(y);
    return mean(x.map((p,i)=>(p-a)*(y[i]-b)));
  }
  function correlation(x,y){
    const d=Math.sqrt(covariance(x,x))*Math.sqrt(covariance(y,y));
    check(d>0,'Both series need some variation.');
    return clamp(covariance(x,y)/d,-1,1);
  }
  function ranks(xs){
    const sorted=xs.map((v,i)=>({i,v})).sort((a,b)=>a.v-b.v);
    let rank=[];
    for(let i=0,j;i<xs.length;i=j){
      j=i+1;
      while(j<xs.length&&sorted[j].v===sorted[i].v)j++;
      for(let k=i;k<j;k++)rank[sorted[k].i]=(i+1+j)/2;
    }
    return rank;
  }
  const sliding=(v,n,fn)=>{
    integer(n,1,v.length);return v.slice(n-1).map((_,i)=>fn(v.slice(i,i+n)));
  };
  const seq=(length,f)=>Array.from({length},(_,i)=>f(i));
  const frac=(n,d)=>d===0?null:n/d;
  function matrix(rows,max=60){
    list(rows,1,max);const n=list(rows[0],1,max).length;
    return rows.map(row=>numbers(row,n,n));
  }
  function solve(coefficients,rhs){
    const A=matrix(coefficients,24),n=A.length;
    numbers(rhs,n,n);
    check(A[0].length===n,'The coefficient matrix must be square.');
    A.forEach((row,i)=>row.push(rhs[i]));
    const scale=Math.max(...coefficients.flat().map(Math.abs));
    for(let k=0;k<n;k++){
      let p=k;
      for(let j=k+1;j<n;j++)if(Math.abs(A[j][k])>Math.abs(A[p][k]))p=j;
      [A[p],A[k]]=[A[k],A[p]];
      const pivot=A[k][k];
      check(Math.abs(pivot)>scale*1e-13,'This matrix is singular or too close to singular.');
      for(let j=k;j<=n;j++)A[k][j]/=pivot;
      for(let i=0;i<n;i++){
        if(i===k)continue;
        const f=A[i][k];
        for(let j=k;j<=n;j++)A[i][j]-=A[k][j]*f;
      }
    }
    return {solution:A.map(row=>row[n])};
  }
  function numeric(route,a){
    const {x,y,values:v,alpha,period,actual,predicted}=a;
    if(v!==undefined)numbers(v);
    if(x!==undefined&&y!==undefined)aligned(x,y);
    switch(route){
      case 'math.summary':return {count:v.length,sum:sum(v),mean:mean(v),median:quantile(v,.5),min:Math.min(...v),max:Math.max(...v),standard_deviation:Math.sqrt(covariance(v,v))};
      case 'math.quantile':return {quantile:quantile(v,a.q)};
      case 'math.correlation':return {correlation:correlation(x,y)};
      case 'math.covariance':return {covariance:covariance(x,y)};
      case 'math.linear_fit':{
        const variance=covariance(x,x);check(variance>0,'Use more than one distinct x value.');
        const slope=covariance(x,y)/variance;
        return {slope,intercept:mean(y)-slope*mean(x),r_squared:covariance(y,y)===0?null:correlation(x,y)**2};
      }
      case 'math.returns':{
        check(['simple','log'].includes(a.kind),'Choose simple or log.');
        check(v.length>1&&v.every(t=>t>0),'Provide at least two positive values.');
        return {returns:v.slice(1).map((t,i)=>a.kind==='log'?Math.log(t/v[i]):t/v[i]-1)};
      }
      case 'math.histogram':{
        const edges=numbers(a.edges,2);
        check(edges.every((e,i)=>!i||e>edges[i-1]),'Bin edges must increase.');
        const counts=Array(edges.length-1).fill(0);let outside=0;
        for(const val of v){
          if(val<edges[0]||val>edges.at(-1)){outside++;continue}
          const i=edges.findIndex(x=>val<x);
          counts[i===-1?counts.length-1:i-1]++;
        }
        return {edges,counts,outside};
      }
      case 'math.cumulative':{let s=0;return {sums:v.map(t=>s+=t)}}
      case 'math.moving_average':return {averages:sliding(v,a.window,mean)};
      case 'math.rolling_minmax':return {min:sliding(v,a.window,t=>Math.min(...t)),max:sliding(v,a.window,t=>Math.max(...t))};
      case 'math.ema':{
        number(alpha,0,1);let level=v[0];return {ema:v.map(t=>level+=alpha*(t-level))};
      }
      case 'math.normalize':{
        const lo=Math.min(...v),range=Math.max(...v)-lo;
        check(range>0,'Use at least two different values.');return {normalized:v.map(x=>(x-lo)/range)};
      }
      case 'math.zscore':{
        const m=mean(v),s=Math.sqrt(covariance(v,v));check(s>0,'Standard deviation must be positive.');
        return {z_scores:v.map(x=>(x-m)/s)};
      }
      case 'math.dot':return {dot:dot(x,y)};
      case 'math.matrix_multiply':{
        const A=matrix(a.left),B=matrix(a.right);
        check(A[0].length===B.length,'The left column count must equal the right row count.');
        const cols=B[0].map((_,j)=>B.map(row=>row[j]));
        return {product:A.map(row=>cols.map(col=>dot(row,col)))};
      }
      case 'math.drawdown':{
        check(v.every(k=>k>0),'Use positive values only.');
        let high=v[0];const drawdown=v.map(t=>t/(high=Math.max(high,t))-1);
        return {drawdown,max_drawdown:-Math.min(...drawdown)};
      }
      case 'math.lag':case 'math.difference':{
        integer(period,1,v.length-1);
        return route==='math.lag'?{lagged:v.map((t,i)=>i<period?null:v[i-period])}:{differences:v.slice(period).map((t,i)=>t-v[i])};
      }
      case 'math.weighted_mean':{
        aligned(v,a.weights);const s=sum(a.weights);
        check(s>0&&a.weights.every(x=>x>=0),'Use nonnegative weights with a positive total.');
        return {weighted_mean:dot(v,a.weights)/s};
      }
      case 'math.rank':return {ranks:ranks(v)};
      case 'stats.wilson':{
        const n=integer(a.trials,1,1e12),p=integer(a.successes,0,n)/n,z=1.95996398454;
        const w=z*z/n,c=(p+w/2)/(1+w),d=z*Math.sqrt((p*(1-p)+w/4)/n)/(1+w);
        return {rate:p,lower:Math.max(0,c-d),upper:Math.min(1,c+d),confidence:.95};
      }
      case 'stats.entropy':{
        const counts=numbers(a.counts),s=sum(counts);
        check(counts.every(x=>x>=0)&&s>0,'Use nonnegative counts with a positive total.');
        const entropy=-sum(counts.filter(x=>x).map(t=>t/s*Math.log2(t/s)));return {bits:entropy,effective_categories:2**entropy};
      }
      case 'stats.spearman':return {spearman:correlation(ranks(x),ranks(y))};
      case 'stats.classification':{
        aligned(actual,predicted);const total=[0,0,0,0];
        actual.forEach((x,i)=>total[integer(x,0,1)*2+integer(predicted[i],0,1)]++);
        const [tn,fp,fn,tp]=total;
        return {accuracy:(tn+tp)/actual.length,precision:frac(tp,tp+fp),recall:frac(tp,tp+fn),f1:frac(2*tp,2*tp+fp+fn),tp,fp,tn,fn};
      }
      case 'stats.outliers':{
        const q1=quantile(v,.25),q3=quantile(v,.75),r=(q3-q1)*1.5;
        const indices=v.flatMap((t,i)=>t<q1-r||t>q3+r?[i]:[]);
        return {indices,outliers:indices.map(i=>v[i]),lower:q1-r,upper:q3+r};
      }
      case 'forecast.holt':{
        numbers(v,2);number(alpha,0,1);number(a.beta,0,1);
        let level=v[0],trend=v[1]-v[0];
        for(const value of v.slice(1)){
          const next=alpha*value+(1-alpha)*(level+trend);
          trend=a.beta*(next-level)+(1-a.beta)*trend;level=next;
        }
        return {forecast:seq(integer(a.horizon),i=>level+trend*(i+1)),level,trend};
      }
      case 'forecast.seasonal_naive':{
        integer(period,1,v.length);return {forecast:seq(integer(a.horizon),i=>v[v.length-period+(i%period)])};
      }
      case 'forecast.errors':{
        aligned(actual,predicted);const e=actual.map((t,i)=>predicted[i]-t);
        return {mae:mean(e.map(Math.abs)),rmse:Math.sqrt(mean(e.map(t=>t*t))),bias:mean(e)};
      }
      case 'forecast.autocorrelation':{
        const m=mean(v),r=v.map(t=>t-m),d=dot(r,r);
        check(d>0,'Use observations that vary.');
        return {autocorrelation:seq(integer(a.lags,1,v.length-1)+1,j=>sum(r.slice(j).map((x,i)=>x*r[i]))/d)};
      }
      case 'forecast.split_mean':{
        const min=integer(a.min_segment,1,Math.floor(v.length/2));
        let best={gain:-1};
        for(let k=min;k<=v.length-min;k++){
          const left=mean(v.slice(0,k)),right=mean(v.slice(k));
          const gain=k*(v.length-k)/v.length*(left-right)**2;
          if(gain>best.gain)best={index:k,before:left,after:right,gain};
        }
        return best;
      }
      case 'numerics.integrate':case 'numerics.interpolate':{
        aligned(x,y,2);check(x.every((t,i)=>!i||t>x[i-1]),'The x coordinates must increase.');
        if(route.endsWith('integrate'))return {integral:sum(x.slice(1).map((t,i)=>(t-x[i])*(y[i+1]+y[i])/2))};
        return {values:numbers(a.points).map(t=>{
          number(t,x[0],x.at(-1));const k=Math.max(1,x.findIndex(p=>p>=t));
          return y[k-1]+(t-x[k-1])/(x[k]-x[k-1])*(y[k]-y[k-1]);
        })};
      }
      case 'numerics.gradient':{
        numbers(v,3);const h=number(a.spacing,Number.MIN_VALUE);
        return {gradient:v.map((t,i)=>(i===0?-3*t+4*v[1]-v[2]:i===v.length-1?3*t-4*v[i-1]+v[i-2]:v[i+1]-v[i-1])/(2*h))};
      }
      case 'numerics.solve':return solve(a.matrix,a.rhs);
      case 'numerics.principal_axis':{
        aligned(x,y,2);
        const xx=covariance(x,x),yy=covariance(y,y),xy=covariance(x,y),d=Math.hypot(xx-yy,2*xy);
        return {center:[mean(x),mean(y)],angle_degrees:Math.atan2(2*xy,xx-yy)*90/Math.PI,variances:[(xx+yy+d)/2,Math.max(0,(xx+yy-d)/2)]};
      }
      default:fail('Unknown calculation.');
    }
  }
  function data(route,a){
    function rows(v){return list(v).map(row=>{check(object(row),'Each row must be an object.');return row})}
    function names(v){
      const cols=list(v,1,256).map(string);check(cols.every(x=>x.trim())&&new Set(cols).size===cols.length,'Column names must be unique and nonempty.');return cols;
    }
    function group(v,k){
      const buckets=new Map();
      for(const row of rows(v)){
        const name=key(row,k),id=canonical(name);
        if(!buckets.has(id))buckets.set(id,{name,rows:[]});buckets.get(id).rows.push(row);
      }
      return buckets;
    }
    switch(route){
      case 'data.json_pointer':{
        let val=a.value;
        if(a.pointer==='')return {value:val};
        check(string(a.pointer).startsWith('/')&&!/~(?![01])/.test(a.pointer),'Use a JSON pointer that begins with /.');
        for(const piece of a.pointer.slice(1).split('/')){
          const k=piece.replace(/~1/g,'/').replace(/~0/g,'~');
          if(Array.isArray(val)){
            check(/^(0|[1-9]\d*)$/.test(k)&&Number(k)<val.length,'That array index does not exist.');val=val[k];
          }else val=key(val,k);
        }
        return {value:val};
      }
      case 'data.json_diff':{
        const changes=[];
        function visit(l,r,path){
          if(l===r)return;
          if((object(l)&&object(r))||(Array.isArray(l)&&Array.isArray(r))){
            for(const k of new Set([...Object.keys(l),...Object.keys(r)])){
              visit(Object.hasOwn(l,k)?l[k]:undefined,Object.hasOwn(r,k)?r[k]:undefined,path+'/'+k.replace(/~/g,'~0').replace(/\//g,'~1'));
            }
          }else changes.push({path,change:l===undefined?'added':r===undefined?'removed':'changed',before:l,after:r});
        }
        visit(a.left,a.right,'');return {changes};
      }
      case 'data.deduplicate':{
        const seen=new Set();
        return {items:list(a.items).filter(x=>{const mark=canonical(x);if(seen.has(mark))return false;seen.add(mark);return true})};
      }
      case 'data.group_count':return {groups:[...group(a.rows,a.key).values()].map(g=>({value:g.name,count:g.rows.length}))};
      case 'data.join':{
        check(['left','inner'].includes(a.kind),'Choose left or inner.');
        const b=group(a.right,a.key),out=[];
        for(const left of rows(a.left)){
          const hits=b.get(canonical(key(left,a.key)))?.rows;
          if(hits)for(const right of hits){
            check(out.length<2000,'The join would produce too many rows.');out.push({left,right});
          }else if(a.kind==='left')out.push({left,right:null});
        }
        return {rows:out};
      }
      case 'data.select':{
        const cols=names(a.keys);return {rows:rows(a.rows).map(row=>Object.fromEntries(cols.map(k=>[k,key(row,k)])))};
      }
      case 'data.filter':return {rows:rows(a.rows).filter(row=>canonical(key(row,a.key))===canonical(a.equals))};
      case 'data.sort':{
        const result=rows(a.rows);
        check(typeof a.descending==='boolean','Select an order.');
        const values=result.map(row=>key(row,a.key));
        check(values.every(x=>typeof x==='number')||values.every(x=>typeof x==='string'),'Sort a column containing only text or only numbers.');
        return {rows:result.sort((x,y)=>(a.descending?-1:1)*(x[a.key]<y[a.key]?-1:x[a.key]>y[a.key]?1:0))};
      }
      case 'data.aggregate':return {groups:[...group(a.rows,a.group).values()].map(g=>{
        const values=g.rows.map(row=>number(key(row,a.value)));
        return {group:g.name,count:values.length,sum:sum(values),mean:mean(values)};
      })};
      case 'data.csv_parse':{
        const input=string(a.text).replace(/^\uFEFF/,'');
        let cell='',quoted=false,fields=[],table=[],closed=false;
        function endCell(){fields.push(cell);cell='';closed=false}
        for(let i=0;i<input.length;i++){
          const ch=input[i];
          if(quoted){
            if(ch==='"'&&input[i+1]==='"'){cell+='"';i++}
            else if(ch==='"'){quoted=false;closed=true}
            else cell+=ch;
          }
          else if(ch===',')endCell();
          else if(ch==='\r'||ch==='\n'){
            if(ch==='\r'&&input[i+1]==='\n')i++;
            endCell();table.push(fields);fields=[];
          }else if(ch==='"'&&cell===''&&!closed)quoted=true;
          else {check(!closed&&ch!=='"','Check the quotation marks in the CSV.');cell+=ch}
        }
        check(!quoted,'Close the final quoted CSV field.');
        if(cell||fields.length||closed){endCell();table.push(fields)}
        const cols=names(table.shift());list(table);
        return {columns:cols,rows:table.map(row=>{
          check(row.length===cols.length,'Each row must have the same number of columns as the header.');
          return Object.fromEntries(cols.map((k,i)=>[k,row[i]]));
        })};
      }
      case 'data.csv_render':{
        const cols=names(a.columns);
        const print=cell=>{const s=cell==null?'':typeof cell==='object'?JSON.stringify(cell):String(cell);return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};
        return {text:[cols,...rows(a.rows).map(row=>cols.map(k=>key(row,k)))].map(row=>row.map(print).join(',')).join('\r\n')};
      }
      case 'data.pivot':{
        const out=[],cols=new Set();
        for(const v of group(a.rows,a.row).values()){
          const dest=new Map([[a.row,v.name]]);
          for(const row of v.rows){
            const name=String(key(row,a.column));
            check(!dest.has(name),'Every combination of row and column needs a unique value.');
            cols.add(name);dest.set(name,key(row,a.value));
          }
          out.push(Object.fromEntries(dest));
        }
        return {columns:[a.row,...cols],rows:out};
      }
      case 'data.unpivot':{
        const cols=names(a.columns),source=rows(a.rows);
        check(cols.length*source.length<=4000,'Use fewer columns or rows.');
        return {rows:source.flatMap(row=>cols.map(col=>({id:key(row,a.id_key),column:col,value:key(row,col)})))};
      }
      default:fail('Unknown data calculation.');
    }
  }
  function strings(route,a){
    const s=a.text!==undefined?string(a.text):'';
    switch(route){
      case 'text.metrics':return {characters:[...s].length,words:s.match(/\S+/gu)?.length||0,lines:s?s.split(/\r\n|\r|\n/).length:0,bytes:new TextEncoder().encode(s).length};
      case 'text.lines':{
        const lines=s.split(/\r\n|\r|\n/),i=integer(a.start,1,32768)-1;
        return {lines:lines.slice(i,i+integer(a.limit)),total:lines.length};
      }
      case 'text.find':{
        const q=string(a.query);check(q.length,'Enter a search term.');
        const offsets=[];let start=0,points=0;
        while(start<s.length){
          const i=s.indexOf(q,start);if(i<0)break;
          points+=[...s.slice(start,i)].length;offsets.push(points);points+=[...q].length;start=i+q.length;
        }
        return {count:offsets.length,offsets};
      }
      case 'text.replace':{
        check(string(a.old).length,'Enter the text to replace.');const sub=string(a.new);
        const max=integer(a.limit,0,1000),parts=s.split(a.old),count=Math.min(parts.length-1,max);
        check(s.length+sub.length*count<1e6,'The replacement would be too long.');
        return {text:[...parts.slice(0,count),parts.slice(count).join(a.old)].join(sub),count};
      }
      case 'text.ngrams':{
        const chars=[...s],k=integer(a.n,1,32),counts=new Map();
        for(let i=0;i<=chars.length-k;i++){const gram=chars.slice(i,i+k).join('');counts.set(gram,1+(counts.get(gram)||0))}
        return {counts:Object.fromEntries(counts)};
      }
      case 'text.edit_distance':case 'text.common_substring':{
        const l=[...string(a.left)],r=[...string(a.right)],edit=route==='text.edit_distance';
        check(l.length*r.length<=2000000,'Shorten the two passages before comparing them.');
        let prev=seq(r.length+1,i=>edit?i:0),length=0,end=0,other=0;
        for(let i=1;i<=l.length;i++){
          const next=[edit?i:0];
          for(let j=1;j<=r.length;j++){
            const eq=l[i-1]===r[j-1];
            next[j]=edit?Math.min(prev[j]+1,next[j-1]+1,prev[j-1]+(eq?0:1)):eq?prev[j-1]+1:0;
            if(!edit&&next[j]>length){length=next[j];end=i;other=j}
          }
          prev=next;
        }
        return edit?{distance:prev.at(-1)}:{substring:l.slice(end-length,end).join(''),length,left_offset:end-length,right_offset:other-length};
      }
      default:fail('Unknown text calculation.');
    }
  }
  function graph(route,a){
    const edges=list(a.edges,0,2000);
    if(route==='graph.toposort'||route==='graph.critical_path'){
      const timed=route==='graph.critical_path';
      const labels=timed?numbers(a.durations).map((v,i)=>{number(v,0);return i}):list(a.nodes,1);
      const ids=new Map(labels.map((k,i)=>[k,i]));
      check(labels.length===ids.size&&labels.every(x=>['number','string'].includes(typeof x)),'Use unique node names.');
      const adj=labels.map(()=>[]),inc=labels.map(()=>0);
      for(const pair of edges){
        const [v,w]=list(pair,2,2);
        check(ids.has(v)&&ids.has(w),'Each edge must connect two listed nodes.');
        adj[ids.get(v)].push(ids.get(w));inc[ids.get(w)]++;
      }
      const q=[],order=[],start=labels.map(()=>0),prev=labels.map(()=>-1);
      inc.forEach((n,i)=>{if(!n)q.push(i)});
      while(q.length){
        const k=q.shift();order.push(labels[k]);
        for(const j of adj[k]){
          if(timed&&start[j]<=start[k]+a.durations[k]){start[j]=start[k]+a.durations[k];prev[j]=k}
          if(!--inc[j])q.push(j);
        }
      }
      check(order.length===labels.length,'These dependencies contain a cycle.');
      if(!timed)return {order};
      const finish=start.map((v,i)=>v+a.durations[i]),total=Math.max(...finish),path=[];
      for(let i=finish.indexOf(total);i>=0;i=prev[i])path.unshift(i);
      return {duration:total,critical_path:path,start,finish};
    }
    if(route==='graph.matching'){
      const n=integer(a.left),m=integer(a.right),adj=seq(n,()=>[]),mate=Array(m).fill(-1);
      for(const pair of edges){
        const [l,r]=list(pair,2,2);
        adj[integer(l,0,n-1)].push(integer(r,0,m-1));
      }
      function assign(l,used){
        for(const r of adj[l]){
          if(used.has(r))continue;used.add(r);
          if(mate[r]===-1||assign(mate[r],used)){mate[r]=l;return true}
        }
        return false;
      }
      for(let i=0;i<n;i++)assign(i,new Set());
      const pairs=mate.flatMap((v,r)=>v===-1?[]:[[v,r]]);
      return {pairs,size:pairs.length};
    }
    const n=integer(a.nodes),id=i=>integer(i,0,n-1);
    const shortest=route==='graph.shortest_path',components=route==='graph.components';
    const adj=seq(n,()=>[]);
    for(const edge of edges){
      const length=components?2:3;
      const [u,v,w]=list(edge,length,length);
      id(u);id(v);
      if(!components)number(w,shortest?0:-1e100);
      adj[u].push([v,w]);
    }
    if(shortest){
      const begin=id(a.start),goal=id(a.end),prev=Array(n).fill(-1),visited=new Set();
      const cost=Array(n).fill(Infinity);cost[begin]=0;
      while(visited.size<n){
        let k=-1;
        for(let i=0;i<n;i++)if(!visited.has(i)&&(k===-1||cost[i]<cost[k]))k=i;
        if(!Number.isFinite(cost[k])||k===goal)break;
        visited.add(k);
        for(const [j,w] of adj[k])if(cost[j]>cost[k]+w){cost[j]=cost[k]+w;prev[j]=k}
      }
      if(!Number.isFinite(cost[goal]))return {path:[],cost:null,reachable:false};
      const path=[];for(let i=goal;i!==-1;i=prev[i])path.unshift(i);
      return {path,cost:cost[goal],reachable:true};
    }
    const root=seq(n,i=>i);
    function find(i){while(root[i]!==i){root[i]=root[root[i]];i=root[i]}return i}
    const chosen=[];
    for(const edge of components?edges:[...edges].sort((x,y)=>x[2]-y[2])){
      const k=find(edge[0]),j=find(edge[1]);
      if(k!==j){root[k]=j;chosen.push(edge)}
    }
    if(components){
      const m=new Map();
      for(let i=0;i<n;i++){const k=find(i);if(!m.has(k))m.set(k,[]);m.get(k).push(i)}
      return {count:m.size,components:[...m.values()]};
    }
    check(route==='graph.spanning_tree','Unknown graph calculation.');
    check(chosen.length===n-1,'A spanning tree needs a connected network.');
    return {cost:sum(chosen.map(e=>e[2])),edges:chosen};
  }
  function geometry(route,a){
    const rad=Math.PI/180,distance=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1]);
    const point=p=>numbers(p,2,2);
    if(route==='geo.great_circle'){
      const coord=p=>{const [lat,lon]=point(p);return [number(lat,-90,90)*rad,number(lon,-180,180)*rad]};
      const [s,x]=coord(a.from),[t,y]=coord(a.to),dl=y-x;
      const h=Math.sin((t-s)/2)**2+Math.cos(s)*Math.cos(t)*Math.sin(dl/2)**2;
      const angle=2*Math.asin(Math.sqrt(clamp(h,0,1)));
      const dir=Math.atan2(Math.sin(dl)*Math.cos(t),Math.cos(s)*Math.sin(t)-Math.sin(s)*Math.cos(t)*Math.cos(dl));
      return {distance_km:6371.0088*angle,initial_bearing_degrees:h<1e-20||1-h<1e-15?null:(dir/rad+360)%360};
    }
    if(route==='geo.map_tile'){
      const n=2**integer(a.zoom,0,30),phi=number(a.lat,-85.05112878,85.05112878)*rad;
      return {x:clamp(Math.floor(n*(1+number(a.lon,-180,180)/180)/2),0,n-1),
        y:clamp(Math.floor(n*(1-Math.asinh(Math.tan(phi))/Math.PI)/2),0,n-1),zoom:a.zoom};
    }
    const points=list(a.points,2).map(point);
    if(route==='geometry.nearest_path'){
      const p=point(a.point);
      let result=null,running=0;
      for(let i=1;i<points.length;i++){
        const [x,y]=points[i-1],dx=points[i][0]-x,dy=points[i][1]-y,length=Math.hypot(dx,dy);
        const t=length?clamp(((p[0]-x)*dx+(p[1]-y)*dy)/(length*length),0,1):0;
        const projection=[x+dx*t,y+dy*t],dist=distance(p,projection);
        if(!result||dist<result.distance)result={projection,distance:dist,segment:i-1,distance_along_path:running+t*length};
        running+=length;
      }
      return result;
    }
    const cross=([x,y],[u,v],[s,t])=>(u-x)*(t-y)-(s-x)*(v-y);
    if(route==='geometry.convex_hull'){
      const sorted=[...new Map(points.map(p=>[String(p),p])).values()].sort((u,v)=>u[0]-v[0]||u[1]-v[1]);
      function half(ps){
        const hull=[];
        for(const p of ps){
          while(hull.length>1&&cross(hull.at(-2),hull.at(-1),p)<=0)hull.pop();
          hull.push(p);
        }
        return hull.slice(0,-1);
      }
      const hull=sorted.length<3?sorted:half(sorted).concat(half([...sorted].reverse()));
      return {hull};
    }
    check(route==='geometry.polygon','Unknown geometry calculation.');
    const p=points.slice();
    if(!distance(p[0],p.at(-1)))p.pop();
    check(p.length>=3&&new Set(p.map(String)).size===p.length,'Use at least three distinct vertices without repeats.');
    let area2=0,perimeter=0,cx=0,cy=0;
    for(let i=0;i<p.length;i++){
      const v=p[i],w=p[(i+1)%p.length];
      for(let j=i+2;j<p.length;j++){
        if(i===0&&j===p.length-1)continue;
        const u=p[j],t=p[(j+1)%p.length];
        const overlap=[0,1].every(k=>Math.max(v[k],w[k])>=Math.min(u[k],t[k])&&Math.max(u[k],t[k])>=Math.min(v[k],w[k]));
        check(!overlap||cross(v,w,u)*cross(v,w,t)>0||cross(u,t,v)*cross(u,t,w)>0,'The polygon crosses itself.');
      }
      const delta=v[0]*w[1]-v[1]*w[0];area2+=delta;
      cx+=(v[0]+w[0])*delta;cy+=(v[1]+w[1])*delta;perimeter+=distance(v,w);
    }
    check(area2!==0,'These points enclose no area.');
    return {area:Math.abs(area2)/2,perimeter,centroid:[cx/(3*area2),cy/(3*area2)]};
  }
  function signal(route,a){
    if(route==='signal.spectrum'){
      const v=numbers(a.values,2,128),n=v.length,rate=number(a.sample_hz,Number.MIN_VALUE);
      const frequency_hz=seq(Math.floor(n/2)+1,i=>i*rate/n);
      const amplitude=frequency_hz.map((_,k)=>{
        let x=0,y=0;
        v.forEach((s,i)=>{const t=k*i*2*Math.PI/n;x+=s*Math.cos(t);y-=s*Math.sin(t)});
        return Math.hypot(x,y)/n*(k===0||k===n/2?1:2);
      });
      return {frequency_hz,amplitude};
    }
    if(route==='signal.convolve'){
      const v=numbers(a.values),kernel=numbers(a.kernel);
      const output=Array(v.length+kernel.length-1).fill(0);
      v.forEach((s,i)=>kernel.forEach((k,j)=>output[i+j]+=s*k));
      return {output};
    }
    if(route==='signal.peaks'){
      const v=numbers(a.values,3),t=number(a.threshold),peaks=[];
      for(let i=1;i<v.length-1;i++){
        let j=i;
        while(j+1<v.length&&v[j+1]===v[i])j++;
        if(v[i]>=t&&v[i]>v[i-1]&&v[j]>v[j+1])peaks.push(Math.floor((i+j)/2));
        i=j;
      }
      return {indices:peaks,heights:peaks.map(i=>v[i])};
    }
    if(route==='physics.rc_step'){
      const tau=number(a.ohm,Number.MIN_VALUE)*number(a.farad,Number.MIN_VALUE);
      const V0=number(a.initial_v),U=number(a.supply_v);
      return {time_constant_s:tau,voltage_v:numbers(a.seconds).map(t=>U+(V0-U)*Math.exp(-number(t,0)/tau))};
    }
    check(route==='physics.wall_heat','Unknown physics calculation.');
    let R=0;
    for(const l of list(a.layers,1)){const [d,k]=numbers(l,2,2);R+=number(d,0)/number(k,Number.MIN_VALUE)}
    check(R>0,'The thermal resistance must be positive.');
    const flow=(number(a.inside_c)-number(a.outside_c))/R;
    return {resistance_m2_k_per_w:R,flux_w_per_m2:flow,heat_flow_w:flow*number(a.area_m2,Number.MIN_VALUE)};
  }
  function optimize(route,a){
    if(route==='interval.union'){
      const intervals=list(a.intervals).map(x=>numbers(x,2,2)).sort((x,y)=>x[0]-y[0]);
      const result=[];
      for(const [l,r] of intervals){
        check(l<=r,'The start of an interval must come first.');
        const tail=result.at(-1);
        if(!tail||l>tail[1])result.push([l,r]);else tail[1]=Math.max(r,tail[1]);
      }
      return {intervals:result,coverage:sum(result.map(([l,r])=>r-l))};
    }
    if(route==='optimize.knapsack'){
      aligned(a.weights,a.values);
      const c=integer(a.capacity,0,20000),n=a.weights.length;
      check(c*n<=3000000,'Use fewer items or a smaller capacity.');
      const score=new Float64Array(c+1),keep=seq(n,()=>new Uint8Array(c+1));
      a.weights.forEach((w,i)=>{
        integer(w,1,1e9);
        for(let j=c;j>=w;j--){
          const value=score[j-w]+a.values[i];
          if(value>score[j]){score[j]=value;keep[i][j]=1}
        }
      });
      let rem=c;const indices=[];
      for(let i=n-1;i>=0;i--)if(keep[i][rem]){indices.unshift(i);rem-=a.weights[i]}
      return {value:score[c],weight:c-rem,indices};
    }
    check(route==='optimize.schedule','Unknown optimization calculation.');
    const jobs=list(a.jobs).map((row,i)=>{
      const [start,end,value]=numbers(row,3,3);
      check(start<end,'Every job must have a positive duration.');return {start,end,value,i};
    }).sort((a,b)=>a.end-b.end||a.start-b.start);
    const best=[{value:0,indices:[]}];
    jobs.forEach(({start,value,i},k)=>{
      let j=k;while(j>0&&jobs[j-1].end>start)j--;
      const score=best[j].value+value;
      best.push(score>best[k].value?{value:score,indices:[...best[j].indices,i]}:best[k]);
    });
    return best.at(-1);
  }
  async function run(route,a){
    const record=view.items.find(item=>item.isLocal&&item.raw===route);
    check(record,'This calculation is unavailable.');
    check(object(a),'Enter an object with named inputs.');
    const expected=Object.keys(record.row[4]);
    check(expected.every(k=>Object.hasOwn(a,k))&&Object.keys(a).every(k=>expected.includes(k)),'Use the fields from the example.');
    check(new TextEncoder().encode(JSON.stringify(a)).length<=32768,'Use less than 32 KB of input.');
    let output;
    if(route==='math.sha256'){
      check(!!globalThis.crypto?.subtle,'SHA-256 requires a secure browser context.');
      const bytes=new TextEncoder().encode(string(a.text));
      const digest=await crypto.subtle.digest('SHA-256',bytes);
      output={sha256:Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('')};
    }else if(route==='pocket.overview')output={counts:view.catalog.counts};
    else if(route==='pocket.search'||route==='pocket.get'){
      const q=norm(string(a.query)),k=string(a.kind),exact=route==='pocket.get';
      check(q,'Enter a search term.');
      const limit=exact?1:integer(a.limit,1,100);
      const list=view.items.filter(item=>!item.isLocal&&!item.isPublic&&(k==='any'||item.kind===k));
      const results=exact?list.filter(item=>norm(item.raw)===q):filterItems(list,q,'','');
      output=results.slice(0,limit).map(item=>({id:item.id,name:item.raw,description:item.description,...routeInfo(item)}));
    }else{
      const registry={math:numeric,forecast:numeric,numerics:numeric,stats:numeric,data,text:strings,graph,geo:geometry,geometry,signal,physics:signal,optimize,interval:optimize};
      output=registry[route.split('.')[0]](route,a);
    }
    const stringified=JSON.stringify(output,(k,v)=>{
      if(typeof v==='number'&&!Number.isFinite(v))fail('The result exceeds the numerical range.');
      return v;
    });
    check(stringified.length<=2000000,'Use a smaller input to reduce the result size.');
    return output;
  }
  return {run};
})();
