"""Fixed producer: complete exact C receipt; metadata witness only."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l05/revision_audit.py",6903,"d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5"),
("portable_lattice/l05/payload-chain/payload_chain.py",11814,"eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710"),
("portable_lattice/l05/segment-custody/segment_custody.py",11278,"3b82031605db30555cb9ed8630fa074aa4a48fb2d6e0a7175c10e786378b76f1"),
("portable_lattice/l05/detached-payload-membership/membership_core.py",5014,"4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556"))
ENTRY=PINS[2][0]
MAX_INPUT=6*1024*1024+1024
MAX_OUTPUT=4*1024*1024
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise ValueError("DEPENDENCY_MISMATCH")
        with p.open("rb") as f:b=f.read(n+1)
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise ValueError("DEPENDENCY_MISMATCH")
        out.append((rel,b))
    return out
try:
    source=pins();rel,b=source[-1];M=ModuleType("_l05_membership_core")
    exec(compile(b,str(ROOT/rel),"exec",dont_inherit=True),M.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def make(q):
    source=pins();M.exact(q,("custody_request","custody_stdout_sha256","expected_anchor","expected_tip","selected_sequences"))
    M.require(len(M.canon(q))<=MAX_INPUT)
    c=q["custody_request"];aa=M.anchor(q["expected_anchor"]);tt=M.anchor(q["expected_tip"])
    lo,hi=aa["sequence"],tt["sequence"];M.require(0<hi-lo<=M.MAX_ROWS)
    M.require(c["anchor"]==aa and c["expected_end"]==hi and len(M.canon(c))<=6*1024*1024)
    sel=M.selection(q["selected_sequences"],lo,hi);pin=M.hex64(q["custody_stdout_sha256"])
    with tempfile.TemporaryDirectory(prefix="l05-membership-") as tmp:
        root=Path(tmp)
        for rel,b in source[:3]:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # Only previously reviewed same checked dependency buffers staged.
        r=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=M.canon(c),cwd=root,
                         env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=30)
        M.require(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT+1 and M.sha(r.stdout)==pin)
        report=M.parse(r.stdout);M.require(M.canon(report)+b"\n"==r.stdout)
    M.require(report["schema"]=="pocket-lattice-l05-v3-c/1" and report["complete_relative_to_expected_anchor"] is True and report["all_segments_complete"] is True)
    M.require(report["anchor"]==aa and report["expected_end"]==hi and report["entity_id"]==c["entity_id"])
    M.require(report["anchored_prefix"]==dict(start=lo+1,end=hi,count=hi-lo,last_entry_sha256=tt["entry_sha256"]))
    # Independently collect exact canonical rows, original full payload bytes,
    # overlap-copy equality, original framing, links and segment anchors.
    rows={};seen=payload=0;entity=M.label(c["entity_id"])
    for s in c["segments"]:
        for x in s["chain"]["entries"]:
            seq=M.number(x["sequence"],lo+1,hi);raw=M.decode(x["payload_base64"]);seen+=1;payload+=len(raw)
            M.require(M.sha(raw)==x["payload_sha256"])
            if seq in rows:M.require(M.canon(rows[seq][0])==M.canon(x))
            else:rows[seq]=(x,len(raw))
    M.require(len(rows)==hi-lo and report["counts"]["supplied_rows"]==seen and report["counts"]["supplied_payload_bytes"]==payload
              and report["counts"]["qualified_unique_coordinates"]==len(rows) and report["counts"]["globally_anchored_coordinates"]==len(rows))
    for s in c["segments"]:
        a=s["chain"]["anchor"];seq=a["sequence"]
        M.require(a["entry_sha256"]==(aa["entry_sha256"] if seq==lo else rows[seq][0]["entry_sha256"]))
    skeleton=[]
    for seq,(r,n) in sorted(rows.items()):
        skeleton.append(dict(sequence=seq,revision_id=r["revision_id"],payload_length=n,payload_sha256=r["payload_sha256"],
                             previous_entry_sha256=r["previous_entry_sha256"],entry_sha256=r["entry_sha256"]))
    w=dict(schema="pocket.lattice.l05.detached_payload_witness.v1",entity_id=entity,anchor=aa,tip=tt,custody_stdout_sha256=pin,selected_sequences=sel,entries=skeleton)
    M.validate(w,aa,tt,sel)
    out=dict(witness=w,witness_sha256=M.sha(M.canon(w)),actual_complete_c_receipt_verified=True,metadata_exposed=True,raw_payload_disclosed=False,source_authenticity_verified=False)
    M.require(len(M.canon(out))+1<=MAX_OUTPUT);return out
def main():
    try:
        M.require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);M.require(len(raw)<=MAX_INPUT)
        sys.stdout.buffer.write(M.canon(make(M.parse(raw)))+b"\n");return 0
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_MEMBERSHIP_PRODUCER"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
