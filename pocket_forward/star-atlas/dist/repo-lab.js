/* Read-only Repository Run Deck; no fetch, setup, clipboard commands, or GitHub launch. */
(() => {
  'use strict';
  const $id=id=>document.getElementById(id),root=$id('repo-lab'),opener=$id('repo-lab-open');if(!root||!opener)return;
  const query=$id('repo-query'),category=$id('repo-category'),grid=$id('repo-grid'),count=$id('repo-count'),total=$id('repo-total'),empty=$id('repo-empty'),detail=$id('repo-detail'),detailContent=$id('repo-detail-content'),brief=$id('repo-provenance');
  let records=[],valid=false,selected=null,priorFocus=null,detailFocus=null;
  function node(tag,text,cls){const el=document.createElement(tag);if(text!=null)el.textContent=text;if(cls)el.className=cls;return el}
  function button(label,text,cls,fn){const b=node('button',text,cls);b.type='button';b.setAttribute('aria-label',label);b.addEventListener('click',fn);return b}
  function size(kb){return kb>=1024*1024?(kb/1024/1024).toFixed(1)+' GB repo':kb>=1024?(kb/1024).toFixed(1)+' MB repo':kb.toLocaleString('en-US')+' KB repo'}
  function link(text,href,cls){const a=node('a',text,cls);a.href=href;a.target='_blank';a.rel='noopener noreferrer';return a}
  function closeDetail(focus=true){detail.hidden=true;selected=null;detailContent.replaceChildren();grid.closest('.repo-main').classList.remove('detail-open');if(focus){if(detailFocus?.isConnected)detailFocus.focus();else query.focus()}detailFocus=null}
  function showDetail(r,b){
    selected=r.repo;detailFocus=b;detailContent.replaceChildren();
    const close=button('Close repository details','×','repo-detail-close circle glass',()=>closeDetail(true));const title=node('h2',r.repo);title.id='repo-detail-title';
    const badges=node('div',null,'repo-detail-badges');badges.append(node('span','Setup required','repo-status setup_required'),node('span',size(r.size_kb)),node('span','Branch '+r.branch),node('span','Commit '+r.sha.slice(0,12)));
    const actions=node('div',null,'repo-detail-actions'),urls=RepoIndex.links(r);actions.append(link('Pinned source ↗',urls.source,'primary'),link('Pinned README ↗',urls.readme,'secondary'));
    const meta=node('section',null,'repo-detail-section');meta.append(node('h3','Evidence limits'),node('p','Original dossier records a pinned repository and README hash. No current source retrieval or project build was performed by this deck.'));
    meta.append(node('p',(r.setup_note_present?'Historical setup note recorded. ':'No historical setup note recorded. ')+(r.test_note_present?'Historical test note recorded.':'No historical test note recorded.')));
    meta.append(node('p',r.existing_catalog_name?'This repository name also occurs in Pocket’s existing catalog.':'This is an additional historical repository name in the dossier deck.','repo-detail-note'));
    const source=node('div',null,'repo-proof');source.append(node('strong','Recorded source pin'),node('p',r.sha),node('strong','Recorded README SHA-256'),node('p',r.readme_sha256));
    detailContent.append(close,node('div',r.category,'repo-detail-kicker'),title,node('p',r.overview||'Open the pinned README for project details.','repo-detail-overview'),badges,actions,node('p','Links open upstream GitHub only if selected; they do not run anything.','repo-external-notice'),meta,source);
    detail.hidden=false;grid.closest('.repo-main').classList.add('detail-open');close.focus();
  }
  function card(r){const item=node('article',null,'repo-card');item.setAttribute('role','listitem');const b=button('Inspect repository '+r.repo,null,null,()=>showDetail(r,b));const top=node('span',null,'repo-card-top');top.append(node('span',r.category,'repo-domain'),node('span',size(r.size_kb),'repo-size'));const foot=node('span',null,'repo-card-foot');foot.append(node('span','HEAD '+r.sha.slice(0,10),'repo-sha'),node('span','Setup required','repo-status setup_required'));b.append(top,node('span',r.repo,'repo-card-title'),node('span',r.overview||'Pinned source dossier.','repo-card-copy'),foot);item.append(b);return item}
  function render(){if(!valid){grid.replaceChildren();total.textContent='0';count.textContent='Repository index unavailable';empty.hidden=false;return}const matches=RepoIndex.filter(records,query.value,category.value);if(selected&&!matches.some(r=>r.repo===selected))closeDetail(false);grid.replaceChildren(...matches.map(card));count.textContent=matches.length+' of '+records.length+' repositories';total.textContent=String(records.length);empty.hidden=matches.length>0}
  function open(){if(root.open)return;priorFocus=document.activeElement;root.showModal();opener.setAttribute('aria-expanded','true');opener.setAttribute('aria-pressed','true');query.focus()}
  function close(){if(root.open)root.close()}
  root.addEventListener('close',()=>{closeDetail(false);opener.setAttribute('aria-expanded','false');opener.setAttribute('aria-pressed','false');if(priorFocus?.isConnected)priorFocus.focus({preventScroll:true});priorFocus=null});
  document.addEventListener('keydown',e=>{if(!root.open)return;e.stopImmediatePropagation();if(e.key==='Escape'){e.preventDefault();if(!detail.hidden)closeDetail(true);else close()}else if(e.key==='/'&&document.activeElement!==query&&!['INPUT','SELECT','TEXTAREA'].includes(e.target?.tagName)){e.preventDefault();query.focus()}},true);
  root.addEventListener('cancel',e=>{e.preventDefault();if(!detail.hidden)closeDetail(true);else close()});
  opener.addEventListener('click',open);$id('repo-lab-close').addEventListener('click',close);query.addEventListener('input',render);category.addEventListener('change',render);
  try{records=RepoIndex.validate(window.atlasRepoCatalog);valid=true;const domains=[...new Set(records.map(r=>r.category))];category.replaceChildren(new Option('All '+domains.length+' domains',''));for(const d of domains)category.add(new Option(d,d));const overlap=records.filter(r=>r.existing_catalog_name).length;brief.textContent=records.length+' dossiers · '+overlap+' already-listed names · '+(records.length-overlap)+' additional names · 0 project executions'}catch{brief.textContent='Repository dossier payload unavailable or invalid. No status inferred.'}render();
})();
