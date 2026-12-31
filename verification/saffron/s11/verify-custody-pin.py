"""Compare an embedded source literal to the independently pinned original; never import either."""
import ast, hashlib, json, platform
from pathlib import Path
def digest(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
wrapper=Path("byte_custody.py").read_bytes()
original=Path("csvqa.py").read_bytes()
tree=ast.parse(wrapper)
fields={}
for statement in tree.body:
    if isinstance(statement,ast.Assign) and len(statement.targets)==1 and isinstance(statement.targets[0],ast.Name) and statement.targets[0].id in {"SOURCE_COMMIT","SOURCE_SHA","PINNED_SOURCE"}:
        name=statement.targets[0].id
        assert name not in fields
        assert isinstance(statement.value,ast.Constant) and isinstance(statement.value.value,str)
        fields[name]=statement.value.value
embedded=fields["PINNED_SOURCE"].encode()
cases=[]
def check(name,exp,actual):
    assert exp==actual,(name,exp,actual)
    cases.append(dict(id=name,expected=exp,actual=actual,status="STATIC_PASS"))
check("exact-original-blob","d627da542843e8cf42e9805be3da34584a3da497",gitblob(original))
check("exact-wrapper-blob","0840a8e698d2dcba2e94054de07585382de0e00f",gitblob(wrapper))
check("declared-original-pin","9f03f870f02a94baad9d2fe17551c56dd4c88e84",fields["SOURCE_COMMIT"])
check("literal-identical-to-original",True,original==embedded)
check("declared-hash-original","2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14",digest(original))
check("declared-hash-literal",fields["SOURCE_SHA"],digest(embedded))
check("negative-changed-byte-digest",False,digest(embedded+b"\n")==fields["SOURCE_SHA"])
print(json.dumps(dict(wrapper_pin="450c151c712df380ad640618a919c1db3fe321cf",wrapper_sha256=digest(wrapper),original_pin=fields["SOURCE_COMMIT"],original_sha256=digest(original),original_bytes=len(original),python=platform.python_version(),cases=cases,limits="Static AST literal comparison and hash only; neither target imported, compiled for execution, or invoked. Byte custody runtime, parsing scope, EOF, input authenticity and deployment not verified."),indent=2,sort_keys=True))
