"""Build the standalone CC BY-SA 4.0 data lens from three exact public CSV inputs.

No network, package installation, or downloaded code. Python 3.11+.
See SOURCES.md for authors, upstream revisions, fields and transformations.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path

PINS={
    "hygdata_v41.csv":"d9f69fd86bbf90a4e4d52b4c5c53eacfa6dfc0bfdef85bfd94f095e0bebe4ebd",
    "NGC.csv":"e78523ee0cf278d6e6baa74ea967b2e128f5a4567912d7be56620f860b93f63c",
    "addendum.csv":"c93f983dda6780b76b7b2e9271a856a892627710148a982ee98101a54c642fdd"
}


def read(root,name,sep=";"):
    source=root/name
    if source.is_symlink() or source.stat().st_size>34000000:
        raise ValueError("Use physical reference CSV files only")
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("Reference revision differs for "+name)
    yield from csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),delimiter=sep)


def angle(x):
    a,b,c=x.lstrip("+-").split(":")
    value=int(a)+int(b)/60+float(c)/3600
    return (-1 if x.startswith("-") else 1)*value


def scalar(x,kind=float):
    return kind(x) if x else None


def identifier(x):
    return re.sub(r"^(NGC|IC|M)0*(\d+)",r"\1\2",x)


def make(root):
    bright=[]
    for r in read(root,"hygdata_v41.csv",","):
        if r["id"]=="0" or float(r["mag"])>6.5:
            continue
        distance=float(r["dist"])
        bright.append([int(r["id"]),scalar(r["hip"],int),scalar(r["hr"],int),r["bf"].strip(),r["proper"],r["con"],
            round(float(r["ra"])*15,6),float(r["dec"]),float(r["mag"]),scalar(r["ci"]),r["spect"],
            distance if 0<distance<100000 else None,float(r["pmra"]),float(r["pmdec"])])
    bright.sort(key=lambda r:(r[8],r[0]))
    objects=[]
    for name in ("NGC.csv","addendum.csv"):
        for r in read(root,name):
            if r["Type"] in {"NonEx","Dup"} or (r["Type"] in {"*","**","Other"} and not r["M"]):
                continue
            objects.append([identifier(r["Name"]),scalar(r["M"],int),r["Type"],r["Const"],
                round(angle(r["RA"])*15,6),round(angle(r["Dec"]),6),
                *[scalar(r[k]) for k in ("V-Mag","B-Mag","MajAx","MinAx","PosAng")],r["Common names"]])
    if len(bright)!=8920 or len(objects)!=12164:
        raise ValueError("Unexpected catalog count")
    if {r[1] for r in objects if r[1]}!=set(range(1,111))-{102}:
        raise ValueError("Unexpected Messier selection")
    for rows,k in ((bright,6),(objects,4)):
        if len({r[0] for r in rows})!=len(rows):
            raise ValueError("Duplicate identifier")
        for row in rows:
            if not (0<=row[k]<360 and -90<=row[k+1]<=90):
                raise ValueError("Invalid position")
            for v in row:
                if isinstance(v,str) and (len(v)>160 or any(ord(c)<32 for c in v)):
                    raise ValueError("Unbounded text")
    return {"attribution":"Adapted from HYG 4.1 by David Nash, Astronexus and OpenNGC by Mattia Verga. CC BY-SA 4.0.",
        "license":"https://creativecommons.org/licenses/by-sa/4.0/",
        "sources":["https://github.com/astronexus/HYG-Database","https://github.com/mattiaverga/OpenNGC"],
        "epoch":"J2000","bright":bright,"objects":objects}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--check",action="store_true")
    opt=p.parse_args()
    data=make(opt.inputs)
    raw=(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode("utf8")
    if opt.check:
        if opt.output.read_bytes()!=raw:
            raise ValueError("Index differs")
    else:
        with opt.output.open("xb") as f:
            f.write(raw)
    print(json.dumps(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                          bright=len(data["bright"]),objects=len(data["objects"]))))


if __name__=="__main__":
    main()
