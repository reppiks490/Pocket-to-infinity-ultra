"""Silent WAVE duration and half-open cue/shot metadata composition; no playback."""
import copy,hashlib,io,json,platform,wave
from fractions import Fraction
from pathlib import Path
from shot_cues import map_cues
def pcm(rate,channels,frames):
    b=io.BytesIO()
    with wave.open(b,"wb") as w:
        w.setparams((channels,2,rate,frames,"NONE","not compressed"))
        w.writeframes(bytes(frames*channels*2))
    raw=b.getvalue()
    with wave.open(io.BytesIO(raw),"rb") as w:
        assert w.getnframes()==frames and w.getnchannels()==channels and w.getsampwidth()==2 and w.getframerate()==rate
        assert len(w.readframes(frames))==frames*channels*2
        duration=Fraction(w.getnframes()*1000,w.getframerate())
    return dict(rate=rate,channels=channels,frames=frames,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),duration_ms=str(duration))
def shot(id,a,b):return dict(id=id,start_ms=a,end_ms=b)
def cue(id,a,b,text):return dict(id=id,start_ms=a,end_ms=b,text=text)
def seg(id,a,b,text,prev=False,nxt=False):return dict(cue_id=id,start_ms=a,end_ms=b,text=text,continues_from_previous=prev,continues_into_next=nxt)
def out(id,a,d,cues):return dict(shot_id=id,start_ms=a,duration_ms=d,cues=cues)
cases=[]
fixture=pcm(48000,2,4800)
assert fixture["duration_ms"]=="100"
q=dict(shots=[shot("A",0,25),shot("B",25,50),shot("C",50,100)],cues=[cue("x",10,25,"First"),cue("y",25,75,"Second"),cue("z",75,100,"Third")])
want=dict(duration_ms=100,captioned_ms=90,shots=[out("A",0,25,[seg("x",10,25,"First")]),out("B",25,25,[seg("y",0,25,"Second",False,True)]),out("C",50,50,[seg("y",0,25,"Second",True),seg("z",25,50,"Third")])],unit="milliseconds",interval="half-open")
actual=map_cues(q);assert actual==want
assert sum(x["duration_ms"] for x in actual["shots"])*48==fixture["frames"]
assert sum(x["end_ms"]-x["start_ms"] for x in q["cues"])*48==4320
cases.append(dict(id="half-open-cue-conservation",input=q,expected=want,actual=actual,status="PASS"))
empty=dict(shots=q["shots"],cues=[])
want_empty=dict(duration_ms=100,captioned_ms=0,shots=[out("A",0,25,[]),out("B",25,25,[]),out("C",50,50,[])],unit="milliseconds",interval="half-open")
got=map_cues(empty);assert got==want_empty
cases.append(dict(id="silent-unlabelled-duration",input=empty,expected=want_empty,actual=got,status="PASS"))
def refuse(name,request):
    try:map_cues(request)
    except ValueError:cases.append(dict(id=name,input=request,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(name)
bad=copy.deepcopy(q);bad["cues"][1]["start_ms"]=24;refuse("overlap-one-ms",bad)
bad=copy.deepcopy(q);bad["cues"][-1]["end_ms"]=101;refuse("cue-past-pcm-end",bad)
bad=copy.deepcopy(q);bad["shots"][1]["start_ms"]=26;refuse("gap-one-ms",bad)
# Fractional duration cannot be represented exactly by this millisecond contract.
fractional=pcm(44100,1,1);assert Fraction(fractional["duration_ms"])==Fraction(10,441)
print(json.dumps(dict(source_pin="abc96d85a318e0cec086116454d2eec997a0b8d4",source_sha256=hashlib.sha256(Path("shot_cues.py").read_bytes()).hexdigest(),python=platform.python_version(),silent_pcm=fixture,fractional_duration_not_invoked=fractional,cases=cases,counterfactual="Inclusive endpoints double-count shared boundaries; channel count does not double duration.",limits="Synthetic silent PCM and metadata only. Fractional millisecond duration not representable here; no playback, speech, video or native host."),indent=2,sort_keys=True))
