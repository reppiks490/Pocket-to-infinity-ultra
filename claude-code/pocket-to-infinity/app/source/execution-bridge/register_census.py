"""Integrate the bounded candidate with a reviewed local Pocket Executor instance."""
from pocket_executor import Route
from census_metadata import plan,execute
ROUTES={
 "census.acs1_group_metadata":"group","census.acs1_variable_metadata":"variable",
 "census.acs1_geography_metadata":"geography","census.acs1_group_index":"group_index"}
def validate(op,args):plan(op,args);return args
def schema(op):
 fields={"year":{"type":"integer","minimum":2015,"maximum":2025}}
 extra={"group":("group","^[BC][0-9]{5}[A-Z]?$"),"variable":("variable","^[BC][0-9]{5}[A-Z]?_[0-9]{3}[A-Z]{1,2}$"),"group_index":("prefix","^[BC][0-9]{1,5}[A-Z]?$")}
 if op in extra:
  k,pat=extra[op];fields[k]={"type":"string","pattern":pat}
 return {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}
def additional_routes():
 return {key:Route("Census ACS1 public metadata: "+op,"https://api.census.gov","public_read",lambda a,http,op=op:execute(op,a),lambda a,op=op:validate(op,a),input_schema=schema(op)) for key,op in ROUTES.items()}
