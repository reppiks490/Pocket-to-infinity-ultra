import json,hashlib,platform,unicodedata
from pathlib import Path
from literal_paste_preview import preview
def desc(s):return {"codepoints":len(s),"utf8_bytes":len(s.encode("utf8")),"utf8_sha256":hashlib.sha256(s.encode("utf8")).hexdigest()}
def run():
    cases=[]
    for name,unit,n,suffix,bytes_,accept in [
      ("two-byte-exact","\u00e9",2048,"",4096,True),
      ("two-byte-over","\u00e9",2048,"a",4097,False),
      ("four-byte-exact","\U0001f642",1024,"",4096,True),
      ("four-byte-over","\U0001f642",1024,"a",4097,False),
      ("combining-exact","e\u0301",1365,"a",4096,True),
      ("combining-over","e\u0301",1365,"ab",4097,False),
      ("joined-emoji-exact","\U0001f469\u200d\U0001f4bb",372,"abcd",4096,True),
      ("joined-emoji-over","\U0001f469\u200d\U0001f4bb",372,"abcde",4097,False),
    ]:
        v=unit*n+suffix
        assert len(v.encode("utf8"))==bytes_
        a={"rows":[[""]],"anchor":"A1","expected":[[""]],"replacement":[[v]]}
        spec={"unit":unit,"repeat":n,"suffix":suffix,"expected_utf8_bytes":bytes_,"old":""}
        if accept:
            r=preview(a)
            assert r["rows"]==[[v]] and r["changes"]==[{"cell":"A1","before":"","after":v}]
            assert preview({"rows":r["rows"],**r["inverse"]})["rows"]==[[""]]
            expected={"value":desc(v),"changed_cells":1,"inverse_restored":True}
            actual={"value":desc(r["rows"][0][0]),"changed_cells":len(r["changes"]),"inverse_restored":True}
        else:
            try:preview(a)
            except ValueError as exc:actual=str(exc)
            else:raise AssertionError(name)
            expected="invalid literal"
        assert actual==expected
        cases.append({"id":name,"input_spec":spec,"expected":expected,"actual":actual,"status":"PASS" if accept else "EXPECTED_REFUSAL"})
    nfc="\u00e9";nfd="e\u0301"
    assert unicodedata.normalize("NFC",nfd)==nfc and nfc!=nfd
    try:preview({"rows":[[nfc]],"anchor":"A1","expected":[[nfd]],"replacement":[[""] ]})
    except ValueError as exc:actual=str(exc)
    else:raise AssertionError("normalization unexpectedly accepted")
    assert actual=="stale expected cell"
    cases.append({"id":"literal-not-normalized","input":{"rows":[[nfc]],"anchor":"A1","expected":[[nfd]],"replacement":[[""]]},"expected":"stale expected cell","actual":actual,"status":"EXPECTED_REFUSAL"})
    assert cases[1]["input_spec"]["repeat"]+1<4096 and cases[1]["actual"]=="invalid literal"
    return {"source_pin":"db0b6da960390bb640a1d09b0a73bb60f70e61ae","source_sha256":hashlib.sha256(Path(__file__).with_name("literal_paste_preview.py").read_bytes()).hexdigest(),"python":platform.python_version(),"unicode_version":unicodedata.unidata_version,"cases":cases,"countercontrols":{"codepoint_cap_instead_of_bytes":"DETECTED","normalizing_literal_equality":"DETECTED"},"scope":"exact UTF-8 length and literal paste/inverse, not grapheme segmentation, native UI, formulas or file access"}
if __name__=="__main__":print(json.dumps(run(),indent=2,ensure_ascii=True,sort_keys=True))
