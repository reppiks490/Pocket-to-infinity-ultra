/* Repo Lab static metadata validation: never dispatches network or source execution. */
const RepoIndex = (() => {
  'use strict';
  const domainNames=['Agents & orchestration','LLM systems','Data engineering','Databases & search','Cloud infrastructure','Observability','Developer tools','Web & app frameworks','ML & scientific computing','Robotics, security & systems'];
  const archivePin='72ff94744560a4b4572f5ed3f6a14d332c684aee71ad2c5b7dda9458659a49a5';
  const revisionPin='e38377c8d8fd6c35a5809fea4c63fa871acad11e';
  const fieldNames=['repo','category','branch','sha','readme_path','readme_sha256','size_kb','overview','setup_note_present','test_note_present','existing_catalog_name','execution_status'];
  function objectExact(value,fields){return value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&fields.every(f=>Object.hasOwn(value,f))}
  const bounded=(v,n)=>typeof v==='string'&&[...v].length<=n&&!/[\u0000-\u001f\u007f]/.test(v);
  const part=v=>/^[A-Za-z0-9_.-]{1,100}$/.test(v)&&v!=='.'&&v!=='..';
  const hex=(v,n)=>typeof v==='string'&&v.length===n&&/^[0-9a-f]+$/.test(v);
  function validRow(r){
    if(!objectExact(r,fieldNames)||!bounded(r.repo,201))return false;
    const names=r.repo.split('/');
    return names.length===2&&names.every(part)&&domainNames.includes(r.category)&&bounded(r.branch,100)&&part(r.branch)&&hex(r.sha,40)&&
      bounded(r.readme_path,100)&&/^[Rr][Ee][Aa][Dd][Mm][Ee]\.(md|rst|asciidoc)$/.test(r.readme_path)&&hex(r.readme_sha256,64)&&
      Number.isSafeInteger(r.size_kb)&&r.size_kb>=0&&r.size_kb<=1e9&&bounded(r.overview,360)&&
      typeof r.setup_note_present==='boolean'&&typeof r.test_note_present==='boolean'&&typeof r.existing_catalog_name==='boolean'&&r.execution_status==='setup_required';
  }
  function validate(v){
    if(!objectExact(v,['source_archive_sha256','source_revision','source_catalog_sha256','records'])||v.source_archive_sha256!==archivePin||v.source_revision!==revisionPin||v.source_catalog_sha256!=='4f94fec461bed316342bae3af9646b5c4c7e253fc460126f8bed3bcb8f7c87ff'||!Array.isArray(v.records)||v.records.length!==150)throw Error('Repository dossier source not available or invalid');
    const seen=new Set(),domains=new Map(domainNames.map(d=>[d,0]));
    for(const r of v.records){if(!validRow(r)||seen.has(r.repo.toLowerCase()))throw Error('Invalid or duplicate repository dossier');seen.add(r.repo.toLowerCase());domains.set(r.category,domains.get(r.category)+1)}
    if([...domains.values()].some(n=>n!==15))throw Error('Repository domain inventory incomplete');
    return Object.freeze(v.records.map(r=>Object.freeze({...r})));
  }
  const normalize=t=>String(t??'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  function filter(rows,query,domain){const q=normalize(query).trim().slice(0,256);return rows.filter(r=>(!domain||r.category===domain)&&(!q||normalize([r.repo,r.category,r.overview].join(' ')).includes(q)))}
  function links(row){if(!validRow(row))throw Error('Invalid repository identity');const path=row.repo.split('/').map(encodeURIComponent).join('/'),root='https://github.com/'+path;return {source:root+'/tree/'+row.sha,readme:root+'/blob/'+row.sha+'/'+encodeURIComponent(row.readme_path)}}
  return Object.freeze({validate,filter,links});
})();
