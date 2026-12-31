"""Independent exact required-field opportunity denominator, no product registry."""
from fractions import Fraction
from form_coverage import audit
import json
def row(i,roles,values):
    return {"id":i,"roles":roles,"values":values}
def request(rows):
    return {"fields":{"a":"integer","b":"boolean","c":"text"},"rows":rows}
def case(name,rows,expected,wrong=None):
    s=audit(request(rows))["summary"]
    actual=(s["required_valid"],s["required"],s["required_fraction"],s["rows_with_required"],s["complete_required_rows"])
    assert actual==expected,(name,actual,expected)
    if wrong is not None:assert actual[2]!=wrong
    return {"case":name,"actual":actual,"expected":expected,"disconfirming_ratio":wrong}
def main():
    one=row("one",{"a":"required","b":"optional","c":"not_applicable"},{"a":0,"b":False,"c":"ignored"})
    three=row("three",{"a":"required","b":"required","c":"required"},{"a":1,"b":None,"c":" "})
    zero=row("zero",{"a":"optional","b":"not_applicable","c":"optional"},{"a":0,"b":False,"c":"present"})
    results=[
        case("weighted_opportunity_not_equal_row_average",[one,three,zero],(2,4,"1/2",2,1),str((Fraction(1)+Fraction(1,3))/2)),
        case("no_required_opportunity",[zero],(0,0,None,0,0),"0"),
        case("observed_false_and_zero", [row("valid",{"a":"required","b":"required","c":"optional"},{"a":0,"b":False})],(2,2,"1",1,1),"0"),
        case("invalid_type_not_complete",[row("bad",{"a":"required","b":"required","c":"required"},{"a":True,"b":0,"c":""})],(0,3,"0",1,0),"1"),
        case("empty_rows",[],(0,0,None,0,0),"0")]
    print(json.dumps({"results":results,"scope":"isolated reviewed S03 fixture; opportunity weighted rate is not mean of row rates; no native host"},sort_keys=True,indent=2))
if __name__=="__main__":main()
