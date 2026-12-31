"""Independent Node RIFF parser + frame enumeration for reviewed two-source path."""
from pathlib import Path
import base64,hashlib,json,subprocess
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
pins={"silent_wav.py":"80360105b4b966d639e127b25331c065cfd605f3ea5e51e898bae09591b34424","cue_coverage.py":"bf8246809a7472cee0107f363e1eeab12fe3d269731e054d089000f0454825a2"}
for f,h in pins.items():assert sha((here/f).read_bytes())==h
from silent_wav import encode
from cue_coverage import evaluate
def enc(x):return json.dumps(x,separators=(",",":"),sort_keys=True).encode()
vectors=[];expected=[];wrong=0
for rate in (8000,48000):
    for channels in (1,2):
        for width in (1,2):
            for frames in (1,7,800):
                m={"sample_rate":rate,"channels":channels,"sample_width":width,"frames":frames}
                cues=[{"id":"a","start_frame":0,"end_frame":max(1,frames//2)},{"id":"b","start_frame":frames//3,"end_frame":frames}]
                wav=encode(enc(m))
                x=evaluate(enc({"sample_rate":rate,"frames":frames,"cues":cues}))
                i=len(vectors)
                vectors.append({"id":i,"metadata":m,"cues":cues,"wav_base64":base64.b64encode(wav).decode()})
                expected.append({"id":i,"wav_sha256":sha(wav),"frames":frames,**{k:x[k] for k in ("duration_seconds","covered_frames","overlap_frames","uncovered_frames")}})
                wrong+=sum(c["end_frame"]-c["start_frame"] for c in cues)!=x["covered_frames"]
actual=json.loads(subprocess.check_output(["node",str(here/"oracle.mjs")],input=enc(vectors)))
assert actual==expected and len(actual)==24 and wrong>0
print(json.dumps({"grade":"actual isolated original silent PCM source and cue source plus independent Node binary parser/frame oracle; no playback/native",
 "source_hashes":pins,"vectors":24,"matched":len(actual),"overlap_double_count_wrong_cases":wrong,
 "exact_results_sha256":sha(enc(actual)),"first_result":actual[0],"last_result":actual[-1]},indent=2,sort_keys=True))
