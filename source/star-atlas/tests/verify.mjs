import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { Script } from 'node:vm';

const root = new URL('../', import.meta.url).pathname;
const read = path => readFileSync(join(root, path));
const files = [];
function walk(dir) {
  for (const name of readdirSync(join(root, dir))) {
    const path = join(dir, name);
    if (statSync(join(root,path)).isDirectory()) walk(path);
    else files.push(path);
  }
}
walk('dist'); walk('src');
const html = read('dist/index.html').toString();
const scriptFiles = [...html.matchAll(/<script src="([^"]+)"><\/script>/g)].map(m=>m[1]);
const styleFiles = [...html.matchAll(/<link rel="stylesheet" href="([^"]+)">/g)].map(m=>m[1]);
for(const file of [...scriptFiles,...styleFiles]) {
  if(!files.includes('dist/'+file)) throw new Error('Missing app reference: '+file);
}
for(const file of scriptFiles) new Script(read('dist/'+file).toString(), {filename:file});
if (files.some(p=>p.endsWith('.openai/hosting.json'))) throw new Error('Atlas app assets must not contain hosting identity.');
if (html.includes('codex-preview')) throw new Error('Temporary preview metadata remains.');
if (files.some(x=>x.split('/').some(part=>['node_modules','.git','private','secret','secrets','credentials','token'].includes(part.toLowerCase())))) {
  throw new Error('Unexpected private or environment file.');
}
console.log('Source check passed. '+scriptFiles.length+' JavaScript files and '+styleFiles.length+' stylesheets are present.');
console.log('Running build and functional checks…');
const build=spawnSync(process.execPath,['src/assemble.mjs'],{cwd:root,encoding:'utf8',stdio:'inherit'});
if(build.status!==0) process.exit(build.status||1);
const catalog=JSON.parse(read('dist/catalog.json').toString());
const examples=JSON.parse(read('dist/calculation-examples.json').toString());
if(catalog.rows.length!==9046||examples.length!==484) throw new Error('Catalog or local example count differs from merged master.');
const snapshots=read('dist/provider-samples.js').toString();
if((snapshots.match(/"url":/g)||[]).length<73) throw new Error('Public lookup snapshots are incomplete.');
const source=read('dist/observations.js').toString();
for(const id of ['quakes','kp','climate','airports']) if(!source.includes('\"'+id+'\":')) throw new Error('Mission data missing '+id);
console.log('All offline calculation, tour, lookup, recipe and mission checks passed.');
