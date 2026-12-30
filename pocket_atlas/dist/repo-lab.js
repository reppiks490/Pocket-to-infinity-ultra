'use strict';
(() => {
  const root=document.getElementById('repo-lab');
  const opener=document.getElementById('repo-lab-open');
  if(!root||!opener)return;
  const query=document.getElementById('repo-query');
  const category=document.getElementById('repo-category');
  const grid=document.getElementById('repo-grid');
  const count=document.getElementById('repo-count');
  const total=document.getElementById('repo-total');
  const empty=document.getElementById('repo-empty');
  const detail=document.getElementById('repo-detail');
  const detailContent=document.getElementById('repo-detail-content');
  const closeDetailButton=()=>root.querySelector('.repo-detail-close');
  let records=[],previousFocus=null,toastTimer=0;
  const esc=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const norm=value=>String(value||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const number=value=>Number(value||0).toLocaleString('en-US');
  const sizeLabel=kb=>{
    const n=Number(kb||0);
    if(n>=1024*1024*1024)return (n/(1024*1024*1024)).toFixed(1)+' TB repo';
    if(n>=1024*1024)return (n/(1024*1024)).toFixed(1)+' GB repo';
    if(n>=1024)return (n/1024).toFixed(1)+' MB repo';
    return number(n)+' KB repo';
  };
  const domainNote=categoryName=>({
    'Agents & orchestration':'Python or JavaScript dependencies are common. Live agent examples may need model-provider credentials.',
    'LLM systems':'Several projects require CUDA, ROCm, or another accelerator. Check the upstream requirements before choosing a machine.',
    'Data engineering':'Small local runs work in a Codespace. Clustered jobs can need Docker, JVM services, or additional workers.',
    'Databases & search':'Many repositories are easiest to exercise with their documented Docker or local-service setup.',
    'Cloud infrastructure':'Local unit tests may work in a Codespace. Integration paths can require a container runtime, cloud account, or cluster.',
    'Observability':'Full-stack demos may start several services. Check the README for Docker, memory, and port requirements.',
    'Developer tools':'These projects need their listed compiler or package manager. The upstream build guide is the authority.',
    'Web & app frameworks':'Use the framework quickstart after pinning the source. Created applications may need a separate workspace.',
    'ML & scientific computing':'CPU paths are available in some projects. GPU acceleration, native libraries, and larger datasets vary.',
    'Robotics, security & systems':'Linux, ROS, elevated system access, target hardware, or test fixtures can be required.'
  })[categoryName]||'Follow the runtime and hardware requirements in the repository documentation.';
  function toast(message){
    const el=document.getElementById('repo-toast');el.textContent=message;el.hidden=false;
    clearTimeout(toastTimer);toastTimer=setTimeout(()=>{el.hidden=true},1900);
  }
  async function copy(value){
    try{
      await navigator.clipboard.writeText(value);
    }catch{
      const area=document.createElement('textarea');
      area.value=value;area.style.position='fixed';area.style.opacity='0';document.body.append(area);
      area.select();document.execCommand('copy');area.remove();
    }
    toast('Command copied');
  }
  function closeDetail(){
    detail.hidden=true;
    grid.closest('.repo-main').classList.remove('detail-open');
  }
  function showDetail(item){
    detail.dataset.repo=item.repo;
    const state=item.execution_status||'setup_required';
    const labels={verified_browser:'Verified browser execution',verified_portable:'Verified portable execution',authorized_connected:'Authorized connected execution',setup_required:'Setup required',unavailable:'Unavailable'};
    const safeState=Object.prototype.hasOwnProperty.call(labels,state)?state:'unavailable';
    const status='<span class="repo-status '+safeState+'">'+labels[safeState]+'</span>';
    const overview=item.overview||'Open the upstream README for the project summary and requirements.';
    const quick=item.quickstart?String(item.quickstart):'';
    const test=item.test_command?String(item.test_command):'';
    const source=item.source_url||('https://github.com/'+item.repo+'/tree/'+item.sha);
    const readme=item.README_url||('https://github.com/'+item.repo);
    const codespaces=item.codespaces_url||('https://github.com/codespaces/new?repo='+item.id);
    detailContent.innerHTML=
      '<button class="repo-detail-close circle glass" type="button" aria-label="Close repository details"><svg class="icon icon-x" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M6 18 18 6"></path></svg></button>'+
      '<div class="repo-detail-kicker">'+esc(item.category)+'</div>'+
      '<h2 id="repo-detail-title">'+esc(item.repo)+'</h2>'+
      '<p class="repo-detail-overview">'+esc(overview)+'</p>'+
      '<div class="repo-detail-badges">'+status+
        '<span>'+esc(sizeLabel(item.size))+'</span><span>Branch '+esc(item.branch)+'</span>'+
        '<span>Commit '+esc(String(item.sha||'').slice(0,12))+'</span>'+
        '<span>README inspected</span></div>'+
      '<div class="repo-detail-actions">'+
        '<a class="primary" href="'+esc(codespaces)+'" target="_blank" rel="noopener noreferrer">Open Codespace <span aria-hidden="true">↗</span></a>'+
        '<a class="secondary" href="'+esc(source)+'" target="_blank" rel="noopener noreferrer">Pinned source <span aria-hidden="true">↗</span></a>'+
        '<a class="secondary" href="'+esc(readme)+'" target="_blank" rel="noopener noreferrer">README <span aria-hidden="true">↗</span></a>'+
      '</div>'+
      '<section class="repo-detail-section"><h3>Pin the source</h3>'+
        '<p>Run in the Codespace terminal to switch to the exact commit recorded in this atlas.</p>'+
        commandHTML(item.pin_command||('git fetch origin '+item.sha+' && git switch --detach '+item.sha),'pin')+
      '</section>'+
      '<section class="repo-detail-section"><h3>Project setup</h3>'+
        '<p>Command text is taken from the repository README. It has not been executed by this atlas.</p>'+
        (quick?commandHTML(quick,'setup'):'<p class="repo-detail-note">This README links its supported installation path from the repository docs. Open the README above to follow the current instructions.</p>')+
      '</section>'+
      '<section class="repo-detail-section"><h3>Test and build</h3>'+
        (test?'<p>README test or development snippet.</p>'+commandHTML(test,'test'):'<p class="repo-detail-note">No test command was stated in the README snippet we inspected. Open the pinned repository to find its own test guide and CI workflow.</p>')+
      '</section>'+
      '<section class="repo-detail-section"><h3>Runtime notes</h3><p>'+esc(domainNote(item.category))+'</p>'+
        '<p class="repo-detail-note">The atlas opens the upstream repository in GitHub Codespaces. It does not execute remote source inside this static page. GitHub sign-in, Codespaces availability, machine quota, and project-specific access may apply.</p>'+
      '</section>'+
      '<div class="repo-proof"><strong>Source record</strong> · '+esc(item.sha)+' · default branch '+esc(item.branch)+' · '+esc(item.repo)+'</div>';
    detail.hidden=false;
    grid.closest('.repo-main').classList.add('detail-open');
    closeDetailButton()?.addEventListener('click',closeDetail);
    detail.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',()=>copy(b.dataset.copy)));
  }
  function commandHTML(command,kind){
    const title=kind==='pin'?'Copy pin command':kind==='test'?'Copy test snippet':'Copy setup snippet';
    return '<div class="repo-command"><pre><code>'+esc(command)+'</code></pre>'+
      '<button type="button" aria-label="'+title+'" title="'+title+'" data-copy="'+esc(command)+'">'+
      '<svg class="icon icon-copy" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 8h12v13H8zM4 16V3h12"></path></svg></button></div>';
  }
  function card(item,index){
    const el=document.createElement('article');el.className='repo-card';el.setAttribute('role','listitem');
    const button=document.createElement('button');button.type='button';button.setAttribute('aria-label','Open REA report for '+item.repo);
    const summary=(item.overview||'Open the repository README for project details.').replace(/\s+/g,' ').trim().slice(0,280);
    button.innerHTML=
      '<span class="repo-card-top"><span class="repo-domain">'+esc(item.category)+'</span><span class="repo-size">'+esc(sizeLabel(item.size))+'</span></span>'+
      '<span class="repo-card-title">'+esc(item.repo)+'</span>'+
      '<span class="repo-card-copy">'+esc(summary)+'</span>'+
      '<span class="repo-card-foot"><span class="repo-sha">HEAD '+esc(String(item.sha||'').slice(0,10))+'</span>'+
      '<span class="repo-card-cta">Inspect &amp; launch <svg class="icon icon-arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-6-6 6 6-6 6"></path></svg></span></span>';
    button.addEventListener('click',()=>showDetail(item));
    el.append(button);return el;
  }
  function render(){
    const q=norm(query.value).trim();
    const c=category.value;
    const matches=records.filter(item=>(!c||item.category===c)&&(!q||norm([item.repo,item.category,item.overview,item.quickstart].join(' ')).includes(q)));
    grid.replaceChildren(...matches.map(card));
    count.textContent=number(matches.length)+' of '+number(records.length)+' repositories';
    total.textContent=number(records.length);
    empty.hidden=matches.length>0;
    if(!matches.some(item=>item.repo===detail.dataset.repo))closeDetail();
  }
  function openLab(){
    if(root.hidden){
      previousFocus=document.activeElement;
      root.hidden=false;opener.setAttribute('aria-expanded','true');opener.setAttribute('aria-pressed','true');
      document.body.classList.add('repo-lab-open');
      document.querySelectorAll('#mast,#workspace,#missions-root,#studio-root,#dialog').forEach(el=>{el.inert=true});
      requestAnimationFrame(()=>query.focus());
    }
  }
  function closeLab(){
    if(root.hidden)return;
    closeDetail();root.hidden=true;opener.setAttribute('aria-expanded','false');opener.setAttribute('aria-pressed','false');
    document.body.classList.remove('repo-lab-open');
    document.querySelectorAll('#mast,#workspace,#missions-root,#studio-root,#dialog').forEach(el=>{el.inert=false});
    if(previousFocus&&previousFocus.isConnected)previousFocus.focus();
  }
  async function init(){
    opener.addEventListener('click',openLab);
    document.getElementById('repo-lab-close').addEventListener('click',closeLab);
    query.addEventListener('input',render);
    category.addEventListener('change',render);
    document.addEventListener('keydown',event=>{
      if(root.hidden)return;
      if(event.key==='Escape'){
        event.preventDefault();event.stopImmediatePropagation();
        if(!detail.hidden)closeDetail();else closeLab();
        return;
      }
      if(event.key==='Tab'){
        const focusable=[...root.querySelectorAll('a[href],button:not(:disabled),input,select,[tabindex]:not([tabindex="-1"])')].filter(el=>!el.hidden&&el.offsetParent!==null);
        if(!focusable.length)return;
        const first=focusable[0],last=focusable[focusable.length-1];
        if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus()}
        else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus()}
        return;
      }
      if(event.key==='/'&&!event.ctrlKey&&!event.metaKey&&!event.altKey){
        if(event.target!==query){event.preventDefault();query.focus()}
      }
    },true);
    let source=window.atlasRepoCatalog;
    if(!Array.isArray(source)){
      try{
        const response=await fetch(new URL('repo-catalog.json',document.baseURI),{cache:'force-cache'});
        if(!response.ok)throw new Error('Repository index request failed');
        source=await response.json();
      }catch{source=[]}
    }
    records=Array.isArray(source)?source:[];
    if(records.length!==150)toast('Repository index is incomplete');
    const domains=[...new Set(records.map(x=>x.category))];
    category.replaceChildren(new Option('All '+domains.length+' domains',''));
    for(const domain of domains)category.add(new Option(domain,domain));
    render();
  }
  init();
})();
