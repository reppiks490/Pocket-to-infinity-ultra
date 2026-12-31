import csv,io,json,hashlib,platform
from pathlib import Path
from shared_workdays import compare
def cal(i,w,op=(),cl=()):return {"id":i,"weekdays":list(w),"open":list(op),"closed":list(cl)}
def run():
    a=cal("Alpha",[1,3],["2024-01-02"],["2024-01-03"])
    b=cal("Beta",[1,2,4],["2024-01-03"],["2024-01-01"])
    ex1="date,shared,Alpha_status,Beta_status\r\n2024-01-01,no,weekly_open,explicit_closed\r\n2024-01-02,yes,explicit_open,weekly_open\r\n2024-01-03,no,explicit_closed,explicit_open\r\n2024-01-04,no,weekly_closed,weekly_open\r\n"
    ex2="date,shared,Beta_status,Alpha_status\r\n2024-01-01,no,explicit_closed,weekly_open\r\n2024-01-02,yes,weekly_open,explicit_open\r\n2024-01-03,no,explicit_open,explicit_closed\r\n2024-01-04,no,weekly_open,weekly_closed\r\n"
    label="A"+"x"*47
    ex3=f"date,shared,{label}_status,B-2_status\r\n9999-12-31,no,weekly_closed,explicit_open\r\n"
    cases=[]
    for name,inp,expected in [
      ("ordered-reasons",{"start":"2024-01-01","end":"2024-01-04","calendars":[a,b]},ex1),
      ("reversed-column-order",{"start":"2024-01-01","end":"2024-01-04","calendars":[b,a]},ex2),
      ("max-id-and-terminal-date",{"start":"9999-12-31","end":"9999-12-31","calendars":[cal(label,[]),cal("B-2",[],["9999-12-31"])]},ex3),
    ]:
        r=compare(inp);actual=r["csv"];assert actual==expected
        parsed=list(csv.reader(io.StringIO(actual,newline="")))
        assert [x[0] for x in parsed[1:] if x[1]=="yes"]==r["shared_dates"]
        assert [x[0] for x in parsed[1:]]==[x["date"] for x in r["days"]]
        assert all(len(x)==len(parsed[0]) for x in parsed)
        assert [x[2:] for x in parsed[1:]]==[[z["reason"] for z in day["statuses"]] for day in r["days"]]
        cases.append({"id":name,"input":inp,"expected":expected,"actual":actual,"csv_utf8_bytes":len(actual.encode()),"csv_sha256":hashlib.sha256(actual.encode()).hexdigest(),"status":"PASS"})
    inp={"start":"2024-01-01","end":"2024-01-01","calendars":[cal(label+"x",[]),cal("B",[])]}
    try:compare(inp)
    except ValueError as exc:actual=str(exc)
    else:raise AssertionError("overlong id")
    assert actual=="Invalid or duplicate calendar id"
    cases.append({"id":"overlong-id","input":inp,"expected":"Invalid or duplicate calendar id","actual":actual,"status":"EXPECTED_REFUSAL"})
    assert ex1!=ex1.replace("\r\n","\n") and ex1!=ex2
    return {"source_pin":"64cee0bbf864a68bc83098841e2e5c7b6b606d55","source_sha256":hashlib.sha256(Path(__file__).with_name("shared_workdays.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"wrong_line_ending":"DETECTED","canonical_sort_instead_of_declared_order":"DETECTED"},"scope":"exact editable CSV text, parsed inert by Python csv reader; input identifiers are bounded ASCII, no formula execution, real calendar or native host"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
