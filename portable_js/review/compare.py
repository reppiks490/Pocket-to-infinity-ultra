import json,random,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from portable_diagram.diagram_ops import OPERATIONS as diagrams
from portable_transforms.transform_ops import OPERATIONS as tables
r=random.Random(20261230)
cases=[]
def add(tool,args):
    try: expected=(tables|diagrams)[tool](args)
    except ValueError:return
    cases.append([tool,args,expected])
for i in range(160):
    n=r.randrange(1,20);ns=[f'Part{j}' for j in range(n)]
    es=[[ns[a],ns[b]] for a in range(n) for b in range(a+1,n) if r.random()<.24]
    g={'nodes':ns,'edges':es}
    for tool in ('degree_summary','components','forest_summary','adjacency_matrix'):add('diagram.'+tool,{'diagram':g})
    m=diagrams['diagram.adjacency_matrix']({'diagram':g});add('diagram.from_adjacency',{'nodes':m['nodes'],'matrix':m['matrix']})
    add('diagram.compare_structure',{'before':g,'after':{'nodes':ns[::-1],'edges':es[::-1]}})
for i in range(200):
    vs=[r.choice([-1,1])*r.uniform(.5,1)*2.0**r.randrange(-60,35) for _ in range(r.randrange(3,60))]
    # Grouped cumulative and rolling sums, intentionally large dynamic range but ordinary synthetic values.
    table={'headers':['label','value'],'rows':[['A',v] for v in vs]}
    common={'table':table,'group_by':['label'],'measure':'value','output':'summary','missing':'skip'}
    add('table.group_running_sum',common)
    add('table.group_rolling_summary',{**common,'window':r.randrange(1,10),'min_periods':1,'statistic':'mean'})
    add('table.sort_stable',{'table':table,'keys':[{'field':'value','type':'number','direction':'asc','nulls':'last'}]})
r=subprocess.run(['node',str(Path(__file__).with_name('compare.mjs'))],input=json.dumps(cases,allow_nan=False),text=True,capture_output=True,check=True)
print(r.stdout.strip())
if json.loads(r.stdout)['passed']!=len(cases):raise SystemExit(1)
