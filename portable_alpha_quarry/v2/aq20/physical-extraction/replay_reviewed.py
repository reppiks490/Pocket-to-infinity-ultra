#!/usr/bin/env python3
"""Explicit offline replay of nine pre-reviewed Alpha-Quarry candidate archives.
Requires local exact ZIP files provided by the caller. Never executes other archives."""
import argparse, hashlib, json, pathlib, re, stat, subprocess, sys, tempfile, zipfile, io, os
PINS={
  "aq01": {
    "head": "21001cd229016d77c5b10ce149ef8664a0c89cbd",
    "sha256": "ed8656c701da78f69ed87b0f0c3fa24ec4559ed51e5c6bcda8ebce90db985255",
    "test": "test_dossier.py",
    "source": "dossier.py"
  },
  "aq04": {
    "head": "e464e9cb6f46ca7b9bd512f88ac8e6c33e1d6998",
    "sha256": "343567a086c8546aac2a0245c06558c0af1bd0ea0f0341f4f9a71993645f081f",
    "test": "test_aggregate.py",
    "source": "aggregate.py"
  },
  "aq06": {
    "head": "63718e1911a4c8d33dd240287e2ee13a3d5f5659",
    "sha256": "1a40763f9ff3703e859fb9ac8dab7f28387e77710e5c7260fcff3069393c49c6",
    "test": "test_assignment.py",
    "source": "assignment.py"
  },
  "aq07": {
    "head": "e5311b644ec430720103e65eaeaf7ee0f9062f86",
    "sha256": "a0b2ffd5af21f125536442a5ca49debdbafaf193b12238805a4610af19ddaf9b",
    "test": "test_calibration.py",
    "source": "calibration.py"
  },
  "aq08": {
    "head": "a461428fe253d9f129107c6cef4ac4e691708fdd",
    "sha256": "aaa36ed361c490a049ddeb3b2be72dab3fe95bf583dfb58fc51b897fda566895",
    "test": "test_uncertainty.py",
    "source": "uncertainty.py"
  },
  "aq11": {
    "head": "f6e49ae48372ed592601f2436c51b0eb09d5d8a2",
    "sha256": "f70312ff6eea64d40defeacc808a22802f3093df4d3bce425c07f746d911ffa8",
    "test": "test_controls.py",
    "source": "controls.py"
  },
  "aq13": {
    "head": "3d7051677fe9800b042aad0f14db4ee51c1ecda2",
    "sha256": "ed962654a1032e40c7de7b97b87ce29b90d51bf517a58ee7782bcfa6f59ac3fe",
    "test": "test_adapter.py",
    "source": "adapter.py"
  },
  "aq14": {
    "head": "78446896ea926eeeda6684cead45287c788b42b4",
    "sha256": "936059a2f60dda9d31b736901e8ff12e2f6410fa48dba7d7fdc932f13c647fb3",
    "test": "test_provenance.py",
    "source": "provenance.py"
  },
  "aq16": {
    "head": "c0020905a3fedfa52bc9fa22ca9fffb3647e9a76",
    "sha256": "8d14f9139598f4cc8c8cba5e95119762c0e8901f1c411b930fec0169c448cfa8",
    "test": "test_aq16.py",
    "source": "report.py"
  }
}
def digest(b):return hashlib.sha256(b).hexdigest()
def replay(directory):
 results=[]
 with tempfile.TemporaryDirectory(prefix="quarry-verified-") as temp:
  root=pathlib.Path(temp)
  for id,pin in PINS.items():
   archive=directory/(id.upper()+"-V2-source.zip")
   if not archive.is_file() or archive.stat().st_size>100_000:raise ValueError("missing or oversized: "+id)
   b=archive.read_bytes()
   if digest(b)!=pin["sha256"]:raise ValueError("wrong archive hash: "+id)
   d=root/id;d.mkdir()
   with zipfile.ZipFile(io.BytesIO(b)) as z:
    if z.testzip() is not None:raise ValueError("CRC")
    names=z.namelist()
    if len(names)!=len(set(names)):raise ValueError("duplicate ZIP path")
    for info in z.infolist():
     path=pathlib.PurePosixPath(info.filename)
     if path.is_absolute() or ".." in path.parts or info.is_dir() or stat.S_ISLNK(info.external_attr>>16) or info.file_size>500_000 or len(path.parts)!=1:raise ValueError("invalid member")
     (d/path.name).write_bytes(z.read(info))
   for line in (d/"SHA256SUMS").read_text().splitlines():
    h,n=line.split("  ",1)
    if pathlib.PurePosixPath(n).name!=n or digest((d/n).read_bytes())!=h:raise ValueError("invalid member hash")
   cmd=[sys.executable,"-I","-B",str(d/pin["test"])]
   if id=="aq16":cmd.append((d/pin["source"]).read_text())
   cmd.append("-v")
   p=subprocess.run(cmd,cwd=d,env={"PATH":os.environ.get("PATH",""),"HOME":temp,"LANG":"C.UTF-8"},stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
   output=p.stdout+p.stderr
   m=re.search(rb"Ran (\d+) tests? in ",output)
   results.append({"id":id,"head":pin["head"],"zip_sha256":pin["sha256"],"extracted_files":len(names),"methods":int(m.group(1)) if m else None,"exit_code":p.returncode,"output_sha256":digest(output)})
 if not all(row["exit_code"]==0 and row["methods"] for row in results):raise ValueError("test failed")
 return {"python":sys.version.split()[0],"physical_extraction_verified":len(results),"test_methods_replayed":sum(row["methods"] for row in results),"results":results}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("archive_directory",type=pathlib.Path);p.add_argument("--replay-reviewed",action="store_true",required=True)
 args=p.parse_args()
 print(json.dumps(replay(args.archive_directory),indent=2,sort_keys=True))
