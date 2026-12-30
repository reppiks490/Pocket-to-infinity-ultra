/* Bounded DOM fixture: tests actual Repo Lab event handlers, not native browser layout. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const index=readFileSync('star-atlas/dist/repo-index.js','utf8'),lab=readFileSync('star-atlas/dist/repo-lab.js','utf8'),payload=JSON.parse(readFileSync('star-atlas/dist/repo-catalog.json','utf8'));
function harness(value){
 const ids=new Map();let document;
 class El{
  constructor(tag='DIV',id=''){this.tagName=tag.toUpperCase();this.id=id;this.children=[];this.attrs={};this.events={};this.hidden=false;this.open=false;this.value='';this.isConnected=true;let classes=new Set();this.classList={add:x=>classes.add(x),remove:x=>classes.delete(x),contains:x=>classes.has(x)}}
  append(...els){this.children.push(...els)}replaceChildren(...els){this.children.forEach(x=>x.isConnected=false);this.children=[...els]}add(el){this.append(el)}
  setAttribute(k,v){this.attrs[k]=v}getAttribute(k){return this.attrs[k]}
  addEventListener(k,fn){(this.events[k]??=[]).push(fn)}emit(k,arg={}){for(const fn of this.events[k]??[])fn(arg)}
  focus(){document.activeElement=this}showModal(){this.open=true}close(){this.open=false;this.emit('close')}
  closest(){return ids.get('repo-main')}
 }
 for(const id of ['repo-lab','repo-lab-open','repo-query','repo-category','repo-grid','repo-count','repo-total','repo-empty','repo-detail','repo-detail-content','repo-provenance','repo-lab-close','repo-main'])ids.set(id,new El(id==='repo-query'?'input':id==='repo-category'?'select':'div',id));
 ids.get('repo-detail').hidden=true;document=new El('document');document.activeElement=ids.get('repo-lab-open');document.getElementById=id=>ids.get(id);document.createElement=tag=>new El(tag);
 class Option extends El{constructor(text,value){super('option');this.textContent=text;this.value=value}}
 const ctx={document,window:{atlasRepoCatalog:value},Option,fetch(){throw Error('network forbidden')}};
 runInNewContext(index+'\n'+lab,ctx);
 const get=id=>ids.get(id),escape=()=>document.emit('keydown',{key:'Escape',target:document.activeElement,stopImmediatePropagation(){},preventDefault(){}});
 const all=(e,fn)=>[...(fn(e)?[e]:[]),...e.children.flatMap(x=>all(x,fn))];
 return {get,document,escape,all};
}
const H=harness(payload),{get,document,escape,all}=H;const grid=get('repo-grid'),open=get('repo-lab-open'),root=get('repo-lab'),query=get('repo-query'),category=get('repo-category');
assert.equal(grid.children.length,150);assert.equal(get('repo-total').textContent,'150');assert.match(get('repo-provenance').textContent,/24 already-listed names · 126 additional names · 0 project executions/);
open.emit('click');assert.equal(root.open,true);assert.equal(document.activeElement,query);assert.equal(open.getAttribute('aria-expanded'),'true');
query.value='langgraph';query.emit('input');assert.equal(grid.children.length,1);const card=grid.children[0].children[0];card.emit('click');const detail=get('repo-detail'),content=get('repo-detail-content');assert.equal(detail.hidden,false);
const links=all(content,x=>x.tagName==='A');assert.equal(links.length,2);assert.ok(links.every(x=>x.href.startsWith('https://github.com/langchain-ai/langgraph/')));assert.ok(links.every(x=>x.rel==='noopener noreferrer'));
assert.ok(all(content,x=>x.textContent==='Setup required').length===1);assert.ok(all(content,x=>x.textContent==='Recorded README SHA-256').length===1);
escape();assert.equal(detail.hidden,true);assert.equal(root.open,true);assert.equal(document.activeElement,card);
query.value='';query.emit('input');category.value='LLM systems';category.emit('change');assert.equal(grid.children.length,15);
query.value='zzzzzzzzzz';query.emit('input');assert.equal(grid.children.length,0);assert.equal(get('repo-empty').hidden,false);
query.value='';category.value='';category.emit('change');assert.equal(grid.children.length,150);assert.equal(get('repo-empty').hidden,true);
escape();assert.equal(root.open,false);assert.equal(document.activeElement,open);assert.equal(open.getAttribute('aria-expanded'),'false');
for(const value of [undefined,{...payload,records:payload.records.slice(1)}]){const h=harness(value);assert.equal(h.get('repo-total').textContent,'0');assert.equal(h.get('repo-count').textContent,'Repository index unavailable');assert.equal(h.get('repo-grid').children.length,0)}
const html=readFileSync('star-atlas/dist/Pocket-Atlas.html','utf8');assert.ok(html.includes('window.atlasRepoCatalog='));assert.ok(html.includes('id="repo-lab"'));assert.ok(html.includes('id="repo-lab-open"'));assert.ok(html.includes('star-atlas')||html.includes('Star Atlas'));
console.log('Actual Repo Lab JS with bounded DOM fixture: open/close, focus and Escape, 150 cards, search, category, empty, detail, safe links, missing/invalid payload fail closed, built inline payload PASS. No native browser/layout claim.');
