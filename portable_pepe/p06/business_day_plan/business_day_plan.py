"""Precedence-only project plan on explicitly supplied business dates; no scheduling side effects."""
import csv, datetime as dt, io, re
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
DATE=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
def date(s):
    if type(s) is not str or not DATE.fullmatch(s):raise ValueError("invalid date")
    return dt.date.fromisoformat(s)
def plan(a):
    if type(a) is not dict or set(a)!={"start","end","workweek","holidays","tasks"}:raise ValueError("invalid plan")
    start,end=date(a["start"]),date(a["end"])
    days=(end-start).days
    if not 0<=days<=3660:raise ValueError("invalid horizon")
    week=a["workweek"];holidays=a["holidays"]
    if type(week) is not list or not 1<=len(week)<=7 or any(type(x) is not int or not 1<=x<=7 for x in week) or len(set(week))!=len(week):raise ValueError("invalid workweek")
    if type(holidays) is not list or len(holidays)>3660:raise ValueError("invalid holidays")
    hol=set(map(date,holidays))
    if len(hol)!=len(holidays):raise ValueError("duplicate holiday")
    calendar=[start+dt.timedelta(days=j) for j in range(days+1)]
    working=[d.isoformat() for d in calendar if d.isoweekday() in week and d not in hol]
    rows=a["tasks"]
    if type(rows) is not list or not 1<=len(rows)<=128:raise ValueError("task count")
    tasks={}
    for row in rows:
        if type(row) is not dict or set(row)!={"id","days","predecessors"}:raise ValueError("invalid task")
        ident,n,deps=row["id"],row["days"],row["predecessors"]
        if type(ident) is not str or not ID.fullmatch(ident) or ident in tasks:raise ValueError("invalid or duplicate task ID")
        if type(n) is not int or not 1<=n<=3660:raise ValueError("invalid duration")
        if type(deps) is not list or len(deps)>128 or any(type(x) is not str or not ID.fullmatch(x) for x in deps) or len(set(deps))!=len(deps):raise ValueError("invalid predecessor list")
        tasks[ident]=(n,deps)
    if any(d not in tasks for _,deps in tasks.values() for d in deps):raise ValueError("unknown predecessor")
    pending=set(tasks);finish={};begin={};order=[]
    while pending:
        ready=sorted(i for i in pending if all(d in finish for d in tasks[i][1]))
        if not ready:raise ValueError("dependency cycle")
        for i in ready:
            n,deps=tasks[i];b=max((finish[d] for d in deps),default=0)
            begin[i]=b;finish[i]=b+n;order.append(i);pending.remove(i)
    length=max(finish.values())
    if length>len(working):raise ValueError("insufficient workdays within horizon")
    latest={};children={i:[] for i in tasks}
    for i,(_,deps) in tasks.items():
        for d in deps:children[d].append(i)
    for i in reversed(order):
        latest[i]=min((latest[c] for c in children[i]),default=length)-tasks[i][0]
    result=[]
    for i in sorted(tasks):
        n,deps=tasks[i];b=begin[i];f=finish[i];ls=latest[i]
        result.append({"id":i,"workdays":n,"predecessors":sorted(deps),"earliest_start":working[b],"earliest_last_workday":working[f-1],"latest_start":working[ls],"latest_last_workday":working[ls+n-1],"slack_workdays":ls-b})
    buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n")
    w.writerow(["task_id","workdays","predecessors","earliest_start","earliest_last_workday","latest_start","latest_last_workday","slack_workdays"])
    for r in result:w.writerow([r["id"],r["workdays"],";".join(r["predecessors"]),r["earliest_start"],r["earliest_last_workday"],r["latest_start"],r["latest_last_workday"],r["slack_workdays"]])
    return {"project_workdays":length,"first_workday":working[0],"project_last_workday":working[length-1],"tasks":result,"csv":buf.getvalue(),"scope":"precedence_only_no_resource_constraints"}
