"""Hand-authored practical task suite; expected values are independently calculated."""
from math import sqrt
from hashlib import sha256
cases=[]
def direct(id,domain,prompt,route,args,expect,paraphrase=None):
 cases.append(dict(id=id,domain=domain,prompt=prompt,route=route,arguments=args,expect=expect,paraphrase=paraphrase))
def workflow(id,domain,prompt,steps,expect):
 cases.append(dict(id=id,domain=domain,prompt=prompt,steps=steps,expect=expect))
def st(id,intent,arguments):return dict(id=id,intent=intent,arguments=arguments)
def ref(id,path):return {'$ref':id,'path':path}
direct('D01','data','Match inventory rows to supplier records with a left join','data.join',{'left':[{'sku':'A','qty':2},{'sku':'B','qty':4}],'right':[{'sku':'A','supplier':'X'}],'key':'sku','kind':'left'},{'rows':[{'left':{'sku':'A','qty':2},'right':{'sku':'A','supplier':'X'}},{'left':{'sku':'B','qty':4},'right':None}]})
direct('D02','data','Find records that fail our required table schema','data.schema_validate',{'rows':[{'id':3,'name':'Jane'},{'id':'4','extra':1}], 'schema':{'id':{'type':'integer','required':True,'nullable':False},'name':{'type':'string','required':False,'nullable':True}},'allow_extra':False},{'valid':False,'error_count':2})
direct('D03','engineering','Compare dependency lockfile integrity drift when version remains unchanged','dev.lock_diff',{'before':[['lib','2.0.0','hash-a'],['old','1.0.0','m']],'after':[['lib','2.0.0','hash-b'],['new','1.0.0','n']]},{'same_version_integrity_changed':['lib'],'added':['new'],'removed':['old']},'Audit lockfile integrity drift in two releases')
direct('D04','engineering','Find breaking API signature changes across two versions','dev.api_contract_diff',{'before':[['load','function','(id)'],['legacy','constant','string']],'after':[['load','function','(id,opts)'],['save','function','(id)']]},{'removed':['legacy'],'changed':['load'],'added':['save'],'compatibility':'REVIEW_REQUIRED'},'Review public API signature changes before release')
direct('D05','engineering','Find incompatible dependency version requirements in this supplied set','dev.semver_conflict_core',{'versions':['1.0.0','2.0.0','3.0.0'],'requirements':[['app','<2.0.0'],['worker','>=2.0.0']],'include_prerelease':False},{'status':'NO_MATCH_IN_SUPPLIED_SET','selected':None,'conflict_core':[['app','<2.0.0'],['worker','>=2.0.0']]},'Locate dependency version conflicts in supplied candidates')
direct('D06','engineering','Check filenames for Windows portability issues before packaging','dev.path_portability_audit',{'paths':['Assets/Logo.svg','assets/logo.svg','CON.txt']},{'portable':False,'invalid_indices':[2],'case_or_duplicate_groups':[[0,1]]},'Audit Windows filename portability in a bundle')
direct('D07','research','Which paper dates straddle my research cutoff date?','research.publication_interval',{'cutoff':'2024-02-16T00:00:00Z','publications':['2023','2024-02','2024-03-01','2024-02-16T00:00:00Z']},{'intervals':[{'status':'at_or_before_cutoff'},{'status':'straddles_cutoff'},{'status':'after_cutoff'},{'status':'at_or_before_cutoff'}],'evidence_scope':'declared_date_precision_not_availability_proof'},'Check research cutoff date uncertainty for published records')
direct('D08','research','Find unresolved bibliography references in my verified identifier list','research.citation_coverage',{'bibliography':[{'kind':'doi','value':'10.1000/a'},{'kind':'doi','value':'10.1000/a'},{'kind':'pmid','value':'123'}],'known':[{'kind':'doi','value':'10.1000/a'}]},{'unique_total':2,'unique_resolved':1,'mentions_total':3,'mentions_resolved':2},'Measure unresolved bibliography identifiers')
direct('D09','research','Compare overlap between two scholarly search result lists','research.query_overlap',{'left':{'source':'a','query_id':'q','observed_at':'2026-01-01T00:00:00Z','identifiers':[{'kind':'doi','value':'10.1000/a'},{'kind':'doi','value':'10.1000/b'}]},'right':{'source':'b','query_id':'q','observed_at':'2026-01-02T00:00:00Z','identifiers':[{'kind':'doi','value':'10.1000/b'},{'kind':'doi','value':'10.1000/c'}]}},{'intersection':['doi:10.1000/b'],'left_only':['doi:10.1000/a'],'right_only':['doi:10.1000/c'],'jaccard':{'numerator':1,'denominator':3}},'Measure scholarly search result overlap across indexes')
direct('D10','planning','Estimate the critical path for this project schedule','graph.critical_path',{'durations':[3,5,2,1],'edges':[[0,1],[0,2],[1,3],[2,3]]},{'duration':9,'path':[0,1,3]})
direct('D11','planning','Find a minimum cost assignment of three technicians to jobs','optimize.assignment',{'costs':[[2,9,6],[8,1,7],[4,5,3]]},{'assignment':[0,1,2],'cost':6})
direct('D12','writing','Count words and characters in my short newsletter draft','text.metrics',{'text':'Hello team.\nReady now.'},{'words':4,'characters':22,'bytes':22,'lines':2},'Measure word count and characters in a draft')
workflow('W01','data','Read my CSV and infer its column types',[
 st('parse','parse csv',{'text':'sku,qty\nA,2\nB,4\n'}),st('schema','infer table schema',{'rows':ref('parse','/rows')})],{'row_count':2,'columns':[{'name':'qty','types':['string'],'missing':0,'nulls':0},{'name':'sku','types':['string'],'missing':0,'nulls':0}]})
workflow('W02','data','Deduplicate a list and export its records as CSV',[
 st('unique','deduplicate rows',{'items':[{'id':'A'},{'id':'A'},{'id':'B'}]}),st('export','rows to csv',{'rows':ref('unique','/items'),'columns':['id']})],{'text':'id\nA\nB\n'})
workflow('W03','planning','Estimate forecast errors, then summarize the error metrics',[
 st('score','forecast error',{'actual':[4,6,8],'predicted':[6,4,8]}),st('summary','average numbers',{'values':[ref('score','/mae'),ref('score','/rmse')]})],{'mean':(4/3+sqrt(8/3))/2,'count':2})
workflow('W04','engineering','Render release inventory to CSV and calculate its SHA-256',[
 st('report','rows to csv',{'rows':[{'file':'a.txt'},{'file':'b.txt'}],'columns':['file']}),st('digest','hash text',{'text':ref('report','/text')})],{'sha256':sha256(b'file\na.txt\nb.txt\n').hexdigest(),'bytes':len(b'file\na.txt\nb.txt\n')})
cases.extend([
 {'id':'P01','domain':'public information','prompt':'Retrieve public GitHub repository metadata for pallets/flask','route':'github.repository','arguments':{'repo':'pallets/flask'},'public':True},
 {'id':'P02','domain':'public information','prompt':'Find earthquake events for January 1 through 2, 2024','route':'usgs.earthquake_query','arguments':{'start':'2024-01-01','end':'2024-01-02'},'public':True},
])
if __name__=='__main__':
 import json
 print(json.dumps(cases,indent=2))
