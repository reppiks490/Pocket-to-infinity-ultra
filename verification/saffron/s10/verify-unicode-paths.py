import hashlib,json,platform,unicodedata
from pathlib import Path
from portable_lattice.l15.wildcard.wildcard_shape import compare,decode
p=Path(__file__).parent
def sha(name):return hashlib.sha256((p/name).read_bytes()).hexdigest()
keys=["é","e\u0301","👩‍🔬","👩🔬","שלום","שָׁלוֹם","☀","☀️"]
before=[{"items":[{k:None for k in keys},{k:0 for k in keys[:4]}]},{"items":[{keys[1]:False}]}]
after=[{"items":[{keys[0]:0,keys[1]:False,keys[2]:None,keys[7]:"x"}]}]
def project(o,keys):
 result=[]
 for k in keys:
  t=next(x for x in o["paths"] if x["path"]==[{"key":"items"},{"any_index":True},{"key":k}])
  result.append({"key":k,"before":[t["before"]["occurrences"],t["before"]["documents_present"],t["before"]["types"]],"after":[t["after"]["occurrences"],t["after"]["documents_present"],t["after"]["types"]],"change":t["presence_change"]})
 return result
want=[]
for i,k in enumerate(keys):
 b=[(3 if i==1 else 2),2 if i==1 else 1,{"null":1,"integer":1,**({"boolean":1} if i==1 else {})}] if i<4 else [1,1,{"null":1}]
 a={0:[1,1,{"integer":1}],1:[1,1,{"boolean":1}],2:[1,1,{"null":1}],7:[1,1,{"string":1}]}.get(i,[0,0,{}])
 want.append({"key":k,"before":b,"after":a,"change":"observed_on_both_sides" if a[0] else "removed"})
args={"before":before,"after":after,"mode":"documents"}
got=project(compare(**args),keys);assert got==want,(got,want)
rows=[{"id":"literal-combining-zwj-variation-rtl-keys","args":args,"expected":want,"actual":got,"pass_":True}]
reversed_before=[{"items":list(reversed(d["items"]))} for d in before]
a=project(compare(reversed_before,after,"documents"),keys);assert a==want
rows.append({"id":"array-reorder-preserves-literal-path-counts","args":{"before":reversed_before,"after":after,"mode":"documents"},"expected":want,"actual":a,"pass_":True})
assert len(set(unicodedata.normalize("NFC",k) for k in keys))<len(keys)
for count,expect in [(32,"accepted"),(33,"refused")]:
 k="🪴"*count;args={"before":{"items":[{k:None}]},"after":{},"mode":"value"}
 try:
  r=compare(**args)
  assert any(x["path"]==[{"key":"items"},{"any_index":True},{"key":k}] for x in r["paths"]);a="accepted"
 except ValueError:a="refused"
 assert a==expect
 rows.append({"id":f"literal-key-{len(k.encode('utf8'))}-bytes","args":args,"expected":expect,"actual":a,"pass_":True})
raw=b'{"before":{"\\u00e9":1,"\\u00e9":2},"after":null,"mode":"value"}'
try:decode(raw);a="accepted"
except ValueError:a="refused"
assert a=="refused";rows.append({"id":"exact-duplicate-escape-refused","args":{"utf8":raw.decode()},"expected":"refused","actual":a,"pass_":True})
print(json.dumps({"target_commit":"ccdb5406ccb59adf057a08ba66aa5d405e586bcd","target_sha256":sha("portable_lattice/l15/wildcard/wildcard_shape.py"),"dependency_sha256":sha("portable_lattice/l15/nested_shape.py"),"python":platform.python_version(),"unicode_version":unicodedata.unidata_version,"cases":rows,"passed":len(rows),"scope":"Actual isolated typed wildcard-path Unicode identity checks, no glyph/grapheme segmentation, visual bidi, normalization or scalar meaning claim. NFC-normalizing keys would collapse distinct records."},indent=2))
