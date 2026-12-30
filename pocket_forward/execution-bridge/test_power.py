"""Independent closed-form cases; 26 operations, 64 distinct positive inputs each."""
import unittest,json,math
from pathlib import Path
from pocket_executor import Executor
from test_expansion import compare
CASES=Path(__file__).with_name("power-cases.json")
def cases():
 out=[]
 def add(r,a,e=None,status="EXECUTED"):out.append({"id":f"{r}-{len(out):04}","route":r,"args":a,"expected":e,"status":status})
 for n in range(1,65):
  add("math.cumulative",{"values":[n,2,-n]},{"values":[n,n+2,2]})
  add("math.moving_average",{"values":[n,n+2,n+4,n+6],"window":2},{"values":[n+1,n+3,n+5]})
  add("math.ema",{"values":[n,n+4,n+8],"alpha":0.5},{"values":[n,n+2,n+5]})
  add("math.normalize",{"values":[n,n+2,n+8]},{"values":[0,0.25,1]})
  add("math.zscore",{"values":[n-1,n+1]},{"values":[-1,1]})
  add("math.covariance",{"x":[n,n+2],"y":[3*n,3*n+6]},{"covariance":3})
  add("math.dot",{"x":[n,2,-n],"y":[3,4,1]},{"value":2*n+8})
  add("math.matrix_multiply",{"left":[[n,2],[3,4]],"right":[[1,0],[2,n]]},{"matrix":[[n+4,2*n],[11,4*n]]})
  add("math.drawdown",{"values":[100+n,100+n+20,100+n+10,100+n+30]},{"values":[0,0,-10/(120+n),0],"maximum_drawdown":10/(120+n)})
  add("math.lag",{"values":[n,n+1,n+2],"period":1},{"values":[None,n,n+1]})
  add("math.difference",{"values":[n,2*n,3*n],"period":1},{"values":[n,n]})
  add("math.rolling_minmax",{"values":[n+3,n,n+2],"window":2},{"minimum":[n,n],"maximum":[n+3,n+2]})
  add("math.weighted_mean",{"values":[n,n+4],"weights":[1,3]},{"mean":n+3})
  add("math.rank",{"values":[n+3,n,n+3,n+1]},{"ranks":[3.5,1,3.5,2]})
  add("data.select",{"rows":[{"id":n,"x":2,"y":3}],"keys":["id","y"]},{"rows":[{"id":n,"y":3}]})
  add("data.filter",{"rows":[{"k":n,"x":1},{"k":n+1},{"k":n,"x":2}],"key":"k","equals":n},{"rows":[{"k":n,"x":1},{"k":n,"x":2}]})
  add("data.sort",{"rows":[{"k":n+2},{"k":n},{"k":n+1}],"key":"k","descending":False},{"rows":[{"k":n},{"k":n+1},{"k":n+2}]})
  add("data.aggregate",{"rows":[{"k":"a","v":n},{"k":"b","v":2},{"k":"a","v":3}],"group":"k","value":"v"},{"groups":[{"key":"a","count":2,"sum":n+3,"mean":(n+3)/2},{"key":"b","count":1,"sum":2,"mean":2}]})
  add("data.csv_parse",{"text":f'id,label\r\n{n},"a,b"\r\n{n+1},"say ""hi"""\r\n'},{"rows":[{"id":str(n),"label":"a,b"},{"id":str(n+1),"label":'say "hi"'}],"columns":["id","label"]})
  add("data.csv_render",{"rows":[{"id":n,"label":"a,b"},{"id":n+1,"label":'say "hi"'}],"columns":["id","label"]},{"text":f'id,label\n{n},"a,b"\n{n+1},"say ""hi"""\n'})
  add("data.pivot",{"rows":[{"r":"a","c":"x","v":n},{"r":"a","c":"y","v":2},{"r":"b","c":"x","v":3}],"row":"r","column":"c","value":"v"},{"rows":[{"key":"a","values":{"x":n,"y":2}},{"key":"b","values":{"x":3}}]})
  add("data.unpivot",{"rows":[{"id":n,"x":2,"y":3}],"id_key":"id","columns":["x","y"]},{"rows":[{"key":n,"column":"x","value":2},{"key":n,"column":"y","value":3}]})
  add("text.find",{"text":"x"*n+"ab"+"x"*n+"ab","query":"ab"},{"positions":[n,2*n+2]})
  add("text.replace",{"text":"a"*n+"z","old":"a","new":"b","limit":1},{"text":"b"+"a"*(n-1)+"z","replaced":1})
  add("text.ngrams",{"text":"a"*n+"bc","n":2},{"grams":[{"gram":"aa","count":n-1},{"gram":"ab","count":1},{"gram":"bc","count":1}] if n>1 else [{"gram":"ab","count":1},{"gram":"bc","count":1}]})
  add("graph.toposort",{"nodes":["a"+str(n),"b","c"],"edges":[["a"+str(n),"b"],["b","c"]]},{"order":["a"+str(n),"b","c"]})
 invalid={
 "math.cumulative":{"values":[]}, "math.moving_average":{"values":[1],"window":2},"math.ema":{"values":[1],"alpha":0},
 "math.normalize":{"values":[1,1]},"math.zscore":{"values":[2]},"math.covariance":{"x":[1],"y":[1,2]},"math.dot":{"x":[1,2],"y":[3]},
 "math.matrix_multiply":{"left":[[1,2]],"right":[[1]]},"math.drawdown":{"values":[0]},"math.lag":{"values":[1],"period":2},
 "math.difference":{"values":[1],"period":1},"math.rolling_minmax":{"values":[1],"window":0},"math.weighted_mean":{"values":[1],"weights":[0]},"math.rank":{"values":[True]},
 "data.select":{"rows":[{"x":1}],"keys":["y"]},"data.filter":{"rows":[{}],"key":"x","equals":1},"data.sort":{"rows":[{"k":"a"},{"k":1}],"key":"k","descending":False},
 "data.aggregate":{"rows":[{"k":"a","v":"x"}],"group":"k","value":"v"},"data.csv_parse":{"text":"a,a\n1,2"}, "data.csv_render":{"rows":[{"a":{}}],"columns":["a"]},
 "data.pivot":{"rows":[{"r":"a","c":"x","v":1},{"r":"a","c":"x","v":2}],"row":"r","column":"c","value":"v"},
 "data.unpivot":{"rows":[{"id":1}],"id_key":"id","columns":["x"]},"text.find":{"text":"abc","query":""},"text.replace":{"text":"abc","old":"","new":"x","limit":1},"text.ngrams":{"text":"a","n":0},"graph.toposort":{"nodes":["a","b"],"edges":[["a","b"],["b","a"]]}}
 for r,a in invalid.items():add(r,a,status="REFUSED");add(r,{},status="REFUSED")
 return out
if not CASES.exists():CASES.write_text(json.dumps(cases(),separators=(",",":"),ensure_ascii=False)+"\n")
class PowerCases(unittest.TestCase):pass
def case(c):
 def t(self):
  r=Executor().run(c["route"],c["args"],"execute");self.assertEqual(r["status"],c["status"],r)
  if c["status"]=="EXECUTED":compare(self,r["result"],c["expected"])
  else:self.assertFalse(r["attempted"])
 return t
for c in json.loads(CASES.read_text()):setattr(PowerCases,"test_"+c["id"].replace(".","_").replace("-","_"),case(c))
