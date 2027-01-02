"""Fixed L20-V3-A synthetic six-family custody/shape/typed handoff."""
import collections,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PIN_SHA="d878e7f6022c18f262781646c1e5e0aaf74a7e2c1060b481f0b18b2b0b6c11e2"
MAX_INPUT=512*1024
MAX_OUTPUT=4*1024*1024
MAX_FRAMES=200
MAX_FIELDS=32
class Refusal(ValueError):
 def __init__(self,code):self.code=code
def require(ok):
 if not ok:raise RuntimeError("stage invariant")
def stable(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pairs(items):
 d={}
 for k,v in items:
  if k in d:raise Refusal("INVALID_INPUT")
  d[k]=v
 return d
def integer(s):
 if len(s)>17 or abs(int(s))>2**53-1:raise Refusal("INVALID_INPUT")
 return int(s)
def real(s):
 if len(s)>512:raise Refusal("INVALID_INPUT")
 x=float(s)
 if not math.isfinite(x):raise Refusal("INVALID_INPUT")
 return x
def nonfinite(s):raise Refusal("INVALID_INPUT")
def parse(raw):
 return json.loads(raw,object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=nonfinite)
def pinned():
 file=HERE/"SOURCE_PINS.json";raw=file.read_bytes()
 require(sha(raw)==PIN_SHA)
 m=json.loads(raw);expected={"portable_lattice/l01/schema_drift.py","portable_lattice/l06/missingness.py","portable_lattice/l13/dictionary_renderer.py","portable_lattice/l14/inert_table.py","portable_lattice/l16/quarantine.py","portable_lattice/l01/e02/quality_handoff.py","portable_lattice/l15/nested_shape.py"}
 require(set(m["files"])==expected)
 for n,p in m["files"].items():
  f=ROOT/n
  require(f.is_file() and f.resolve()==f and f.stat().st_size==p["bytes"])
  b=f.read_bytes();require(sha(b)==p["sha256"] and git(b)==p["git_blob"])
 return m
def path_of(raw):
 if type(raw) is not list or not 1<=len(raw)<=24:raise Refusal("PROJECTION_INVALID_MAPPING")
 out=[]
 for seg in raw:
  if type(seg) is not dict or len(seg)!=1:raise Refusal("PROJECTION_INVALID_MAPPING")
  k,v=next(iter(seg.items()))
  if k=="key" and type(v) is str and len(v.encode("utf-8","strict"))<=128:pass
  elif k=="index" and type(v) is int and 0<=v<1000:pass
  else:raise Refusal("PROJECTION_INVALID_MAPPING")
  out.append((k,v))
 if out[0][0]!="key":raise Refusal("PROJECTION_INVALID_MAPPING")
 return tuple(out)
def label_path(path):return [{k:v} for k,v in path]
def mappings(fields):
 if type(fields) is not list or not 1<=len(fields)<=MAX_FIELDS:raise Refusal("PROJECTION_INVALID_MAPPING")
 paths={};names=set();contracts=[]
 for f in fields:
  if type(f) is not dict or not {"name","path","type","description","required"}<=set(f)<={"name","path","type","description","required","unit"}:raise Refusal("PROJECTION_INVALID_MAPPING")
  n=f["name"]
  if type(n) is not str or not n or len(n.encode("utf-8","strict"))>128 or n in names:raise Refusal("PROJECTION_COLLISION")
  p=path_of(f["path"])
  if any(p[:len(q)]==q or q[:len(p)]==p for q in paths):raise Refusal("PROJECTION_COLLISION")
  # Distinct typed siblings may not demand conflicting container kinds under a common prefix.
  for q in paths:
   for i,(x,y) in enumerate(zip(p,q)):
    if x!=y:
     if x[0]!=y[0]:raise Refusal("PROJECTION_COLLISION")
     break
  paths[p]=n;names.add(n);contracts.append({k:v for k,v in f.items() if k!="path"})
 return paths,contracts
def kind(v):
 return {type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string",list:"array",dict:"object"}[type(v)]
def walk(v,p,leaves,counts):
 t=kind(v);counts.setdefault(p,collections.Counter())[t]+=1
 if t in ("object","array"):
  if not v:counts[p]["empty_"+t+"s"]+=1
  if not v and p:raise Refusal("PROJECTION_EMPTY_CONTAINER")
  if t=="object":
   for k,x in v.items():walk(x,p+(("key",k),),leaves,counts)
  else:
   for i,x in enumerate(v):walk(x,p+(("index",i),),leaves,counts)
 else:leaves[p]=v
def rebuild(items):
 if not items:return {}
 def tree(seq):
  leaf=[v for p,v in seq if not p]
  if leaf:
   require(len(seq)==len(leaf)==1);return leaf[0]
  groups={}
  for p,v in seq:groups.setdefault(p[0],[]).append((p[1:],v))
  tags={tag for tag,_ in groups};require(len(tags)==1)
  if tags=={"key"}:return {k:tree(v) for (_,k),v in groups.items()}
  require(tags=={"index"})
  ordered=sorted(groups,key=lambda t:t[1])
  require([i for _,i in ordered]==list(range(len(ordered))))
  return [tree(groups[k]) for k in ordered]
 return tree(items)
def project(docs,paths):
 rows=[];counts={}
 for doc in docs:
  if type(doc) is not dict:raise Refusal("PROJECTION_EXPECTED_OBJECT")
  leaves={};walk(doc,(),leaves,counts)
  if not set(leaves)<=set(paths):raise Refusal("PROJECTION_UNMAPPED_LEAF")
  row={paths[p]:v for p,v in leaves.items()}
  reconstructed=rebuild([(p,row[n]) for p,n in paths.items() if n in row])
  require(stable(reconstructed)==stable(doc))
  rows.append(row)
 return rows,counts
def receipt(inp,out,disclosed=True,result=None,format="canonical_json"):
 raw=inp if type(inp) is bytes else stable(inp)
 shown=out if disclosed else result
 return {"input_sha256":sha(raw),"input_format":format,"output_sha256":sha(stable(out)),"output_disclosed":disclosed,"result_sha256":sha(stable(shown)),"result":shown}
def frames(text,quarantine):
 if type(text) is not str:raise Refusal("INVALID_INPUT")
 b=text.encode("utf-8","strict");r=quarantine(b)
 parts=b.split(b"\n");lines=[x+b"\n" for x in parts[:-1]]+([parts[-1]] if parts[-1] else [])
 merged=sorted(r["accepted"]+r["rejected"],key=lambda x:x["line"])
 require(r["input_sha256"]==sha(b) and len(lines)==len(merged)==r["counts"]["lines"] and len(r["accepted"])==r["counts"]["accepted"] and len(r["rejected"])==r["counts"]["rejected"])
 require(all(x["line"]==i and x["sha256"]==sha(line) for i,(x,line) in enumerate(zip(merged,lines),1)))
 if r["rejected"] or any(set(x["record"])!={"document_json"} or type(x["record"]["document_json"]) is not str for x in r["accepted"]):raise Refusal("QUARANTINE_STRICT_REFUSAL")
 if len(r["accepted"])>MAX_FRAMES:raise Refusal("INVALID_INPUT")
 docs=[]
 for x in r["accepted"]:
  try:doc=parse(x["record"]["document_json"])
  except (ValueError,OverflowError,RecursionError):raise Refusal("INVALID_INNER_JSON") from None
  if type(doc) is not dict:raise Refusal("PROJECTION_EXPECTED_OBJECT")
  docs.append(doc)
 return docs,receipt(b,r,False,{"counts":r["counts"],"accepted_lines":[{"line":x["line"],"sha256":x["sha256"]} for x in r["accepted"]],"parsed_documents_sha256":sha(stable(docs))},format="utf8_framed_jsonl")
def shape_check(shape,bc,ac,b,a):
 require(shape["documents_before"]==len(b) and shape["documents_after"]==len(a))
 require(shape["nodes_before"]==sum(sum(v for k,v in x.items() if not k.startswith("empty_")) for x in bc.values()))
 require(shape["nodes_after"]==sum(sum(v for k,v in x.items() if not k.startswith("empty_")) for x in ac.values()))
 observed={}
 for r in shape["paths"]:
  p=tuple(next(iter(seg.items())) for seg in r["path"]);require(p not in observed);observed[p]=r
 require(set(observed)==set(bc)|set(ac)|{()})
 for p,r in observed.items():
  for side,c,n in (("before",bc,len(b)),("after",ac,len(a))):
   x=c.get(p,{});types={k:v for k,v in x.items() if not k.startswith("empty_")};present=sum(types.values())
   require(r[side]=={"types":types,"present":present,"absent":n-present,"empty_objects":x.get("empty_objects",0),"empty_arrays":x.get("empty_arrays",0)})
def transport(rows,columns,paths,docs,encode,decode):
 headers=[tag+name for name in columns for tag in ("present:","value:")]
 table={"headers":headers,"rows":[[x for n in columns for x in (n in row,row.get(n))] for row in rows]}
 try:encoded=encode(table)
 except ValueError:raise Refusal("TRANSPORT_DOMAIN_REFUSAL") from None
 decoded=decode(**encoded)
 require(stable(decoded)==stable(table) and encoded["manifest"]["table_sha256"]==sha(stable(table)) and encoded["manifest"]["transport_sha256"]==sha(encoded["transport"].encode("ascii")))
 back=[]
 for vals in decoded["rows"]:
  require(len(vals)==2*len(columns));row={}
  for i,n in enumerate(columns):
   present,v=vals[2*i:2*i+2];require(type(present) is bool and (present or v is None))
   if present:row[n]=v
  back.append(row)
 require(stable(back)==stable(rows))
 restored=[rebuild([(p,row[n]) for p,n in paths.items() if n in row]) for row in back]
 require(stable(restored)==stable(docs))
 return receipt(table,encoded),receipt(encoded,decoded,False,{"table_sha256":sha(stable(decoded)),"restored_documents_sha256":sha(stable(restored)),"row_count":len(restored)})
def run(raw):
 if len(raw)>MAX_INPUT:raise Refusal("INVALID_INPUT")
 q=parse(raw.decode("utf-8","strict"))
 if type(q) is not dict or set(q)!={"before_jsonl","after_jsonl","fields"}:raise Refusal("INVALID_INPUT")
 pin=pinned();sys.path.insert(0,str(ROOT))
 from portable_lattice.l16.quarantine import quarantine
 from portable_lattice.l15.nested_shape import compare as shape_compare
 from portable_lattice.l01.schema_drift import compare
 from portable_lattice.l06.missingness import report
 from portable_lattice.l13.dictionary_renderer import render
 from portable_lattice.l14.inert_table import encode,decode
 from portable_lattice.l01.e02.quality_handoff import _schema_invariants,_missing_invariants,_dictionary_invariants
 paths,fields=mappings(q["fields"]);columns=[f["name"] for f in fields]
 b,qb=frames(q["before_jsonl"],quarantine);a,qa=frames(q["after_jsonl"],quarantine)
 shape=shape_compare(b,a,"documents")
 bf,bc=project(b,paths);af,ac=project(a,paths);shape_check(shape,bc,ac,b,a)
 mapping=[{"path":label_path(p),"name":n} for p,n in paths.items()]
 schema=compare(bf,af);_schema_invariants(schema,bf,af)
 # Cross-stage typed path counts must equal flat schema counts, not just row counts.
 sf={x["field"]:x for x in schema["fields"]}
 for p,n in paths.items():
  for side,c,num in (("before",bc,len(b)),("after",ac,len(a))):
   types=dict(c.get(p,{}));null=types.pop("null",0);present=null+sum(types.values())
   actual=sf.get(n,{}).get(side,{"present":0,"absent":num,"null":0,"types":{}})
   require((actual["present"],actual["absent"],actual["null"],actual["types"])==(present,num-present,null,types))
 missing=report(af,columns);_missing_invariants(missing,schema,columns,af)
 dictionary=render(fields,missing["column_counts"]);_dictionary_invariants(dictionary,fields,missing["column_counts"])
 eb,db=transport(bf,columns,paths,b,encode,decode);ea,da=transport(af,columns,paths,a,encode,decode)
 result={"schema":"pocket.lattice.l20.v3-a.compositional_acceptance.v1","request_sha256":sha(raw),"source_pin_manifest_sha256":PIN_SHA,"coverage":{"executed_families":["L16","L15","L01","L06","L13","L14"],"executed_count":6,"portfolio_total":19,"unexecuted_families":["L02","L03","L04","L05","L07","L08","L09","L10","L11","L12","L17","L18","L19"],"empty_before":not b,"empty_after":not a,"external_completeness_verified":False},"verification":{"projection_exact_roundtrip":True,"typed_shape_counts_match_schema":True,"inert_roundtrip_exact":True,"quarantine_line_hashes_verified":True,"missingness_schema_counts_match":True,"dictionary_count_and_artifact_hashes_verified":True},"stages":{"quarantine_before":qb,"quarantine_after":qa,"shape":receipt({"before":b,"after":a,"mode":"documents"},shape),"project_before":receipt({"documents":b,"mapping":mapping},bf,False,{"row_count":len(bf),"mapping":mapping}),"project_after":receipt({"documents":a,"mapping":mapping},af,False,{"row_count":len(af),"mapping":mapping}),"schema":receipt({"before":bf,"after":af},schema),"missingness":receipt({"rows":af,"columns":columns},missing),"dictionary":receipt({"fields":fields,"column_counts":missing["column_counts"]},dictionary),"inert_before":eb,"inert_before_decode":db,"inert_after":ea,"inert_after_decode":da},"scope":"synthetic framed JSONL only; inert transport is reversible and not private; no actual source completeness, contract type verification, host or production claim"}
 if len(stable(result))>MAX_OUTPUT:raise Refusal("OUTPUT_LIMIT")
 return result
def main():
 try:r=run(sys.stdin.buffer.read(MAX_INPUT+1));sys.stdout.buffer.write(stable(r)+b"\n")
 except Refusal as e:sys.stderr.buffer.write(stable({"error":e.code})+b"\n");return 2
 except (ValueError,UnicodeError,OverflowError,RecursionError):sys.stderr.buffer.write(b'{"error":"INVALID_INPUT"}\n');return 2
 except (RuntimeError,OSError,ImportError,KeyError,TypeError):sys.stderr.buffer.write(b'{"error":"INTEGRITY_FAILURE"}\n');return 2
 return 0
if __name__=="__main__":raise SystemExit(main())
