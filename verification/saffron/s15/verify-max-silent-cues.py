"""Maximum bounded original silent PCM plus adopted cue coverage."""
import hashlib,io,json,sys,subprocess,wave,struct
from pathlib import Path
from fractions import Fraction
root=Path(sys.argv[1]).resolve()
pins={"silent_wav.py":"80360105b4b966d639e127b25331c065cfd605f3ea5e51e898bae09591b34424","saffron_cue_coverage.py":"bf8246809a7472cee0107f363e1eeab12fe3d269731e054d089000f0454825a2"}
def sha(x):return hashlib.sha256(x).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(name,a,success=True):
    r=subprocess.run([sys.executable,str(root/name)],input=json.dumps(a,separators=(",",":")).encode(),capture_output=True)
    assert r.returncode==(0 if success else 2)
    return r.stdout
cases=[]
for frames,rate,c,w in [(48000,48000,2,2),(47999,44100,1,1)]:
    raw=run("silent_wav.py",{"sample_rate":rate,"channels":c,"sample_width":w,"frames":frames})
    with wave.open(io.BytesIO(raw),"rb") as f:
        assert (f.getnframes(),f.getframerate(),f.getnchannels(),f.getsampwidth())==(frames,rate,c,w)
        samples=f.readframes(frames)
    expected=(b"\x80" if w==1 else b"\0\0")*frames*c
    assert samples==expected
    payload_bytes=frames*c*w
    assert int.from_bytes(raw[4:8],"little")==len(raw)-8
    assert int.from_bytes(raw[40:44],"little")==payload_bytes
    assert len(raw)==44+payload_bytes+(payload_bytes%2)
    if payload_bytes%2:assert raw[-1:]==b"\0"
    cues=[{"id":str(i),"start_frame":50+i*350,"end_frame":50+i*350+(600 if i%4 else 200)} for i in range(128)]
    assert max(r["end_frame"] for r in cues)<=frames
    q=json.loads(run("saffron_cue_coverage.py",{"frames":frames,"sample_rate":rate,"cues":cues}))
    counts=[0]*frames
    for x in cues:
        for i in range(x["start_frame"],x["end_frame"]):counts[i]+=1
    covered=sum(v>0 for v in counts);overlap=sum(v>1 for v in counts)
    gaps=[];i=0
    while i<frames:
        if counts[i]:i+=1;continue
        lo=i
        while i<frames and counts[i]==0:i+=1
        gaps.append({"start_frame":lo,"end_frame":i,"start_seconds":str(Fraction(lo,rate)),"end_seconds":str(Fraction(i,rate))})
    assert (q["covered_frames"],q["overlap_frames"],q["uncovered_frames"])==(covered,overlap,frames-covered)
    assert q["duration_seconds"]==str(Fraction(frames,rate))
    assert q["covered_seconds"]==str(Fraction(covered,rate))
    assert q["overlap_seconds"]==str(Fraction(overlap,rate))
    assert q["uncovered_seconds"]==str(Fraction(frames-covered,rate))
    assert q["gaps"]==gaps and sum(counts)!=covered
    bad=json.loads(run("saffron_cue_coverage.py",{"frames":frames,"sample_rate":rate,"cues":cues+[{"id":"extra","start_frame":0,"end_frame":1}]},False))
    assert bad["error"]=="expected up to 128 cues"
    cases.append({"frames":frames,"rate":rate,"channels":c,"width":w,"wav_bytes":len(raw),"wav_sha256":sha(raw),"silent_data_sha256":sha(samples),"duration":q["duration_seconds"],"covered":covered,"overlap":overlap,"uncovered":frames-covered,"gap_count":len(gaps),"wrong_double_count":sum(counts),"129_cue_refusal":bad["error"]})
print(json.dumps({"schema":"saffron-max-silent-cue-chain-v1","source_refs":{"silent_wav.py":"8b5b541eea7948d92fa506618998dec87896f8c9","saffron_cue_coverage.py":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9"},"pins":pins,"cases":cases,"grade":"actual isolated original synthetic silence and reviewed direct cue source","limitations":"No protected music, recordings, playback, installed host or deployment; no arbitrary audio input."},indent=2,sort_keys=True))
