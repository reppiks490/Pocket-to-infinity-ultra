"""Offline reconstruction and negative controls using only the public CPU kit."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.cpu_bundle import NAME,DISTRIBUTION,metadata,join,sha,create
from orbit_cpu.assets import require


def test(parts):
    with tempfile.TemporaryDirectory(prefix="cpu-distribution-") as temp:
        root=Path(temp).resolve()
        manifest=metadata(parts)
        success=join(parts,root/"recovery",True)
        rebuilt=create(root/"recovery/model",root/"roundtrip")
        require(rebuilt==manifest and sha(root/"roundtrip"/NAME)==DISTRIBUTION)
        controls=[]
        def blocked(label,src,dst):
            try:
                join(src,dst,True)
            except (ValueError,OSError):
                controls.append(label)
            else:
                raise RuntimeError("Invalid input accepted.")
        blocked("preexisting output",parts,root/"recovery")
        require(sha(root/"recovery"/NAME)==DISTRIBUTION)
        broken=root/"negative"
        broken.mkdir()
        target=broken/"MANIFEST.json"
        shutil.copyfile(parts/"MANIFEST.json",target)
        out=root/"new"
        blocked("missing part",broken,out)
        first=manifest["parts"][0]["name"]
        chunk=broken/first
        chunk.symlink_to((parts/first).resolve())
        blocked("symlink part",broken,out)
        chunk.unlink()
        chunk.write_bytes(b"abc")
        blocked("short part",broken,out)
        shutil.copyfile(parts/first,chunk)
        with chunk.open("r+b") as f:
            byte=f.read(1)
            f.seek(0)
            f.write(bytes([byte[0]^1]))
        blocked("single-bit change",broken,out)
        manifest["parts"][0]["name"]="../"+first
        target.write_text(json.dumps(manifest))
        blocked("escape path",broken,out)
        manifest["parts"][0]["name"]=first
        manifest["sha256"]="0"*64
        target.write_text(json.dumps(manifest))
        blocked("different bundle digest",broken,out)
        require(not out.exists())
    return dict(success,rebuild_identical=True,rejected=controls)


if __name__=="__main__":
    require(len(sys.argv)==2,"Provide the directory containing the nine parts.")
    print(json.dumps(test(Path(sys.argv[1])),indent=2))
