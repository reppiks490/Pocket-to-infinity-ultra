"""Independent date, float, resource, file and interactive project checks."""
import base64
from copy import deepcopy
from datetime import date, timedelta
import hashlib
import importlib.util
import os
import io
from pathlib import Path
import random
import subprocess
import unittest
import xml.etree.ElementTree as ET
import zipfile

import lab_agenda
import lab_files
import lab_timeline as tl
from lab_core import TOOLS, Refused


def run(route, **kw):
    op = TOOLS["timeline." + route]
    return op.execute(op.validate(kw), None)


def content(r):
    raw = base64.b64decode(r["file"]["base64"], validate=True)
    assert r["bytes"] == len(raw) and r["sha256"] == hashlib.sha256(raw).hexdigest()
    return raw


class Timeline(unittest.TestCase):
    def test_samples(self):
        for k, op in list(TOOLS.items()):
            if k.startswith("timeline."):
                with self.subTest(k=k):
                    got = run(k[9:], **op.example)
                    self.assertEqual({n:got[n] for n in op.expected}, op.expected)
                    self.assertEqual(got, run(k[9:], **op.example))
                    with self.assertRaises(Refused):
                        run(k[9:], extra=True, **op.example)

    def test_csv(self):
        text = '\ufeffdays,depends,id,owner,Task\r\n1,"B, A",C,Ira,"Finish, publish"\n2,,A,Rae,Design\n1,,B,Sue,Research\n'
        plan = run("read", text=text)
        self.assertEqual(plan["order"], ["A","B","C"])
        self.assertEqual(plan["tasks"][0]["depends"], ["B","A"])
        self.assertEqual(plan["tasks"][0]["task"], "Finish, publish")
        r = run("schedule",tasks=plan["tasks"],start="2026-04-04",holidays=["2026-04-06"])
        self.assertEqual((r["start"],r["finish"]), ("2026-04-07","2026-04-09"))

    def test_rejections(self):
        for bad in ["A,T,0,,L", "A,T,1,X,L","A,T,1,A,L","A,T,1,,L\nA,T,2,,F","A,T,1,B,L\nB,U,2,A,L",
                    "A,T,1,,L\nB,U,2,A|A,L", "A,T,1,,L\nB,U,2,A|,Y", "A,b,2,,","A,\"oops,1,,L",
                    "A,T,366,,L", "A,T,1,,L,extra","A,T,1,,X\x00Y","A,T,2,,X\nB,broken,1,A,P\nC,c,2,$,Q"]:
            with self.subTest(bad=bad), self.assertRaises(Refused):
                run("read",text="id,task,days,depends,owner\n"+bad)
        for s in ["2026-02-29", "2026-03-1", "9998-12-31", "2026-03-01T09:00Z"]:
            with self.assertRaises(Refused):
                run("schedule", tasks=tl._TASKS,start=s)
        with self.assertRaises(Refused):
            run("schedule", tasks=[dict(tl._TASKS[0],days=True)], start=tl._START)

    def test_slack_and_holiday(self):
        r=run("schedule",tasks=tl._TASKS,start="2026-04-04",holidays=["2026-04-08"])
        self.assertEqual(r["scheduled"][1]["work"],["2026-04-07","2026-04-09","2026-04-10"])
        self.assertEqual(r["finish"],"2026-04-14")
        self.assertEqual(r["scheduled"][2]["float_days"],1)
        late=run("backward",tasks=tl._TASKS,finish=r["finish"],holidays=["2026-04-08"])
        self.assertEqual(late["start"],r["start"])
        self.assertEqual(late["scheduled"][2]["work"],["2026-04-09","2026-04-10"])
        self.assertEqual(run("workload",scheduled=late["scheduled"])["conflict_days"],2)
        delay=run("slip",tasks=tl._TASKS,id="C",extra_days=1,start=tl._START)
        self.assertEqual(delay["delayed_by"],0)
        self.assertEqual(len(delay["changes"]),1)

    def test_graphs_against_longest_chains(self):
        rng=random.Random(32)
        for _ in range(30):
            tasks=[dict(id=str(i),task="Phase "+str(i),owner="Owner "+str(i%3),days=rng.randint(1,4),
                        depends=[str(p) for p in range(i) if rng.random()<.23]) for i in range(10)]
            lengths=[]
            def walk(key,prefix,chain):
                chain=chain+[key]
                length=prefix+tasks[int(key)]["days"]
                lengths.append((length,chain))
                for row in tasks:
                    if key in row["depends"]:
                        walk(row["id"],length,chain)
            for row in tasks:
                if not row["depends"]:
                    walk(row["id"],0,[])
            longest=max(length for length,chain in lengths)
            rng.shuffle(tasks)
            plan=run("schedule",tasks=tasks,start=tl._START)
            self.assertEqual(longest,plan["working_days"])
            for item in plan["scheduled"]:
                through=max(length for length,chain in lengths if item["id"] in chain)
                self.assertEqual(item["float_days"],longest-through)
                self.assertEqual(item["critical"],through==longest)
            balanced=run("level",tasks=tasks,start=tl._START)
            self.assertGreaterEqual(balanced["working_days"],longest)
            self.assertEqual(run("workload",scheduled=balanced["scheduled"])["conflicts"],[])
            occupied={}
            for t in balanced["scheduled"]:
                for p in next(s for s in tasks if s["id"]==t["id"])["depends"]:
                    self.assertLess(occupied[p],t["start"])
                occupied[t["id"]]=t["finish"]

    def test_workload(self):
        tasks=[dict(tl._TASKS[0],id=str(i),days=3) for i in range(4)]
        r=run("schedule",tasks=tasks,start=tl._START)
        load=run("workload",scheduled=r["scheduled"])
        self.assertEqual(load["owners"][0], dict(owner="Rae",person_days=12,occupied_days=3,overload_days=9,peak=4))
        self.assertEqual(load["conflict_days"],3)
        self.assertEqual(run("level",tasks=tasks,start=tl._START)["extra_days"],9)

    def test_progress(self):
        r=run("readiness",tasks=tl._TASKS,done=["B","A"])
        self.assertEqual(r["ready"],["C"])
        self.assertEqual(r["remaining_days"],4)
        self.assertEqual(r["blocked"][0]["waiting_for"],["C"])
        for bad in [["B"],["Z"],["A","A"]]:
            with self.assertRaises(Refused):
                run("readiness",tasks=tl._TASKS,done=bad)

    def test_consistency(self):
        for key,val in [("days",2),("start","2026-04-16"),("critical",0),("float_days",True),
                        ("work",["2026-04-05"]),("depends",["B"]),("finish","2026-04-01")]:
            data=deepcopy(tl._SCHEDULED)
            data[0][key]=val
            with self.assertRaises(Refused):
                run("board",scheduled=data)

    def test_calendar_split_roundtrip(self):
        task=dict(tl._TASKS[0],task="Semicolon; comma, slash\\ "+"雨"*30,days=4)
        r=run("schedule",tasks=[task],start="2026-04-03",holidays=["2026-04-07"])
        raw=content(run("calendar",scheduled=r["scheduled"]))
        self.assertTrue(all(len(line)<=75 for line in raw.split(b"\r\n")))
        events=lab_agenda.ics_read(raw.decode())["events"]
        self.assertEqual(len(events),3)
        days=[]
        for event in events:
            self.assertIn(task["task"],event["title"])
            self.assertTrue(event["all_day"])
            d=date.fromisoformat(event["start"][:10])
            while str(d)<event["end"][:10]:
                days.append(str(d))
                d+=timedelta(days=1)
        self.assertEqual(days,["2026-04-03","2026-04-06","2026-04-08","2026-04-09"])

    def test_file_roundtrips(self):
        payload='</script><img src=x onerror=alert(1)>'
        s=deepcopy(tl._SCHEDULED)
        s[2]["task"]=payload
        s[0]["owner"]="=A2"
        self.assertNotIn(payload.encode(),content(run("board",scheduled=s,title=payload)))
        svg=ET.fromstring(content(run("gantt",scheduled=s,title=payload)))
        self.assertEqual(svg.find("{*}title").text,payload)
        self.assertIsNone(svg.find(".//{*}script"))
        tab=run("table",scheduled=s)
        self.assertEqual(tab["rows"][1][8],2)
        b=content(lab_files.xlsx_create(tab["headers"],tab["rows"]))
        with zipfile.ZipFile(io.BytesIO(b)) as zip:
            xml=ET.fromstring(zip.read("xl/worksheets/sheet1.xml"))
            self.assertIsNone(xml.find(".//{*}f"))
            self.assertIn("=A2","".join(xml.itertext()))

    @unittest.skipUnless(importlib.util.find_spec("playwright") and Path(os.environ.get("CHROMIUM_PATH","/usr/bin/chromium")).is_file(),
                         "Optional Chromium and Playwright")
    def test_offline_board(self):
        from playwright.sync_api import sync_playwright
        page=content(run("board",scheduled=tl._SCHEDULED)).decode()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"))
            try:
                p=browser.new_page(viewport={"width":320,"height":750},offline=True)
                requests,errors=[],[]
                p.on("request",lambda r:requests.append(r.url))
                p.on("pageerror",lambda e:errors.append(str(e)))
                p.set_content(page)
                self.assertEqual(p.locator("output").text_content(),"5 of 5 tasks")
                p.locator("select").select_option("conflict")
                self.assertEqual(p.locator("article:visible").count(),2)
                p.locator("input").fill("coastline")
                self.assertEqual(p.locator("article:visible").count(),1)
                p.locator("#reset").click()
                self.assertEqual(p.locator("article:visible").count(),5)
                self.assertTrue(p.evaluate("document.body.scrollWidth<=innerWidth"))
                self.assertFalse(errors+requests)
            finally:
                browser.close()
