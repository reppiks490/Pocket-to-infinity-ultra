"""Extract only numeric facts. Supply a local directory with the exact pinned originals.

No network or execution of source files. With --write the output directory must
not already exist. Default compares a fresh extraction with the shipped data.
"""
import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "ultra" / "knowledge"
SOURCES = {
    "nist2018": ("NIST 2018 CODATA adjustment","https://physics.nist.gov/cuu/Constants/ArchiveASCII/allascii_2018.txt",
                 "8c47c05db62c4d314a5244db51a47b4831616e55a8d357ced373a8620ff43be1"),
    "nist2022": ("NIST 2022 CODATA adjustment","https://physics.nist.gov/cuu/Constants/Table/allascii.txt",
                 "77fb90e66c40db3e6eb16630bc9c88e4c7c8beddbe5e71be406f2f26e3f67e67"),
    "census": ("US Census Bureau, Vintage 2024 state population estimates",
               "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/state/totals/NST-EST2024-ALLDATA.csv",
               "b8b50bd345d8a5f33d5c8a28c95aeaa0a50971356f000d9b48276a65fd9022a7"),
    "bls": ("US Bureau of Labor Statistics, CUUR0000SA0",
            "https://download.bls.gov/pub/time.series/cu/cu.data.1.AllItems",
            "27e367de511c91f930f6d6cf21c8e97dc5c46588e827a4da77951f57a455f007"),
    "noaa": ("NOAA Global Monitoring Laboratory, Mauna Loa monthly CO2",
             "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.txt",
             "5dfe76208aa4ae16fcc4bbcf5bf7c44a5241a0bf850a622a760645d7870d7e7b")
}
EXPECTED = {"nist2018":354, "nist2022":355, "bls":1367, "noaa":623, "census":53}


def ensure(condition, msg="Source validation failed"):
    if not condition:
        raise ValueError(msg)


def convert(key, lines):
    if key.startswith("nist"):
        ensure(key[4:] in lines[2])
        yield ["quantity","value","uncertainty","unit","line"]
        for i,line in enumerate(lines[11:],12):
            name, value, uncertainty, unit = (line[a:b].strip() for a,b in [(0,60),(60,85),(85,110),(110,None)])
            value = value.replace(" ","")
            uncertainty = uncertainty.replace(" ","")
            ensure(name and Decimal(value.replace("...","")).is_finite())
            ensure(uncertainty=="(exact)" or Decimal(uncertainty)>=0)
            yield [name, value, uncertainty, unit, i]
    elif key=="census":
        years = list(range(2020,2025))
        yield ["name","code",*years,"line"]
        for i,row in enumerate(csv.DictReader(lines),2):
            if row["SUMLEV"] in ("010","040"):
                values = [int(row["POPESTIMATE"+str(y)]) for y in years]
                ensure(all(n>0 for n in values))
                yield [row["NAME"],row["STATE"],*values,i]
    elif key=="bls":
        yield ["month","index","flag","line"]
        for i,line in enumerate(lines,1):
            parts = line.split()
            if not parts or parts[0]!="CUUR0000SA0" or parts[2]=="M13":
                continue
            ensure(re.fullmatch(r"M(0[1-9]|1[0-2])",parts[2]))
            flag = parts[4] if len(parts)==5 else ""
            ensure(len(parts) in (4,5) and ((parts[3]=="-" and flag=="X") or (not flag and Decimal(parts[3])>0)))
            yield [parts[1]+"-"+parts[2][1:],parts[3] if not flag else "",flag,i]
    elif key=="noaa":
        yield ["month","ppm","days","uncertainty","flag","line"]
        for i,line in enumerate(lines,1):
            if line.startswith("#") or not line.strip():
                continue
            year,month,_,ppm,_,days,sigma,unc = line.split()
            # Use NOAA observations from 1975 onward, after the historical Scripps segment.
            if int(year)<1975:
                continue
            when=f"{year}-{int(month):02d}"
            ensure(250<Decimal(ppm)<600 and 1<=int(month)<=12)
            flag="interpolated" if Decimal(sigma)<0 or Decimal(unc)<0 else ""
            if "2022-12"<=when<="2023-07":
                flag="alternate_site" if when<"2023-07" else "site_transition"
            yield [when,ppm,days,unc if Decimal(unc)>=0 else "",flag,i]


def build(directory):
    manifest = {}
    outputs = {}
    for key,(title,url,sha) in SOURCES.items():
        path=directory/key
        ensure(not path.is_symlink() and path.is_file() and path.stat().st_size<=5_500_000)
        raw=path.read_bytes()
        ensure(hashlib.sha256(raw).hexdigest()==sha, "Source hash mismatch for "+key)
        rows=list(convert(key,raw.decode("ascii").splitlines()))
        ensure(len(rows)-1==EXPECTED[key] and len(set(row[0] for row in rows[1:]))==EXPECTED[key], "Count or identifier mismatch for "+key)
        out=io.StringIO(newline="")
        csv.writer(out,lineterminator="\n").writerows(rows)
        data=out.getvalue().encode("utf8")
        outputs[key+".csv"]=data
        manifest[key]=dict(source=title,url=url,source_sha256=sha,bytes=len(raw),retrieved_utc="2026-12-30",
                           rows=len(rows)-1,sha256=hashlib.sha256(data).hexdigest())
    outputs["sources.json"]=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
    return outputs


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals",type=Path)
    cli.add_argument("--write",type=Path)
    args=cli.parse_args()
    files=build(args.originals)
    if args.write is not None:
        args.write.mkdir(exist_ok=False)
        for name,data in files.items():
            with (args.write/name).open("xb") as stream:
                stream.write(data)
    else:
        ensure(all((DATA/n).read_bytes()==d for n,d in files.items()),"Shipped data mismatch")
    print("Verified",sum(EXPECTED.values()),"rows from",len(SOURCES),"pinned files.")
    print("Manifest",hashlib.sha256(files["sources.json"]).hexdigest())


if __name__=="__main__":
    main()
