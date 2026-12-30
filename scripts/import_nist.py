"""Validate byte-pinned public NIST StRD files and extract numerical fixtures only.

By default this command is offline and compares its extraction to the committed
JSON. --fetch requests a fixed list of public HTTPS resources into a separate
quarantine with no credentials. --write explicitly replaces derived JSON.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

BASE=Path(__file__).resolve().parents[1]
REF=BASE/"orbit"/"reference"
PINNED=REF/"nist-sources.json"
VALUES=REF/"nist-measurements.json"
NUMBER=r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?"
NAMES={"polynomial":{6,11},"double_peak":{8},"triple_decay":{6},"rational_cubic":{7},
       "saturation":{2},"power":{2},"gaussian":{3},"attenuation":{3}}


def require(value):
    if not value:
        raise ValueError("Unexpected reference data. Preserve quarantine and review the source.")


def numbers(text,n):
    items=text.split()
    require(len(items)==n and all(re.fullmatch(NUMBER,x) for x in items))
    values=list(map(float,items))
    require(all(math.isfinite(x) and abs(x)<1e18 for x in values))
    return values


def extract(item,path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==item["bytes"]<=35000)
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==item["sha256"])
    rows=raw.decode("ascii").splitlines()
    label=item["id"]
    require(rows[0].strip()=="NIST/ITL StRD" and "("+label+".dat)" in rows[1])
    n=item["observations"]
    require(1<n<=500 and len(rows)==60+n and rows[59].strip().startswith("Data:"))
    pairs=[numbers(row,2) for row in rows[60:]]
    linear=item["model"]=="polynomial"
    coeffs,errors,first,second=[],[],[],[]
    for line in rows[20:55]:
        match=re.fullmatch(r"\s*B(\d+)\s+(.+)",line) if linear else re.fullmatch(r"\s*b(\d+)\s*=\s*(.+)",line)
        if match:
            require(int(match[1])==len(coeffs)+(0 if linear else 1))
            z=numbers(match[2],2 if linear else 4)
            if not linear:
                first.append(z[0])
                second.append(z[1])
            coeffs.append(z[-2])
            errors.append(z[-1])
    require(len(coeffs) in NAMES[item["model"]])
    header="\n".join(rows[:59])
    def capture(key):
        m=re.search(r"(?mi)^\s*"+key+r"\s+("+NUMBER+r")\s*$",header)
        require(m)
        return numbers(m[1],1)[0]
    if linear:
        terms=next(row for row in rows if re.match(r"^\s*Residual\s+\d+\s+",row)).split()
        require(int(terms[1])==n-len(coeffs))
        sse=numbers(terms[2],1)[0]
        sigma=capture("Standard Deviation")
        setup={"degree":len(coeffs)-1}
    else:
        sse=capture("Residual Sum of Squares:")
        sigma=capture("Residual Standard Deviation:")
        setup={"starts":[first,second]}
    require(sse>=0 and sigma>=0 and all(x>=0 for x in errors))
    require(math.isclose(sse,sigma**2*(n-len(coeffs)),rel_tol=2e-8,abs_tol=1e-29))
    return dict(id=label,family=item["model"],**setup,x=[r[1] for r in pairs],y=[r[0] for r in pairs],
                certified=dict(parameters=coeffs,standard_errors=errors,sse=sse,sigma=sigma))


def download(item,directory,target):
    curl=shutil.which("curl")
    require(curl and not Path(curl).resolve().is_relative_to(BASE))
    env={"PATH":"/usr/local/bin:/usr/bin:/bin","LANG":"C.UTF-8","HOME":str(directory)}
    for key in ("HTTPS_PROXY","https_proxy","NO_PROXY","no_proxy","CURL_CA_BUNDLE","SSL_CERT_FILE"):
        if key in os.environ:
            env[key]=os.environ[key]
    with tempfile.NamedTemporaryFile(dir=directory,prefix="pending-") as temp:
        result=subprocess.run([curl,"-q","--silent","--show-error","--proto","=https",
            "--max-time","30","--max-filesize","35000","--output",temp.name,
            "--write-out","%{http_code}",item["url"]],capture_output=True,env=env,timeout=35,cwd=directory)
        if result.stdout==b"429":
            raise SystemExit("Rate limited. Stopped this provider without retry.")
        require(result.returncode==0 and result.stdout==b"200")
        extract(item,Path(temp.name))
        os.link(temp.name,target)


def process(directory,fetch=False,write=False):
    require(not directory.resolve().is_relative_to(BASE))
    directory.mkdir(exist_ok=True,parents=True,mode=0o700)
    rows=json.loads(PINNED.read_text())["records"]
    require(len(rows)==len({row["id"] for row in rows})==18)
    output=[]
    for item in rows:
        name=item["id"]
        require(re.fullmatch(r"[A-Za-z0-9]{1,18}",name))
        folder="lls" if item["model"]=="polynomial" else "nls"
        require(item["url"]==f"https://www.itl.nist.gov/div898/strd/{folder}/data/LINKS/DATA/{name}.dat")
        path=directory/(name+".dat")
        if fetch and not path.exists():
            download(item,directory,path)
        output.append(extract(item,path))
    data=("\n".join(["["]+[json.dumps(row,allow_nan=False,separators=(",",":"))+
                          ("," if i+1<len(output) else "") for i,row in enumerate(output)]+["]"])+"\n").encode()
    if write:
        VALUES.write_bytes(data)
    require(VALUES.read_bytes()==data)
    print(json.dumps(dict(files=len(rows),observations=sum(len(r["x"]) for r in output),
        data_sha256=hashlib.sha256(data).hexdigest(),source_bytes=sum(row["bytes"] for row in rows))))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("quarantine",type=Path)
    cli.add_argument("--fetch",action="store_true")
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    process(args.quarantine.resolve(),args.fetch,args.write)
