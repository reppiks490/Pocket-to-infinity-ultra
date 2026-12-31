import hashlib,io,json,platform,sys,wave
from pathlib import Path
from fractions import Fraction as F
from edit_continuity import audit,Refusal
p=Path(__file__).with_name("edit_continuity.py")
def header(rate,frames,channels,width):
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setparams((channels,width,rate,frames,"NONE","not compressed"))
        w.writeframes(bytes([128 if width==1 else 0])*(frames*channels*width))
    with wave.open(io.BytesIO(buf.getvalue()),"rb") as w:
        assert (w.getnframes(),w.getframerate(),w.getnchannels(),w.getsampwidth())==(frames,rate,channels,width)
        assert w.readframes(frames)==bytes([128 if width==1 else 0])*(frames*channels*width)
        return {"rate":w.getframerate(),"frames":w.getnframes(),"channels":w.getnchannels(),"width":w.getsampwidth(),"sha256":hashlib.sha256(buf.getvalue()).hexdigest()}
a=header(44100,441,2,2);b=header(48000,480,1,1)
def req(a,edits,length):
    return {"sources":[{"id":"silent","timebase":f"1/{a['rate']}","length_ticks":a["frames"]}],"edits":[{"id":str(i),"source_id":"silent","source_in":lo,"source_out":hi,"destination_start":start} for i,(lo,hi,start) in enumerate(edits)],"destination_timebase":"1/48000","destination_length_ticks":length}
cases=[("exact-10ms",a,[(0,441,0)],480,{"status":"pass","covered_ticks":"480","gap_ticks":"0","overlap_excess_ticks":"0","max_depth":1}),("contiguous-split",b,[(0,240,0),(240,480,240)],480,{"status":"pass","covered_ticks":"480","gap_ticks":"0","overlap_excess_ticks":"0","max_depth":1}),("one-source-frame",a,[(0,1,0)],2,{"status":"review_required","covered_ticks":"160/147","gap_ticks":"134/147","overlap_excess_ticks":"0","max_depth":1}),("one-frame-repeat",b,[(0,1,0),(0,1,0)],2,{"status":"review_required","covered_ticks":"1","gap_ticks":"1","overlap_excess_ticks":"1","max_depth":2}),("out-of-bounds",a,[(0,442,0)],481,{"error":"source_interval_invalid"})]
rows=[]
for name,h,edits,length,expected in cases:
    inp=req(h,edits,length)
    try:
        o=audit(inp);actual={"status":o["status"],**{k:o["destination"][k] for k in expected if k!="status"}} 
    except Refusal as e:actual={"error":str(e)}
    assert actual==expected,(name,actual,expected)
    rows.append({"id":name,"header":h,"input":inp,"expected":expected,"actual":actual,"outcome":"expected refusal" if "error" in expected else "comparison passed"})
assert rows[2]["actual"]["covered_ticks"]!="1"
print(json.dumps({"source_commit":"f0a800b810d76a3c60316023706f80b21db4860b","source_path":"portable_alpha_quarry/v2/aq17/edit_continuity/edit_continuity.py","source_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"python":platform.python_version(),"cases":rows,"negative_control":"one-frame duration cannot equal one destination tick","grade":"actual isolated metadata on synthetic silent PCM header; no playback, renderer or native registration"},indent=2))
