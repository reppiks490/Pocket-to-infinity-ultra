"""Export route guidance for the Worker from the same portable contracts."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"execution-bridge"))
from pocket_executor import Executor
from routing_contracts import contract
e=Executor()
print(json.dumps({r["route"]:c for r in e.list() if (c:=contract(e,r["route"])) is not None},separators=(",",":"),ensure_ascii=False))
