"""Independent bounded sparse rational run verification; supplied literals only."""
import random,json,math
from fractions import Fraction as F
from sparse_run_length import sparse
rng=random.Random(5901);fields=0
pool=[({},None,"absent"),({"value":None},None,"null"),({"value":" "},None,"blank"),({"value":True},None,"invalid"),({"value":"bad"},None,"invalid"),({"value":"0"},F(0),"observed"),({"value":"-0"},F(0),"observed"),({"value":"2/2"},F(1),"observed"),({"value":"1.0"},F(1),"observed"),({"value":"-1/3"},F(-1,3),"observed"),({"value":"999999999999.999999999999"},F("999999999999.999999999999"),"observed")]
for k in range(192):
 n=256 if k<32 else rng.randrange(1,257)
 fixtures=[rng.choice(pool) for _ in range(n)];z=sparse({"positions":[a for a,_,_ in fixtures]});values=[b for _,b,_ in fixtures]
 starts=[i for i,v in enumerate(values) if v is not None and (i==0 or values[i-1]!=v)]
 runs=[]
 for i in starts:
  j=i+1
  while j<n and values[j]==values[i]:j+=1
  runs.append({"start":i,"end":j,"length":j-i,"value":str(values[i])})
 assert z["observed_runs"]==runs
 known=[i for i in range(n-1) if values[i] is not None and values[i+1] is not None]
 assert z["known_adjacent_edges"]==len(known)
 assert z["known_transitions"]==(sum(values[i]!=values[i+1] for i in known) if known else None)
 assert F(z["coverage"])==F(sum(x is not None for x in values),n)
 assert z["counts"]=={s:sum(x[2]==s for x in fixtures) for s in ("absent","null","blank","invalid","observed")}
 for i,(_,v,s) in enumerate(fixtures):
  assert z["records"][i]["state"]==s and z["records"][i]["value"]==(str(v) if v is not None else None)
  fields+=2
 fields+=5
print(json.dumps({"cases":192,"field_checks":fields,"scope":"bounded scalar observation states only; no gap bridging or inferred data","mismatches":0}))
