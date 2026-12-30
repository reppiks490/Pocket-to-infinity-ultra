'use strict';
// One search surface for navigation and for connecting steps in Studio.
const Finder=(()=>{
  const modeName={local:'On device',online:'Public lookup',manual:'Needs a host'};
  const modeIcon={local:'play',online:'globe',manual:'out'};
  const asWords=s=>norm(s).replace(/[._/-]+/g,' ').replace(/\s+/g,' ').trim();
  function closeThen(run){
    const d=$('dialog');
    if(!d.open)return run();
    // The previous dialog's close listener clears the body. Let it finish first.
    d.addEventListener('close',()=>run(),{once:true});
    d.close();
  }
  function commands(){
    const entries=[];
    function add(label,section,desc,ico,run,terms='',body){
      entries.push({name:label,section,desc,ico,run,body,key:asWords(label),terms:asWords([label,desc,terms,section].join(' '))});
    }
    const navigate=run=>()=>closeThen(run);
    function filterLibrary(kind){
      setPage('galaxy');
      $('kind').value=kind;
      $('kind').dispatchEvent(new Event('change',{bubbles:true}));
    }
    add('Open Studio','Action','Combine tools and data','mix',navigate(()=>goStudio('home')),'build project create workflow steps hybrid');
    add('Browse missions','Action','Explore interactive maps and measurements','compass',navigate(()=>goMissions()),'earth science lab');
    add('Explore the galaxy','Action',int(view.items.length)+' capabilities','orbit',navigate(()=>setPage('galaxy')),'catalog library');
    add('Saved','Action','Your bookmarks and combinations','bookmark',navigate(()=>setPage('saved')),'favorites saved projects');
    add('Guided tours','Action','Follow a route through the catalog','route',navigate(()=>setPage('tours')),'walkthrough');
    add('Tools that run here','Action','Filter the Galaxy','play',navigate(()=>filterLibrary('runnable')),'local on device executable compute calculator');
    add('Public lookups','Action','Explore tools that can request public data','globe',navigate(()=>filterLibrary('online')),'live online remote api');
    add('Downloads','Action','Get the offline atlas and exports','download',()=>infoPage('download'),'export save offline file');
    add('Keyboard shortcuts','Action','Navigate with the keyboard','keyboard',()=>infoPage('shortcuts'),'help hotkeys');
    add('AI access','Action','Connect a compatible host','code',()=>infoPage('access'),'MCP integration');
    add(view.paused?'Resume motion':'Pause motion','Action','Change the animation setting',view.paused?'play':'pause',navigate(toggleMotion),'stop animation');
    for(const m of Missions.list){
      add(m.title,'Mission',m.summary,m.icon||'compass',navigate(()=>goMissions(m.id,true)),[m.id,m.badge].join(' '));
    }
    for(const r of Recipes.list()){
      add(r.name,'Recipe',r.summary,'mix',navigate(()=>Studio.beginRecipe(r.id)),[r.category,...r.steps.map(([k])=>k)].join(' '),r.body);
    }
    for(const t of TOURS){
      add(t.title,'Tour',t.intro,'route',navigate(()=>openTour(t)),t.steps.map(([k])=>k).join(' '));
    }
    for(const {data} of Studio.saved()){
      const steps=data.nodes.map(n=>Flow.find(n.tool)?.name).filter(Boolean);
      add(data.name,'Project',steps.join(' → ')||'Saved combination','bookmark',navigate(()=>Studio.loadStored(data)),['saved studio',...steps].join(' '));
    }
    return entries;
  }
  // Describe the same proposed links Studio will create, including table columns.
  function recommendation(t,source){
    const mode=Flow.mode(t);
    if(!source.length||mode==='online')return {weight:0,details:'',matched:false};
    const links=Flow.wire(t,source);
    if(t.raw==='data.aggregate'&&links.rows)delete links.value;
    if(t.raw==='forecast.holt'&&links.values?.path.at(-1)==='training'){
      const horizon=source.find(p=>!p.ref.input&&p.ref.node===links.values.node&&p.key==='horizon');
      if(horizon)links.horizon=horizon.ref;
    }
    const parts=[],ports={},scores=[];
    for(const [k,ref] of Object.entries(links)){
      const p=source.find(p=>p.ref===ref);
      if(!p)continue;
      parts.push(p.label+' → '+k.replaceAll('_',' '));ports[k]=p;
      scores.push(Flow.score(t,k,p));
    }
    if(!parts.length)return {weight:0,details:'',matched:false};
    const details=parts.join('   ·   ');
    if(mode==='manual')return {weight:0,details,matched:false};
    let weight=50+Math.max(...scores)+Math.min(12,parts.length*4);
    const key=t.raw;
    const pair=['x','y','actual','predicted','weights','values'].filter(k=>Object.hasOwn(t.row[4],k));
    if(pair.length>1&&pair.some(k=>!ports[k]))weight-=31;
    if(pair.length===2&&ports[pair[0]]?.value?.length!==ports[pair[1]]?.value?.length)weight-=23;
    if(['mix.list','mix.data','mix.text'].includes(key))weight-=20;
    if(['data.json_diff','data.json_pointer','mix.bundle'].includes(key))weight-=23;
    const values=ports.values?.value;
    if(Array.isArray(values)){
      if(key==='signal.spectrum'&&values.length>128)weight-=50;
      if(key==='math.moving_average'&&values.length<t.row[4].window)weight-=25;
      if(['math.returns','math.drawdown'].includes(key)&&values.some(n=>n<=0))weight-=45;
      if(['math.summary','stats.outliers','math.moving_average','forecast.holt'].includes(key))weight+=9;
      if(ports.values.key==='amplitude'&&key==='signal.peaks')weight+=24;
    }
    if(ports.rows&&['mix.clean','data.sort','data.select','data.csv_render'].includes(key))weight+=4;
    if(ports.text&&['text.metrics','text.replace','text.lines'].includes(key))weight+=7;
    return {weight,details,matched:true};
  }
  // One edited character is enough for a suggestion, never a silent substitution.
  function almost(a,b){
    if(Math.abs(a.length-b.length)>1)return false;
    if(a.length>b.length)return almost(b,a);
    let i=0;
    while(i<a.length&&a[i]===b[i])i++;
    if(i===a.length)return true;
    if(a.length<b.length)return a.slice(i)===b.slice(i+1);
    return a.slice(i+1)===b.slice(i+1)||
      (a[i]===b[i+1]&&a[i+1]===b[i]&&a.slice(i+2)===b.slice(i+2));
  }
  function catalog(source,picking){
    let manual;
    const list=[...Flow.native,...view.items];
    return list.map((t,i)=>{
      const mode=Flow.mode(t),key=t.sortName||norm(t.name);
      // Manual tools accept the same single brief. Rank native tools first.
      const match=mode==='manual'?(manual??=recommendation(t,source)):recommendation(t,source);
      let priority=match.weight;
      if(picking&&mode==='local')priority+=15;
      if(picking&&mode==='online')priority+=5;
      if(!picking&&t.kind==='mix')priority-=8;
      if(view.saved.has(t.id))priority+=3;
      return {t,mode,key,i,priority,match};
    });
  }
  function rank(key,query,tokens){
    if(key===query)return 0;
    if(key.startsWith(query))return 1;
    if(key.includes(query))return 2;
    if(tokens.every(k=>key.includes(k)))return 3;
    return 4;
  }
  function hits(rows,actions,query,tab,picking){
    const q=asWords(query)||norm(query),tokens=q.split(/\s+/).filter(Boolean),raw=norm(query);
    const accepts=r=>{
      if(tab==='all'||tab==='tools')return true;
      if(tab==='saved')return view.saved.has(r.t.id);
      if(tab==='matches')return r.match.matched;
      return tab===r.mode;
    };
    const available=rows.filter(accepts);
    const extras=actions.filter(a=>
      (tab==='all'||tab==='missions'&&a.section==='Mission'||tab==='recipes'&&a.section==='Recipe'||
        tab==='tours'&&a.section==='Tour'||tab==='saved'&&a.section==='Project'||tab==='actions'&&a.section==='Action')
      &&tokens.every(k=>a.terms.includes(k))
    );
    let matches=available;
    if(q){
      const wanted=new Set(filterItems(view.items,query,'',''));
      matches=available.filter(r=>wanted.has(r.t)||tokens.every(k=>r.t.search.includes(k)));
    }
    let approximate=false;
    if(!matches.length&&!extras.length&&q.length>=4&&q.length<=45){
      approximate=true;
      matches=available.filter(r=>almost(q,r.key)||!q.includes(' ')&&r.key.split(/[\s_.-]/).some(k=>almost(q,k)));
    }
    const result=[];
    for(const row of matches){
      const {t,key,priority}=row;
      row.tier=q?(norm(t.raw)===raw||t.id.toLowerCase()===raw?0:rank(key,q,tokens)):0;
      result.push(row);
    }
    for(const a of extras){
      const tier=q?rank(a.key,q,tokens):0;
      const priority=q?(a.section==='Action'?4:8):({Action:16,Project:18,Mission:11,Recipe:10,Tour:9})[a.section];
      result.push({a,tier,priority});
    }
    result.sort((a,b)=>a.tier-b.tier||b.priority-a.priority);
    return {result,approximate};
  }
  function launch(options){
    const {el,div,ib,orb}=UI;
    const picking=typeof options.choose==='function';
    const source=Array.isArray(options.source)?options.source:[];
    const incoming=source.some(p=>!p.ref.input);
    const rows=catalog(source,picking),actions=picking?[]:commands();
    const tabs=picking?[
      ['all','All'],...(incoming?[['matches','Connected']]:[]),['local','On device'],['online','Public data'],['manual','Needs a host']
    ]:[
      ['all','All'],['tools','Tools'],['missions','Missions'],['recipes','Recipes'],['tours','Tours'],['saved','Saved'],['actions','Actions']
    ];
    let tab=tabs.some(([k])=>k===options.desired)?options.desired:'all';
    let items=[],index=0,current=-1,rowH=70,frame=0,from=-1,to=-1,done=false;
    const heading=title(options.title||(picking?'Add a tool':'Search Star Atlas'));
    const shell=el('section','finder');
    const input=text('input');
    input.type='search';input.autocomplete='off';input.spellcheck=false;
    input.value=typeof options.query==='string'?options.query:'';
    input.placeholder=picking?'Search all tools by name or task':'Search tools, missions, recipes and more';
    input.setAttribute('aria-label',input.placeholder);
    input.setAttribute('role','combobox');
    input.setAttribute('aria-autocomplete','list');input.setAttribute('aria-expanded','true');
    input.setAttribute('aria-controls','finder-list');input.setAttribute('aria-haspopup','listbox');
    const reset=ib('Clear search','x',()=>{input.value='';refresh();input.focus()},'finder-clear');
    const searchBox=div('finder-search',icon('search'),input,reset);
    const controls=div('finder-tabs');
    controls.setAttribute('role','group');controls.setAttribute('aria-label','Filter results');
    for(const [k,label] of tabs){
      const b=button(label,()=>{
        tab=k;refresh();input.focus({preventScroll:true});b.scrollIntoView({block:'nearest',inline:'nearest'});
      },null,'finder-filter');
      b.dataset.tab=k;controls.append(b);
    }
    const track=div('finder-track'),list=div('finder-list',track);
    list.setAttribute('role','listbox');list.id='finder-list';
    list.setAttribute('aria-label',picking?'Choose a tool':'Search results');
    const count=text('span','','finder-count');
    count.setAttribute('role','status');count.setAttribute('aria-live','polite');
    const summary=text('span','','finder-caption');
    const empty=div('finder-empty',icon('search'),text('strong','No matches'));
    const again=button('',()=>{
      if(tab==='all')input.value='';
      tab='all';refresh();input.focus();
    },null,'text-button');
    empty.append(again);empty.hidden=true;
    const keys=div('finder-keys',text('kbd','↑'),text('kbd','↓'),text('span','Move'),text('kbd','↵'),text('span',picking?'Add':'Open'));
    const foot=div('finder-footer',summary,keys);
    const head=div('finder-head',heading,count);
    shell.append(head,searchBox,controls,list,empty,foot);
    function invoke(i){
      if(done||!items[i])return;
      const {t,a}=items[i];
      done=true;
      if(picking)return closeThen(()=>options.choose(t));
      if(a)return a.run();
      if(t.kind==='mix')return closeThen(()=>Studio.fromItem(t));
      if(view.page==='studio'||view.page==='missions')return closeThen(()=>toItem(t));
      // The catalog detail sheet can replace an open finder in place.
      toItem(t);
    }
    function makeRow(i){
      const {t,a,mode,match}=items[i];
      const row=div('finder-row');
      row.setAttribute('role','option');
      row.setAttribute('aria-selected',String(index===i));
      row.setAttribute('aria-posinset',String(i+1));
      row.setAttribute('aria-setsize',String(items.length));
      row.id='finder-r'+i;row.dataset.pos=String(i);
      row.style.top=i*rowH+'px';
      const first=t||a,heading=first.name;
      const graphic=Number.isInteger(first.body)?orb(first):el('span','finder-symbol',icon(a?.ico||'mix'));
      const badge=a?a.section:modeName[mode];
      const isWired=picking&&!!match?.details;
      const detail=isWired?match.details:t?t.description:a.desc;
      const name=text('strong',heading);
      const desc=text('small',detail);
      if(isWired){desc.className='finder-port';desc.prepend(icon('link'))}
      const content=div('finder-copy',name,desc);
      const tag=el('span','finder-badge',t?icon(modeIcon[mode]):null,text('span',badge));
      tag.dataset.kind=mode||a.section;
      row.title=[heading,detail,isWired?t.description:null,badge].filter(Boolean).join('\n');
      row.append(graphic,content,tag,icon(picking?'plus':'arrow'));
      return row;
    }
    function paint(){
      frame=0;
      if(!list.isConnected||list.hidden)return;
      const start=Math.max(0,Math.floor(list.scrollTop/rowH)-3);
      const end=Math.min(items.length,Math.ceil((list.scrollTop+list.clientHeight)/rowH)+3);
      if(start===from&&end===to&&current===index)return;
      if(start!==from||end!==to){
        from=start;to=end;
        const group=document.createDocumentFragment();
        for(let i=start;i<end;i++)group.append(makeRow(i));
        track.replaceChildren(group);
      }else{
        $('finder-r'+current)?.setAttribute('aria-selected','false');
        $('finder-r'+index)?.setAttribute('aria-selected','true');
      }
      current=index;
      if(index>=start&&index<end)input.setAttribute('aria-activedescendant','finder-r'+index);
      else input.removeAttribute('aria-activedescendant');
      const choice=items[index];
      if(!choice)return;
      const {t,a,match,mode}=choice;
      let message=a?a.section:modeName[mode]+' · '+(t.kind==='mix'?'Studio':t.topic);
      if(picking&&incoming){
        if(match?.matched)message=t.description;
        else if(mode==='manual')message=match.details?'Copies the result into an editable brief':'Needs an external host';
        else if(mode==='online')message='A separate lookup you run explicitly';
        else message='Starts with editable example inputs';
      }
      summary.textContent=message;summary.title=message;
    }
    function move(pos,scroll){
      if(!items.length)return;
      index=clamp(pos,0,items.length-1);
      if(scroll){
        const top=index*rowH;
        if(top<list.scrollTop)list.scrollTop=top;
        else if(top+rowH>list.scrollTop+list.clientHeight)list.scrollTop=top+rowH-list.clientHeight;
      }
      paint();
    }
    function resize(){
      rowH=parseFloat(getComputedStyle(shell).getPropertyValue('--finder-row'))||70;
      track.style.height=items.length*rowH+'px';from=to=-1;paint();
    }
    function refresh(){
      done=false;
      const {result,approximate}=hits(rows,actions,input.value.trim(),tab,picking);
      items=result;index=0;from=to=current=-1;
      list.scrollTop=0;
      count.textContent=(approximate&&items.length?'Similar · ':'')+int(items.length)+(items.length===1?' result':' results');
      for(const b of controls.children)b.setAttribute('aria-pressed',String(b.dataset.tab===tab));
      reset.hidden=!input.value;
      list.hidden=!items.length;empty.hidden=!!items.length;
      if(!items.length){
        input.removeAttribute('aria-activedescendant');
        again.textContent=tab==='all'?'Clear search':'Search all categories';
        summary.textContent='Try a tool name or a shorter phrase';track.replaceChildren();
      }
      resize();
    }
    input.addEventListener('input',refresh);
    input.addEventListener('keydown',e=>{
      if(e.isComposing||e.altKey)return;
      if(!['ArrowDown','ArrowUp','PageDown','PageUp','Enter','Home','End'].includes(e.key))return;
      if(['Home','End'].includes(e.key)&&!e.ctrlKey&&!e.metaKey&&input.value.length)return;
      e.stopPropagation();e.preventDefault();
      if(!items.length)return;
      const step=Math.max(1,Math.floor(list.clientHeight/rowH));
      if(e.key==='Enter')invoke(index);
      else if(e.key==='Home')move(0,true);
      else if(e.key==='End')move(items.length-1,true);
      else if(e.key==='ArrowDown')move((index+1)%items.length,true);
      else if(e.key==='ArrowUp')move((index+items.length-1)%items.length,true);
      else move(index+(e.key==='PageDown'?step:-step),true);
    });
    list.addEventListener('scroll',()=>{if(!frame)frame=requestAnimationFrame(paint)},{passive:true});
    track.addEventListener('pointermove',e=>{
      if(e.pointerType==='touch'||!e.movementX&&!e.movementY)return;
      const r=e.target.closest('.finder-row');
      if(r)move(+r.dataset.pos,false);
    });
    track.addEventListener('pointerdown',e=>{
      if(e.pointerType==='mouse')e.preventDefault();
    });
    track.addEventListener('click',e=>{
      const r=e.target.closest('.finder-row');
      if(r)invoke(+r.dataset.pos);
    });
    const observer=new ResizeObserver(resize);
    const viewport=window.visualViewport;
    function fitViewport(){
      if(!viewport)return;
      shell.style.setProperty('--finder-viewport',Math.max(170,viewport.height-30)+'px');
      shell.classList.toggle('finder-short',viewport.height<440);
      $('dialog').style.setProperty('--finder-top',Math.max(0,viewport.offsetTop)+'px');
    }
    shell.releaseResources=()=>{
      observer.disconnect();cancelAnimationFrame(frame);
      viewport?.removeEventListener('resize',fitViewport);
      viewport?.removeEventListener('scroll',fitViewport);
      $('dialog').style.removeProperty('--finder-top');
    };
    showDialog(shell,'finder-dialog');fitViewport();refresh();observer.observe(list);
    viewport?.addEventListener('resize',fitViewport);
    viewport?.addEventListener('scroll',fitViewport);
    input.focus({preventScroll:true});if(input.value)input.select();
    const active=controls.querySelector('[aria-pressed="true"]');
    if(active)active.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  return {open:(query='')=>launch({query}),tools:options=>launch(options)};
})();
