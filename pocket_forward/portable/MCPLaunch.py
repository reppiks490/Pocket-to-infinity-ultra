"""Fixed local stdio launcher for hosts supporting explicit absolute argv."""
import runpy,sys
from pathlib import Path
def main():
    sys.dont_write_bytecode=True
    if sys.version_info < (3,10) or len(sys.argv)!=1:raise SystemExit("Python 3.10+ and no launcher arguments required")
    root=Path(__file__).resolve().parent;bridge=root/"source"/"execution-bridge"
    entry=bridge/"mcp_stdio.py";catalog=root/"source"/"remote-registry.json.gz"
    if not (entry.is_file() and catalog.is_file()):raise SystemExit("Extract the entire plugin first")
    sys.path.insert(0,str(bridge))
    sys.argv=[str(entry),"--bundled-catalog",str(catalog)]
    runpy.run_path(str(entry),run_name="__main__")
if __name__=="__main__":main()
