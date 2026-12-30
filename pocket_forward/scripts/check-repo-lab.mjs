import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const code=readFileSync('star-atlas/dist/repo-index.js','utf8'),payload=JSON.parse(readFileSync('star-atlas/dist/repo-catalog.json','utf8'));
const clone=x=>JSON.parse(JSON.stringify(x)),evalIndex=(p,expr)=>runInNewContext(code+'\n'+expr,{payload:p});
const result=evalIndex(payload,'[RepoIndex.validate(payload).length,RepoIndex.filter(RepoIndex.validate(payload),"langgraph","").length,RepoIndex.filter(RepoIndex.validate(payload),"","LLM systems").length,RepoIndex.filter(RepoIndex.validate(payload),"zzzzzzzzzz","").length]');
assert.equal(JSON.stringify(result),'[150,1,15,0]');
for(const alter of [x=>x.records.pop(),x=>x.records[1]=clone(x.records[0]),x=>x.records[0].execution_status='verified_portable',x=>x.records[0].repo='../example',x=>x.records[0].repo='other/http:evil',x=>x.records[0].sha='a'.repeat(39),x=>x.records[0].readme_path='../README.md',x=>x.records[0].size_kb=-1,x=>x.records[0].overview='x'.repeat(361),x=>x.records[0].overview='x\n',x=>x.records[0].category='Unknown',x=>x.records[0].extra='bad',x=>x.records[0].setup_note_present=1,x=>x.source_archive_sha256='0'.repeat(64),x=>x.source_revision='a'.repeat(40),x=>x.records[0].source_url='https://example.test',x=>x.source_catalog_sha256='a'.repeat(64)]){
 const p=clone(payload);alter(p);assert.throws(()=>evalIndex(p,'RepoIndex.validate(payload)'),/Repository|repository/);
}
for(const field of ['quickstart','test_command','pin_command','codespaces_url','source_url','README_url'])assert.ok(!payload.records.some(r=>Object.hasOwn(r,field)));
const links=evalIndex(payload,'RepoIndex.links(RepoIndex.validate(payload)[0])');assert.equal(links.source,'https://github.com/langchain-ai/langgraph/tree/'+payload.records[0].sha);assert.equal(links.readme,'https://github.com/langchain-ai/langgraph/blob/'+payload.records[0].sha+'/'+payload.records[0].readme_path);
assert.equal(payload.records.filter(r=>r.existing_catalog_name).length,24);assert.ok(payload.records.every(r=>r.execution_status==='setup_required'));
console.log('Repo Lab 150 static records, 24 overlap, 126 extra names, 17 malformed controls, exact fixed-origin link construction PASS');
