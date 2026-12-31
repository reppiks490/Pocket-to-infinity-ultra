"""Fixed reviewed DataCite receipt -> dossier intake composition, offline only."""
import hashlib,json,pathlib,sys
MAX_BYTES=1048576
PINS={"bridge.py":"91e2b84f1ff0686864cd6cdc776e2a27f9e338ce48ecac8605a82dad8c296ad9","datacite_receipt.py":"dfd9787ee75f0a7ce8b405925463e7b4ffd63c6839aefcbd76410cc1c695c985","dossier.py":"16a6d2f0aa74c4709038beed36dcef71a5d397b986db3f1a2005415db251c948","normalize_doi.py":"538459cd2cda2749c8302ff96efd5dbd8a552a60703fd085fa02376b9fb3a28e"}
class Refusal(ValueError):
    def __init__(self,code,index=None):self.code=code;self.index=index
def fail(code="invalid_request",index=None):raise Refusal(code,index)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def canonical(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
def fixed():
    if "DEPS" in globals():return {k:v.encode() for k,v in DEPS.items()}
    p=pathlib.Path(__file__).resolve().parent
    out={}
    for k in PINS:
        with (p/k).open("rb") as f:out[k]=f.read(32769)
    return out
def checked(deps):
    if set(deps)!=set(PINS):fail("dependency_pin")
    scopes={}
    for k in PINS:
        b=deps[k]
        if type(b) is not bytes or len(b)>32768 or hashlib.sha256(b).hexdigest()!=PINS[k]:fail("dependency_pin")
        ns={"__name__":"reviewed_"+k[:-3]}
        exec(compile(b,k,"exec"),ns)
        scopes[k]=ns
    return scopes
def intake(req,deps):
    p=checked(deps); dc=p["datacite_receipt.py"]; bridge=p["bridge.py"]
    if type(req) is not dict or set(req)!={"receipts","records","claims"}:fail()
    receipts,records,claims=req["receipts"],req["records"],req["claims"]
    if type(receipts) is not list or not 1<=len(receipts)<=16 or type(records) is not list or len(records)+len(receipts)>256:fail()
    mapped=list(records); audit=[]
    for i,raw in enumerate(receipts):
        b=canonical(raw)
        if len(b)>dc["MAX_BYTES"]:fail("receipt_limit",i)
        try:r=dc["check"](raw)
        except (ValueError,TypeError,KeyError,OverflowError,UnicodeError):fail("receipt_refused",i)
        doi=r["doi"]
        if not p["dossier.py"]["DOI"].fullmatch(doi):fail("dossier_doi_subset",i)
        # The original dossier cannot store subsecond timestamps. Preserve the full
        # exact supplied canonical receipt, and never silently truncate.
        stamped=r["retrieved_at"]
        precision="exact_second" if stamped.endswith(".000000Z") else "fractional_second_unrepresentable"
        observed=stamped[:-8]+"Z" if precision=="exact_second" else None
        idx=len(mapped)
        mapped.append({"identity":{"scheme":"doi","value":doi},"title":None,
                      "source":{"locator":r["source_url"],"observed_at":observed},
                      "rights":{"status":"unknown","statement":None}})
        audit.append({"receipt_index":i,"record_index":idx,"canonical_input_sha256":hashlib.sha256(b).hexdigest(),
                      "validated_receipt":r,"observed_at_mapping":precision})
    try:result=bridge["bridge"]({"records":mapped,"claims":claims},deps["normalize_doi.py"],deps["dossier.py"])
    except bridge["Refusal"] as e:
        fail(e.code)
    return {**result,"intake_receipts":audit,"dependency_sha256":PINS,
            "scope":"Caller supplied offline metadata structure only; no titles, content, rights, transport, DOI existence or factual support verified. Input digest is canonical JSON, not original transport bytes."}
def main():
    try:
        b=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(b)>MAX_BYTES:fail()
        req=json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail())
        print(json.dumps(intake(req,fixed()),ensure_ascii=True,separators=(",",":")));return 0
    except Refusal as e:
        err={"error":e.code}
        if e.index is not None:err["receipt_index"]=e.index
        print(json.dumps(err,separators=(",",":")));return 2
    except (ValueError,TypeError,RecursionError,UnicodeError,OSError,OverflowError,KeyError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
