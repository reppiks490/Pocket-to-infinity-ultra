"""Declarative fixed-origin public GET connector, no credentials or writes."""
import json,re,threading,time,math
from datetime import date,datetime,timezone
from pathlib import Path
from urllib.parse import quote,urlencode,urlsplit
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError
from pocket_executor import Route,Refused,ProviderError,NoRedirect,MAX_RESPONSE,fields,strval
from pypi_stream import read_pypi_info,read_bounded_bytes,ProjectionError,npm_index_result
PINS=json.loads((Path(__file__).resolve().parent.parent/"worker"/"universe-rest-pins.json").read_text())
locks={s["origin"]:threading.Lock() for s in PINS.values()};cooldown={};gate=threading.BoundedSemaphore(3)
def ror_id_valid(value):
    if not isinstance(value,str) or not re.fullmatch(r"0[0-9a-hj-km-np-tv-z]{6}[0-9]{2}",value):return False
    alphabet="0123456789abcdefghjkmnpqrstvwxyz";n=0
    for c in value[:7]:n=n*32+alphabet.index(c)
    return int(value[-2:])==98-(n*100)%97
def validate(route,args):
    s=PINS[route];spec=s["fields"];req={k for k,v in spec.items() if "default" not in v};a=fields(args,req,set(spec)-req);r={}
    for k,f in spec.items():
        v=a.get(k,f.get("default"))
        if f["type"]=="integer":
            if type(v)is not int or not f["min"]<=v<=f["max"]:raise Refused("Invalid bounded integer")
        elif f["type"]=="string":
            v=strval(v,f["max"])
            if ("pattern" in f and not re.fullmatch(f["pattern"],v)) or any(x in (".","..") for x in v.split("/")):raise Refused("Invalid public query identifier")
        else:raise Refused("Unsupported field")
        r[k]=v
    if route=="treasury.interest_expense_month":
        from calendar import monthrange
        d=bank_date(r["date"])
        if d is None or d<date(2010,5,31) or d.day!=monthrange(d.year,d.month)[1] or (datetime.now(timezone.utc).date()-d).days<90:raise Refused("Use historical completed month-end at least 90 days old")
    if route=="treasury.mspd_table1_snapshot":
        from calendar import monthrange
        d=bank_date(r["date"])
        if d is None or d<date(2001,1,31) or d.day!=monthrange(d.year,d.month)[1] or (datetime.now(timezone.utc).date()-d).days<30:raise Refused("Use a completed historical month-end at least 30 days old")
    if route=="treasury.auction_date_metadata":
        d=bank_date(r["date"])
        if d is None or not date(1979,11,15)<=d<datetime.now(timezone.utc).date():raise Refused("Invalid historical auction date")
    if route=="treasury.mts_table1_snapshot":
        from treasury_mts_projection import plan as treasury_plan
        try:treasury_plan(r)
        except (ValueError,TypeError):raise Refused("Invalid Treasury historical date") from None
    if route.startswith("usgs_earthquake."):
        first,last=bank_date(r["start"]),bank_date(r["end"])
        if first is None or last is None or not date(2000,1,1)<=first<last or (last-first).days>7 or (datetime.now(timezone.utc).date()-last).days<30:raise Refused("Use a historical USGS date interval of 1 to 7 days")
    if route=="nasa_cmr.granule_search":
        first,last=bank_date(r["start"]),bank_date(r["end"])
        if first is None or last is None or not date(2000,1,1)<=first<=last or (last-first).days>6 or (datetime.now(timezone.utc).date()-last).days<90:raise Refused("Use completed historical UTC date span, 1 to 7 days")
    if route=="copernicus.stac_search":
        w,south,e,n=map(float,r["bbox"].split(","));first,last=bank_date(r["start"]),bank_date(r["end"])
        if not (-180<=w<e<=180 and -90<=south<n<=90 and .5<=e-w<=10 and .5<=n-south<=10) or first is None or last is None or not date(2015,1,1)<=first<=last or (last-first).days>7 or (datetime.now(timezone.utc).date()-last).days<30:raise Refused("Use bounded coarse historical area/date span")
    if route=="noaa_erddap.blended_wind_point":
        first,last=bank_date(r["start"]),bank_date(r["end"])
        if first is None or last is None or not date(1990,1,1)<=first<=last<datetime.now(timezone.utc).date() or (last-first).days>6 or abs(float(r["lat"]))>90 or abs(float(r["lon"]))>180:raise Refused("Invalid NOAA historical point or date span")
    if route in ("nasa_power.monthly_point","nasa_power.climatology_point"):
        if abs(float(r["lat"]))>90 or abs(float(r["lon"]))>180 or (route=="nasa_power.monthly_point" and not 1981<=r["start_year"]<=r["end_year"]<datetime.now(timezone.utc).year ) or (route=="nasa_power.monthly_point" and r["end_year"]-r["start_year"]>4):raise Refused("Invalid NASA historical coordinates or year range")
    if route=="nasa_power.hourly_temperature_point":
        d=bank_date(r["date"][:4]+"-"+r["date"][4:6]+"-"+r["date"][6:])
        if d is None or d<date(2001,1,1) or (datetime.now(timezone.utc).date()-d).days<90 or abs(float(r["lat"]))>90 or abs(float(r["lon"]))>180:raise Refused("Invalid historical hourly temperature coordinates or date")
    if route=="nasa_power.daily_point":
        from nasa_power_projection import plan
        try:plan(nasa_args(r))
        except (ValueError,TypeError,KeyError):raise Refused("Invalid NASA historical coordinates, dates or parameters") from None
    if route=="crossref.journal":
        d=r["issn"].replace("-","");check=10 if d[-1]=="X" else int(d[-1])
        if (sum(int(d[i])*(8-i) for i in range(7))+check)%11:raise Refused("Invalid ISSN checksum")
    if route=="ror.organization" and not ror_id_valid(r["id"]):raise Refused("Invalid ROR checksum")
    if route=="bankcanada.fx_daily_panel_historical":
        start,end=bank_date(r["start"]),bank_date(r["end"])
        if start is None or end is None or not date(2017,1,3)<=start<=end or (end-start).days>6 or (datetime.now(timezone.utc).date()-end).days<90:raise Refused("Use 1 to 7 historical days at least 90 days old")
    if route=="bankcanada.series_historical":
        start,end=bank_date(r["start"]),bank_date(r["end"])
        if start is None or end is None or not 0<=(end-start).days<=13:raise Refused("Invalid bounded history date range")
    if route=="statcan.changed_tables" and bank_date(r["date"]) is None:raise Refused("Invalid calendar date")
    return r
def nasa_args(a):return {"lat":float(a["lat"]),"lon":float(a["lon"]),"start":a["start"],"end":a["end"],"parameters":a["parameters"].split(",")}
def hackernews_response(route,args,val):
    if not route.startswith("hackernews."):return val
    def require(ok):
        if not ok:raise ProviderError("Incomplete or mismatched Hacker News public metadata")
    def ident(x):return type(x) is int and 1<=x<=1000000000
    if route=="hackernews.feed_ids":
        max_items=200 if args["feed"] in ("askstories","showstories","jobstories") else 500
        require(isinstance(val,list) and len(val)<=max_items and all(ident(x) for x in val) and len(set(val))==len(val))
        return {"items":[{"id":n,"feed":args["feed"],"rank":i+1} for i,n in enumerate(val)]}
    require(isinstance(val,dict) and ident(val.get("id")) and val["id"]==args["id"] and val.get("type") in ("story","job") and isinstance(val.get("title"),str) and bool(val["title"].strip()) and len(val["title"])<=300 and type(val.get("time")) is int and 0<val["time"]<=4102444800)
    require(("dead" not in val or val["dead"] is False) and ("deleted" not in val or val["deleted"] is False))
    item={k:val[k] for k in ("id","type","title","time")};item["discussion_url"]="https://news.ycombinator.com/item?id="+str(val["id"])
    for c in ("score","descendants"):
        if c in val:
            require(type(val[c]) is int and 0<=val[c]<=2**53-1);item[c]=val[c]
    return {"item":item}
def statcan_response(route,args,val):
    if not route.startswith("statcan."):return val
    def require(ok):
        if not ok:raise ProviderError("Incomplete or mismatched Statistics Canada metadata")
    require(isinstance(val,dict) and val.get("status")=="SUCCESS" and "object" in val)
    obj=val["object"]
    if route=="statcan.table_csv_locator":
        language="eng" if args["language"]=="en" else "fra"
        expected=f'https://www150.statcan.gc.ca/n1/tbl/csv/{args["product_id"]}-{language}.zip'
        require(obj==expected);return {"object":{"productId":args["product_id"],"language":args["language"],"download_url":obj}}
    if route=="statcan.changed_tables":
        if isinstance(obj,list) and len(obj)==1 and isinstance(obj[0],list):obj=obj[0]
        require(isinstance(obj,list))
        for r in obj:
            require(isinstance(r,dict) and type(r.get("responseStatusCode")) is int and r["responseStatusCode"]==0 and type(r.get("productId")) is int and 10000000<=r["productId"]<=99999999 and isinstance(r.get("releaseTime"),str) and r["releaseTime"][:10]==args["date"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]",r["releaseTime"]))
        return {"object":obj}
    raise ProviderError("Unknown Statistics Canada operation")
def bank_date(x):
    if not isinstance(x,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",x) or not "1900-01-01"<=x<="2099-12-31":return None
    try:return date.fromisoformat(x)
    except ValueError:return None
def bank_canada_response(route,args,val):
    def text(x):return isinstance(x,str) and bool(x.strip()) and len(x)<=4000
    def require(ok):
        if not ok:raise ProviderError("Incomplete or mismatched Bank of Canada source metadata")
    if route in ("bankcanada.fx_daily_group_metadata","bankcanada.fx_daily_panel_historical"):
        group=val.get("groupDetail") if isinstance(val,dict) else None
        require(isinstance(group,dict) and group.get("label")=="Daily exchange rates" and group.get("metadata")=={"unit":"Canadian dollars per foreign currency unit","frequency":"Business daily"} and val.get("terms")=={"url":"https://www.bankofcanada.ca/terms/"})
        base={"group":"FX_RATES_DAILY","frequency":"Business daily","unit":"Canadian dollars per foreign currency unit","source_attribution":"Bank of Canada","source_terms":"https://www.bankofcanada.ca/terms/","scope":"INDICATIVE_STATISTICAL_DAILY_AVERAGES_NOT_EXECUTABLE_QUOTES","projection_notice":"Selected and reorganized source metadata; rates unchanged; free from Bank of Canada."}
        def series_meta(k,v):
            require(isinstance(k,str) and re.fullmatch(r"FX[A-Z]{3}CAD",k) and isinstance(v,dict) and v.get("label")==k[2:5]+"/CAD" and v.get("dateFormat")=="daily")
            return {"id":k,"label":v["label"]}
        if route=="bankcanada.fx_daily_group_metadata":
            raw=group.get("groupSeries");require(group.get("name")=="FX_RATES_DAILY" and isinstance(raw,dict) and 1<=len(raw)<=50)
            return {**base,"series":[series_meta(k,raw[k]) for k in sorted(raw)]}
        raw=val.get("seriesDetail");rr=val.get("observations");keys=["FXEURCAD","FXGBPCAD","FXJPYCAD","FXUSDCAD","FXAUDCAD"]
        require(isinstance(raw,dict) and isinstance(rr,list) and len(rr)<=7 and all(k in raw for k in keys))
        series=[series_meta(k,raw[k]) for k in keys]
        seen=set();out=[]
        for row in rr:
            require(isinstance(row,dict))
            d=row.get("d");require(bank_date(d) is not None and args["start"]<=d<=args["end"] and d not in seen)
            seen.add(d);cells={}
            for k in keys:
                if k not in row:cells[k]={"state":"absent","value":None};continue
                v=row[k];require(isinstance(v,dict) and "v" in v)
                x=v["v"];require(x is None or isinstance(x,str) and len(x)<=40 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",x) and 0<float(x)<1e8)
                cells[k]={"state":"null" if x is None else "published","value":x}
            out.append({"date":d,"rates":cells})
        return {**base,"series":series,"observations":sorted(out,key=lambda r:r["date"])}
    if route=="bankcanada.series_metadata":
        r=val.get("seriesDetails") if isinstance(val,dict) else None
        require(isinstance(r,dict) and r.get("name")==args["series"] and text(r.get("label")) and text(r.get("description")))
        return val
    if route!="bankcanada.series_historical":return val
    require(isinstance(val,dict) and isinstance(val.get("seriesDetail"),dict))
    detail=val["seriesDetail"].get(args["series"]);rr=val.get("observations")
    require(isinstance(detail,dict) and text(detail.get("label")) and text(detail.get("description")) and isinstance(rr,list) and len(rr)<=14)
    seen=set();out=[]
    for r in rr:
        require(isinstance(r,dict));d=r.get("d");v=r.get(args["series"])
        require(bank_date(d) is not None and args["start"]<=d<=args["end"] and d not in seen and isinstance(v,dict) and "v" in v)
        x=v["v"];require(x is None or isinstance(x,str) and len(x)<=80 and re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?",x) and math.isfinite(float(x)))
        seen.add(d);out.append(dict(date=d,series=args["series"],source_value=x,label=detail["label"],description=detail["description"]))
    return {"observations":out}
def crates_path(name):
    n=name.lower()
    return f"/{len(n)}/{n}" if len(n)<=2 else f"/3/{n[0]}/{n}" if len(n)==3 else f"/{n[:2]}/{n[2:4]}/{n}"
def crates_project(route,args,raw):
    from security_boundary import parse_provider_json
    rows=[];seen=set()
    for line in raw.splitlines():
        try:d=parse_provider_json(line)
        except Exception:raise ProviderError("Invalid sparse index record") from None
        if not isinstance(d,dict) or type(d.get("name"))is not str or d["name"].lower()!=args["name"].lower() or type(d.get("vers"))is not str or not 1<=len(d["vers"])<=64 or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.+-]+)?",d["vers"]) or d["vers"] in seen or type(d.get("yanked"))is not bool or type(d.get("cksum"))is not str or not re.fullmatch("[a-f0-9]{64}",d["cksum"]):raise ProviderError("Sparse index identity/schema")
        if "rust_version" in d and d["rust_version"] is not None and (type(d["rust_version"]) is not str or not re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?",d["rust_version"])):raise ProviderError("Sparse index Rust version metadata")
        if "v" in d and (type(d["v"]) is not int or not 1<=d["v"]<=2):raise ProviderError("Unsupported sparse index metadata format")
        seen.add(d["vers"]);rows.append(d)
    if not rows or len(rows)>10000:raise ProviderError("Sparse index count")
    def pick(d):return {k:d[k] for k in ("name","vers","cksum","yanked","rust_version","v") if k in d}
    if route=="crates.release_index":return {"observed_versions":len(rows),"order":"registry_index_order_not_semver","releases":[pick(x) for x in rows[-args["limit"]:]]}
    found=[d for d in rows if d["vers"]==args["version"]]
    if len(found)!=1:raise ProviderError("Exact version missing")
    d=found[0];deps=d.get("deps")
    if not isinstance(deps,list) or len(deps)>100 or any(not isinstance(x,dict) or type(x.get("name"))is not str or type(x.get("req"))is not str or ("optional" in x and type(x["optional"]) is not bool) for x in deps):raise ProviderError("Sparse dependency schema")
    return {**pick(d),"dependencies":[{k:x[k] for k in ("name","req","kind","optional","target","package") if k in x} for x in deps]}
def wikidata_project(route,args,val):
    if not isinstance(val,dict) or val.get("error") or val.get("success")!=1:raise ProviderError("Wikidata response schema")
    def label(x):
        if x is None:return None
        if type(x)is not str or len(x)>300:raise ProviderError("Wikidata label schema")
        return x
    def identifier(x):
        return type(x)is str and re.fullmatch(r"Q[1-9][0-9]{0,11}",x) is not None
    if route=="wikidata.entity_search":
        rows=val.get("search")
        if not isinstance(rows,list) or len(rows)>3:raise ProviderError("Wikidata search schema")
        items=[]
        for r in rows:
            if not isinstance(r,dict) or not identifier(r.get("id")) or type(r.get("label"))is not str:raise ProviderError("Wikidata search identity")
            items.append({"id":r["id"],"label":label(r["label"]),"description":label(r.get("description"))})
    else:
        entities=val.get("entities")
        if not isinstance(entities,dict) or set(entities)!={args["id"]}:raise ProviderError("Wikidata entity identity")
        r=entities[args["id"]]
        if not isinstance(r,dict) or r.get("id")!=args["id"] or "missing" in r:raise ProviderError("Wikidata entity missing")
        lang=args.get("language","en")
        def localized(k):
            labels=r.get(k,{})
            if not isinstance(labels,dict):raise ProviderError("Wikidata language schema")
            if lang not in labels:return None
            entry=labels[lang]
            if not isinstance(entry,dict) or entry.get("language")!=lang or type(entry.get("value"))is not str:raise ProviderError("Wikidata language identity")
            return label(entry["value"])
        items=[{"id":args["id"],"label":localized("labels"),"description":localized("descriptions")}]
        if lang!="en":return {"items":items,"language":lang,"scope":"PUBLIC_EXACT_LANGUAGE_LABEL_METADATA_NOT_VERIFIED_FACT"}
    return {"items":items,"scope":"PUBLIC_ENGLISH_LABEL_METADATA_NOT_VERIFIED_FACT"}
def url_for(route,args):
    s=PINS[route];p=re.sub(r"\{([a-z_]+)\}",lambda m:quote(str(args[m[1]]),safe=""),s["path"]);url=s["origin"]+p
    if route.startswith("crates."):url=s["origin"]+crates_path(args["name"])
    if route=="mdn.bcd_feature":
        from mdn_bcd_pinned import plan
        url=plan({"kind":args["kind"],"feature":args["feature"],"browsers":[args["browser"]]})
    q={k:args[v[1:]] if v.startswith("$") else v for k,v in s["query"].items()}
    if route in ("treasury.mspd_table1_snapshot","treasury.interest_expense_month"):q["filter"]="record_date:eq:"+args["date"]
    if route=="treasury.auction_date_metadata":q["filter"]="auction_date:eq:"+args["date"]
    if route=="treasury.mts_table1_snapshot":q["filter"]="record_date:eq:"+args["date"]
    if route=="nasa_cmr.granule_search":q["temporal"]=args["start"]+"T00:00:00Z,"+args["end"]+"T23:59:59Z"
    if route=="copernicus.stac_search":q["datetime"]=args["start"]+"T00:00:00Z/"+args["end"]+"T23:59:59Z"
    if q:url+="?"+urlencode(q)
    if route=="noaa_erddap.blended_wind_point":
        lat=args["lat"];lon=f"{float(args['lon'])%360:.6f}".rstrip("0").rstrip(".")
        dims=f"[({args['start']}T00:00:00Z):({args['end']}T00:00:00Z)][(10.0)][({lat})][({lon})]"
        url+="?"+quote(",".join(v+dims for v in ("windspeed","u_wind","v_wind","mask")),safe=",()")

    u=urlsplit(url)
    if u.scheme!="https" or "https://"+u.netloc!=s["origin"] or u.username or u.password or u.fragment:raise Refused("Unexpected public origin")
    return url
def ptr(v,path):
    for k in path.split("/")[1:]:v=v[int(k)] if isinstance(v,list) else v[k]
    return v
def project(row,keys):
    if not isinstance(row,dict):raise ProviderError("Unexpected public record")
    if not keys:
        if len(row)>100 or any(len(k)>100 or not isinstance(v,str) or len(v)>100 for k,v in row.items()):raise ProviderError("Unexpected tag data")
        return row
    out={}
    for path in keys:
        v=row
        for k in path.split("."):
            if not isinstance(v,dict) or k not in v:break
            v=v[k]
        else:out[path]=v
    if not out:raise ProviderError("Public record lacks expected fields")
    return out
def crossref_identity(route,args,result):
    def check(ok):
        if not ok:raise ProviderError("Unexpected Crossref requested identity")
    if route in ("crossref.work","crossref.agency","datacite.doi"):
        doi=result.get("doi" if route=="datacite.doi" else "DOI")
        # DOI names are ASCII case-insensitive here; retain the source spelling.
        if not isinstance(doi,str) or not re.fullmatch(PINS[route]["fields"]["doi"]["pattern"],doi) or doi.lower()!=args["doi"].lower():
            raise ProviderError("Unexpected requested DOI identity")
        if route=="crossref.agency":
            agency=result.get("agency")
            if not isinstance(agency,dict) or any(not isinstance(agency.get(k),str) or not agency[k].strip() for k in ("id","label")):
                raise ProviderError("Incomplete DOI registration agency metadata")
    elif route=="crossref.deposited_reference_dois":
        doi=result.get("DOI");declared=result.get("reference-count");refs=result.get("reference",[])
        check(isinstance(doi,str) and doi.lower()==args["doi"].lower() and type(declared)is int and 0<=declared<=100000 and isinstance(refs,list) and len(refs)<=500)
        seen=set();out=[];missing=invalid=duplicate=0
        for ref in refs:
            check(isinstance(ref,dict))
            rid=ref.get("DOI")
            if rid is None:missing+=1
            elif not isinstance(rid,str) or len(rid)>260 or not re.fullmatch(PINS[route]["fields"]["doi"]["pattern"],rid):invalid+=1
            elif rid.lower() in seen:duplicate+=1
            else:seen.add(rid.lower());out.append(rid)
        return {"doi":doi,"declared_reference_count":declared,"deposited_rows":len(refs),"missing_doi_rows":missing,"invalid_doi_rows":invalid,"duplicate_doi_rows":duplicate,"unique_doi_count":len(out),"doi_ids":out[:100],"truncated":len(out)>100,"scope":"DEPOSITED_REFERENCE_IDENTIFIERS_NOT_COMPLETE_CITATION_GRAPH"}
    elif route=="crossref.type_metadata":check(result.get("id")==args["type"] and isinstance(result.get("label"),str) and 1<=len(result["label"].strip())<=150)
    elif route=="crossref.member":
        ident=result.get("id")
        valid=(type(ident) in (int,float) and math.isfinite(ident) and int(ident)==ident and 1<=ident<=999999999999) or (isinstance(ident,str) and re.fullmatch(r"[0-9]{1,12}",ident) and int(ident)>0)
        check(valid and int(ident)==int(args["id"]) and isinstance(result.get("primary-name"),str) and bool(result["primary-name"].strip()))
    elif route=="crossref.funder":check(str(result.get("id"))==args["id"] and result.get("uri")=="https://doi.org/10.13039/"+args["id"])
    elif route=="crossref.journal":check(isinstance(result.get("ISSN"),list) and args["issn"] in result["ISSN"])
    elif route=="crossref.prefix":check(result.get("prefix") in (args["prefix"],"https://id.crossref.org/prefix/"+args["prefix"],"http://id.crossref.org/prefix/"+args["prefix"]))
    elif route=="crossref.funder_works":
        for row in result:
            doi=row.get("DOI");fs=row.get("funder")
            check(isinstance(doi,str) and re.fullmatch(r"10\.[0-9]{4,9}/[A-Za-z0-9._;()/:+%-]+",doi) and isinstance(fs,list) and any(isinstance(f,dict) and f.get("DOI")=="10.13039/"+args["id"] for f in fs))
    elif route in ("ror.organization","ror.search"):
        records=result if isinstance(result,list) else [result];seen=set()
        for row in records:
            ident=row.get("id");status=row.get("status");names=row.get("names")
            if not isinstance(ident,str) or not ident.startswith("https://ror.org/") or not ror_id_valid(ident[16:]) or ident in seen or status not in ("active","inactive","withdrawn") or not isinstance(names,list) or not names:raise ProviderError("Unexpected ROR metadata identity")
            if route=="ror.organization" and ident!="https://ror.org/"+args["id"] or route=="ror.search" and status!="active":raise ProviderError("Unexpected ROR requested identity or status")
            seen.add(ident)
    return result
def worldbank_metadata(route,args,result):
    def check(ok):
        if not ok:raise ProviderError("Incomplete or mismatched World Bank source metadata")
    if route=="treasury.auction_date_metadata":
        check(isinstance(result,list) and len(result)<=args["limit"])
        for row in result:
            auction=bank_date(row.get("auction_date"));issue=bank_date(row.get("issue_date"));maturity=bank_date(row.get("maturity_date"))
            check(row.get("auction_date")==args["date"] and auction is not None and issue is not None and maturity is not None and auction<=issue<maturity and row.get("security_type") in ("Bill","Note","Bond","TIPS","FRN") and isinstance(row.get("security_term"),str) and 1<=len(row["security_term"].strip())<=50)
    elif route=="worldbank.source_concepts":
        check(isinstance(result,list) and len(result)==1 and result[0].get("id")==args["source_id"] and isinstance(result[0].get("name"),str) and 1<=len(result[0]["name"].strip())<=200)
        rows=result[0].get("concept");check(isinstance(rows,list) and 1<=len(rows)<=100);seen=set()
        for row in rows:
            check(isinstance(row,dict) and set(row)=={"id","value"} and isinstance(row.get("id"),str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,79}",row["id"]) and row["id"] not in seen and isinstance(row.get("value"),str) and 1<=len(row["value"].strip())<=120)
            seen.add(row["id"])
    elif route=="worldbank.country":
        requested=args["country"].upper();seen=set()
        check(isinstance(result,list) and bool(result) and (requested=="ALL" or len(result)==1))
        for row in result:
            ident,iso=row.get("id"),row.get("iso2Code")
            check(isinstance(ident,str) and re.fullmatch(r"[A-Za-z0-9]{3}",ident) and isinstance(iso,str) and re.fullmatch(r"[A-Za-z0-9]{2}",iso))
            check(isinstance(row.get("name"),str) and bool(row["name"].strip()) and ident.upper() not in seen)
            check(requested=="ALL" or requested==(iso if len(requested)==2 else ident).upper())
            seen.add(ident.upper())
    elif route=="worldbank.indicator":
        for row in result:
            check(row.get("id")==args["indicator"] and isinstance(row.get("name"),str) and bool(row["name"].strip()))
    elif route=="worldbank.series":
        requested=args["country"].upper()
        for row in result:
            indicator,country=row.get("indicator"),row.get("country")
            check(isinstance(indicator,dict) and indicator.get("id")==args["indicator"])
            check(isinstance(country,dict) and isinstance(country.get("id"),str) and bool(country["id"].strip()))
            code=country["id"].upper()
            iso=row.get("countryiso3code")
            check(requested=="ALL" or (len(requested)==2 and code==requested) or (len(requested)==3 and (code==requested or isinstance(iso,str) and iso.upper()==requested)))
            check(isinstance(row.get("date"),str) and bool(row["date"].strip()))
            value=row.get("value")
            check("value" in row and (value is None or type(value) in (int,float) and math.isfinite(value)))
    elif route in ("homebrew.formula_metadata","homebrew.cask_metadata"):
        formula=route=="homebrew.formula_metadata"
        def label(v,n=500):return isinstance(v,str) and 1<=len(v.strip())<=n
        def many(v,n=100):return isinstance(v,list) and len(v)<=n and all(label(x,150) for x in v) and len(set(v))==len(v)
        k="name" if formula else "token";full="full_name" if formula else "full_token"
        if result.get(k)!=args["name"] or result.get(full)!=args["name"] or result.get("tap")!=("homebrew/core" if formula else "homebrew/cask") or not label(result.get("desc")) or any(type(result.get(x))is not bool for x in ("deprecated","disabled")):raise ProviderError("Homebrew package identity mismatch")
        if formula:
            if not label(result.get("versions.stable"),100) or type(result.get("revision"))is not int or not 0<=result["revision"]<=100000 or not many(result.get("dependencies")) or not many(result.get("build_dependencies")) or (result.get("license") is not None and not label(result.get("license"),500)):raise ProviderError("Homebrew formula metadata mismatch")
        elif not label(result.get("version"),200) or not many(result.get("name"),20) or not result["name"]:raise ProviderError("Homebrew cask metadata mismatch")
    elif route=="nasa_cmr.granule_search":
        if not isinstance(result,list) or len(result)>args["limit"]:raise ProviderError("NASA granule search exceeds requested page")
        seen=set()
        for row in result:
            gid=row.get("id")
            if not isinstance(gid,str) or not re.fullmatch(r"G[1-9][0-9]{0,14}-[A-Z0-9_]{1,30}",gid) or gid in seen or row.get("collection_concept_id")!=args["collection"]:raise ProviderError("NASA granule search identity mismatch")
            seen.add(gid)
            worldbank_metadata("nasa_cmr.granule_metadata",{"id":gid},[row])
            first,last=(datetime.fromisoformat(row[k].replace("Z","+00:00")) for k in ("time_start","time_end"))
            if last<datetime.fromisoformat(args["start"]+"T00:00:00+00:00") or first>datetime.fromisoformat(args["end"]+"T23:59:59+00:00"):raise ProviderError("NASA granule outside requested time")
    elif route=="nasa_cmr.granule_metadata":
        if not isinstance(result,list) or len(result)!=1:raise ProviderError("NASA granule absent or ambiguous")
        row=result[0]
        if row.get("id")!=args["id"] or not isinstance(row.get("collection_concept_id"),str) or not re.fullmatch(r"C[1-9][0-9]{0,14}-[A-Z0-9_]{1,30}",row["collection_concept_id"]) or any(not isinstance(row.get(k),str) or not 1<=len(row[k].strip())<=500 for k in ("producer_granule_id","title","data_center")):raise ProviderError("NASA granule identity mismatch")
        try:
            if any(not isinstance(row.get(k),str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z",row[k]) for k in ("time_start","time_end")):raise ValueError()
            first,last=(datetime.fromisoformat(row[k].replace("Z","+00:00")) for k in ("time_start","time_end"))
            if first.tzinfo!=timezone.utc or last.tzinfo!=timezone.utc or first>last:raise ValueError()
        except (KeyError,TypeError,ValueError,AttributeError):raise ProviderError("NASA granule time mismatch") from None
    elif route=="nasa_cmr.collection_by_short_name":
        if not isinstance(result,list) or len(result)>args["limit"]:raise ProviderError("NASA CMR bounded search mismatch")
        seen=set()
        for row in result:
            if row.get("short_name")!=args["short_name"] or not isinstance(row.get("id"),str) or not re.fullmatch(r"C[1-9][0-9]{0,14}-[A-Z0-9_]{1,30}",row["id"]) or row["id"] in seen or any(not isinstance(row.get(k),str) or not 1<=len(row[k].strip())<=500 for k in ("version_id","title","data_center")) or any(k in row and (not isinstance(row[k],str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z",row[k])) for k in ("time_start","time_end")):raise ProviderError("NASA CMR short name identity mismatch")
            seen.add(row["id"])
    elif route=="nasa_cmr.collection_metadata":
        if not isinstance(result,list) or len(result)!=1:raise ProviderError("NASA CMR collection identity absent or ambiguous")
        row=result[0]
        if row.get("id")!=args["id"] or any(not isinstance(row.get(k),str) or not 1<=len(row[k].strip())<=500 for k in ("short_name","version_id","title","data_center")) or any(k in row and (not isinstance(row[k],str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z",row[k])) for k in ("time_start","time_end")):raise ProviderError("NASA CMR collection metadata mismatch")
    elif route=="gbif.organization_metadata":
        if result.get("key")!=args["key"] or not isinstance(result.get("title"),str) or not 1<=len(result["title"].strip())<=500 or ("country" in result and (not isinstance(result["country"],str) or not re.fullmatch(r"[A-Z]{2}",result["country"]))) or ("endorsementApproved" in result and type(result["endorsementApproved"]) is not bool):raise ProviderError("Unexpected GBIF publishing organization identity")
    elif route=="gbif.dataset_metadata":
        publisher=result.get("publishingOrganizationKey")
        if result.get("key")!=args["key"] or not isinstance(publisher,str) or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",publisher) or any(not isinstance(result.get(k),str) or not result[k].strip() for k in ("title","type")):raise ProviderError("Unexpected GBIF dataset registry identity")
    elif route=="usgswater.time_series_metadata":
        check=isinstance(result,list) and len(result)<=2
        if not check:raise ProviderError("USGS time series page exceeds bound")
        seen=set()
        for row in result:
            ident=row.get("id")
            if not isinstance(ident,str) or not re.fullmatch(r"[0-9a-f]{32}",ident) or ident in seen or row.get("properties.monitoring_location_id")!=args["site"] or row.get("properties.parameter_code")!=args["parameter"] or any(not isinstance(row.get("properties."+k),str) or not 1<=len(row["properties."+k].strip())<=200 for k in ("parameter_name","unit_of_measure","computation_period_identifier")) or not isinstance(row.get("properties.statistic_id"),str) or not re.fullmatch(r"[0-9]{5}",row["properties.statistic_id"]):raise ProviderError("USGS time series metadata identity mismatch")
            seen.add(ident)
    elif route in ("usgswater.parameter_code","usgswater.statistic_code"):
        kind="parameter" if route.endswith("parameter_code") else "statistic"
        if result.get("id")!=args["code"] or result.get("properties.id")!=args["code"] or any(not isinstance(result.get("properties."+kind+k),str) or not 1<=len(result["properties."+kind+k].strip())<=500 for k in ("_name","_description")):raise ProviderError("USGS code identity or definition mismatch")
        if kind=="parameter" and any(k in result and result[k] is not None and (not isinstance(result[k],str) or len(result[k])>500) for k in ("properties.unit_of_measure","properties.parameter_group_code","properties.medium","properties.statistical_basis","properties.time_basis")):raise ProviderError("USGS parameter metadata mismatch")
    elif route=="openlibrary.author_works":
        if not isinstance(result,list) or len(result)>args["limit"]:raise ProviderError("Open Library author works page exceeds bound")
        seen=set();out=[]
        for row in result:
            k=row.get("key");t=row.get("title");a=row.get("authors")
            if not isinstance(k,str) or not re.fullmatch(r"/works/OL[1-9][0-9]{0,13}W",k) or k in seen or not isinstance(t,str) or not 1<=len(t.strip())<=500 or not isinstance(a,list) or not 1<=len(a)<=40 or not any(isinstance(x,dict) and isinstance(x.get("author"),dict) and x["author"].get("key")=="/authors/"+args["id"] for x in a):raise ProviderError("Open Library catalog relationship mismatch")
            seen.add(k);out.append({"key":k,"title":t,"author_catalog_key":"/authors/"+args["id"],"scope":"CATALOG_RELATIONSHIP_NOT_VERIFIED_AUTHORSHIP"})
        return out
    elif route=="openlibrary.work_editions":
        seen=set()
        for row in result:
            key=row.get("key");works=row.get("works")
            if not isinstance(key,str) or not re.fullmatch(r"/books/OL[1-9][0-9]{0,13}M",key) or key in seen or not isinstance(row.get("title"),str) or not row["title"].strip() or not isinstance(works,list) or not works or any(not isinstance(w,dict) or not isinstance(w.get("key"),str) or not re.fullmatch(r"/works/OL[1-9][0-9]{0,13}W",w["key"]) for w in works) or not any(w["key"]=="/works/"+args["id"] for w in works):raise ProviderError("Unexpected Open Library edition or linked work identity")
            seen.add(key)
    elif route=="openlibrary.author":
        if result.get("key")!="/authors/"+args["id"] or not isinstance(result.get("name"),str) or not result["name"].strip():raise ProviderError("Unexpected Open Library author identity")
    elif route in ("openlibrary.work","openlibrary.edition"):
        path="/works/" if route=="openlibrary.work" else "/books/"
        if result.get("key")!=path+args["id"] or not isinstance(result.get("title"),str) or not result["title"]:raise ProviderError("Unexpected Open Library requested identity")
        if route=="openlibrary.edition":
            works=result.get("works")
            if not isinstance(works,list) or not works or any(not isinstance(w,dict) or not isinstance(w.get("key"),str) or not re.fullmatch(r"/works/OL[1-9][0-9]{0,13}W",w["key"]) for w in works):raise ProviderError("Unexpected Open Library linked work identity")
    return result
def clinicaltrials_identity(route,args,result):
    if route=="clinicaltrials.study":
        ident=result.get("protocolSection.identificationModule.nctId")
        title=result.get("protocolSection.identificationModule.briefTitle")
        if not isinstance(ident,str) or ident!=args["nct_id"] or not isinstance(title,str) or not title.strip():
            raise ProviderError("Incomplete or mismatched ClinicalTrials.gov registration metadata")
    return result
def govuk_metadata(route,args,result):
    if route=="govuk.content_metadata":
        if result.get("base_path")!="/"+args["slug"] or any(not isinstance(result.get(k),str) or not result[k].strip() for k in ("title","document_type")):
            raise ProviderError("Incomplete or mismatched GOV.UK page metadata")
    return result
def nhtsa_metadata(route,args,result):
    def require(ok):
        if not ok:raise ProviderError("Incomplete or mismatched NHTSA public metadata")
    def text(x):return isinstance(x,str) and bool(x.strip())
    def positive(x):return type(x) is int and x>0
    if route=="nhtsa_vpic.make_types":
        for r in result:require(positive(r.get("VehicleTypeId")) and text(r.get("VehicleTypeName")))
    elif route=="nhtsa_vpic.make_year_models":
        for r in result:require(type(r.get("Make_ID")) is int and r["Make_ID"]==args["make_id"] and text(r.get("Make_Name")) and positive(r.get("Model_ID")) and text(r.get("Model_Name")))
    elif route in ("nhtsa.recall_vehicle_metadata","nhtsa.recall_campaign_metadata"):
        for r in result:
            campaign=r.get("NHTSACampaignNumber");year=r.get("ModelYear")
            require(text(campaign) and bool(re.fullmatch(r"[0-9]{2}[A-Z][0-9]{6}",campaign))
                    and all(text(r.get(k)) for k in ("Manufacturer","ReportReceivedDate","Component","Make","Model"))
                    and (type(year) is int or isinstance(year,str) and bool(re.fullmatch(r"[0-9]{4}",year))))
            if route=="nhtsa.recall_vehicle_metadata":
                require(r["Make"].lower()==args["make"].lower() and r["Model"].lower()==args["model"].lower() and str(year)==str(args["year"]))
            else:require(campaign==args["campaign"])
    return result
def nws_metadata(route,args,result,raw):
    def check(ok):
        if not ok:raise ProviderError("Incomplete or mismatched NWS forecast zone metadata")
    if route=="nws.office_metadata":
        check(result.get("id")==args["office"] and isinstance(result.get("name"),str) and 1<=len(result["name"].strip())<=120 and isinstance(raw,dict) and raw.get("@id")=="https://api.weather.gov/offices/"+args["office"])
    elif route=="nws.zone_metadata":
        check(result.get("id")==args["zone"] and result.get("type")=="forecast" and isinstance(result.get("name"),str) and bool(result["name"].strip()))
    elif route=="nws.zone_forecast":
        # A zone link is optional in the reviewed response; if present it must identify the request.
        props=raw.get("properties",{}) if isinstance(raw,dict) else {}
        if "zone" in props:check(props["zone"]=="https://api.weather.gov/zones/forecast/"+args["zone"])
        check(bool(result));seen=set()
        for row in result:
            number=row.get("number")
            check(type(number) in (int,float) and 0<number<=2**53-1 and math.isfinite(number) and number==int(number) and number not in seen)
            check(all(isinstance(row.get(k),str) and bool(row[k].strip()) for k in ("name","detailedForecast")))
            seen.add(number)
    return result
def zenodo_metadata(route,args,result):
    if route=="zenodo.record":
        title=result.get("metadata.title")
        if type(result.get("id")) is not int or result["id"]!=args["id"] or not isinstance(title,str) or not title.strip():
            raise ProviderError("Incomplete or mismatched Zenodo record metadata")
    return result
def gitlab_metadata(route,args,result):
    if route=="gitlab.project":
        ident=result.get("id");path=result.get("path_with_namespace");name=result.get("name")
        good=type(ident) is int and 0<ident<=2**53-1 and isinstance(path,str) and bool(path.strip()) and isinstance(name,str) and bool(name.strip())
        requested=args["id"]
        good=good and (ident==int(requested) if requested.isascii() and requested.isdecimal() else path.lower()==requested.lower())
        if not good:raise ProviderError("Incomplete or mismatched GitLab project metadata")
    elif route=="gitlab.branch":
        commit=result.get("commit.id")
        if result.get("name")!=args["branch"] or not isinstance(commit,str) or not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})",commit):
            raise ProviderError("Incomplete or mismatched GitLab branch metadata")
    return result
def rubygems_identity(route,args,result):
    if route not in ("rubygems.package","rubygems.version","rubygems.latest"):return result
    version=result.get("version")
    if not isinstance(version,str) or not re.fullmatch(r"[A-Za-z0-9_.+-]{1,60}",version):
        raise ProviderError("Incomplete RubyGems version metadata")
    if route!="rubygems.latest" and result.get("name")!=args["name"]:raise ProviderError("Unexpected RubyGems package identity")
    if route=="rubygems.version" and version!=args["version"]:raise ProviderError("Unexpected RubyGems version identity")
    return result
def reviewed_json_media_type(value,required=None):
    if not isinstance(value,str):return False
    mime=value.split(";",1)[0].strip().lower()
    if required is not None:return mime==required
    return mime=="application/json" or bool(re.fullmatch(r"application/[a-z0-9!#$&^_.+-]+\+json",mime))
def python_statistics_inventory(raw):
    if not isinstance(raw,str) or len(raw.encode("utf-8"))>300000:raise ValueError("bounded HTML")
    title=re.findall(r"<title>statistics [^<>]{1,160} Python (3[.]13[.][0-9]{1,3}) documentation</title>",raw)
    names=re.findall(r'<dt class="sig sig-object py" id="(statistics[.][A-Za-z_][A-Za-z0-9_]*(?:[.][A-Za-z_][A-Za-z0-9_]*)?)">',raw)
    if len(title)!=1 or not 8<=len(names)<=80 or len(set(names))!=len(names) or not {"statistics.mean","statistics.median","statistics.NormalDist"}<=set(names):raise ValueError("document identity")
    return {"module":"statistics","observed_documentation_version":title[0],"symbol_names":names,"documentation_url":"https://docs.python.org/3.13/library/statistics.html","scope":"DOCUMENTED_API_NAMES_ONLY_NOT_RUNTIME_AVAILABILITY"}
def python_numeric_inventory(module,raw):
    if module not in ("math","fractions") or not isinstance(raw,str) or len(raw.encode("utf-8"))>300000:raise ValueError("bounded math/fractions HTML")
    title=re.findall(r"<title>"+module+r" [^<>]{1,160} Python (3[.]13[.][0-9]{1,3}) documentation</title>",raw)
    names=re.findall(r'<dt class="sig sig-object py" id="('+module+r'[.][A-Za-z_][A-Za-z0-9_]*(?:[.][A-Za-z_][A-Za-z0-9_]*)?)">',raw)
    required={"math":{"math.sqrt","math.gcd","math.gamma"},"fractions":{"fractions.Fraction","fractions.Fraction.limit_denominator"}}[module]
    if len(title)!=1 or not 8<=len(names)<=100 or len(set(names))!=len(names) or not required<=set(names):raise ValueError("document identity")
    return {"module":module,"observed_documentation_version":title[0],"symbol_names":names,"documentation_url":"https://docs.python.org/3.13/library/"+module+".html","scope":"DOCUMENTED_API_NAMES_ONLY_NOT_RUNTIME_AVAILABILITY"}
def cran_description(name,raw):
    if not isinstance(raw,str) or len(raw.encode("utf-8"))>64000:raise ValueError("bounded DCF")
    fields={};key=None
    for line in raw.splitlines():
        if not line.strip():continue
        if line[0] in " \t":
            if key is None:raise ValueError("orphan continuation")
            fields[key]+=" "+line.strip()
        else:
            m=re.fullmatch(r"([A-Za-z][A-Za-z0-9@./_-]{0,80}):[ \t]*(.*)",line)
            if not m or m.group(1) in fields:raise ValueError("invalid or duplicate field")
            key=m.group(1);fields[key]=m.group(2)
    if fields.get("Package")!=name or not re.fullmatch(r"[0-9]+(?:[.-][0-9]+)+",fields.get("Version","")) or not 1<=len(fields.get("License",""))<=200 or fields.get("NeedsCompilation") not in (None,"yes","no"):raise ValueError("CRAN identity or schema")
    out={"package":name,"version":fields["Version"],"license":fields["License"],"scope":"DECLARED_PACKAGE_METADATA_NOT_INSTALLED_OR_REVIEWED_CODE"}
    for f,k in (("Depends","depends"),("Imports","imports"),("LinkingTo","linking_to"),("NeedsCompilation","needs_compilation")):
        if f in fields:
            if len(fields[f])>2000:raise ValueError("field exceeds bound")
            out[k]=fields[f]
    return out
def execute(route,args,fetch=None):
    s=PINS[route];origin=s["origin"];url=url_for(route,args)
    if cooldown.get(origin,0)>time.monotonic() or not gate.acquire(blocking=False):raise ProviderError("Public endpoint busy or cooling down")
    if not locks[origin].acquire(blocking=False):gate.release();raise ProviderError("Public endpoint busy")
    try:
        if route=="nuget.version_index":
            discovery="https://api.nuget.org/v3/index.json"
            if fetch:service=fetch(discovery,"application/json")
            else:
                try:
                    from security_boundary import parse_provider_json
                    req=Request(discovery,headers={"Accept":"application/json","User-Agent":"Pocket-Public-Read/0.9"})
                    with build_opener(NoRedirect()).open(req,timeout=12) as r:
                        if not reviewed_json_media_type(r.headers.get("content-type","")):raise ProviderError("NuGet service index MIME mismatch")
                        service=parse_provider_json(read_bounded_bytes(r,deadline=time.monotonic()+12,max_bytes=128000))
                except HTTPError as e:
                    if e.code==429:cooldown[origin]=time.monotonic()+60
                    raise ProviderError("NuGet service discovery HTTP failure; no retry") from None
                except (URLError,TimeoutError,ProjectionError,TypeError,ValueError,UnicodeError):raise ProviderError("NuGet service discovery unavailable; no retry") from None
            if not isinstance(service,dict) or not isinstance(service.get("version"),str) or not re.fullmatch(r"3[.][0-9]+[.][0-9]+",service["version"]) or not isinstance(service.get("resources"),list):raise ProviderError("NuGet service index mismatch")
            matches=[r.get("@id") for r in service["resources"] if isinstance(r,dict) and r.get("@type")=="PackageBaseAddress/3.0.0"]
            if matches!=["https://api.nuget.org/v3-flatcontainer/"]:raise ProviderError("NuGet resource changed; review required")
        if fetch:val=fetch(url,s["accept"])
        else:
            try:
                req=Request(url,headers={"Accept":s["accept"],"User-Agent":"Pocket-Public-Read/0.9"})
                fda_stream=route=="openfda.drug_label_metadata"
                npm_stream=route=="npm.release_index"
                stream_route=fda_stream or npm_stream or route in ("pypi.project","pypi.version","pypi.index")
                top_level=route in ("pypi.index","npm.release_index")
                deadline=time.monotonic()+(30 if stream_route else 18)
                with build_opener(NoRedirect()).open(req,timeout=25 if stream_route else 16) as r:
                    if route=="rust.error_code_link":
                        if r.headers.get("content-type","").split(";",1)[0].strip().lower()!="text/html":raise ProviderError("Expected Rust error code index HTML")
                        from rust_error_index import project as rust_index_project
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=150000);record=rust_index_project(args,raw.decode("utf-8"))
                        except (ProjectionError,ValueError,UnicodeError):raise ProviderError("Rust index response mismatch") from None
                        return {"source_url":url,"source_provider":"doc.rust-lang.org","records":record,"returned_count":1}
                    if route=="cran.package_description":
                        if r.headers.get("content-type","").split(";",1)[0].strip().lower()not in ("","text/plain"):raise ProviderError("Expected CRAN DESCRIPTION text or headerless exact source")
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=64000).decode("utf-8");record=cran_description(args["name"],raw)
                        except (ProjectionError,UnicodeError,ValueError):raise ProviderError("CRAN DESCRIPTION mismatch") from None
                        return {"source_url":url,"source_provider":"cran.r-project.org","records":record,"returned_count":1}
                    if route=="python.numeric_api_inventory":
                        if r.headers.get("content-type","").split(";",1)[0].strip().lower()!="text/html":raise ProviderError("Expected Python numeric documentation HTML")
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=300000).decode("utf-8");record=python_numeric_inventory(args["module"],raw)
                        except (ProjectionError,UnicodeError,ValueError):raise ProviderError("Python numeric documentation mismatch") from None
                        return {"source_url":url,"source_provider":"docs.python.org","records":record,"returned_count":1}
                    if route=="python.statistics_api_inventory":
                        if r.headers.get("content-type","").split(";",1)[0].strip().lower()!="text/html":raise ProviderError("Expected Python statistics HTML")
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=300000).decode("utf-8");record=python_statistics_inventory(raw)
                        except (ProjectionError,UnicodeError,ValueError):raise ProviderError("Python statistics documentation mismatch") from None
                        return {"source_url":url,"source_provider":"docs.python.org","records":record,"returned_count":1}
                    if route=="python.doc_module_link":
                        if r.headers.get("content-type","").split(";",1)[0].strip().lower()!="text/html":raise ProviderError("Expected Python module index HTML")
                        from python_docindex import project as python_index_project
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=500000);record=python_index_project(args,raw.decode("utf-8"))
                        except (ProjectionError,ValueError,UnicodeError):raise ProviderError("Python index response mismatch") from None
                        return {"source_url":url,"source_provider":"docs.python.org","records":record,"returned_count":1}
                    if route=="mdn.bcd_feature":
                        mime=r.headers.get("content-type","").split(";",1)[0].strip().lower()
                        if mime not in ("text/plain","application/json"):raise ProviderError("Expected reviewed MDN JSON bytes")
                        from mdn_bcd_pinned import project as mdn_project
                        from security_boundary import parse_provider_json
                        import hashlib
                        try:
                            raw=read_bounded_bytes(r,deadline=deadline,max_bytes=300000)
                            record=mdn_project({"kind":args["kind"],"feature":args["feature"],"browsers":[args["browser"]]},parse_provider_json(raw))
                        except (ProjectionError,ValueError,TypeError,KeyError,UnicodeError):raise ProviderError("MDN response failed reviewed schema") from None
                        return {"source_url":url,"source_provider":"raw.githubusercontent.com","records":{"source_sha256":hashlib.sha256(raw).hexdigest(),"record":record},"returned_count":1}
                    if route.startswith("crates."):
                        if r.headers.get("content-type","").split(";",1)[0].strip().lower()!="text/plain":raise ProviderError("Expected sparse index text")
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=1000000)
                        except ProjectionError as e:raise ProviderError(str(e)) from None
                        return {"source_url":url,"source_provider":"index.crates.io","records":crates_project(route,args,raw),"returned_count":1}
                    if not reviewed_json_media_type(r.headers.get("content-type","")):raise ProviderError("Public endpoint non-JSON")
                    if fda_stream:
                        if s["pointer"]!="/results" or s["kind"]!="list" or not s["pick"]:raise ProviderError("Reviewed FDA projection contract changed")
                        try: projected,_=read_pypi_info(r,s["pick"],deadline=deadline,max_retained=MAX_RESPONSE,list_limit=args["limit"])
                        except ProjectionError as e:raise ProviderError(str(e)) from None
                        val={"results":projected}
                    elif npm_stream:
                        if s["pointer"]!="" or s["kind"]!="object" or set(s["pick"])!={"name","dist-tags","modified","versions"} or s["accept"]!="application/vnd.npm.install-v1+json":raise ProviderError("Reviewed npm index contract changed")
                        if not reviewed_json_media_type(r.headers.get("content-type",""),"application/vnd.npm.install-v1+json"):raise ProviderError("Expected abbreviated npm metadata")
                        try:val,_=read_pypi_info(r,s["pick"],deadline=deadline,max_retained=MAX_RESPONSE,npm_index=True)
                        except ProjectionError as e:raise ProviderError(str(e)) from None
                    elif stream_route:
                        if s["pointer"]!=("" if top_level else "/info") or s["kind"]!="object" or not s["pick"] or any("." in k for k in s["pick"]):raise ProviderError("Reviewed PyPI projection contract changed")
                        try: projected,_=read_pypi_info(r,s["pick"],deadline=deadline,max_retained=MAX_RESPONSE,top_level=top_level)
                        except ProjectionError as e:raise ProviderError(str(e)) from None
                        val=projected if top_level else {"info":projected}
                    else:
                        try:raw=read_bounded_bytes(r,deadline=deadline,max_bytes=MAX_RESPONSE)
                        except ProjectionError as e:raise ProviderError(str(e)) from None
                        from security_boundary import parse_provider_json
                        try:val=parse_provider_json(raw)
                        except (TypeError,ValueError,UnicodeError):raise ProviderError("Invalid or excessive provider JSON; no retry") from None
            except HTTPError as e:
                if e.code==429:cooldown[origin]=time.monotonic()+60
                raise ProviderError(f"Public endpoint HTTP {e.code}; no retry") from None
            except (URLError,TimeoutError,UnicodeError,json.JSONDecodeError):raise ProviderError("Public response unavailable; no retry") from None
        val=hackernews_response(route,args,statcan_response(route,args,bank_canada_response(route,args,val)))
        if route=="treasury.mts_table1_snapshot":
            from treasury_mts_projection import project as treasury_project
            try:val=treasury_project(args,val)
            except (ValueError,TypeError,KeyError):raise ProviderError("Treasury amount/source schema mismatch") from None
        if route.startswith("wikidata."):val=wikidata_project(route,args,val)
        if route in ("nasa_power.daily_parameters","nasa_power.monthly_parameters","nasa_power.climatology_parameters"):
            temporal=route.split(".")[1].split("_")[0].upper()
            row=val.get(args["parameter"]) if isinstance(val,dict) else None
            if not isinstance(row,dict) or row.get("community")!=args["community"] or row.get("temporal")!=temporal or type(row.get("calculated")) is not bool or any(not isinstance(row.get(k),str) or not 1<=len(row[k])<=500 for k in ("name","units","type")):
                raise ProviderError("NASA POWER parameter identity or schema mismatch")
            val={"code":args["parameter"],"community":args["community"],"temporal":temporal,"name":row["name"],"units":row["units"],"type":row["type"],"calculated":row["calculated"],"source_attribution":"NASA Langley Research Center POWER Project","referencing_guide":"https://power.larc.nasa.gov/docs/referencing/"}
        if route=="treasury.interest_expense_month":
            try:
                keys=("record_date","expense_catg_desc","expense_group_desc","expense_type_desc","month_expense_amt","fytd_expense_amt","src_line_nbr");types=("DATE","STRING","STRING","STRING","CURRENCY","CURRENCY","INTEGER")
                rows=val["data"];meta=val["meta"];total=meta["total-count"];out=[];last=0
                if meta["dataTypes"]!=dict(zip(keys,types)) or type(total)is not int or not 1<=total<=50 or meta.get("count")!=total or meta.get("total-pages")!=1 or not isinstance(rows,list) or len(rows)!=total:raise ValueError("incomplete page")
                for row in rows:
                    if not isinstance(row,dict) or set(row)!=set(keys) or row["record_date"]!=args["date"] or any(not isinstance(row[k],str) or not 1<=len(row[k].strip())<=200 for k in keys[1:4]) or any(not isinstance(row[k],str) or not re.fullmatch(r"(?:null|-?[0-9]{1,18}(?:[.][0-9]{1,8})?)",row[k]) for k in keys[4:6]) or not isinstance(row["src_line_nbr"],str) or not re.fullmatch(r"[1-9][0-9]{0,3}",row["src_line_nbr"]) or int(row["src_line_nbr"])<=last:raise ValueError("row identity")
                    last=int(row["src_line_nbr"]);out.append({k:row[k] for k in keys})
                val={"record_date":args["date"],"rows":out,"row_count":len(out),"unit":"USD (provider decimal strings; no conversion)","source_attribution":"U.S. Treasury Bureau of the Fiscal Service / Interest Expense on Debt Outstanding","source_scope":"HISTORICAL_ACCOUNTING_ROWS_MONTHLY_AND_FISCAL_YTD_NOT_TRADABLE_OR_RELEASE_TIME_PROOF"}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("Treasury interest expense source mismatch") from None
        if route=="treasury.mspd_table1_snapshot":
            try:
                keys=("record_date","security_type_desc","security_class_desc","debt_held_public_mil_amt","intragov_hold_mil_amt");rows=val["data"];meta=val["meta"];total=meta["total-count"];seen=set();out=[]
                if meta["dataTypes"]!=dict(zip(keys,("DATE","STRING","STRING","CURRENCY0","CURRENCY0"))) or type(total) is not int or not 1<=total<=50 or not isinstance(rows,list) or len(rows)!=total:raise ValueError("incomplete table or metadata")
                for row in rows:
                    if set(row)!=set(keys) or row["record_date"]!=args["date"] or any(not isinstance(row[k],str) or not 1<=len(row[k])<=120 for k in keys[1:3]) or any(not isinstance(row[k],str) or not re.fullmatch(r"(?:null|-?[0-9]{1,16}(?:[.][0-9]{1,12})?)",row[k]) for k in keys[3:]):raise ValueError("row identity")
                    key=(row[keys[1]],row[keys[2]])
                    if key in seen:raise ValueError("duplicate class")
                    seen.add(key);out.append({k:row[k] for k in keys})
                val={"record_date":args["date"],"rows":out,"row_count":len(out),"unit":"USD millions (provider decimal strings)","source_attribution":"U.S. Treasury Bureau of the Fiscal Service / MSPD Table 1","source_scope":"HISTORICAL_PROVIDER_HIERARCHICAL_ROWS_DO_NOT_SUM_TOTAL_ROWS_OR_INFER_MARKET_DATA"}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("Treasury MSPD source mismatch") from None
        if route=="openaire.project_metadata":
            try:
                if not isinstance(val,dict) or val.get("id")!=args["id"]:raise ValueError("id")
                title=val["title"];code=val.get("code");acronym=val.get("acronym");start=val.get("startDate");end=val.get("endDate")
                if not isinstance(title,str) or not 1<=len(title)<=500 or any(x is not None and (not isinstance(x,str) or not 1<=len(x)<=120) for x in (code,acronym)) or any(x is not None and bank_date(x) is None for x in (start,end)) or start is not None and end is not None and start>end:raise ValueError("fields")
                val={"id":args["id"],"code":code,"acronym":acronym,"title":title,"start_date":start,"end_date":end,"source_attribution":"OpenAIRE Graph (projected metadata; no endorsement)","source_license":"CC-BY; https://graph.openaire.eu/faq","source_scope":"EXACT_PROJECT_METADATA_NOT_FUNDING_VERIFICATION_OR_CONTACT_DIRECTORY"}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("OpenAIRE project response mismatch") from None
        if route=="openaire.doi_metadata":
            try:
                header=val["header"];rows=val["results"];n=header["numFound"]
                if type(n) is not int or not 0<=n<=1 or type(header["page"]) is not int or header["page"]!=1 or type(header["pageSize"]) is not int or header["pageSize"]!=1 or not isinstance(rows,list) or len(rows)!=n:raise ValueError("ambiguous or invalid result count")
                item=None
                if n:
                    r=rows[0];identifier=r["id"];title=r["mainTitle"];date_s=r["publicationDate"];kind=r["type"];pids=r["pids"]
                    if not isinstance(identifier,str) or not re.fullmatch(r"[A-Za-z0-9_:-]{1,120}",identifier) or not isinstance(title,str) or not 1<=len(title)<=400 or not isinstance(date_s,str) or bank_date(date_s) is None or kind not in ("publication","dataset","software","other") or not isinstance(pids,list) or len(pids)>100 or sum(isinstance(p,dict) and p.get("scheme")=="doi" and isinstance(p.get("value"),str) and p["value"].isascii() and p["value"].lower()==args["doi"].lower() for p in pids)!=1:raise ValueError("record identity")
                    access=r.get("bestAccessRight");label=access.get("label") if isinstance(access,dict) else None
                    if label is not None and (not isinstance(label,str) or not 1<=len(label)<=80):raise ValueError("access label")
                    item={"graph_id":identifier,"title":title,"publication_date":date_s,"type":kind,"provider_access_label":label}
                val={"doi":args["doi"],"found":bool(n),"record":item,"source_attribution":"OpenAIRE Graph (projected metadata; no endorsement)","source_license":"CC-BY; https://graph.openaire.eu/faq","source_scope":"EXACT_DOI_CATALOG_METADATA_NOT_PAPER_CONTENT_OR_ACCESS_PERMISSION"}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("OpenAIRE DOI response mismatch") from None
        if route=="nuget.version_index":
            versions=val.get("versions") if isinstance(val,dict) else None
            pattern=r"[0-9]+(?:[.][0-9]+){2,3}(?:-[a-z0-9]+(?:[.-][a-z0-9]+)*)?"
            if not isinstance(versions,list) or not 1<=len(versions)<=5000 or any(not isinstance(v,str) or len(v)>100 or not re.fullmatch(pattern,v) for v in versions) or len(set(versions))!=len(versions):raise ProviderError("NuGet normalized versions mismatch")
            out=versions[-args["limit"]:];val={"package":args["package"],"versions":out,"version_count":len(versions),"returned":len(out),"truncated":len(out)<len(versions),"source_scope":"NUGET_VERSION_INDEX_PROVIDER_ORDER_NOT_LATEST_OR_INSTALLATION"}
        if route.startswith("usgs_earthquake."):
            try:
                common={"start":args["start"],"end":args["end"],"min_magnitude":args["min_magnitude"],"source_attribution":"USGS Earthquake Hazards Program / ComCat","source_scope":"HISTORICAL_CATALOG_NOT_ALERT_OR_FORECAST"}
                if route.endswith("historical_count"):
                    count,max_allowed=val["count"],val["maxAllowed"]
                    if type(count) is not int or type(max_allowed) is not int or not 0<=count<=2**53-1 or not 1<=max_allowed<=20000:raise ValueError("count")
                    val={**common,"count":count,"max_allowed":max_allowed}
                else:
                    rows=val["features"];items=[];seen=set();first=int(datetime.fromisoformat(args["start"]).replace(tzinfo=timezone.utc).timestamp()*1000);last=int(datetime.fromisoformat(args["end"]).replace(tzinfo=timezone.utc).timestamp()*1000)
                    if val["type"]!="FeatureCollection" or not isinstance(rows,list) or len(rows)>args["limit"]:raise ValueError("shape")
                    for row in rows:
                        i=row["id"];props=row["properties"];g=row["geometry"];t=props["time"];mag=props["mag"];coords=g["coordinates"]
                        if row["type"]!="Feature" or props["type"]!="earthquake" or not isinstance(i,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,60}",i) or i in seen or type(t) is not int or not first<=t<=last or type(mag) not in (int,float) or not math.isfinite(mag) or not args["min_magnitude"]<=mag<=10 or g["type"]!="Point" or not isinstance(coords,list) or len(coords)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in coords) or not -180<=coords[0]<=180 or not -90<=coords[1]<=90 or not -10<=coords[2]<=800:raise ValueError("event identity")
                        seen.add(i);items.append({"id":i,"time_utc_ms":t,"magnitude":mag,"depth_km":coords[2]})
                    if any(a["time_utc_ms"]<b["time_utc_ms"] for a,b in zip(items,items[1:])):raise ValueError("ordering")
                    val={**common,"items":items,"returned":len(items),"may_be_truncated":len(items)==args["limit"]}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("USGS historical response mismatch") from None
        if route=="copernicus.stac_collection_metadata":
            if not isinstance(val,dict) or val.get("id")!=args["collection"] or any(not isinstance(val.get(k),str) or not 1<=len(val[k])<=300 for k in ("title","license","stac_version")):raise ProviderError("Copernicus collection identity mismatch")
            val={"id":val["id"],"title":val["title"],"license":val["license"],"stac_version":val["stac_version"],"source_attribution":"Copernicus Data Space Ecosystem","source_scope":"COLLECTION_METADATA_ONLY_NO_ASSET_FETCH"}
        if route=="copernicus.stac_search":
            try:
                rows=val["features"];results=[];seen=set()
                if not isinstance(rows,list) or len(rows)>args["limit"]:raise ValueError("count")
                for row in rows:
                    p=row["properties"];i=row["id"];t=p["datetime"];cloud=p.get("eo:cloud_cover")
                    if row["collection"]!=args["collection"] or not isinstance(i,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,180}",i) or i in seen or not isinstance(t,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z",t) or not args["start"]<=t[:10]<=args["end"] or cloud is not None and (type(cloud) not in (int,float) or not math.isfinite(cloud) or not 0<=cloud<=100):raise ValueError("item identity")
                    datetime.fromisoformat(t[:-1]+"+00:00");seen.add(i);results.append({"id":i,"collection":row["collection"],"acquired_utc":t,"cloud_cover_percent":cloud})
                val={"collection":args["collection"],"items":results,"returned":len(results),"source_attribution":"Copernicus Data Space Ecosystem","source_scope":"HISTORICAL_CATALOG_METADATA_ONLY_NO_ASSET_LINKS_OR_FETCH"}
            except (ValueError,KeyError,TypeError,AttributeError):raise ProviderError("Copernicus catalog item mismatch") from None
        if route=="noaa_erddap.blended_wind_point":
            try:
                t=val["table"];names=["time","zlev","latitude","longitude","windspeed","u_wind","v_wind","mask"];units=t["columnUnits"];rows=t["rows"];first,last=bank_date(args["start"]),bank_date(args["end"])
                if t["columnNames"]!=names or units!=["UTC","meters","degrees_north","degrees_east","m s-1","m s-1","m s-1",None] or not isinstance(rows,list) or not 1<=len(rows)<=(last-first).days+1:raise ValueError("shape")
                points=[];seen=set()
                for r in rows:
                    if not isinstance(r,list) or len(r)!=8 or not isinstance(r[0],str) or not r[0].endswith("T00:00:00Z") or r[0] in seen:raise ValueError("row")
                    day=bank_date(r[0][:10]);seen.add(r[0])
                    if day is None or not first<=day<=last or any(type(x) not in (float,int) or not math.isfinite(x) for x in r[1:4]) or r[1]!=10 or abs(r[2]-float(args["lat"]))>.5 or abs(((r[3]-float(args["lon"])+180)%360)-180)>.5 or any(x is not None and (type(x) not in (float,int) or not math.isfinite(x)) for x in r[4:]):raise ValueError("point")
                    points.append(dict(zip(names,r)))
                val={"dataset":"noaacwBlendedWindsDaily","points":points,"column_units":dict(zip(names,units)),"requested_wgs84":{"lat":float(args["lat"]),"lon":float(args["lon"])},"source_attribution":"NOAA CoastWatch / NOAA NCEI Blended Seawinds","source_scope":"HISTORICAL_GRID_ESTIMATE_NOT_NAVIGATION_OR_LIVE_OBSERVATION"}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("NOAA ERDDAP point identity mismatch") from None
        if route in ("nasa_power.monthly_point","nasa_power.climatology_point"):
            try:
                g=val["geometry"];coords=g["coordinates"];h=val["header"];v=val["properties"]["parameter"];p=args["parameter"];units=val["parameters"][p]["units"];fill=h["fill_value"]
                if g["type"]!="Point" or len(coords)<2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in coords[:2]) or abs(coords[0]-float(args["lon"]))>.001 or abs(coords[1]-float(args["lat"]))>.001 or set(v)!={p} or type(fill) not in (int,float) or not math.isfinite(fill) or not isinstance(units,str) or not 1<=len(units)<=100:raise ValueError("identity")
                if route.endswith("monthly_point"):
                    years=range(args["start_year"],args["end_year"]+1);periods=[f"{y}{m:02}" for y in years for m in range(1,13)];annual=[f"{y}13" for y in years]
                else:periods="JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split();annual=["ANN"]
                rows=v[p]
                if set(rows)!=set(periods+annual) or any(type(x) not in (int,float) or not math.isfinite(x) for x in rows.values()):raise ValueError("periods")
                val={"coordinates":coords[:2],"parameter":p,"units":units,"periods":{k:rows[k] for k in periods},"annual_values":{k:rows[k] for k in annual},"fill_value":fill,"missing_periods":[k for k in periods+annual if rows[k]==fill],"source_scope":"NASA_POWER_GRIDDED_ESTIMATES_MAY_BE_REVISED_NOT_STATION_OR_LIVE_DATA","source_attribution":"NASA Langley Research Center POWER Project","referencing_guide":"https://power.larc.nasa.gov/docs/referencing/"}
            except (KeyError,TypeError,ValueError,AttributeError):raise ProviderError("NASA historical point schema mismatch") from None
        if route=="nodejs.standard_module_inventory":
            try:
                mod=args["module"];src="doc/api/"+mod+".md"
                if val["type"]!="module" or val["source"]!=src or not isinstance(val["modules"],list) or len(val["modules"])!=1:raise ValueError("source")
                m=val["modules"][0];st=m["stability"];intro=m["introduced_in"]
                if m["type"]!="module" or m["name"]!=mod or m["displayName"]!={"assert":"Assert","string_decoder":"String decoder"}[mod] or type(st)is not int or not 0<=st<=3 or not isinstance(intro,str) or not re.fullmatch(r"v[0-9]+(?:[.][0-9]+){2}",intro):raise ValueError("identity")
                def methods(v):
                    if not isinstance(v,list) or len(v)>80:raise ValueError("methods")
                    names=[]
                    for row in v:
                        n=row["name"]
                        if row["type"]!="method" or not isinstance(n,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",n):raise ValueError("name")
                        names.append(n)
                    unique=list(dict.fromkeys(names))
                    return unique,len(names)
                names,count=methods(m.get("methods",[]));raw=m.get("classes",[])
                if not isinstance(raw,list) or len(raw)>20:raise ValueError("classes")
                classes=[];seen=set()
                for c in raw:
                    n=c["name"]
                    if c["type"]!="class" or not isinstance(n,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:[.][A-Za-z][A-Za-z0-9_]*)?",n) or len(n)>80 or n in seen:raise ValueError("class")
                    seen.add(n);cn,cc=methods(c.get("methods",[]));classes.append({"name":n,"method_names":cn,"method_occurrences":cc})
                if not names and not classes:raise ValueError("empty")
                val={"version":args["version"],"module":mod,"source":src,"method_names":names,"method_occurrences":count,"classes":classes,"module_stability":st,"introduced_in":intro,"documentation_url":"https://nodejs.org/docs/"+args["version"]+"/api/"+mod+".html","scope":"DOCUMENTED_API_NAMES_ONLY_NOT_RUNTIME_OR_SECURITY_CERTIFICATION"}
            except (ValueError,TypeError,KeyError,AttributeError,IndexError):raise ProviderError("Node.js documentation source identity mismatch") from None
        if route=="nodejs.path_api_inventory":
            try:
                if val["type"]!="module" or val["source"]!="doc/api/path.md" or not isinstance(val["modules"],list) or len(val["modules"])!=1:raise ValueError("source")
                m=val["modules"][0];methods=m["methods"];names=[v["name"] for v in methods];introduced=m["introduced_in"];stability=m["stability"]
                if m["type"]!="module" or m["name"]!="path" or m["displayName"]!="Path" or type(stability)is not int or not 0<=stability<=3 or not isinstance(introduced,str) or not re.fullmatch(r"v[0-9]+(?:[.][0-9]+){2}",introduced) or not isinstance(methods,list) or not 1<=len(methods)<=50 or len(set(names))!=len(names) or any(v["type"]!="method" or not isinstance(v["name"],str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",v["name"]) for v in methods):raise ValueError("identity")
                val={"version":args["version"],"module":"path","source":"doc/api/path.md","method_names":names,"module_stability":stability,"introduced_in":introduced,"documentation_url":"https://nodejs.org/docs/"+args["version"]+"/api/path.html","scope":"DOCUMENTED_API_NAMES_ONLY_NOT_RUNTIME_OR_SECURITY_CERTIFICATION"}
            except (ValueError,TypeError,KeyError,AttributeError,IndexError):raise ProviderError("Node.js Path documentation identity mismatch") from None
        if route=="nasa_power.hourly_temperature_point":
            try:
                d=args["date"];g=val["geometry"];c=g["coordinates"];h=val["header"];api=h["api"];vs=val["properties"]["parameter"];p=val["parameters"];fill=h["fill_value"];sources=h["sources"]
                finite=lambda x:type(x) in (int,float) and math.isfinite(x)
                if g["type"]!="Point" or not isinstance(c,list) or len(c)<2 or not all(finite(x) for x in c[:2]) or abs(c[0]-float(args["lon"]))>.001 or abs(c[1]-float(args["lat"]))>.001 or h["time_standard"]!="UTC" or h["start"]!=d or h["end"]!=d or api["name"]!="POWER Hourly API" or not isinstance(api["version"],str) or not re.fullmatch(r"v[0-9]+(?:[.][0-9]+){1,3}",api["version"]) or sources!=["MERRA2"] or set(vs)!={"T2M"} or set(p)!={"T2M"} or p["T2M"]["units"]!="C" or not finite(fill):raise ValueError("source identity")
                rows=vs["T2M"];keys=[f"{d}{i:02}" for i in range(24)]
                if not isinstance(rows,dict) or set(rows)!=set(keys) or any(not finite(rows[k]) for k in keys):raise ValueError("hours")
                val={"coordinates":c[:2],"date":d,"parameter":"T2M","units":"C","time_standard":"UTC","api_version":api["version"],"sources":sources,"fill_value":fill,"hourly_values":{k:rows[k] for k in keys},"missing_hours":[k for k in keys if rows[k]==fill],"source_scope":"NASA_POWER_HISTORICAL_REANALYSIS_GRID_ESTIMATES_MAY_BE_REVISED_NOT_STATION_OR_LIVE","source_attribution":"NASA Langley Research Center POWER Project","referencing_guide":"https://power.larc.nasa.gov/docs/referencing/"}
            except (TypeError,ValueError,KeyError,AttributeError):raise ProviderError("NASA hourly temperature source mismatch") from None
        if route=="nasa_power.daily_point":
            from nasa_power_projection import project as nasa_project
            try:val=nasa_project(nasa_args(args),val)
            except (ValueError,KeyError,TypeError):raise ProviderError("NASA point response mismatch") from None
        if route=="datagov.catalog_keywords":
            if not isinstance(val,dict) or type(val.get("min_count")) is not int or val["min_count"]!=args["min_count"] or type(val.get("size")) is not int or val["size"]!=args["size"] or not isinstance(val.get("keywords"),list) or len(val["keywords"])>args["size"]:raise ProviderError("Data.gov metadata schema")
            rows=val["keywords"]
            if any(not isinstance(r,dict) or type(r.get("keyword")) is not str or not 1<=len(r["keyword"])<=300 or type(r.get("count")) is not int or not args["min_count"]<=r["count"]<=2**53-1 for r in rows):raise ProviderError("Data.gov keyword schema")
            val={"keywords":[{"keyword":r["keyword"],"count":r["count"]} for r in rows],"size":args["size"],"min_count":args["min_count"],"returned_count":len(rows),"scope":"CATALOG_METADATA_COUNTS_NOT_DATASET_RECORDS"}

        try:b=ptr(val,s["pointer"])
        except (KeyError,TypeError,IndexError,ValueError):raise ProviderError("Public response path missing") from None
        if s["kind"]=="list":
            if not isinstance(b,list):raise ProviderError("Public records absent")
            if route=="usgswater.time_series_metadata" and len(b)>2:raise ProviderError("USGS time series page exceeds bound")
            if route=="openlibrary.author_works" and len(b)>args["limit"]:raise ProviderError("Open Library returned too many entries")
            if route=="nasa_cmr.granule_search" and len(b)>args["limit"]:raise ProviderError("NASA granule source page exceeds requested limit")
            result=[project(x,s["pick"]) for x in b[:min(args.get("limit",20),20)]]
        else:
            if route=="npm.release_index":
                try:b=npm_index_result(b)
                except ProjectionError as e:raise ProviderError(str(e)) from None
                if b["name"]!=args["package"]:raise ProviderError("Unexpected npm package identity")
            result=project(b,s["pick"])
        result=gitlab_metadata(route,args,zenodo_metadata(route,args,nws_metadata(route,args,nhtsa_metadata(route,args,govuk_metadata(route,args,worldbank_metadata(route,args,crossref_identity(route,args,result)))),val)))
        result=clinicaltrials_identity(route,args,result)
        result=rubygems_identity(route,args,result)
        return {"source_url":url,"source_provider":urlsplit(origin).hostname,"records":result,"returned_count":len(result) if isinstance(result,list) else 1,**({"source_attribution":"Statistics Canada","source_license":"https://www.statcan.gc.ca/en/terms-conditions/open-licence"} if route.startswith("statcan.") else {})}
    finally:
        interval=s.get("minimum_interval_ms",0)
        if fetch is None and interval:cooldown[origin]=max(cooldown.get(origin,0),time.monotonic()+interval/1000)
        locks[origin].release();gate.release()
def routes():
    return {n:Route(s.get("description","Public REST operation "+n),s["origin"],"public_read",lambda a,http,n=n:execute(n,a),lambda a,n=n:validate(n,a)) for n,s in PINS.items()}
