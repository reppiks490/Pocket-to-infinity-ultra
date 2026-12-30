"""Optional operator-local durability journal. No raw tool inputs, results or credentials.
Atomic replace + fsync and single-writer lock. Hash chain detects tampering; a separately
pinned expected head is required to detect a missing valid tail.
"""
import json,os,tempfile,re
from datetime import datetime
from pathlib import Path
from pocket_executor import canonical,digest,Refused
GENESIS="0"*64
MAX_JOURNAL_BYTES=64_000_000
ALLOWED=("request_id","route","mode","status","attempted","input_sha256","result_sha256","started_at","finished_at","duration_ms","evidence_grade")
# The journal is a metadata ledger, never a general-purpose JSON store.
STATUS=frozenset(("UNBOUND","READY_TO_TEST","EXECUTED","REFUSED","PROVIDER_FAILED",
                  "WORKFLOW_PLANNED","WORKFLOW_CANCELLED","WORKFLOW_PARTIAL","WORKFLOW_PAUSED","WORKFLOW_EXECUTED"))
GRADES=frozenset(("local_compute","observed_public_read","mixed_step_receipts"))
def _unique_pairs(pairs):
    row={}
    for key,value in pairs:
        if key in row:raise ValueError("duplicate journal member")
        row[key]=value
    return row
def _invalid_constant(_):raise ValueError("nonfinite journal value")
def _timestamp(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})",value):return False
    try:return datetime.fromisoformat(value.replace("Z","+00:00")).utcoffset() is not None
    except (ValueError,OverflowError):return False
def _token(value,pattern):return isinstance(value,str) and re.fullmatch(pattern,value) is not None
def _validate_receipt(r):
    if not isinstance(r,dict) or set(r)-set(ALLOWED) or not _token(r.get("request_id"),r"[A-Za-z0-9_.:-]{1,128}"):
        raise Refused("invalid journal receipt identity or fields")
    for k,v in r.items():
        if k=="route":valid=_token(v,r"[a-z][a-z0-9_.-]{0,127}")
        elif k=="status":valid=isinstance(v,str) and v in STATUS
        elif k=="mode":valid=isinstance(v,str) and v in ("plan","execute")
        elif k=="evidence_grade":valid=isinstance(v,str) and v in GRADES
        elif k=="attempted":valid=type(v) is bool
        elif k=="duration_ms":valid=type(v) is int and 0<=v<=2**53-1
        elif k.endswith("_sha256"):valid=_token(v,r"[a-f0-9]{64}")
        elif k in ("started_at","finished_at"):valid=_timestamp(v)
        else:valid=k=="request_id"
        if not valid:raise Refused("invalid journal receipt metadata")
    return r
class Journal:
    def __init__(self,path):
        self.path=Path(path).absolute();self.lock=self.path.with_suffix(self.path.suffix+".lock")
        if not self.path.parent.is_dir():raise Refused("journal directory must already exist")
    def read(self,expected_head=None):
        # Snapshot the opened file, not a separate stat followed by an unbounded read.
        try:
            with self.path.open("rb") as source:
                if os.fstat(source.fileno()).st_size>MAX_JOURNAL_BYTES:raise Refused("journal size cap; rotate with preserved head")
                raw=source.read(MAX_JOURNAL_BYTES+1)
        except FileNotFoundError: entries=[]
        else:
            if len(raw)>MAX_JOURNAL_BYTES:raise Refused("journal size cap; rotate with preserved head")
            try:entries=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_pairs,parse_constant=_invalid_constant)
            except (ValueError,RecursionError):raise Refused("invalid journal encoding or JSON") from None
        if not isinstance(entries,list):raise Refused("invalid journal format")
        head=GENESIS;ids=set()
        for i,e in enumerate(entries,1):
            if not isinstance(e,dict) or set(e)!={"sequence","previous","receipt","entry_sha256"}:raise Refused("invalid journal entry")
            body={k:e[k] for k in ("sequence","previous","receipt")}
            rid=_validate_receipt(e["receipt"])["request_id"]
            if not isinstance(rid,str) or not rid or rid in ids or type(e["sequence"]) is not int or e["sequence"]!=i or e["previous"]!=head:raise Refused("journal chain mismatch")
            try:valid=digest(body)==e["entry_sha256"]
            except (ValueError,TypeError,RecursionError):raise Refused("invalid journal receipt encoding") from None
            if not valid:raise Refused("journal chain mismatch")
            ids.add(rid);head=e["entry_sha256"]
        if expected_head is not None and head!=expected_head:raise Refused("journal head mismatch")
        return entries,head
    def _sync_directory(self):
        if os.name=="posix":
            try:
                dfd=os.open(self.path.parent,os.O_RDONLY)
                try:os.fsync(dfd)
                finally:os.close(dfd)
            except OSError:raise Refused("journal commit uncertain; verify receipt and current head before retrying journal append; do not re-execute tool") from None
    def append(self,receipt,expected_head=None,before_replace=None):
        # Fail closed on concurrent/stale lock. Operator must inspect a stale lock after crash.
        try:fd=os.open(self.lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        except FileExistsError:raise Refused("journal busy or interrupted; inspect lock before recovery") from None
        temp=None
        try:
            os.write(fd,str(os.getpid()).encode());os.fsync(fd);os.close(fd);fd=None
            entries,head=self.read(expected_head)
            if not isinstance(receipt,dict):raise Refused("invalid journal receipt")
            r=_validate_receipt({k:receipt[k] for k in ALLOWED if k in receipt})
            rid=r["request_id"]
            for item in entries:
                if item["receipt"]["request_id"]==rid:
                    if item["receipt"]!=r:raise Refused("receipt identity replay conflict")
                    # A prior append may have renamed successfully but failed directory sync.
                    # Re-sync without creating another entry, and return the actual latest head.
                    self._sync_directory()
                    return head
            body={"sequence":len(entries)+1,"previous":head,"receipt":r}
            e={**body,"entry_sha256":digest(body)}
            snapshot=canonical(entries+[e])+b"\n"
            if len(snapshot)>MAX_JOURNAL_BYTES:raise Refused("journal size cap; rotate with preserved head")
            f=tempfile.NamedTemporaryFile(mode="wb",prefix=".pocket-journal-",dir=self.path.parent,delete=False)
            temp=Path(f.name)
            with f:
                f.write(snapshot);f.flush();os.fsync(f.fileno())
            if before_replace:before_replace() # test-only fault injection
            os.replace(temp,self.path);temp=None
            self._sync_directory()
            return e["entry_sha256"]
        finally:
            if fd is not None:os.close(fd)
            if temp is not None:temp.unlink(missing_ok=True)
            self.lock.unlink(missing_ok=True)
