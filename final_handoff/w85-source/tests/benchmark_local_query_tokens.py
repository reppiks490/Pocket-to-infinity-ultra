"""Synthetic benchmark; argv: exact parent source dir, exact candidate source dir."""
import importlib.util,sys,time,json,random,statistics
from pathlib import Path
from unittest.mock import patch
base=Path(sys.argv[1]).resolve();new=Path(sys.argv[2]).resolve();sys.path.insert(0,str(base))
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=load('old_pocket',base/'pocket.py');new=load('new_pocket',new/'pocket.py')
rng=random.Random(7002);tools=[{'id':'ultra.'+rng.choice(['vector','matrix','other'])+'.'+str(i),'title':rng.choice(['Vector matrix','VECTOR','Matrix','Other'])+' fixture '*8}for i in range(10000)];q=' '.join(['vector']*585);assert len(q)<=4096
runs=[]
for _ in range(3):
 row={};answers=[]
 for label,m in [('baseline',old),('candidate',new)]:
  with patch.object(m.core,'manifest',return_value={'tools':tools,'digest':'a'*64}):
   t=time.perf_counter();a=m.local_rows(q);row[label]=(time.perf_counter()-t)*1000
  answers.append([{k:v for k,v in x.items() if k not in ('local_discovery_rank','local_discovery_basis')}for x in a])
 assert answers[0]==answers[1];row['results']=len(answers[0]);runs.append(row)
print(json.dumps({'descriptors':len(tools),'query_chars':len(q),'token_count':585,'distinct_tokens':1,'runs':runs,'ratio':statistics.median(x['baseline']for x in runs)/statistics.median(x['candidate']for x in runs)},sort_keys=True))
