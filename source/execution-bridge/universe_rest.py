"""Declarative fixed-origin public GET connector, no credentials or writes."""
import json,re,threading,time,math
from datetime import date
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
    if route=="crossref.journal":
        d=r["issn"].replace("-","");check=10 if d[-1]=="X" else int(d[-1])
        if (sum(int(d[i])*(8-i) for i in range(7))+check)%11:raise Refused("Invalid ISSN checksum")
    if route=="ror.organization" and not ror_id_valid(r["id"]):raise Refused("Invalid ROR checksum")
    if route=="bankcanada.series_historical":
        start,end=bank_date(r["start"]),bank_date(r["end"])
        if start is None or end is None or not 0<=(end-start).days<=13:raise Refused("Invalid bounded history date range")
    if route=="statcan.changed_tables" and bank_date(r["date"]) is None:raise Refused("Invalid calendar date")
    return r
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
def url_for(route,args):
    s=PINS[route];p=re.sub(r"\{([a-z_]+)\}",lambda m:quote(str(args[m[1]]),safe=""),s["path"]);url=s["origin"]+p
    q={k:args[v[1:]] if v.startswith("$") else v for k,v in s["query"].items()}
    if q:url+="?"+urlencode(q)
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
    if route=="worldbank.country":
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
    elif route=="gbif.dataset_metadata":
        publisher=result.get("publishingOrganizationKey")
        if result.get("key")!=args["key"] or not isinstance(publisher,str) or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",publisher) or any(not isinstance(result.get(k),str) or not result[k].strip() for k in ("title","type")):raise ProviderError("Unexpected GBIF dataset registry identity")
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
    if route=="nws.zone_metadata":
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
def execute(route,args,fetch=None):
    s=PINS[route];origin=s["origin"];url=url_for(route,args)
    if cooldown.get(origin,0)>time.monotonic() or not gate.acquire(blocking=False):raise ProviderError("Public endpoint busy or cooling down")
    if not locks[origin].acquire(blocking=False):gate.release();raise ProviderError("Public endpoint busy")
    try:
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
        try:b=ptr(val,s["pointer"])
        except (KeyError,TypeError,IndexError,ValueError):raise ProviderError("Public response path missing") from None
        if s["kind"]=="list":
            if not isinstance(b,list):raise ProviderError("Public records absent")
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
