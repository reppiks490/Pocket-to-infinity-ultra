"""Fixed read-only education/collection metadata connectors. No generic URL interface."""
import datetime as dt
import hashlib,json,re,time
from urllib.error import HTTPError,URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler,Request,build_opener

NOBEL='https://api.nobelprize.org/2.1/nobelPrizes'
MET='https://collectionapi.metmuseum.org/public/collection/'
NOBEL_TERMS='https://www.nobelprize.org/about/terms-of-use-for-api-nobelprize-org-and-data-nobelprize-org/'
MET_TERMS='https://metmuseum.github.io/'
BYTE_LIMIT=262144
LICENSE='CC0-1.0'
CATS={'Chemistry','Economic Sciences','Literature','Peace','Physics','Physiology or Medicine'}
class ProviderUnavailable(ValueError):pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def need(ok):
    if not ok:raise ValueError('invalid request or provider projection')
def strict_json(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d and k not in ('__proto__','constructor','prototype'));d[k]=v
        return d
    def invalid(_):raise ValueError('nonfinite')
    return json.loads(raw.decode('utf8','strict'),object_pairs_hook=unique,parse_constant=invalid)
def fields(a,required):
    need(type(a) is dict and set(a)==set(required))
def integer(x,lo,hi):
    need(type(x) is int and lo<=x<=hi);return x
def label(s,maxlen=400):
    need(type(s) is str and len(s)<=maxlen and all(ord(c)>=32 and not 0xD800<=ord(c)<=0xDFFF for c in s));return s
def url_for(route,a):
    if route=='culture.prize_year_metadata':
        fields(a,('year',));year=integer(a['year'],1901,2026)
        return NOBEL+'?'+urlencode({'nobelPrizeYear':year,'limit':6})
    if route=='culture.met_object_metadata':
        fields(a,('object_id',));return MET+'v1/objects/'+str(integer(a['object_id'],1,20000000))
    if route=='culture.met_departments':
        fields(a,());return MET+'v1/departments'
    if route=='culture.met_title_ids':
        fields(a,('title_query','limit'));q=a['title_query'];need(type(q) is str and 1<=len(q)<=100 and q.strip()==q and all(c.isalnum() or c in " -'’," for c in q) and any(c.isalpha() for c in q));n=integer(a['limit'],1,10)
        return MET+'v1.1/search?'+urlencode({'q':q,'title':'true','offset':0,'limit':n})
    raise ValueError('unknown route')
def provider_name(route):return 'nobel' if route=='culture.prize_year_metadata' else 'met'
def project(route,a,j):
    need(type(j) is dict)
    if route=='culture.prize_year_metadata':
        records=j.get('nobelPrizes');meta=j.get('meta')
        need(type(records) is list and len(records)<=6 and type(meta) is dict and meta.get('terms')==NOBEL_TERMS)
        count=integer(meta.get('count'),0,6);need(count==len(records) and meta.get('offset')==0 and meta.get('limit')==6)
        items=[];used=set()
        for x in records:
            need(type(x) is dict and x.get('awardYear')==str(a['year']) and type(x.get('category')) is dict)
            cat=x['category'].get('en');need(cat in CATS and cat not in used);used.add(cat)
            date=x.get('dateAwarded')
            if date is not None:need(type(date) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}',date) and dt.date.fromisoformat(date).isoformat()==date)
            people=x.get('laureates')
            need(people is None or type(people) is list and len(people)<=3 and all(type(z) is dict for z in people))
            items.append({'awardYear':x['awardYear'],'category_en':cat,'dateAwarded':date,'laureate_count':None if people is None else len(people)})
        return {'year':a['year'],'provider_count':count,'returned':len(items),'entries':items,'projection':'Award year, English category, original award-date string and derived count; laureate identities, motivations and monetary fields excluded.'}
    if route=='culture.met_object_metadata':
        need(type(j.get('objectID')) is int and j['objectID']==a['object_id'] and type(j.get('isPublicDomain')) is bool)
        # Basic collection identifying data; no image or image link, artist identity or narrative.
        v={'objectID':j['objectID'],'isPublicDomain':j['isPublicDomain']}
        for k in ('title','department','objectName','objectDate','medium','accessionNumber'):
            need(k in j);v[k]=label(j[k],1500)
        return {'record':v,'projection':'Basic collection metadata only. Public-domain flag is provider metadata, not an image license grant.'}
    if route=='culture.met_departments':
        data=j.get('departments');need(type(data) is list and len(data)<=64 and len(data)>0)
        out=[];seen=set()
        for row in data:
            need(type(row) is dict);i=integer(row.get('departmentId'),1,500);need(i not in seen);seen.add(i)
            out.append({'departmentId':i,'displayName':label(row.get('displayName'))})
        return {'returned':len(out),'departments':out,'projection':'Department IDs and display labels, no objects enumerated.'}
    if route=='culture.met_title_ids':
        total=integer(j.get('total'),0,10000000);ids=j.get('objectIDs');was_null=ids is None
        if was_null:need(total==0);ids=[]
        need(type(ids) is list and len(ids)<=a['limit'] and len(ids)==min(total,a['limit']));out=[integer(v,1,20000000) for v in ids];need(len(set(out))==len(out))
        return {'query':a['title_query'],'limit':a['limit'],'offset':0,'provider_total':total,'returned':len(out),'objectIDs':out,'may_be_truncated':len(out)<total,'provider_null_ids':was_null,'projection':'First bounded title-match ID page only; no object/image retrieval or license inference.'}
    raise ValueError('unknown route')
class Reader:
    """One bounded GET each; stop on provider refusal for current session; no retries."""
    def __init__(self):
        self.last=None;self.blocked=set();self.opener=build_opener(NoRedirect())
    def read(self,route,args):
        url=url_for(route,args);p=provider_name(route)
        if p in self.blocked:raise ProviderUnavailable('provider held for this session')
        if self.last is not None:
            delay=1.1-(time.monotonic()-self.last)
            if delay>0:time.sleep(delay)
        self.last=time.monotonic()
        try:
            req=Request(url,headers={'Accept':'application/json','User-Agent':'Pocket ULTRA educational metadata'},method='GET')
            with self.opener.open(req,timeout=12) as response:
                need(response.status==200 and response.geturl()==url and response.headers.get_content_type()=='application/json')
                raw=response.read(BYTE_LIMIT+1);need(len(raw)<=BYTE_LIMIT)
        except HTTPError as e:
            if e.code in (401,403,429) or 300<=e.code<400:self.blocked.add(p)
            raise ProviderUnavailable('provider refused or unavailable; no retry') from None
        except (URLError,TimeoutError,OSError):
            self.blocked.add(p);raise ProviderUnavailable('provider unavailable; no retry') from None
        data=project(route,args,strict_json(raw))
        return {'source_url':url,'source_provider':'Nobel Prize Outreach' if p=='nobel' else 'The Metropolitan Museum of Art','data_license':LICENSE,'terms_or_docs':NOBEL_TERMS if p=='nobel' else MET_TERMS,'retrieved_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'response_sha256':hashlib.sha256(raw).hexdigest(),'http_status':200,'data':data,'scope':'Bounded public metadata projection. No images, fulltext, credentials, account actions or claims of endorsement.'}
