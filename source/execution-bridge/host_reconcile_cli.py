"""Offline host reconciliation; writes only stdout; never executes host tools."""
from pathlib import Path
import argparse
import gzip
import json
from host_negotiation import reconcile, Rejected

def load_json(path, *, compressed=False, max_bytes=32_000_000):
    p=Path(path)
    if not p.is_file() or p.stat().st_size>max_bytes:
        raise Rejected("inventory file missing or oversized")
    with (gzip.open(p,"rb") if compressed else p.open("rb")) as f:
        raw=f.read(max_bytes+1)
    if len(raw)>max_bytes:raise Rejected("expanded inventory exceeds bound")
    return json.loads(raw)

def report(registry_path,snapshot_path):
    registry=load_json(registry_path,compressed=True)
    snapshot=load_json(snapshot_path, max_bytes=16_000_000)
    if not isinstance(registry,dict) or not isinstance(registry.get("actions"),list) or not isinstance(snapshot,list):
        raise Rejected("invalid inventory envelope")
    # Snapshot scope may be partial. Use the full historical registry and classify
    # unobserved rows without falsely asserting their tools are unavailable.
    return reconcile(registry["actions"],snapshot)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("registry",help="bundled remote-registry.json.gz")
    ap.add_argument("current_snapshot",help="array of exact name/declaration records from receiving host")
    a=ap.parse_args()
    try:r=report(a.registry,a.current_snapshot)
    except (Rejected,ValueError,OSError):ap.exit(2,"Reconciliation refused: invalid inventory or declaration\n")
    print(json.dumps(r,indent=2,ensure_ascii=False))

if __name__=="__main__":main()
