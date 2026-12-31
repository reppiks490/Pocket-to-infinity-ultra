import json,hashlib,platform
from pathlib import Path
from silent_edit_cues import remap
def clip(i,a,b):return {"id":i,"start_ms":a,"end_ms":b}
def cue(i,a,b):return {"id":i,"start_ms":a,"end_ms":b,"text":"Original silence marker "+i}
def piece(c,q,a,b,x,y):return {"clip_id":c,"cue_id":q,"source_start_ms":a,"source_end_ms":b,"start_ms":x,"end_ms":y,"text":"Original silence marker "+q}
def run():
    h=43200000;d=86400000
    vectors=[
      ("repeat-half-day",[clip("A",0,h),clip("B",0,h)],[cue("Q",h-1,h+1)],d,2,[piece("A","Q",h-1,h,h-1,h),piece("B","Q",h-1,h,d-1,d)]),
      ("edge-reorder",[clip("A",d-1,d),clip("B",0,1)],[cue("Q",0,1),cue("R",d-1,d)],2,2,[piece("A","R",d-1,d,0,1),piece("B","Q",0,1,1,2)]),
      ("full-day-no-cues",[clip("A",0,d)],[],d,0,[]),
      ("last-millisecond-half-open",[clip("A",d-2,d-1)],[cue("Q",d-1,d)],1,0,[]),
    ]
    cases=[]
    for name,clips,cues,duration,covered,segments in vectors:
        a={"clips":clips,"cues":cues}
        expected={"duration_ms":duration,"captioned_ms":covered,"uncovered_ms":duration-covered,"cues":segments}
        r=remap(a);actual={k:r[k] for k in expected};assert actual==expected,(name,actual,expected)
        assert r["timeline"][0]["edit_start_ms"]==0 and r["timeline"][-1]["edit_end_ms"]==duration
        assert all(x["edit_end_ms"]==y["edit_start_ms"] for x,y in zip(r["timeline"],r["timeline"][1:]))
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"timeline":r["timeline"],"status":"PASS"})
    for name,a,expected in [
      ("duration-one-over",{"clips":[clip("A",0,h),clip("B",0,h+1)],"cues":[]},"clip limit"),
      ("source-end-one-over",{"clips":[clip("A",d-1,d+1)],"cues":[]},"invalid span"),
      ("cue-end-one-over",{"clips":[clip("A",0,1)],"cues":[cue("Q",d-1,d+1)]},"invalid span"),
    ]:
        try:remap(a)
        except ValueError as exc:actual=str(exc)
        else:raise AssertionError(name)
        assert actual==expected
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"status":"EXPECTED_REFUSAL"})
    assert cases[0]["actual"]["captioned_ms"]!=1
    assert cases[3]["actual"]["captioned_ms"]!=1
    return {"source_pin":"db0b6da960390bb640a1d09b0a73bb60f70e61ae","source_sha256":hashlib.sha256(Path(__file__).with_name("silent_edit_cues.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"deduplicate_repeated_cue":"DETECTED","inclusive_end":"DETECTED"},"scope":"original silent metadata only, no audio generation, decoding, playback or native host"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
