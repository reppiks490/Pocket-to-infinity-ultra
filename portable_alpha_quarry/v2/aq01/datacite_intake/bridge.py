"""Fixed bridge: narrowly scoped DOI normalization before dossier structural matching."""
import copy,hashlib,json,pathlib,re,sys
MAX_BYTES=1048576
NORMALIZER_SHA="538459cd2cda2749c8302ff96efd5dbd8a552a60703fd085fa02376b9fb3a28e"
DOSSIER_SHA="16a6d2f0aa74c4709038beed36dcef71a5d397b986db3f1a2005415db251c948"
class Refusal(ValueError):
    def __init__(self,code,location=None):
        self.code=code;self.location=location
def fail(code="invalid_request",location=None):raise Refusal(code,location)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def pin(b,digest,name):
    if type(b) is not bytes or len(b)>32768 or hashlib.sha256(b).hexdigest()!=digest:fail("dependency_pin")
    # Exactly one of two immutable reviewed modules, never caller-selected code.
    ns={"__name__":name}
    exec(compile(b,name+".py","exec"),ns)
    return ns
def fixed_dependencies():
    p=pathlib.Path(__file__).resolve().parent
    def read(name):
        with (p/name).open("rb") as f:return f.read(32769)
    return read("normalize_doi.py"),read("dossier.py")
def bridge(req,normalizer_bytes,dossier_bytes):
    n=pin(normalizer_bytes,NORMALIZER_SHA,"pinned_normalizer")
    d=pin(dossier_bytes,DOSSIER_SHA,"pinned_dossier")
    if type(req) is not dict or set(req)!={"records","claims"}:fail()
    r=copy.deepcopy(req)
    if type(r["records"]) is not list or len(r["records"])>256 or type(r["claims"]) is not list or not 1<=len(r["claims"])<=128:fail()
    receipts=[];total=0
    def transform(ref,where,nullable=False):
        if ref is None and nullable:return
        if type(ref) is not dict or set(ref)!={"scheme","value"}:fail()
        if ref["scheme"]!="doi":return
        if type(ref["value"]) is not str:fail("doi_normalization_refused",where)
        output=n["normalize"](ref["value"])
        if not output["supported"]:fail("doi_normalization_refused",where)
        canonical=output["doi"]
        if type(canonical) is not str or not d["DOI"].fullmatch(canonical):fail("dossier_doi_subset",where)
        ref["value"]=canonical
        receipts.append({"location":where,"canonical_doi":canonical})
    for i,row in enumerate(r["records"]):
        if type(row) is not dict or "identity" not in row:fail()
        transform(row["identity"],{"record_index":i},True)
    for i,c in enumerate(r["claims"]):
        if type(c) is not dict or type(c.get("references")) is not list or len(c["references"])>64:fail()
        total+=len(c["references"])
        if total>4096:fail()
        for j,ref in enumerate(c["references"]):
            transform(ref,{"claim_index":i,"reference_index":j})
    try:out=d["build"](r)
    except (ValueError,TypeError,UnicodeError,RecursionError):fail()
    return {"dossier":out,"normalization_receipt":{"occurrences":receipts,"normalizer_sha256":NORMALIZER_SHA,"dossier_sha256":DOSSIER_SHA,"scope":"exact pinned normalization then structural matching; no DOI registration, source or rights verification"}}
def main(deps=None):
    try:
        b=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(b)>MAX_BYTES:fail()
        req=json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail())
        if deps is None:deps=fixed_dependencies()
        print(json.dumps(bridge(req,*deps),ensure_ascii=True,separators=(",",":")));return 0
    except Refusal as e:
        err={"error":e.code}
        if e.location is not None:err["location"]=e.location
        print(json.dumps(err));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,OSError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
