/** Create a closed, audited set of local numerical dependencies. No runtime import,
 * package install or upstream code execution by this build step. Source and
 * license hashes are pinned independently of the downloaded metadata.
 */
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../portable/REA/upstream/',import.meta.url));
const sha = data=>createHash('sha256').update(data).digest('hex');
const allowed={
  'mourner/quickselect':['68b7f6be024c4133fee963502b24b804237144d8ec95d4f873a37f4749b89b72','quickselect'],
  'mourner/rbush':['43d5358b57cab22e9e9bddc81df9cd6ca37409a31b7c1d718504c6168b773661','RBush'],
  'mourner/tinyqueue':['4ab450ec366d74fd5721d2bf5cec0422451bbb80fe58169a21e0f9abf192ec18','TinyQueue'],
  'mapbox/polylabel':['126c0cce172893f6ff1302f55e8d2c23ee8ab108f31a05b83bbc011ab2d3d525','polylabel'],
  'mapbox/lineclip':['cf34fd6bab50370bb2aeb3398bc5ea5129cb3df2f6ffb18ec1445fe60588843c','clipPolyline'],
  'mapbox/cheap-ruler':['ec39e795b53905b865e539c68912eecdec2a3de9d444666258b7e8fbc2637317','CheapRuler'],
  'mourner/suncalc':['c6d9b43a0ff321751f5c8bb8149328036b3114ab538682ca9e94d72c1a30dd7c','{getPosition,getMoonPosition,getMoonIllumination}']
};
export async function numericalModules(){
  let script="const numerical=(()=>{\nconst library=Object.create(null);\n";
  const manifest=[];
  for(const [repo,[digest,symbol]] of Object.entries(allowed)){
    const dir=resolve(root,repo);
    const info=JSON.parse(await readFile(resolve(dir,'PIN.json'),'utf8'));
    if(info.repo!==repo||!/^[0-9a-f]{40}$/.test(info.ref))throw Error('Invalid GitHub identity for '+repo);
    const [raw,notice]=await Promise.all([repo==='mapbox/polylabel'?'polylabel.js.txt':'index.js.txt','LICENSE.txt'].map(name=>readFile(resolve(dir,name),'utf8')));
    if(sha(raw)!==digest||sha(raw)!==info.files[0].sha256||sha(notice)!==info.files[1].sha256||
        notice.includes('*/')||/[<>]\/script/i.test(notice)||notice.length>4000)throw Error('Unreviewed snapshot or notice '+repo);
    let body=raw.replace(/^export (?:default )?/gm,'');
    let change='Static module wrapping';
    if(repo==='mourner/rbush')body=body.replace("import quickselect from 'quickselect';","const quickselect=library['mourner/quickselect'];");
    if(repo==='mapbox/polylabel'){
      body=body.replace("import Queue from 'tinyqueue';","const Queue=library['mourner/tinyqueue'];")
        .replace('function potentiallyQueue(x, y, h, seed) {',"function potentiallyQueue(x, y, h, seed) {\n        if (numProbes>50000) throw Error('Use coarser precision.');")
        .replace('result.distance = bestCell.d;', 'result.distance = bestCell.d; result.probes = numProbes;');
      change+=' with a work budget and probe count';
    }
    if(repo==='mapbox/lineclip'){
      body=body.replace('while (true) {',"let guards=0;\n        while (true) {\n            if (++guards>16) throw Error('Rescale the input coordinates.');");
      change+=' with a limit on clipping iterations';
    }
    if(repo==='mourner/suncalc'){
      // Pocket uses geometric altitude, keeping observer refraction out of this contract.
      body=body.replaceAll('(h + astroRefraction(h)) / rad','h / rad')
          .replaceAll('apparent (refraction-corrected) altitude','geometric altitude (Pocket modification)')
          .replace('for (;;) {','for (let iterations=0;iterations<96;iterations++) {');
      change+=' with geometric altitude and a bounded crossing loop';
    }
    if(/^\s*(import|export)\s/m.test(body)||/<\/script/i.test(body))throw Error('Unexpected dependency '+repo);
    script+='/* '+repo+' at '+info.ref+'\nPocket changes — '+change+'\n'+notice+'\n*/\n';
    script+='library['+JSON.stringify(repo)+']=(()=>{\n'+body+'\nreturn '+symbol+';})();\n';
    manifest.push({repo,ref:info.ref,license:info.license,license_sha256:sha(notice),source_sha256:digest,modifications:change});
  }
  return {script:script+'return Object.freeze(library)})();\n',manifest};
}

