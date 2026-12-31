import datetime as dt
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from portable_lattice.l04.timeline.visibility_timeline import (
    timeline,decode,stable,verify_source_pin,MAX_REVISIONS,MAX_EVENT_GROUPS,MAX_INPUT_BYTES,SOURCE_SHA256)
from portable_lattice.l04.bitemporal import retrieve

E1="2025-12-01T00:00:00Z"
E2="2025-12-15T00:00:00Z"
FIXED="2025-12-31T00:00:00Z"
FUTURE="2026-02-01T00:00:00Z"
ROOT=Path(__file__).resolve().parents[3]

def stamp(n):
    return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=n)).isoformat().replace("+00:00","Z")

def row(entity,revision,recorded,effective=E1,payload=None):
    return {"entity_id":entity,"revision_id":revision,"recorded_at":stamp(recorded) if isinstance(recorded,int) else recorded,
            "effective_at":effective,"payload":{} if payload is None else payload}

def identities(rows):
    return [x["revision_id"] for x in rows]

def spans(r):
    return [(x["known_start"],x["known_end"],identities(x["selected"])) for x in r["intervals"]]

def request(rows,start=0,end=10):
    return {"revisions":rows,"effective_at":FIXED,"known_start":stamp(start),"known_end":stamp(end)}

class TimelineTests(unittest.TestCase):
    def test_empty_before_first_eligible_and_future_event(self):
        rows=[row("A","A1",2),row("A","F",4,FUTURE),row("A","A2",5,E2)]
        r=timeline(**request(rows))
        self.assertEqual(spans(r),[(stamp(0),stamp(2),[]),(stamp(2),stamp(5),["A1"]),(stamp(5),stamp(10),["A2"])])
        future=r["events"][1]
        self.assertFalse(future["selection_changed"])
        self.assertEqual(future["arrivals"][0]["classification"],"effective_future")
        self.assertEqual(r["counts"]["state_change_events"],2)

    def test_pre_window_start_event_equal_payload_older_late_no_change(self):
        rows=[row("A","new-effective",-2,E2,{"x":7}),row("A","correction",0,E2,{"x":7}),row("A","older-late",4,E1,{"x":8})]
        r=timeline(**request(rows))
        self.assertEqual(spans(r),[(stamp(0),stamp(10),["correction"])])
        first,late=r["events"]
        self.assertEqual(first["changes"],[{"entity_id":"A","before_revision_id":"new-effective","after_revision_id":"correction"}])
        self.assertTrue(first["selection_changed"])
        self.assertFalse(late["selection_changed"]);self.assertEqual(late["changes"],[])
        self.assertEqual(late["arrivals"][0]["classification"],"eligible_not_selected")
        self.assertTrue(r["start_predecessor_verified"])

    def test_atomic_simultaneous_arrivals(self):
        rows=[row("A","a-older",3,E1),row("B","b1",3,E1),row("A","a-newer",3,E2)]
        r=timeline(**request(rows))
        self.assertEqual(spans(r),[(stamp(0),stamp(3),[]),(stamp(3),stamp(10),["a-newer","b1"])])
        self.assertEqual(len(r["events"]),1)
        event=r["events"][0]
        self.assertEqual({x["revision_id"]:x["classification"] for x in event["arrivals"]},
                         {"a-older":"eligible_not_selected","a-newer":"selected","b1":"selected"})
        self.assertEqual(len(event["changes"]),2)

    def test_end_boundary_and_future_identity_not_disclosed(self):
        rows=[row("A","inside",9),row("A","FUTURE_END",10,E2),row("FutureEntity","FUTURE_LATE",11)]
        r=timeline(**request(rows))
        self.assertEqual(spans(r),[(stamp(0),stamp(9),[]),(stamp(9),stamp(10),["inside"])])
        self.assertNotIn("FUTURE_END",stable(r).decode())
        self.assertNotIn("FUTURE_LATE",stable(r).decode())
        self.assertNotIn("FutureEntity",stable(r).decode())
        self.assertNotIn(stamp(10),[x["known_at"] for x in r["oracle_checks"]])
        self.assertEqual(r["counts"]["arrivals_in_window"],1)

    def test_every_second_independent_actual_l04_oracle(self):
        rows=[row("A","A0",-1,E1),row("A","A1",2,E2),row("B","B1",2,E1),
              row("A","A2",4,E1),row("B","B2",6,E1),row("C","Cfuture",8,FUTURE)]
        r=timeline(**request(rows))
        for t in range(10):
            hit=[i for i in r["intervals"] if i["known_start"]<=stamp(t)<i["known_end"]]
            self.assertEqual(len(hit),1)
            actual=retrieve(rows,FIXED,stamp(t))["selected"]
            self.assertEqual(identities(hit[0]["selected"]),identities(actual))
        self.assertEqual({x["known_at"] for x in r["oracle_checks"]},{stamp(i) for i in range(10)})

    def test_adjacent_probe_deduplication(self):
        r=timeline(**request([row("A","r",4)]))
        self.assertEqual([x["known_at"] for x in r["oracle_checks"]],[stamp(x) for x in (0,3,4,5,9)])
        self.assertEqual(r["oracle_probe_count"],5)

    def test_permutation_determinism(self):
        rows=[row("b","2",3),row("a","1",2),row("a","3",3,E2)]
        self.assertEqual(timeline(**request(rows)),timeline(**request(list(reversed(rows)))))

    def test_empty_window_and_no_rows(self):
        r=timeline(**request([],0,10))
        self.assertEqual(spans(r),[(stamp(0),stamp(10),[])])
        self.assertEqual(r["counts"]["arrivals_in_window"],0)
        r=timeline(**request([row("A","r",0)],0,0))
        self.assertEqual((r["intervals"],r["events"],r["oracle_checks"]),([],[],[]))
        self.assertEqual(r["oracle_probe_count"],0)
        self.assertIsNone(r["start_predecessor_verified"])

    def test_extreme_calendar_bounds(self):
        low="0001-01-01T00:00:00Z";high="9999-12-31T23:59:59Z"
        rows=[row("A","first",low,low)]
        r=timeline(rows,low,low,"0001-01-01T00:00:01Z")
        self.assertEqual(spans(r),[(low,"0001-01-01T00:00:01Z",["first"])])
        self.assertIsNone(r["start_predecessor_verified"])
        r=timeline([],high,"9999-12-31T23:59:58Z",high)
        self.assertEqual(r["oracle_probe_count"],1)

    def test_validation_rejects_all_invalid_even_excluded(self):
        for rows in ([row("A","r",0),row("B","r",99)],
                     [row("A","r1",1),row("A","r2",1)],
                     [row("A","r",99,payload={"x":[]})],
                     [row("A","r",0,payload={"x":float("nan")})],
                     [row("A","",0)]):
            with self.subTest(rows=repr(rows)),self.assertRaises(ValueError):timeline(**request(rows))
        with self.assertRaises(ValueError):timeline(**request([],10,0))
        for value in ("2026-01-01T00:00:00+00:00","2026-01-01T00:00:00.0Z","2026-02-30T00:00:00Z"):
            q=request([]);q["known_start"]=value
            with self.assertRaises(ValueError):timeline(**q)

    def test_bounds(self):
        with self.assertRaises(ValueError):timeline(**request([row(str(i),str(i),0) for i in range(MAX_REVISIONS+1)]))
        rows=[row("A",str(i),i) for i in range(MAX_EVENT_GROUPS)]
        r=timeline(**request(rows,0,MAX_EVENT_GROUPS+1))
        self.assertEqual(len(r["events"]),MAX_EVENT_GROUPS)
        with self.assertRaises(ValueError):timeline(**request(rows+[row("A","extra",MAX_EVENT_GROUPS)],0,MAX_EVENT_GROUPS+1))
        with self.assertRaises(ValueError):decode(b" "*(MAX_INPUT_BYTES+1))

    def test_input_and_interval_output_bounds(self):
        giant=[row("A",str(i),i,payload={"text":"x"*4096}) for i in range(270)]
        with self.assertRaisesRegex(ValueError,"canonical revision bytes"):
            timeline(**request(giant))
        baseline=[row(f"entity{i}",f"base{i}",-1) for i in range(100)]
        arrivals=[row("entity0",f"late{i}",i,E2) for i in range(100)]
        with self.assertRaisesRegex(ValueError,"interval state entry"):
            timeline(**request(baseline+arrivals,0,101))

    def test_dense_independent_oracle_with_rivals(self):
        rows=[]
        effectives=(E1,E2,FUTURE)
        for time in range(20):
            for entity in range(4):
                e=effectives[(time+2*entity)%3]
                rows.append(row(f"e{entity}",f"r{entity}-{time}",time,e,{"x":time%2}))
            if time%4==0: rows.append(row("e0",f"rival-{time}",time,effectives[(time+1)%3]))
        r=timeline(**request(list(reversed(rows)),0,20))
        for t in range(20):
            hit=next(i for i in r["intervals"] if i["known_start"]<=stamp(t)<i["known_end"])
            actual=retrieve(rows,FIXED,stamp(t))["selected"]
            self.assertEqual(identities(hit["selected"]),identities(actual))
        self.assertEqual(r["oracle_probe_count"],20)

    def test_duplicate_nonfinite_and_bad_transport(self):
        for raw in (b'{"effective_at":"x","effective_at":"y","known_start":"x","known_end":"y","revisions":[]}',
                    b'{"effective_at":"x","known_start":"x","known_end":"y","revisions":[{"payload":{"x":NaN}}]}',
                    b'{"effective_at":"x","known_start":"x","known_end":"y","revisions":[],"extra":true}',b'{',b'\xff'):
            with self.subTest(raw=raw[:70]),self.assertRaises(ValueError):decode(raw)

    def test_actual_cli_and_static_refusal(self):
        q=request([row("A","r1",2),row("A","r2",4,E2)])
        cmd=[sys.executable,"-B","-m","portable_lattice.l04.timeline.visibility_timeline"]
        p=subprocess.run(cmd,input=stable(q),cwd=ROOT,capture_output=True,timeout=15,check=True)
        self.assertEqual(p.stdout,stable(timeline(**q))+b"\n");self.assertEqual(p.stderr,b"")
        q["revisions"].append(row("A","r1",3))
        bad=subprocess.run(cmd,input=stable(q),cwd=ROOT,capture_output=True,timeout=15)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""))

    def test_oracle_mismatch_fails_closed_and_source_pin(self):
        self.assertEqual(verify_source_pin(),SOURCE_SHA256)
        def bad(*args):
            r=retrieve(*args)
            if r["known_at"]==stamp(4) and r["selected"]:
                r["selected"][0]["revision_id"]="wrong"
            return r
        with patch("portable_lattice.l04.bitemporal.retrieve",side_effect=bad):
            with self.assertRaises(RuntimeError):timeline(**request([row("A","r",4)]))

if __name__=="__main__":unittest.main()
