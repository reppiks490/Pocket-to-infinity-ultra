"""Additional authored evaluation prompts after concept definitions. No tuning from results."""
import json
D=[]
def add(id,route,prompt,args,expect):
 D.append(dict(id=id,domain='additional practical',route=route,prompt=prompt,arguments=args,expect=expect))
add('D31','dev.path_portability_audit','Check for Windows filename conflicts before shipping this bundle',{'paths':['src/File.js','SRC/file.js','PRN']},{'portable':False,'invalid_indices':[2],'case_or_duplicate_groups':[[0,1]]})
add('D32','data.join_cardinality','Estimate potential pairs when joining customer records with invoices',{'left':[{'id':1},{'id':2}],'right':[{'id':1},{'id':1},{'id':3}],'left_keys':['id'],'right_keys':['id'],'pair_budget':3},{'inner_pairs':2,'full_pairs':4,'full_within_budget':False})
add('D33','data.interval_coverage','Which uncovered time gaps remain between these meeting slots?',{'rows':[{'team':'a','s':0,'e':3},{'team':'a','s':4,'e':6}],'group_keys':['team'],'start':'s','end':'e'},{'groups':[{'group':['a'],'covered':[[0,3],[4,6]],'gaps':[[3,4]],'covered_duration':5,'gap_duration':1}]})
add('D34','dev.checksum_list_parse','Extract normalized records from this SHA512 manifest',{'algorithm':'sha512','lines':['B'*128+' *bundle.zip']},{'count':1,'entries':[{'path':'bundle.zip','digest':'b'*128,'mode':'binary'}],'bytes_verified':False})
add('D35','dev.lock_version_inventory','Find multiple package versions installed in dependency tree paths',{'entries':[['one/a','a','0.9.0','h'],['two/a','a','1.0.0','j']]},{'occurrences':2,'multiple_exact_versions':['a'],'same_version_integrity_disagreements':[]})
add('D36','research.source_agreement','Compare source digest records at the research observation cutoff',{'cutoff':'2025-01-01T00:00:00Z','observations':[{'identifier':{'kind':'doi','value':'10.1000/a'},'source':'a','observed_at':'2025-01-01T00:00:00Z','sha256':'a'*64},{'identifier':{'kind':'doi','value':'10.1000/a'},'source':'b','observed_at':'2025-01-02T00:00:00Z','sha256':'b'*64}]},{'after_cutoff_indices':[1]})
add('D37','text.edit_distance','Minimum character substitutions and edits needed to match these strings',{'left':'cat','right':'cut'},{'distance':1})
# Three distinct unseen intents outside concept families, plus two abstract variants
# on covered tasks. Their failures remain visible; explicit route fallback still verifies values.
add('D38','dev.openapi_skeleton','Draft a basic interface description for this product endpoint',{'title':'Products','version':'1.0.0','endpoints':[{'method':'GET','path':'/products','operation_id':'listProducts','summary':'List products','parameters':[],'request_fields':[],'response_status':200,'response_fields':[{'name':'count','type':'integer','required':True}]}]},{'operation_count':1,'path_count':1,'server_started':False})
add('D39','data.csv_render','Turn this little table into an importable comma-separated report',{'rows':[{'sku':'P','amount':5}],'columns':['sku','amount']},{'text':'sku,amount\nP,5\n'})
add('D40','optimize.assignment','Choose who should handle each customer case at minimal combined effort',{'costs':[[1,8],[5,2]]},{'cost':3,'assignment':[0,1]})
add('D41','dev.path_portability_audit','Will everyone on a different operating system be able to unpack this?',{'paths':['a/file','A/FILE']},{'portable':False,'case_or_duplicate_groups':[[0,1]]})
add('D42','text.edit_distance','How far are these two strings apart?',{'left':'abc','right':'abd'},{'distance':1})
print(json.dumps(D,indent=2))
