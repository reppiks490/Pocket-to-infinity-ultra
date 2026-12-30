/* The Node loader only reads the pinned data files bundled with this edition. */
import {readFileSync,lstatSync,realpathSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {demand} from './lib/core.mjs';
import {createAtlas} from './lib/engine.mjs';

export const pins={
  places:'0b8f921aed57f31677a8b98fb7b5784e96acdbdc89c16be19e7917ac308e6a8d',
  earth:'b59202cf64f731e281df65ce989d71f3fc380acac8dcdb26ce5cfaa0a848df3f',
  sky:'d22728b02cf5bccb67918d2c549d8d449636039cb7d28696e9e336ddf9bdca86',
  observatory:'edff7fcdd5b7a0a77225019149b5233b7c3e640998c8701f51518ba6913be6aa'
};
export function pinned(url,pin,cap=4000000) {
  try {
    const path=fileURLToPath(url),info=lstatSync(path);
    if(!info.isFile() || info.size>cap || realpathSync(path)!==path) throw Error();
    const raw=readFileSync(path);
    if(createHash('sha256').update(raw).digest('hex')!==pin) throw Error();
    return raw;
  } catch {
    demand(false,'SOURCE_PIN','A required local file is missing or changed. Restore a verified matching edition.');
  }
}
export function loadData() {
  return Object.fromEntries(Object.entries(pins).map(([k,h])=>[k,
    JSON.parse(pinned(new URL('./data/bundle/'+k+'.json',import.meta.url),h).toString('utf8'))]));
}
export function loadAtlas() {
  demand(Number(process.versions.node.split('.')[0])>=22,'RUNTIME','Use Node 22 or newer.');
  return createAtlas(loadData());
}
