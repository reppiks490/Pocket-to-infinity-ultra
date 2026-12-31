from silent_edit_cues import remap
import json,random
rng=random.Random(21);positive=negative=0
cues=[{"id":"A","start_ms":0,"end_ms":6,"text":"Original & <caption>"},{"id":"B","start_ms":8,"end_ms":14,"text":"第二幕"}]
for _ in range(150):
    clips=[]
    for j in range(5):
        a,b=sorted(rng.sample(range(17),2))
        clips.append({"id":f"C{j}","start_ms":a,"end_ms":b})
    result=remap({"clips":clips,"cues":cues})
    expected=[next((c["id"] for c in cues if c["start_ms"]<=n<c["end_ms"]),None) for x in clips for n in range(x["start_ms"],x["end_ms"])]
    actual=[None]*len(expected)
    for x in result["cues"]:
        for n in range(x["start_ms"],x["end_ms"]):
            assert actual[n] is None
            actual[n]=x["cue_id"]
        assert x["text"]==next(c["text"] for c in cues if c["id"]==x["cue_id"])
    assert actual==expected and result["captioned_ms"]==sum(x is not None for x in expected)
    assert result["uncovered_ms"]==expected.count(None) and result["duration_ms"]==len(expected)
    positive+=1
clip={"id":"A","start_ms":0,"end_ms":14}
for bad in [{"clips":[clip,clip],"cues":cues},{"clips":[dict(clip,end_ms=0)],"cues":cues},{"clips":[],"cues":cues},{"clips":[clip],"cues":[cues[1],cues[0]]},{"clips":[clip],"cues":[cues[0],dict(cues[1],start_ms=5)]},{"clips":[clip],"cues":[dict(cues[0],text="")]},{"clips":[clip],"cues":[dict(cues[0],text="x"*1025)]},{"clips":[dict(clip,start_ms=False)],"cues":cues}]:
    try:remap(bad)
    except ValueError:negative+=1
    else:raise AssertionError
print(json.dumps({"positive":positive,"refusals":negative,"seed":21}))
