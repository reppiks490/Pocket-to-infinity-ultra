"""Detached verifier: no C, no hidden bytes, no source lookup."""
import hashlib,sys
from pathlib import Path
from types import ModuleType
MAX_INPUT=8*1024*1024
MAX_OUTPUT=1024*1024
try:
    p=Path(__file__).resolve().parent/"membership_core.py"
    if p.is_symlink():raise ValueError()
    with p.open("rb") as f:b=f.read(5014+1)
    if len(b)!=5014 or hashlib.sha256(b).hexdigest()!="4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556":raise ValueError()
    M=ModuleType("_l05_exact_membership_core");exec(compile(b,str(p),"exec",dont_inherit=True),M.__dict__)
except (OSError,ValueError,SyntaxError,ImportError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def main():
    try:
        M.require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);M.require(len(raw)<=MAX_INPUT)
        out=M.canon(M.verify(M.parse(raw)))+b"\n";M.require(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_DETACHED_MEMBERSHIP"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
