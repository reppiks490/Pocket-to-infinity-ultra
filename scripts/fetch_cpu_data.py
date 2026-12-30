"""Check local files by default. --fetch downloads four pinned public inputs only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu.assets import REPO,REVISION,PINS,require,read,inspect,checked_path


def fetch(folder):
    checked_path(folder)
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    curl=shutil.which("curl",path="/usr/local/bin:/usr/bin:/bin")
    require(curl and not Path(curl).resolve().is_relative_to(ROOT),"A trusted system curl is required.")
    env={"PATH":"/usr/local/bin:/usr/bin:/bin","LANG":"C.UTF-8","HOME":str(folder)}
    for k in ("HTTPS_PROXY","https_proxy","NO_PROXY","no_proxy","SSL_CERT_FILE","CURL_CA_BUNDLE"):
        if k in os.environ:
            env[k]=os.environ[k]
    for name,(length,_) in PINS.items():
        target=folder/name
        if target.exists() or target.is_symlink():
            read(folder,name)
            continue
        url="https://huggingface.co/"+REPO+"/resolve/"+REVISION+"/"+name
        # The directory is local, private and unique per run. A cancelled or
        # failed transfer cannot block a later fetch or replace a user's file.
        with tempfile.TemporaryDirectory(prefix=".staging-",dir=folder) as raw:
            stage=Path(raw)
            pending=stage/name
            with pending.open("xb") as out:
                process=subprocess.run([curl,"-q","-s","-L","--max-redirs","4","--proto","=https",
                   "--proto-redir","=https","--connect-timeout","12","--max-time","240",
                   "--max-filesize",str(length),"-w","%{stderr}%{http_code}",url],
                   env=env,cwd=stage,timeout=245,stdout=out,stderr=subprocess.PIPE)
            if process.stderr.endswith(b"429"):
                raise SystemExit("Rate limited. Stopped without retry.")
            require(process.returncode==0 and process.stderr==b"200","Public input unavailable. No activation attempted.")
            read(stage,name)
            os.link(pending,target)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_directory",type=Path)
    parser.add_argument("--fetch",action="store_true")
    args=parser.parse_args()
    if args.fetch:
        fetch(args.model_directory)
    print(json.dumps(inspect(args.model_directory),indent=2))
