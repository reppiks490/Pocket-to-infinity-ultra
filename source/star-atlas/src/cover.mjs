// Render the exact opening camera with the browser's planet shader for a quick first paint.
// Requires the sharp package only when the cover is rebuilt.
import {readFileSync as read} from 'node:fs';
import {runInThisContext} from 'node:vm';
import {createRequire} from 'node:module';
const sharp=createRequire(import.meta.url)('sharp');
const sphere=runInThisContext(read('dist/sphere.js','utf8')+'\nSphere');
const maps={};
await Promise.all(['day','night','cloud','ocean','moon'].map(async name=>{
  const {info:{width,height},data}=await sharp('dist/assets/sky/'+name+'.webp').ensureAlpha().raw().toBuffer({resolveWithObject:true});
  maps[name]={width,height,data};
}));
for(const name of ['earth','moon']){
  const size=name==='earth'?1240:920;
  const pixels=new Uint8ClampedArray(size*size*4);
  console.time(name);
  sphere.draw(pixels,size,maps,sphere[name],name==='earth'?null:2.29);
  console.timeEnd(name);
  const rendered=sharp(pixels,{raw:{width:size,height:size,channels:4}});
  if(name==='earth')await rendered.clone().webp({quality:95}).toFile('dist/assets/sky/earth.webp');
  if(process.argv[2])await rendered.clone().resize(580).flatten({background:'#060816'}).png().toFile(process.argv[2]+'/'+name+'-render.png');
}
