"""Pinned public measurements and estimates. Runtime access is strictly local."""
import csv
from decimal import Context, Decimal, ROUND_HALF_UP, localcontext
import hashlib
import io
import json
import math
from pathlib import Path
import re
from statistics import median

from .contracts import Refused, Route, fields

DATA = Path(__file__).resolve().parents[1] / "knowledge"
MANIFEST = "f807f42c6bbce829e843ef9d32a876971529aee465c077ffc0848c45fe1915bb"
CTX = Context(prec=48,rounding=ROUND_HALF_UP)
MISSING = "The required data snapshot is missing or altered. Restore it from a trusted source."


def check(ok, why):
    if not ok:
        raise Refused(why)


def read_data(path, sha):
    try:
        check(path.resolve(strict=True)==path and path.is_file() and path.stat().st_size<=180000,MISSING)
        raw=path.read_bytes()
    except (OSError, RuntimeError):
        raise Refused(MISSING) from None
    check(hashlib.sha256(raw).hexdigest()==sha,MISSING)
    return raw.decode("utf8")


def data(key):
    inventory=json.loads(read_data(DATA/"sources.json",MANIFEST))
    check(key in inventory,"Unknown dataset.")
    record=inventory[key]
    text=read_data(DATA/(key+".csv"),record["sha256"])
    rows=list(csv.DictReader(io.StringIO(text,newline="")))
    check(len(rows)==record["rows"],MISSING)
    return rows,dict(dataset=key, **record)


def exact(text):
    return re.sub(r"\s+"," ",text.casefold().strip())


def constant_args(a):
    fields(a,["quantity"],["edition"])
    quantity, edition=a["quantity"],a.get("edition",2022)
    check(type(quantity) is str and 1<=len(quantity.strip())<=100,"Give a named physical constant.")
    check(type(edition) is int and edition in (2018,2022),"Choose the 2018 or 2022 CODATA adjustment.")
    return dict(quantity=exact(quantity),edition=edition)


def constant(quantity,edition):
    rows,source=data("nist"+str(edition))
    matches=[r for r in rows if exact(r["quantity"])==quantity]
    if len(matches)!=1:
        terms=set(re.findall("[a-z0-9]+",quantity))
        likely=[r["quantity"] for r in rows if terms and terms<=set(re.findall("[a-z0-9]+",exact(r["quantity"])))]
        return dict(status="AMBIGUOUS" if likely else "NO_MATCH",candidates=likely[:10],source=source)
    r=matches[0]
    return dict(status="FOUND",source=source,reading=dict(**r,edition=edition,
                exact=r["uncertainty"]=="(exact)", abbreviated="..." in r["value"]))


def revision_args(a):
    fields(a,["older","newer"])
    for k,year in (("older",2018),("newer",2022)):
        r=a[k]
        fields(r,["edition","quantity","value","unit","uncertainty","exact","abbreviated","line"])
        check(all(type(r[key]) is str for key in ("quantity","value","unit","uncertainty","line"))
              and type(r["exact"]) is bool and type(r["abbreviated"]) is bool
              and type(r["edition"]) is int and r["edition"]==year,"Supply the two source readings in order.")
    check(a["older"]["quantity"]==a["newer"]["quantity"],"Use the same physical quantity.")
    return a


def revision(older,newer):
    # Look up both lines again. Do not convert a displayed truncated exact value to a rounded decimal.
    for r in (older,newer):
        check(constant(exact(r["quantity"]),r["edition"]).get("reading")==r,"A physical constant disagrees with the source.")
    if older["unit"]!=newer["unit"]:
        return dict(status="UNIT_CHANGED",difference=None)
    if older["abbreviated"] or newer["abbreviated"]:
        return dict(status="DISPLAY_TRUNCATED",difference=None)
    with localcontext(CTX):
        diff=Decimal(newer["value"])-Decimal(older["value"])
        return dict(status="CHANGED" if diff else "UNCHANGED", difference=str(diff.normalize()) if diff else "0",
                    unit=newer["unit"],uncertainty_changed=older["uncertainty"]!=newer["uncertainty"])


def price_args(a):
    fields(a, ["month"])
    check(type(a["month"]) is str and re.fullmatch(r"(?:19|20)\d\d-(?:0[1-9]|1[012])", a["month"])
          and "1913-01"<=a["month"]<="2026-11","Use YYYY-MM from 1913-01 through 2026-11.")
    return a


def price(month):
    rows,source=data("bls")
    r=next((row for row in rows if row["month"]==month),None)
    check(r is not None, MISSING)
    return dict(status="FOUND" if r["index"] else "UNAVAILABLE",reading=r,source=source)


def amount(text):
    check(type(text) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,10})(?:\.[0-9]{1,2})?",text),
          "Provide a nonnegative USD amount as a decimal string with at most two decimal places.")
    return text


def value_args(a):
    fields(a,["amount","base","target"])
    amount(a["amount"])
    for key in ("base","target"):
        row=a[key]
        fields(row,["month","index","flag","line"])
        price_args({"month":row["month"]})
        check(all(type(x) is str for x in row.values()),"Supply two CPI-U records.")
    return a


def revalue(amount,base,target):
    for r in (base,target):
        check(price(r["month"])["reading"]==r,"The price index differs from the source.")
    if not base["index"] or not target["index"]:
        return dict(status="DATA_GAP",missing=[r["month"] for r in (base,target) if not r["index"]])
    with localcontext(CTX):
        factor=Decimal(target["index"])/Decimal(base["index"])
        adjusted=Decimal(amount)*Decimal(target["index"])/Decimal(base["index"])
        return dict(status="VALUED",amount=amount,adjusted=format(adjusted,".2f"),
                    percent_change=format((factor-1)*100,".4f"),
                    description="US city average, all items, CPI-U, unadjusted. Rounded half up to USD cents.")


def population_args(a):
    fields(a,["places"],["start","end"])
    places=a["places"]
    check(type(places) is list and 1<=len(places)<=12 and
          all(type(place) is str and 1<=len(place.strip())<=35 for place in places),
          "Name one to twelve states, the District of Columbia, Puerto Rico or United States.")
    places=list(map(exact,places))
    check(len(set(places))==len(places),"Choose distinct places.")
    start,end=a.get("start",2020),a.get("end",2024)
    check(type(start) is int and type(end) is int and 2020<=start<=end<=2024,
          "Choose years in ascending order from 2020 through 2024.")
    return dict(places=places,start=start,end=end)


def population(places,start,end):
    rows,source=data("census")
    by_name={exact(r["name"]):r for r in rows}
    series=[]
    missing=[]
    for name in places:
        if name not in by_name:
            missing.append(name)
            continue
        row=by_name[name]
        first,last=int(row[str(start)]),int(row[str(end)])
        with localcontext(CTX):
            pct=format(Decimal(last-first)*100/first,".4f")
        series.append(dict(place=row["name"],first=first,last=last,change=last-first,percent_change=pct,
                           population=[int(row[str(year)]) for year in range(start,end+1)],line=row["line"]))
    return dict(source=source,start=start,end=end,estimates=series,missing=missing,
                labels=[r["place"] for r in series],values=[r["last"] for r in series])


def co2_args(a):
    fields(a,["start","end"])
    check(type(a["start"]) is int and type(a["end"]) is int and 1975<=a["start"]<a["end"]<=2025,
          "Choose at least two complete years from 1975 to 2025.")
    return a


def co2(start,end):
    rows,source=data("noaa")
    annual=[]
    notes=[]
    for year in range(start,end+1):
        months=[row for row in rows if row["month"].startswith(str(year)+"-")]
        check([r["month"] for r in months]==[f"{year}-{i:02d}" for i in range(1,13)],MISSING)
        notes.extend(dict(month=r["month"],flag=r["flag"],line=r["line"]) for r in months if r["flag"])
        with localcontext(CTX):
            avg=sum(Decimal(r["ppm"]) for r in months)/12
            annual.append(dict(year=year,mean_ppm=format(avg,".4f"),first_line=months[0]["line"],
                               last_line=months[-1]["line"],flagged=sum(bool(r["flag"]) for r in months)))
    points=[[r["year"],float(r["mean_ppm"])] for r in annual]
    return dict(annual=annual,flags=notes,source=source,points=points,
                series=[dict(label="Mauna Loa CO2 (ppm)",points=points)])


def trend_args(a):
    fields(a,["points"])
    points=a["points"]
    check(type(points) is list and 2<=len(points)<=180 and
          all(type(p) is list and len(p)==2 and all(type(n) in (int,float) and math.isfinite(n)
               and abs(n)<=1e12 for n in p) for p in points),"Use 2 to 180 bounded numeric [x,y] pairs.")
    check(all(b[0]-a[0]>=1e-9 for a,b in zip(points,points[1:])),"Use strictly increasing, distinct x values.")
    return a


def trend(points):
    xs,ys=zip(*points)
    count=len(xs)
    mx=math.fsum(xs)/count
    my=math.fsum(ys)/count
    dx=[x-mx for x in xs]
    dy=[y-my for y in ys]
    cov=math.fsum(x*y for x,y in zip(dx,dy))
    xx=math.fsum(x*x for x in dx)
    yy=math.fsum(y*y for y in dy)
    slope=cov/xx
    robust=median((yb-ya)/(xb-xa) for i,(xa,ya) in enumerate(points) for xb,yb in points[i+1:])
    residuals=[y-slope*x for x,y in zip(dx,dy)]
    return dict(slope=slope,intercept=my-slope*mx,median_slope=robust,
                r_squared=min(1.0,cov*cov/(xx*yy)) if yy else None,
                max_abs_residual=max(map(abs,residuals)),samples=count,
                definition="Least squares with an intercept and the median slope of all distinct pairs. Descriptive only.")


def routes():
    text={"type":"string","minLength":1}
    year={"type":"integer"}
    row={"type":"object"}
    entries={
        "facts.constant":("Read one named CODATA physical constant and its uncertainty.",constant_args,constant,
                          dict(quantity=text,edition={"enum":[2018,2022]}),["quantity"]),
        "facts.revision":("Verify and compare two published CODATA adjustments for one physical constant.",
                          revision_args,revision,dict(older=row,newer=row),None),
        "facts.cpi":("Find a monthly unadjusted US CPI-U value, including suppressed months.",
                     price_args,price,dict(month={"type":"string","pattern":r"^\d{4}-\d\d$"}),None),
        "facts.purchasing_power":("Check two CPI-U source readings and compute equivalent purchasing power.",
                                 value_args,revalue,dict(amount=text,base=row,target=row),None),
        "facts.population":("Compare 2020 to 2024 Census state population estimates, including percent growth.",
                            population_args,population,dict(places={"type":"array","items":text},start=year,end=year),["places"]),
        "facts.co2_annual":("Average 12 monthly Mauna Loa CO2 values per complete year and preserve observation flags.",
                            co2_args,co2,dict(start=year,end=year),None),
        "series.trend":("Fit least squares and median pair slopes with residuals on numeric [x,y] pairs.",
                        trend_args,trend,dict(points={"type":"array","items":{"type":"array","minItems":2,"maxItems":2,
                                                                              "items":{"type":"number"}}}),None)
    }
    return {k:Route(desc,"Pocket public facts and series", "local_compute",lambda a,_,fn=fn: fn(**a),check_args,
                    dict(type="object",properties=props,required=req or list(props),additionalProperties=False))
            for k,(desc,check_args,fn,props,req) in entries.items()}
