import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("iso_week_dates.py")
def call(a):return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
cases=[("2015-12-31",2015,53,4,"2015-12-28","2016-01-03"),("2016-01-01",2015,53,5,"2015-12-28","2016-01-03"),("2018-12-31",2019,1,1,"2018-12-31","2019-01-06"),("2021-01-01",2020,53,5,"2020-12-28","2021-01-03"),("2024-02-29",2024,9,4,"2024-02-26","2024-03-03"),("0001-01-01",1,1,1,"0001-01-01","0001-01-07"),("9999-12-31",9999,52,5,"9999-12-27",None)]
n=0
for date,y,w,d,a,b in cases:
    expected={"date":date,"iso_year":y,"iso_week":w,"iso_weekday":d,"week_start":a,"week_end":b,"unit":"ISO Gregorian week, Monday start"}
    for arg in [{"date":date},{"iso_year":y,"iso_week":w,"iso_weekday":d}]:
        r=call(arg);assert r.returncode==0 and json.loads(r.stdout)==expected;n+=1
bad=[{"date":"2023-02-29"},{"date":"2024-1-01"},{"iso_year":2021,"iso_week":53,"iso_weekday":1},{"iso_year":2024,"iso_week":0,"iso_weekday":1},{"iso_year":2024,"iso_week":1,"iso_weekday":8},{"iso_year":True,"iso_week":1,"iso_weekday":1},{"iso_year":9999,"iso_week":52,"iso_weekday":7}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
