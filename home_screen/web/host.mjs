/* First-party host contract. Inputs are JSON, not a script or an open path. */
import {canonical,clean,hash,object,requireThat} from './contracts.mjs';
import {executeFlow,planFlow,planText,recipe,recipes} from './tasks.mjs';
import {packageFlow} from './archive.mjs';

export function bindHost(portal){
  let epoch=0;
  const jobs=new Map();
  const plan=(q,c={})=>planText(portal,q,clean(c));
  async function ask(q,c={}){
    const token=epoch,p=await plan(q,c);
    requireThat(token===epoch,'CANCELLED','Request interrupted.');
    if(p.status!=='ready')return {ok:false,attempted:false,plan:p};
    return {...await portal.run(p.name,p.args),plan:p};
  }
  async function flow(given,review) {
    const token=epoch,spec=clean(given,61440);
    if(review===undefined)return planFlow(portal,spec);
    requireThat(typeof review==='string' && /^[0-9a-f]{64}$/.test(review),'REVIEW','Review the complete plan before executing.');
    const key=await hash(canonical({spec,review}));
    requireThat(epoch===token,'CANCELLED','Request interrupted.');
    if(jobs.has(key))return structuredClone(await jobs.get(key));
    requireThat(jobs.size<2,'BUSY','Two workflows are already running.');
    const promise=executeFlow(portal,spec,review,()=>token===epoch);
    jobs.set(key,promise);
    try{return structuredClone(await promise);}finally{if(jobs.get(key)===promise)jobs.delete(key);}
  }
  function stop(){epoch++;jobs.clear();portal.stop();}
  return Object.freeze({version:'1.0.0',list:portal.catalog.list,search:portal.catalog.search,
    describe:portal.describe,run:portal.run,find:portal.find,plan,ask,
    studio:portal.studio,flow,recipe,recipes:()=>structuredClone(recipes),bundle:packageFlow,
    artifact:portal.artifact,status:()=>({...portal.status(),flows:jobs.size}),stop});
}
