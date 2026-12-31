import copy,hashlib,json,re,platform
from datetime import datetime,timezone,timedelta
def utc(s):
    if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',s):raise ValueError('UTC_REQUIRED')
    try:return datetime.fromisoformat(s.replace('Z','+00:00'))
    except ValueError:raise ValueError('UTC_REQUIRED')
def validate(packet,expected_commit,reference_time,max_age_seconds):
    required={'source','commit','as_of','grade','method','counterevidence','limitations','artifact_sha256','cases','claim'}
    if not isinstance(packet,dict) or set(packet)!=required:raise ValueError('SCHEMA')
    p=packet
    if not isinstance(p['commit'],str) or not re.fullmatch('[0-9a-f]{40}',p['commit']) or p['commit']!=expected_commit:raise ValueError('PIN_MISMATCH')
    for k in ('source','method','limitations','counterevidence'):
        if not isinstance(p[k],str) or not p[k].strip():raise ValueError('REQUIRED_TEXT')
    if not isinstance(p['artifact_sha256'],str) or not re.fullmatch('[0-9a-f]{64}',p['artifact_sha256']):raise ValueError('HASH_FORMAT')
    age=(utc(reference_time)-utc(p['as_of'])).total_seconds()
    if age<0 or age>max_age_seconds:raise ValueError('FRESHNESS')
    if p['grade'] not in ('source-only','standalone-fixture','actual-isolated'):raise ValueError('GRADE')
    if p['claim'] not in ('source-only','fixture-executed','target-executed'):raise ValueError('CLAIM')
    if not isinstance(p['cases'],list) or len(p['cases'])>1000:raise ValueError('CASES')
    ids=set()
    for c in p['cases']:
        if not isinstance(c,dict) or set(c)!={'id','status'} or not isinstance(c['id'],str) or not c['id'] or c['id'] in ids or c['status'] not in ('PASS','FAIL','REFUSED','NOT_RUN'):raise ValueError('CASES')
        ids.add(c['id'])
    if (p['grade'],p['claim']) not in [('source-only','source-only'),('standalone-fixture','fixture-executed'),('actual-isolated','target-executed')]:raise ValueError('CLAIM_GRADE')
    if p['grade']=='source-only' and any(c['status']!='NOT_RUN' for c in p['cases']):raise ValueError('SOURCE_ONLY_EXECUTION')
    if p['grade']!='source-only' and not any(c['status'] in ('PASS','FAIL','REFUSED') for c in p['cases']):raise ValueError('NO_EXECUTION')
    return {'case_count':len(ids),'passed':sum(c['status']=='PASS' for c in p['cases']),'failed':sum(c['status']=='FAIL' for c in p['cases']),'refused':sum(c['status']=='REFUSED' for c in p['cases']),'not_run':sum(c['status']=='NOT_RUN' for c in p['cases'])}
# All evidence is synthetic. A valid packet is not proof of the truth of its claims.
pin='a'*40; t='2026-12-31T04:00:00Z'
good={'source':'synthetic/fixture','commit':pin,'as_of':'2026-12-31T03:50:00Z','grade':'actual-isolated','method':'fixed oracle','counterevidence':'wrong denominator fails','limitations':'one synthetic case only','artifact_sha256':hashlib.sha256(b'fixture').hexdigest(),'cases':[{'id':'x','status':'PASS'},{'id':'y','status':'NOT_RUN'}],'claim':'target-executed'}
vectors=[('good',{},'OK'),('wrong-pin',{'commit':'b'*40},'PIN_MISMATCH'),('short-hash',{'artifact_sha256':'00'},'HASH_FORMAT'),('stale',{'as_of':'2026-12-31T03:00:00Z'},'FRESHNESS'),('future',{'as_of':'2026-12-31T04:00:01Z'},'FRESHNESS'),('naive-time',{'as_of':'2026-12-31T03:50:00'},'UTC_REQUIRED'),('missing-counterevidence',{'counterevidence':''},'REQUIRED_TEXT'),('duplicate',{'cases':[{'id':'x','status':'PASS'},{'id':'x','status':'FAIL'}]},'CASES'),('source-overclaim',{'grade':'source-only'},'CLAIM_GRADE'),('source-fake-pass',{'grade':'source-only','claim':'source-only'},'SOURCE_ONLY_EXECUTION'),('fixture-overclaim',{'grade':'standalone-fixture'},'CLAIM_GRADE'),('no-execution',{'cases':[{'id':'y','status':'NOT_RUN'}]},'NO_EXECUTION'),('retained-negative',{'cases':[{'id':'z','status':'FAIL'}]},'OK'),('source-only-honest',{'grade':'source-only','claim':'source-only','cases':[{'id':'z','status':'NOT_RUN'}]},'OK')]
cases=[]
for name,patch,expected in vectors:
    p=copy.deepcopy(good);p.update(patch)
    try:summary=validate(p,pin,t,1800);actual='OK'
    except ValueError as e:actual=str(e);summary=None
    cases.append(dict(caseId=name,packet=p,expected=expected,actual=actual,summary=summary,result='PASS' if expected==actual else 'FAIL'))
assert cases[-2]['summary']['failed']==1 # failure must not be promoted to pass
assert cases[1]['actual']!='OK' # naive presence-only validation would pass
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',scope='Saffron-specific synthetic structural guard; not authenticity or artifact verification',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
