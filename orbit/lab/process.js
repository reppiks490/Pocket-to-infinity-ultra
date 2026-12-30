/* First-party process discovery from case-level event records. Times in whole seconds.
 * A trace is ordered by start, then original data row. Ties never imply causality.
 */
"use strict";
(() => {
  const {define,need,by,group,sum,mean,quantile,label,integer,schema:s}=PocketLab;
  const name=s.text(64), time=s.int(-10000000000,10000000000);
  const event=s.object({case:name,task:name,start:time,end:time,resource:s.nullable(name),row:s.int(0,999999)});
  const events=s.array(event,1,1000);
  events.description="Each row has case, task, start, end, resource (or null), and a unique zero-based source row number. Times are integer seconds on one clock.";
  const mapping=s.object({case:name,task:name,start:name,end:name,resource:s.nullable(name)});
  const sheet=s.object({headers:s.array(name,4,40),rows:s.array(s.array({},4,40),1,1000)});
  const demo={table:{headers:["ticket","step","start","end","team"],rows:[
    ["A","Open",0,1,"Front"],["B","Open",1,2,"Front"],["C","Open",4,5,"Front"],
    ["A","Review",2,6,"Desk"],["A","Review",7,9,"Desk"],["C","Review",7,10,"Desk"],
    ["B","Close",10,11,"Front"],["A","Close",12,13,"Front"],["C","Close",10,11,"Front"]
  ]},columns:{case:"ticket",task:"step",start:"start",end:"end",resource:"team"},clock:"seconds"};

  function timestamp(value,clock) {
    if (clock==="seconds") {
      need(typeof value==="number" || (typeof value==="string" && /^-?(?:0|[1-9]\d{0,10})$/.test(value)),
        "Use integer seconds or choose a timestamp with an explicit offset.");
      const t=Number(value);
      need(integer(t,time.minimum,time.maximum),"Time is outside the supported range.");
      return t;
    }
    const m=typeof value==="string" && /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(Z|[+-](\d\d):(\d\d))$/.exec(value);
    need(m && +m[1]>=1654 && +m[1]<=2285 && m[7]!=="-00:00" &&
      (m[7]==="Z" || (+m[8]<=14 && +m[9]<60 && (+m[8]<14 || +m[9]===0))),
      "Expected YYYY-MM-DDThh:mm:ss with Z or an explicit UTC offset.");
    const wall=Date.UTC(...[+m[1],m[2]-1,+m[3],+m[4],+m[5],+m[6]]);
    need(new Date(wall).toISOString().slice(0,19)===value.slice(0,19),"Invalid calendar date or time.");
    const t=Date.parse(value)/1000;
    need(integer(t,time.minimum,time.maximum),"Timestamp outside supported range.");
    return t;
  }
  function traces(input) {
    const tasks=new Set(),resources=new Set(),rows=new Set();
    for (const e of input) {
      need(label(e.case) && label(e.task) && (e.resource===null || label(e.resource)),
        "Use nonblank case, activity and resource labels without surrounding spaces.");
      need(!rows.has(e.row),"Source row numbers must be unique.");
      rows.add(e.row);
      need(e.end>=e.start,"An event finishes before its start.");
      tasks.add(e.task);
      if(e.resource!==null) resources.add(e.resource);
    }
    const cases=group(input,e=>e.case);
    need(tasks.size<=64 && resources.size<=128 && cases.size<=256,"Limit of 64 activities, 128 resources and 256 cases.");
    return [...cases].sort(([a],[b])=>by(a,b)).map(([id,items])=>{
      need(items.length<=128, "Use at most 128 events per case.");
      items.sort((a,b)=>a.start-b.start || a.row-b.row);
      const start=items[0].start,end=Math.max(...items.map(e=>e.end));
      return {id,items,start,end,path:items.map(e=>e.task)};
    });
  }
  function build({table:{headers,rows},columns,clock}) {
    need(headers.every(x=>label(x)) && new Set(headers).size===headers.length,"Use distinct headers.");
    const fields=Object.entries(columns).filter(([,v])=>v!==null);
    need(fields.every(([,v])=>headers.includes(v)),"A mapped field is missing.");
    need(new Set(fields.map(([,v])=>v)).size===fields.length,"Choose a different column for each role.");
    const index=Object.fromEntries(fields.map(([field,key])=>[field,headers.indexOf(key)]));
    const records=rows.map((row,i)=>{
      need(row.length===headers.length,"A row does not match its headers.");
      const raw=row[index.case];
      need(typeof raw==="string" || Number.isSafeInteger(raw),"Case ID must be text or a safe integer.");
      return {case:String(raw),task:row[index.task],start:timestamp(row[index.start],clock),
        end:timestamp(row[index.end],clock),resource:columns.resource===null?null:row[index.resource],row:i};
    });
    need(new Set(rows.map(row=>typeof row[index.case])).size===1,"Use consistently typed case IDs.");
    const cases=traces(records),ties=[],repeats=[];
    for (const {items} of cases) {
      for (const rows of group(items,e=>e.start).values()) if(rows.length>1) ties.push(rows.map(e=>e.row));
      for (const rows of group(items,e=>JSON.stringify([e.task,e.start,e.end,e.resource])).values())
        if(rows.length>1) repeats.push(rows.map(e=>e.row));
    }
    return {events:cases.flatMap(c=>c.items),case_count:cases.length,event_count:records.length,
      tied_start_rows:ties,identical_event_rows:repeats,order:"start_then_source_row"};
  }
  define("process.build_log","Map a typed table to case traces ordered by start time. Convert offset timestamps and report ties and repeated events without dropping evidence.",
    {table:sheet,columns:mapping,clock:s.choose("seconds","iso8601")},
    {events:"array",case_count:"integer",event_count:"integer",tied_start_rows:"array",identical_event_rows:"array",order:"string"},demo,build);
  const sample=build(demo).events;
  function study(id,description,outputs,run,fields={},options={}) {
    define("process."+id,description,{events,...fields},outputs,{events:sample,...options},
      args=>run(traces(args.events),args));
  }
  function summary(values) {
    return {count:values.length,total:sum(values),median:quantile(values,.5),p90:quantile(values,.9),max:Math.max(...values)};
  }
  function variants(cases) {
    return [...group(cases,c=>JSON.stringify(c.path)).values()].map(group=>({
      path:group[0].path,cases:group.map(c=>c.id),count:group.length,share:group.length/cases.length,
      seconds:summary(group.map(c=>c.end-c.start))
    })).sort((a,b)=>b.count-a.count || by(JSON.stringify(a.path),JSON.stringify(b.path)));
  }
  study("variants","Discover distinct workflow paths, case membership and elapsed percentiles for each exact sequence of activities.",
    {variants:"array",case_count:"integer",variant_count:"integer",entropy_bits:"number"},cases=>{
      const rows=variants(cases);
      return {variants:rows,case_count:cases.length,variant_count:rows.length,
        entropy_bits:sum(rows.map(x=>-x.share*Math.log2(x.share)))};
    });
  study("transitions","Build a directly follows graph of adjacent activity starts with per-case support, boundary frequencies and overlapping handoffs.",
    {edges:"array",starts:"array",ends:"array",edge_count:"integer",observations:"integer"},cases=>{
      const links=cases.flatMap(c=>c.items.slice(1).map((to,i)=>({from:c.items[i],to})));
      const edges=[...group(links,x=>JSON.stringify([x.from.task,x.to.task])).values()].map(xs=>({
        from:xs[0].from.task,to:xs[0].to.task,count:xs.length,cases:new Set(xs.map(x=>x.to.case)).size,
        overlaps:xs.filter(x=>x.to.start<x.from.end).length,
        median_signed_gap:quantile(xs.map(x=>x.to.start-x.from.end),.5)
      })).sort((a,b)=>b.count-a.count || by(a.from,b.from) || by(a.to,b.to));
      const ends=i=>[...group(cases,c=>c.path.at(i))].map(([task,x])=>({task,count:x.length}));
      return {edges,starts:ends(0),ends:ends(-1),edge_count:edges.length,observations:links.length};
    });
  // Charge a gap to the event holding the most recent completion frontier.
  // A nested activity ending earlier than that frontier never starts a second idle interval.
  function duration(c) {
    let covered=c.start,service=0,active=0,last=null;
    const gaps=[];
    for(const e of c.items) {
      if(e.start>covered) gaps.push({case:c.id,from:last.task,to:e.task,from_row:last.row,to_row:e.row,seconds:e.start-covered});
      service+=e.end-e.start;
      active+=Math.max(0,e.end-Math.max(e.start,covered));
      if(!last || e.end>covered) {covered=e.end;last=e;}
    }
    const elapsed=c.end-c.start,wait=elapsed-active;
    need(wait===sum(gaps.map(g=>g.seconds)),"Elapsed time did not reconcile.");
    return {case:c.id,elapsed,active,wait,overlap:service-active,efficiency:elapsed?active/elapsed:null,gaps};
  }
  study("case_time","Partition cycle time into active service, idle gaps and concurrent work by merging overlapping intervals. Produce a reusable table of cases.",
    {cases:"array",elapsed:"object",active_seconds:"integer",wait_seconds:"integer",table:"object"},cases=>{
      const stats=cases.map(c=>{const {gaps,...v}=duration(c);return v;});
      const headers=["case","elapsed","active","wait","overlap","efficiency"];
      return {cases:stats,elapsed:summary(stats.map(x=>x.elapsed)),active_seconds:sum(stats.map(x=>x.active)),
        wait_seconds:sum(stats.map(x=>x.wait)),table:{headers,rows:stats.map(x=>headers.map(k=>x[k]))}};
    });
  study("wait_hotspots","Attribute idle seconds to the last completed task and next start. Rank bottlenecks and show source row pairs for every gap.",
    {hotspots:"array",gaps:"array",wait_seconds:"integer"},cases=>{
      const gaps=cases.flatMap(c=>duration(c).gaps),wait_seconds=sum(gaps.map(g=>g.seconds));
      const hotspots=[...group(gaps,g=>JSON.stringify([g.from,g.to])).values()].map(xs=>({
        from:xs[0].from,to:xs[0].to,cases:new Set(xs.map(x=>x.case)).size,
        ...summary(xs.map(x=>x.seconds)),share:sum(xs.map(x=>x.seconds))/wait_seconds
      })).sort((a,b)=>b.total-a.total || by(a.from,b.from) || by(a.to,b.to));
      return {hotspots,gaps,wait_seconds};
    });
  function occupancy(intervals) {
    const changes=new Map();
    for(const {start,end} of intervals) {
      changes.set(start,(changes.get(start)??0)+1);
      changes.set(end,(changes.get(end)??0)-1);
    }
    let running=0,t=null,peak=0,area=0,covered=0,conflict=0;
    const spans=[];
    for (const [at,delta] of [...changes].sort(([a],[b])=>a-b)) {
      if(t!==null && at>t) {
        if(spans.length && spans.at(-1).count===running) spans.at(-1).end=at;
        else spans.push({start:t,end:at,count:running});
        area+=running*(at-t);
        if(running>0) covered+=at-t;
        if(running>1) conflict+=at-t;
        peak=Math.max(peak,running);
      }
      running+=delta;
      t=at;
    }
    need(running===0 && area===sum(intervals.map(x=>x.end-x.start)), "Concurrency did not reconcile.");
    const window=spans.length?t-spans[0].start:0;
    return {spans,peak,area,covered,conflict,window,average:window?area/window:null};
  }
  study("work_in_progress","Reconstruct the time-weighted queue of open cases and peak concurrency from first start through last finish. Endpoints are half-open.",
    {timeline:"array",peak:"integer",case_seconds:"integer",average:["number","null"],window_seconds:"integer"},cases=>{
      const x=occupancy(cases);
      return {timeline:x.spans,peak:x.peak,case_seconds:x.area,average:x.average,window_seconds:x.window};
    });
  study("resource_load","Measure resource utilization and overlapping bookings within the observation window. Return all conflict intervals without assuming staffing capacity.",
    {resources:"array",unassigned:"array",window_seconds:"integer"},(cases,{events})=>{
      const window=Math.max(...cases.map(c=>c.end))-Math.min(...cases.map(c=>c.start));
      const mapped=group(events,e=>e.resource);
      const unassigned=(mapped.get(null)??[]).map(e=>e.row);
      mapped.delete(null);
      const resources=[...mapped].map(([id,xs])=>{
        const v=occupancy(xs);
        return {resource:id,events:xs.length,busy:v.covered,load:v.area,
          fraction_busy:window?v.covered/window:null,peak:v.peak,overlap_seconds:v.conflict,
          simultaneous:v.spans.filter(x=>x.count>1)};
      }).sort((a,b)=>b.overlap_seconds-a.overlap_seconds || by(a.resource,b.resource));
      return {resources,unassigned,window_seconds:window};
    });
  study("rework","Find repeat visits and immediate retries, distinguish longer loops and measure service devoted to repeat steps. Repetition can be intentional.",
    {repeats:"array",affected_cases:"integer",repeat_seconds:"integer",loops:"array"},cases=>{
      const repeats=[];
      for(const {items,id} of cases) {
        const seen=new Map();
        for(const [i,x] of items.entries()) {
          const j=seen.get(x.task);
          if(j!==undefined) repeats.push({case:id,task:x.task,previous_row:items[j].row,row:x.row,
            intermediate:i-j-1,seconds:x.end-x.start,loop:items.slice(j,i+1).map(e=>e.task)});
          seen.set(x.task,i);
        }
      }
      const loops=[...group(repeats,r=>JSON.stringify(r.loop)).values()].map(rs=>({
        path:rs[0].loop,visits:rs.length,cases:new Set(rs.map(r=>r.case)).size,seconds:sum(rs.map(r=>r.seconds))
      })).sort((a,b)=>b.seconds-a.seconds || b.visits-a.visits);
      return {repeats,affected_cases:new Set(repeats.map(r=>r.case)).size,
        repeat_seconds:sum(repeats.map(r=>r.seconds)),loops};
    });
  study("funnel","Measure ordered milestone conversion and drop-off by case. Extra steps are allowed and each milestone consumes a distinct event.",
    {stages:"array",completed:"integer",missing:"array",conversion:"number"},(cases,{milestones})=>{
      need(milestones.every(m=>label(m)));
      const hits=milestones.map(()=>[]),missing=[];
      for (const c of cases) {
        let next=0;
        for (const e of c.items) {
          if(e.task===milestones[next]) hits[next++].push({case:c.id,row:e.row,offset:e.start-c.start});
        }
        if(next<milestones.length) missing.push({case:c.id,next_index:next,task:milestones[next]});
      }
      const stages=hits.map((list,i)=>{
        const previous=i?hits[i-1].length:cases.length;
        return {task:milestones[i],reached:list.length,drop:previous-list.length,
          retention:previous?list.length/previous:null,median_seconds_to_start:list.length?quantile(list.map(r=>r.offset),.5):null,
          witnesses:list};
      });
      const completed=hits.at(-1).length;
      return {stages,completed,missing,conversion:completed/cases.length};
    },{milestones:s.array(name,1,32)},{milestones:["Open","Review","Close"]});

  study("response_audit","Match each completed trigger to a later response start in the same case, one to one in FIFO order. Distinguish late, absent and pending by a supplied cutoff.",
    {pairs:"array",on_time:"integer",late:"integer",missing:"integer",pending:"integer",unused_responses:"array"},
    (cases,{trigger,response,deadline,cutoff})=>{
      need(label(trigger) && label(response) && trigger!==response,"Choose two distinct activities.");
      const pairs=[],unused_responses=[],counts={on_time:0,late:0,missing:0,pending:0};
      for(const c of cases) {
        const byEnd=c.items.filter(x=>x.task===trigger && x.end<=cutoff).sort((a,b)=>a.end-b.end || a.row-b.row);
        const responses=c.items.filter(x=>x.task===response && x.start<=cutoff);
        let j=0;
        for(const t of byEnd) {
          while(j<responses.length && responses[j].start<t.end) unused_responses.push(responses[j++].row);
          const y=responses[j++],due=t.end+deadline;
          const status=y ? (y.start<=due?"on_time":"late") : (due<=cutoff?"missing":"pending");
          counts[status]++;
          pairs.push({case:c.id,trigger_row:t.row,response_row:y?.row??null,
            due,delay:y?y.start-t.end:null,status});
        }
        unused_responses.push(...responses.slice(j).map(x=>x.row));
      }
      return {pairs,...counts,unused_responses};
    },{trigger:name,response:name,deadline:s.int(0,1000000000),cutoff:time},
    {trigger:"Open",response:"Review",deadline:1,cutoff:13});

  study("handover","Identify resource changes between consecutive tasks. Show directed exchanges, within-team continuations and unassigned steps.",
    {pairs:"array",unchanged:"integer",unassigned:"integer",changes:"integer"},cases=>{
      let unchanged=0,unassigned=0;
      const links=[];
      for (const {items,id} of cases) for(let i=1;i<items.length;i++) {
        const a=items[i-1],b=items[i];
        if(a.resource===null || b.resource===null) unassigned++;
        else if(a.resource===b.resource) unchanged++;
        else links.push({from:a.resource,to:b.resource,gap:b.start-a.end,case:id});
      }
      const pairs=[...group(links,x=>JSON.stringify([x.from,x.to])).values()].map(xs=>({
        from:xs[0].from,to:xs[0].to,count:xs.length,cases:new Set(xs.map(x=>x.case)).size,
        median_signed_gap:quantile(xs.map(x=>x.gap),.5)
      })).sort((a,b)=>b.count-a.count);
      return {pairs,unchanged,unassigned,changes:links.length};
    });

  study("parallel_tasks","Detect activities that really overlap in wall time within a case. Compute pairwise intersection seconds and retain source witnesses.",
    {pairs:"array",overlapping_cases:"integer",intersections:"integer"},cases=>{
      const pairs=new Map(),ids=new Set();
      let intersections=0;
      for(const {id,items} of cases) {
        for(let i=0;i<items.length;i++) {
          const a=items[i];
          for(let j=i+1;j<items.length && items[j].start<a.end;j++) {
            const b=items[j],overlap=Math.min(a.end,b.end)-b.start;
            if(!overlap) continue;
            const tasks=[a.task,b.task].sort(by),key=JSON.stringify(tasks);
            if(!pairs.has(key)) pairs.set(key,{tasks,seconds:0,count:0,witness:[a.row,b.row]});
            const p=pairs.get(key);
            p.seconds+=overlap;
            p.count++;
            ids.add(id);
            intersections++;
          }
        }
      }
      return {pairs:[...pairs.values()].sort((a,b)=>b.seconds-a.seconds),overlapping_cases:ids.size,intersections};
    });

  study("next_activity","Estimate observed next steps or end of case for a trace prefix. Use the longest suffix with enough support, one last matching occurrence per case.",
    {matched_suffix:"array",support:"integer",predictions:"array",status:"string"},(cases,{prefix,min_cases})=>{
      need(prefix.every(x=>label(x)));
      for(let size=prefix.length;size>=1;size--) {
        const suffix=prefix.slice(-size),votes=[];
        for(const c of cases) {
          for(let end=c.path.length;end>=size;end--) {
            if(suffix.every((x,i)=>x===c.path[end-size+i])) {
              votes.push({case:c.id,next:c.path[end]??null,row:c.items[end-1].row});
              break;
            }
          }
        }
        if(votes.length>=min_cases) {
          const predictions=[...group(votes,x=>x.next)].map(([next,rows])=>({
            next,count:rows.length,share:rows.length/votes.length,evidence_rows:rows.map(v=>v.row)
          })).sort((a,b)=>b.count-a.count || by(JSON.stringify(a.next),JSON.stringify(b.next)));
          return {matched_suffix:suffix,support:votes.length,predictions,status:"OBSERVED"};
        }
      }
      return {matched_suffix:[],support:0,predictions:[],status:"INSUFFICIENT_SUPPORT"};
    },{prefix:s.array(name,1,16),min_cases:s.int(1,256)},{prefix:["Open","Review"],min_cases:2});
  const modelSchema=s.object({
    initial:name,accepting:s.array(name,1,512),
    transitions:s.array(s.array(name,3,3),0,1000)
  });
  modelSchema.description="Finite state model. Each transition is [source state, activity label, target state]. Duplicate choices for the same state and label are refused.";
  const model={initial:"new",accepting:["closed"],transitions:[
    ["new","Open","pending"],["pending","Review","approved"],["approved","Close","closed"]
  ]};
  function machine(m) {
    const states=new Map(),arcs=[];
    function state(key) {
      need(label(key),"Invalid state.");
      if(!states.has(key)) {
        states.set(key,states.size);
        arcs.push(new Map());
      }
      return states.get(key);
    }
    const initial=state(m.initial),ends=new Set(m.accepting.map(state));
    need(ends.size===m.accepting.length,"Repeated accepting state.");
    for(const [from,task,to] of m.transitions) {
      const u=state(from),v=state(to);
      need(label(task) && !arcs[u].has(task),"Ambiguous transition. Use one target per state and activity.");
      arcs[u].set(task,v);
    }
    need(states.size<=512,"Model exceeds 512 states.");
    const reachable=new Set([initial]);
    for(const u of reachable) for(const v of arcs[u].values()) reachable.add(v);
    need([...ends].some(x=>reachable.has(x)), "The model cannot reach an accepting state.");
    return {arcs,ends,initial,count:states.size,labels:[...states.keys()]};
  }
  // Build an acyclic deterministic acceptor by combining equivalent trie suffixes.
  // Signature includes final status, so a prefix can itself be a complete case.
  study("discover_model","Infer a minimal acyclic deterministic model accepting exactly the observed paths. Use a separate log for conformance checks.",
    {model:"object",states:"integer",trie_states:"integer",language_size:"integer"},cases=>{
      const node=()=>({children:new Map(),final:false});
      const root=node();
      let trie_states=1,language_size=0;
      for(const c of cases) {
        let cur=root;
        for (const t of c.path) {
          if(!cur.children.has(t)) {cur.children.set(t,node());trie_states++;}
          cur=cur.children.get(t);
        }
        if(!cur.final) language_size++;
        cur.final=true;
      }
      const index=new Map(),accepting=[],transitions=[];
      function intern(n) {
        const edges=[...n.children].sort(([a],[b])=>by(a,b)).map(([task,child])=>[task,intern(child)]);
        const key=JSON.stringify([n.final,edges]);
        if(!index.has(key)) {
          const id="q"+index.size;
          index.set(key,id);
          if(n.final) accepting.push(id);
          for(const [t,v] of edges) transitions.push([id,t,v]);
        }
        return index.get(key);
      }
      const initial=intern(root);
      const model={initial,accepting,transitions};
      const {count}=machine(model);
      return {model,states:count,trie_states,language_size};
    });
  function replay(m,path) {
    let state=m.initial;
    for(const [i,t] of path.entries()) {
      if(!m.arcs[state].has(t)) return {index:i,state,valid:false};
      state=m.arcs[state].get(t);
    }
    return {index:path.length,state,valid:m.ends.has(state)};
  }
  study("first_deviation","Locate the first unexpected step or premature finish in each case. Return the permitted next steps at each failure.",
    {accepted:"array",violations:"array",conforming:"integer",total:"integer"},(cases,{model})=>{
      const m=machine(model),accepted=[],violations=[];
      for(const c of cases) {
        const r=replay(m,c.path);
        if(r.valid) accepted.push(c.id);
        else violations.push({case:c.id,index:r.index,source_row:c.items[r.index]?.row??null,
          observed:c.path[r.index]??null,state:m.labels[r.state],can_end:m.ends.has(r.state),
          permitted:[...m.arcs[r.state].keys()].sort(by)});
      }
      return {accepted,violations,conforming:accepted.length,total:cases.length};
    },{model:modelSchema},{model});
  // A vertex of the product graph is (number of consumed events, model state).
  // Non-negative insertion and deletion costs allow exact Dijkstra even for loops.
  // Use a min-heap ordered by distance and then vertex for reproducible witnesses.
  class Heap {
    a=[];
    earlier(a,b) {return a[0]<b[0] || (a[0]===b[0] && a[1]<b[1]);}
    push(item) {
      const a=this.a;
      let i=a.length;
      a.push(item);
      while(i>0) {
        const j=(i-1)>>1;
        if(!this.earlier(item,a[j])) break;
        a[i]=a[j];i=j;
      }
      a[i]=item;
    }
    pop() {
      const a=this.a,top=a[0],last=a.pop();
      if(a.length) {
        let i=0;
        while(i*2+1<a.length) {
          let j=2*i+1;
          if(j+1<a.length && this.earlier(a[j+1],a[j])) j++;
          if(!this.earlier(a[j],last)) break;
          a[i]=a[j];i=j;
        }
        a[i]=last;
      }
      return top;
    }
  }
  function align(m,c,insert,remove) {
    const width=m.count, n=(c.path.length+1)*width;
    const distance=new Float64Array(n).fill(Infinity),previous=new Int32Array(n).fill(-1);
    const action=new Array(n),heap=new Heap();
    distance[m.initial]=0;
    heap.push([0,m.initial]);
    while(heap.a.length) {
      const [cost,id]=heap.pop();
      if(distance[id]!==cost) continue;
      const i=Math.floor(id/width),u=id%width;
      if(i===c.path.length && m.ends.has(u)) {
        const steps=[];
        for(let k=id;previous[k]!==-1;k=previous[k]) steps.push(action[k]);
        steps.reverse();
        const corrected=steps.filter(x=>x.move!=="remove").map(x=>x.task);
        const consumed=steps.filter(x=>x.move!=="insert").map(x=>x.row);
        need(replay(m,corrected).valid && consumed.length===c.items.length &&
          consumed.every((r,j)=>r===c.items[j].row) && sum(steps.map(x=>x.cost))===cost,
          "Alignment check failed.");
        return {case:c.id,cost,steps,corrected};
      }
      function relax(j,v,move,task,weight) {
        const z=j*width+v;
        if(cost+weight>=distance[z]) return;
        distance[z]=cost+weight;
        previous[z]=id;
        action[z]={move,task,cost:weight,row:i===j?null:c.items[i].row,index:i};
        heap.push([distance[z],z]);
      }
      const next=m.arcs[u];
      if(i<c.path.length) {
        if(next.has(c.path[i])) relax(i+1,next.get(c.path[i]),"match",c.path[i],0);
        relax(i+1,u,"remove",c.path[i],remove);
      }
      for(const [task,v] of next) relax(i,v,"insert",task,insert);
    }
    throw new PocketLab.Invalid("No accepting path.");
  }
  study("align","Find a minimum-cost sequence of missing and extra activities for each case against an explicit process model, including branches and cycles. Produce a replayable witness.",
    {alignments:"array",total_cost:"integer",conforming:"integer",inserts:"integer",removals:"integer"},
    (cases,{model,insert_cost,remove_cost})=>{
      const m=machine(model),alignments=[];
      let inserts=0,removals=0,steps=0;
      for(const c of cases) {
        const x=align(m,c,insert_cost,remove_cost);
        steps+=x.steps.length;
        need(steps<=10000,"More than 10,000 alignment moves. Split the log by case.");
        for(const a of x.steps) {
          if(a.move==="insert") inserts++;
          if(a.move==="remove") removals++;
        }
        alignments.push(x);
      }
      const total_cost=sum(alignments.map(x=>x.cost));
      need(total_cost===inserts*insert_cost+removals*remove_cost);
      return {alignments,total_cost,conforming:alignments.filter(x=>x.cost===0).length,inserts,removals};
    },{model:modelSchema,insert_cost:s.int(1,10000),remove_cost:s.int(1,10000)},
    {model,insert_cost:1,remove_cost:1});

  study("variant_shift","Compare case paths across two periods. Decompose Jensen-Shannon divergence into individual path contributions and quantify new or vanished variants.",
    {divergence_bits:"number",variations:"array",new_cases:"integer",lost_cases:"integer",before:"integer",after:"integer"},
    (cases,{split})=>{
      const before=cases.filter(c=>c.start<split).length,after=cases.length-before;
      need(before>0 && after>0,"Choose a split with case starts on both sides.");
      let new_cases=0,lost_cases=0;
      const variations=[...group(cases,c=>JSON.stringify(c.path)).values()].map(xs=>{
        const a=xs.filter(c=>c.start<split).length,b=xs.length-a;
        if(!a) new_cases+=b;
        if(!b) lost_cases+=a;
        const p=a/before,q=b/after,m=(p+q)/2;
        const bits=(p?p*Math.log2(p/m):0)/2+(q?q*Math.log2(q/m):0)/2;
        return {path:xs[0].path,before:a,after:b,share_change:q-p,bits};
      }).sort((a,b)=>b.bits-a.bits);
      return {divergence_bits:sum(variations.map(v=>v.bits)),variations,new_cases,lost_cases,before,after};
    },{split:time},{split:4});

  study("elapsed_target","Separate finished cases missing a cycle-time target from observed open cases. Bound the final breach rate with unresolved cases and report as-of ages.",
    {completed:"integer",breached:"integer",unresolved:"integer",risk_lower:"number",risk_upper:"number",cases:"array"},
    (cases,{finish,deadline,as_of})=>{
      need(label(finish));
      let completed=0,breached=0,unresolved=0;
      const rows=cases.filter(c=>c.start<=as_of).map(c=>{
        const ends=c.items.filter(e=>e.task===finish && e.end<=as_of).map(e=>e.end);
        const end=ends.length?Math.min(...ends):null;
        const age=(end??as_of)-c.start;
        const status=age>deadline?"breached":end===null?"unresolved":"within";
        if(end!==null) completed++;
        if(status==="breached") breached++;
        if(status==="unresolved") unresolved++;
        return {case:c.id,end,age,status};
      });
      need(rows.length,"No cases had started by this cutoff.");
      return {completed,breached,unresolved,risk_lower:breached/rows.length,
        risk_upper:(breached+unresolved)/rows.length,cases:rows};
    },{finish:name,deadline:s.int(0,1000000000),as_of:time},{finish:"Close",deadline:9,as_of:11});
})();
