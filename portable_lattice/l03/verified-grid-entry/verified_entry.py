"""Fixed verified direct entry for the historical uncertain-grid A CLI."""
import hashlib,sys,tempfile
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
ROOT_SOURCE="portable_lattice/l03/grid_coverage.py"
A_SOURCE="portable_lattice/l03/uncertain-grid/uncertain_grid.py"
PINS=((ROOT_SOURCE,5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
      (A_SOURCE,5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"))
class PinError(ValueError):pass
def pin_sources():
    """Exactly two literal bounded reads; no input-selected paths."""
    buffers={}
    for rel,n,digest in PINS:
        path=ROOT/rel
        try:
            if path.is_symlink() or path.parent.is_symlink():raise PinError()
            with path.open("rb") as stream:raw=stream.read(n+1)
        except OSError:raise PinError() from None
        if len(raw)!=n or hashlib.sha256(raw).hexdigest()!=digest:raise PinError()
        buffers[rel]=raw
    return buffers
def main():
    try:
        buffers=pin_sources()
        # Do not reuse or overwrite a preloaded name in an embedding process.
        if "grid_coverage" in sys.modules:raise PinError()
        with tempfile.TemporaryDirectory(prefix="l03-verified-entry-") as d:
            stage=Path(d)
            for rel in (ROOT_SOURCE,A_SOURCE):
                path=stage/rel
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(buffers[rel])
            # A's historical redundant file digest read uses the staged
            # source path. Its normal fixed import resolves only the exact
            # already-loaded module; never a source/pyc from the checkout.
            original=ModuleType("grid_coverage")
            original.__file__=str(stage/ROOT_SOURCE)
            saved=sys.path[:]
            try:
                exec(compile(buffers[ROOT_SOURCE],original.__file__,"exec",dont_inherit=True),original.__dict__)
                sys.modules["grid_coverage"]=original
                a=ModuleType("_l03_verified_uncertain_grid")
                a.__file__=str(stage/A_SOURCE)
                exec(compile(buffers[A_SOURCE],a.__file__,"exec",dont_inherit=True),a.__dict__)
                if a.old is not original:raise PinError()
                # Restore the import path immediately after A's static
                # bootstrap; its fixed functions use their own globals.
                sys.path[:]=saved
                return a.main()
            finally:
                sys.path[:]=saved
                if sys.modules.get("grid_coverage") is original:
                    del sys.modules["grid_coverage"]
    except (PinError,OSError):
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr)
        return 2
if __name__=="__main__":raise SystemExit(main())
