import hashlib,json,platform,unicodedata
from pathlib import Path
from sparse_records import encode,decode
def digest(s):return {"codepoints":len(s),"utf8_bytes":len(s.encode("utf8")),"sha256":hashlib.sha256(s.encode("utf8")).hexdigest()}
def run():
    cases=[]
    for name,target,unit,n,suffix,expected_cp,expected_bytes,accept in [
      ("label-astral-at-cap","label","\U0001f642",128,"",128,512,True),
      ("label-astral-over","label","\U0001f642",128,"a",129,513,False),
      ("label-combining-at-cap","label","e\u0301",64,"",128,192,True),
      ("label-combining-over","label","e\u0301",64,"a",129,193,False),
      ("value-astral-at-cap","value","\U0001f642",1024,"",1024,4096,True),
      ("value-astral-over","value","\U0001f642",1024,"a",1025,4097,False),
      ("value-combining-at-cap","value","e\u0301",512,"",1024,1536,True),
      ("value-combining-over","value","e\u0301",512,"a",1025,1537,False),
    ]:
        v=unit*n+suffix
        assert len(v)==expected_cp and len(v.encode("utf8"))==expected_bytes
        label=v if target=="label" else "field"
        value="plain" if target=="label" else v
        a={"columns":[label],"rows":[{label:value}]}
        packed={"columns":[label],"records":[{"present":"1","values":[value]}]}
        spec={"target":target,"unit":unit,"repeat":n,"suffix":suffix,"other":"plain" if target=="label" else "field"}
        if accept:
            encoded=encode(a);assert encoded==packed
            restored=decode(json.loads(json.dumps(encoded,ensure_ascii=True)))
            assert restored==a
            expected={"text":digest(v),"roundtrip":True}
            restored_text=restored["columns"][0] if target=="label" else restored["rows"][0][label]
            actual={"text":digest(restored_text),"roundtrip":restored==a}
        else:
            expected="Invalid field label" if target=="label" else "Invalid scalar"
            errors=[]
            for fn,obj in [(encode,a),(decode,packed)]:
                try:fn(obj)
                except ValueError as exc:errors.append(str(exc))
                else:raise AssertionError(name)
            assert errors==[expected,expected]
            actual=errors[0]
        assert actual==expected
        cases.append({"id":name,"input_spec":spec,"expected":expected,"actual":actual,"status":"PASS" if accept else "EXPECTED_REFUSAL","codepoints":expected_cp,"utf8_bytes":expected_bytes})
    assert cases[0]["utf8_bytes"]>128 and cases[0]["status"]=="PASS"
    assert cases[4]["utf8_bytes"]>1024 and cases[4]["status"]=="PASS"
    assert len(unicodedata.normalize("NFC","e\u0301"*64))==64
    return {"source_pin":"7aa683d8fed50d9669990d239289f984d73e3b51","source_sha256":hashlib.sha256(Path(__file__).with_name("sparse_records.py").read_bytes()).hexdigest(),"python":platform.python_version(),"unicode_version":unicodedata.unidata_version,"cases":cases,"countercontrols":{"byte_cap_instead_of_codepoints":"DETECTED","normalization_changes_preserved_codepoints":"DETECTED"},"scope":"documented codepoint caps, not UTF-8 byte caps, original key/value identity; no host transport/native or grapheme segmentation tested"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True,ensure_ascii=True))
