"""Exact known outputs and fail-closed controls for abstract diagrams."""
import hashlib,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_diagram'
CLI=[sys.executable,'-I','-B',str(HERE/'native_diagram.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='diagram-qa-') as tmp:
        p=None;seq=good=bad=0;used=set()
        if unified:p=subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def rpc(method,params):
            nonlocal seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def call(n,a):
            if unified:
                r=rpc('tools/call',{'name':n,'arguments':a})
                return None if 'error' in r else json.loads(r['result']['content'][0]['text'])
            r=subprocess.run(CLI+['call',n],input=json.dumps(a),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,cwd=tmp)
            return None if r.returncode else json.loads(r.stdout)
        def take(n,a):
            nonlocal good
            r=call(n,a);assert r is not None,(n,a);used.add(n);good+=1;return r
        def reject(n,a):
            nonlocal bad
            assert call(n,a) is None,(n,a);bad+=1
        try:
            if unified:
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'diagram-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            D='diagram.degree_summary';C='diagram.components';F='diagram.forest_summary';M='diagram.adjacency_matrix';R='diagram.from_adjacency';X='diagram.compare_structure'
            diagram={'nodes':['Shelf','Bracket','Bolt','Panel','Spare','Trim'],'edges':[['Bracket','Shelf'],['Shelf','Bolt'],['Bolt','Bracket'],['Panel','Trim']]}
            base={'diagram':diagram}
            empty={'diagram':{'nodes':[],'edges':[]}}
            lone={'diagram':{'nodes':['A'],'edges':[]}}
            tree={'diagram':{'nodes':['A','B','C','D'],'edges':[['C','B'],['A','C'],['D','B']]}}
            deg=take(D,base);assert deg=={'node_count':6,'edge_count':4,'degrees':[{'node':n,'degree':v} for n,v in zip(diagram['nodes'],[2,2,2,1,0,1])],'isolates':['Spare'],'degree_sum':8}
            assert take(D,empty)['degree_sum']==0 and take(D,lone)['isolates']==['A']
            assert take(C,base)=={'component_count':3,'components':[['Shelf','Bracket','Bolt'],['Panel','Trim'],['Spare']],'connected':False}
            assert take(C,empty)=={'component_count':0,'components':[],'connected':False}
            assert take(C,tree)['components']==[['A','B','C','D']]
            z=take(F,base);assert z['cycle_rank']==1 and not z['is_forest'] and not z['is_tree'] and [x['cycle_rank'] for x in z['components']]==[1,0,0]
            assert take(F,tree)['is_tree']
            assert take(F,lone)['is_tree']
            assert take(F,empty)['is_forest'] and not take(F,empty)['is_tree']
            g={'diagram':{'nodes':['A','B','C','D'],'edges':[['B','A'],['D','C']]}}
            assert take(F,g)['is_forest'] and not take(F,g)['is_tree']
            matrix=take(M,base);assert matrix['matrix']==[[0,1,1,0,0,0],[1,0,1,0,0,0],[1,1,0,0,0,0],[0,0,0,0,0,1],[0,0,0,0,0,0],[0,0,0,1,0,0]]
            assert take(R,{'nodes':matrix['nodes'],'matrix':matrix['matrix']})['diagram']=={'nodes':diagram['nodes'],'edges':[['Shelf','Bracket'],['Shelf','Bolt'],['Bracket','Bolt'],['Panel','Trim']]}
            assert take(R,{'nodes':[],'matrix':[]})=={'diagram':{'nodes':[],'edges':[]},'edge_count':0}
            assert take(M,lone)['matrix']==[[0]]
            reversed_diagram={'nodes':list(reversed(diagram['nodes'])),'edges':[list(reversed(e)) for e in reversed(diagram['edges'])]}
            assert take(X,{'before':diagram,'after':reversed_diagram})['unchanged']
            after={'nodes':['Shelf','Bracket','Bolt','Panel','Insert','Trim'],'edges':[['Bracket','Shelf'],['Shelf','Bolt'],['Panel','Trim'],['Insert','Panel']]}
            assert take(X,{'before':diagram,'after':after})=={'added_nodes':['Insert'],'removed_nodes':['Spare'],'added_edges':[['Insert','Panel']],'removed_edges':[['Bolt','Bracket']],'unchanged_nodes':5,'unchanged_edges':3,'unchanged':False}
            assert take(X,{'before':{'nodes':[],'edges':[]},'after':{'nodes':['A'],'edges':[]}})['added_nodes']==['A']
            assert used==names
            for n in names:reject(n,{'extra':True})
            for g in [
                {'nodes':['A','A'],'edges':[]},{'nodes':['A'],'edges':[['A','A']]},{'nodes':['A'],'edges':[['A','B']]},{'nodes':['A','B'],'edges':[['A','B'],['B','A']]},{'nodes':['A','B'],'edges':[['A']]},{'nodes':['A','B'],'edges':[['A','B',1]]},{'nodes':['A','B'],'edges':[['A',2]]},{'nodes':['invalid label'],'edges':[]},{'nodes':['constructor'],'edges':[]},{'nodes':['A']*129,'edges':[]},{'nodes':['A'],'edges':[[]]*513}]:
                reject(D,{'diagram':g})
            for a in [
                {'nodes':['A'],'matrix':[[1]]},{'nodes':['A','B'],'matrix':[[0,1],[0,0]]},{'nodes':['A','B'],'matrix':[[0,True],[True,0]]},{'nodes':['A','B'],'matrix':[[0,2],[2,0]]},{'nodes':['A','B'],'matrix':[[0,1]]},{'nodes':['A','B'],'matrix':[[0,1],[1,0,0]]},{'nodes':['A'],'matrix':[[0.0]]},{'nodes':['A','A'],'matrix':[[0,0],[0,0]]},{'nodes':['V'+str(i) for i in range(34)],'matrix':[[int(i!=j) for j in range(34)] for i in range(34)]}]:reject(R,a)
            reject(C,{'diagram':{'nodes':['A'],'edges':[],'directed':True}})
            reject(X,{'before':diagram,'after':{'nodes':['A'],'edges':[['A','B']]}})
            reject('unknown',{})
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Abstract component diagram calculations; exact known outputs and refusal checks'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
