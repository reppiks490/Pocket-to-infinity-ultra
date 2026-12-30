"""Independent reference semantics and bounded-cache controls."""
import gzip,json,tempfile,unittest
from pathlib import Path
from offline_catalog import Catalog
from inventory_index import index_registry
from pocket_executor import digest
from unittest.mock import patch

def reference(c,a):
 q=a["query"].casefold();rows=[]
 for k,records in c.groups.items():
  if a["kind"] not in ("any",k):continue
  for row in records:
   if not isinstance(row,dict):continue
   label=next((row.get(x) for x in ("name","title","id","full_name","repo","repository","repo_id","slug","skill","plugin_id") if isinstance(row.get(x),str)),"")
   if not label:continue
   desc=json.dumps(row,ensure_ascii=False).casefold()
   score=0 if label.casefold()==q else 1 if q in label.casefold() else 2 if q in desc else None
   if score is not None:rows.append((score,k,label,row))
 rows.sort(key=lambda r:r[:3])
 if a["operation"]=="get":rows=[r for r in rows if r[0]==0][:1]
 else:rows=rows[:a.get("limit",1)]
 bound=100000 if a["operation"]=="get" else 1600
 return [{"kind":k,"name":n,"record":{key:(v[:bound]+"…" if isinstance(v,str) and len(v)>bound else v) for key,v in row.items()}} for _,k,n,row in rows]

class PerformanceControls(unittest.TestCase):
 def test_actual_catalog_differential(self):
  c=Catalog(Path(__file__).resolve().parent.parent/"remote-registry.json.gz")
  for k,q in [("any","agent"),("tool","github"),("skill","python"),("any","日本語"),("any","unknown-314159"),("any","")]:
   for op in ["get","search"]:
    a=dict(kind=k,query=q,operation=op,limit=20)
    self.assertEqual(c.search(a)["records"],reference(c,a))
  before=c._search_bytes
  for i in range(5):c.search(dict(kind="any",query="query-fixture-"+str(i),operation="search",limit=1))
  self.assertLessEqual(c._search_bytes,24*1024*1024)
  self.assertEqual(c._search_bytes,before)
 def test_stable_tie_casefold_and_budget(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"r.gz"
   d={"name":"test","version":"test","actions":[{"name":"Straße","description":"a"},{"name":"same","description":"first alpha"},{"name":"same","description":"second alpha"},{"name":"x","description":"a"*2000}]}
   with gzip.open(p,"wt") as f:json.dump(d,f)
   c=Catalog(p);c._search_bytes=24*1024*1024
   for q in ["same","strasse","alpha","a",""]:
    for op in ["get","search"]:
     a=dict(kind="any",query=q,operation=op,limit=4)
     self.assertEqual(c.search(a)["records"],reference(c,a))
   self.assertTrue(all(r[4] is None for rows in c._search_index.values() for r in rows))
 def test_historical_pagination_hashes_only_page(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"r.gz"
   with gzip.open(p,"wt") as f:json.dump({"inventory":{"tables":{"b":{"rows":[{"v":i} for i in range(5)]},"a":{"rows":[{"v":i} for i in range(9)]}}}},f)
   with patch("inventory_index.digest",wraps=digest) as calls:
    r=index_registry(p,offset=7,limit=4)
    self.assertEqual(calls.call_count,4);self.assertEqual(r["matched"],14);self.assertEqual(r["next_offset"],11)
    self.assertEqual([(x["table"],x["row"]) for x in r["results"]],[("a",8),("a",9),("b",1),("b",2)])
    self.assertEqual(r["results"][0]["row_sha256"],digest({"v":7}))
    calls.reset_mock();r=index_registry(p,offset=100,limit=2)
    self.assertEqual(calls.call_count,0);self.assertEqual(r["matched"],14);self.assertEqual(r["results"],[]);self.assertIsNone(r["next_offset"])
