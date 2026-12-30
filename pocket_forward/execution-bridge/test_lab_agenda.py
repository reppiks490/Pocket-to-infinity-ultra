"""Interoperability, refusal and independent interval checks for local agendas."""
import base64
from datetime import datetime, timedelta
import hashlib
import io
import json
import random
import unittest
import zipfile

import lab_agenda
import lab_delimited
from lab_core import TOOLS, Refused


def run(suffix, **args):
    op = TOOLS["agenda." + suffix]
    return op.execute(op.validate(args), None)


def body(result):
    raw = base64.b64decode(result["file"]["base64"], validate=True)
    assert result["sha256"] == hashlib.sha256(raw).hexdigest() and result["bytes"] == len(raw)
    return raw.decode()


def calendar(*events):
    items = "".join("BEGIN:VEVENT\n" + value + "\nEND:VEVENT\n" for value in events)
    return "BEGIN:VCALENDAR\nVERSION:2.0\n" + items + "END:VCALENDAR\n"


def event(a, b, title="Workshop", **fields):
    def iso(minutes):
        return (datetime(2026, 3, 19) + timedelta(minutes=minutes)).isoformat()+"Z"
    return dict(title=title, start=iso(a), end=iso(b), **fields)


class Agenda(unittest.TestCase):
    def test_examples(self):
        for name, op in list(TOOLS.items()):
            if name.startswith("agenda."):
                with self.subTest(name=name):
                    result = run(name[7:], **op.example)
                    self.assertEqual({k: result[k] for k in op.expected}, op.expected)
                    self.assertEqual(result, run(name[7:], **op.example))
                    with self.assertRaises(Refused):
                        run(name[7:], **op.example, unsupported=True)

    def test_ics_interop(self):
        title = "Stratégie, étude;\n" + "水" * 40 + "\\tag"
        end = "2026-05-03T12:55:09Z"
        contents = body(TOOLS["doc.ics_events"].fn([[title, "2026-05-03T11:15:03Z", end, "Room A, B"]]))
        self.assertIn("\r\n ", contents)
        self.assertEqual(run("ics_read", text="\ufeff" + contents)["events"],
                         [dict(title=title, start="2026-05-03T11:15:03Z", end=end, location="Room A, B",
                               all_day=False, busy=True)])

    def test_ignore_alarm_attendees_and_links(self):
        text = calendar('UID:opening\nDTSTART:20260319T180000Z\nDURATION:PT30M\n'
                        'SUMMARY;LANGUAGE=en;ALTREP="https://example.org/x;y":Launch\n'
                        '\t session\nATTACH:https://example.org/deck\nDESCRIPTION:Sensitive\n'
                        'ATTENDEE;CN="Name, Test":mailto:test@example.org\nBEGIN:VALARM\n'
                        'ACTION:DISPLAY\nTRIGGER:-PT15M\nDESCRIPTION:Leave early\nEND:VALARM')
        text = text.replace("VERSION:2.0", "VERSION:2.0\nCALSCALE:GREGORIAN\nMETHOD:PUBLISH\nX-WR-CALNAME:Demo")
        data = run("ics_read", text=text)
        self.assertEqual(data["events"], [event(1080, 1110, "Launch session", all_day=False, location="", busy=True)])
        self.assertNotIn("example.org", str(data))
        self.assertNotIn("Sensitive", str(data))
        self.assertNotIn("Leave early", str(data))

    def test_dates_duration_status(self):
        text = calendar("DTSTART;VALUE=DATE:20240229", "DTSTART;VALUE=DATE:20240301\nDURATION:P1W",
                        "DTSTART;TZID=UTC:20240308T120000\nTRANSP:TRANSPARENT\nDURATION:PT10M",
                        "DTSTART:20240308T150000Z", "STATUS:CANCELLED",
                        "DTSTART:20240308T170000Z\nSTATUS:TENTATIVE\nDURATION:PT1S")
        data = run("ics_read", text=text)
        self.assertEqual(data["count"], 5)
        self.assertEqual(data["cancelled"], 1)
        events = data["events"]
        self.assertEqual(events[0]["end"], "2024-03-01T00:00:00Z")
        self.assertEqual(events[1]["end"], "2024-03-08T00:00:00Z")
        self.assertEqual([e["busy"] for e in events], [True, True, False, False, True])
        self.assertEqual(run("workload", events=events)["busy_seconds"], 8*86400 + 1)
        self.assertEqual(run("free_windows", events=events)["count"], 1)

    def test_refusals(self):
        start = "DTSTART:20260319T090000Z"
        bad = ["DTSTART;TZID=Pacific/Auckland:20260319T080000", "DTSTART:20260319T080000",
               "DTSTART:20250229T080000Z", "DTSTART;VALUE=DATE:20260101\nDURATION:PT5H",
               "DTSTART;VALUE=DATE:20260101\nDTEND:20260102T010000Z", "DTSTART:20260319T090099Z",
               "DTSTART;TZID=UTC:20260319T080000Z", "DTSTART:20260319T080000-0500",
               "DTSTART;VALUE=DATE;VALUE=DATE:20260101", "DTEND:20260319T110000Z",
               start+"\nDTEND:20260319T120000Z\nDURATION:PT3H", start+"\nDTEND:20260319T080000Z",
               start+"\n"+start, start+"\nDURATION:PT", start+"\nDURATION:P2DT",
               start+"\nRRULE:FREQ=DAILY", start+"\nEXDATE:20260319T090000Z",
               start+"\nRECURRENCE-ID:20260319T090000Z", start+"\nRDATE:20260319T120000Z",
               start+"\nSUMMARY:unknown\\z", start+"\nLOCATION:invalid\\", start+"\nSUMMARY:\x00",
               start+"\nBEGIN:VALARM", start+"\nSUMMARY;ENCODING=BASE64:aGVsbG8="]
        valid = calendar(start)
        cases = [calendar(item) for item in bad] + [
            valid.replace("VEVENT", "VTODO"), valid+valid, valid.replace("VERSION:2.0", "VERSION:1.0"),
            valid.replace("VERSION:2.0", "VERSION:2.0\nMETHOD:REQUEST"), valid.replace("END:VCALENDAR", ""),
            calendar(*([start] * 129)), calendar(start+"\nUID:1", start+"\nUID:1"), " \n"+valid,
            calendar(start+"\nSUMMARY:" + "A"*33000)]
        for s in cases:
            with self.subTest(case=s[:130]), self.assertRaises(Refused):
                run("ics_read", text=s)

    def test_midnight_and_three_overlaps(self):
        intervals = [event(1420, 1470), event(1430, 1450), event(1430, 1440), event(1470, 1480)]
        report = run("workload", events=intervals)
        self.assertEqual([row["busy_seconds"] for row in report["days"]], [1200, 2400])
        self.assertEqual([row["scheduled_seconds"] for row in report["days"]], [2400, 3000])
        self.assertEqual(report["overlap_seconds"], 1200)
        result = run("conflicts", events=intervals)
        self.assertEqual(result["conflicted"], 3)
        self.assertEqual(result["peak"], 3)
        self.assertEqual([x["events"] for x in result["conflicts"]], [[1, 2, 3], [1, 2]])

    def test_windows_and_bounds(self):
        intervals = [event(510, 535), event(600, 615), event(650, 735), event(570, 760, busy=False)]
        result = run("free_windows", events=intervals, closes="12:00", buffer=10)
        self.assertEqual(result["windows"], [{"start": "2026-03-19T09:05:00Z", "end": "2026-03-19T09:50:00Z",
                                             "seconds": 2700}])
        self.assertEqual(result["free_seconds"], 3600)
        self.assertEqual(result["qualifying_seconds"], 2700)
        self.assertEqual(run("free_windows", events=[], first_day="2026-03-21", last_day="2026-03-22",
                             opens="00:00", closes="24:00")["free_seconds"], 2*86400)
        self.assertEqual(run("free_windows", events=[event(0, 1440)])["count"], 0)
        for changes in [dict(first_day="2026-03-01", last_day="2026-04-01"), dict(minutes=0),
                        dict(opens="24:00"), dict(closes="00:00"), dict(buffer=-1), dict(minutes=True)]:
            with self.subTest(changes=changes), self.assertRaises(Refused):
                run("free_windows", events=intervals, **changes)
        with self.assertRaises(Refused):
            run("workload", events=[event(0, 1440*367)])

    def test_weighted_solver_against_subsets(self):
        rng = random.Random(8812)
        for _ in range(40):
            pairs = [sorted(rng.sample(range(24), 2)) for _ in range(7)]
            weights = [rng.randint(1, 12) for _ in pairs]
            intervals = [event(a, b) for a, b in pairs]
            choice = run("resolve", events=intervals, weights=weights)
            optimum = (0, 0)
            for mask in range(1 << len(pairs)):
                selected = [i for i in range(len(pairs)) if mask & (1 << i)]
                if all(pairs[i][1] <= pairs[j][0] or pairs[j][1] <= pairs[i][0]
                       for i in selected for j in selected if i < j):
                    optimum = max(optimum, (sum(weights[i] for i in selected), len(selected)))
            self.assertEqual((choice["score"], len(choice["kept"])), optimum)
            self.assertFalse(run("conflicts", events=choice["events"])["conflicts"])
        out = run("resolve", events=[event(0, 20), event(5, 20, busy=False), event(5, 5)])
        self.assertEqual(out["kept"], [1, 2, 3])
        self.assertEqual(out["score"], 1)

    def test_randomized_against_minute_grid(self):
        rng = random.Random(172)
        for _ in range(45):
            pairs = [sorted(rng.sample(range(-50, 185), 2)) for _ in range(4)]
            current = [event(a, b) for a, b in pairs]
            occupancy = [sum(a <= t < b for a, b in pairs) for t in range(-50, 185)]
            self.assertEqual(run("workload", events=current)["busy_seconds"], sum(t > 0 for t in occupancy)*60)
            self.assertEqual(run("conflicts", events=current)["overlap_seconds"], sum(t > 1 for t in occupancy)*60)
            result = run("free_windows", events=current, first_day="2026-03-19", last_day="2026-03-19",
                         opens="00:00", closes="02:00", minutes=1, buffer=5)
            expected = [t for t in range(120) if not any(a-5 <= t < b+5 for a, b in pairs)]
            self.assertEqual(result["free_seconds"], len(expected)*60)
            self.assertEqual(result["qualifying_seconds"], len(expected)*60)

    def test_static_export_and_data_minimization(self):
        events = [event(20, 40, "<script>boom</script>", location="<img src=bad>"),
                  event(0, 20, "=1+1"), event(30, 50, "Invisible", busy=False)]
        text = body(run("print", events=events, title="<header>"))
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("<script>", text)
        self.assertNotIn("<img", text)
        self.assertIn("&lt;script&gt;", text)
        busy = body(run("freebusy_ics", events=events))
        self.assertEqual(busy.count("FREEBUSY:"), 1)
        self.assertIn("\r\nFREEBUSY:20260319T000000Z/20260319T004000Z\r\n", busy)
        for term in ("Invisible", "boom", "img", "=1+1"):
            self.assertNotIn(term, busy)
        data = run("table", events=events)
        self.assertEqual(data["rows"][0][0], "=1+1")
        csv = lab_delimited.delimited_file(data["headers"], data["rows"])
        self.assertIn("'=1+1", body(csv))
        self.assertEqual(csv["protected"], 1)

    def test_invalid_events(self):
        for row in [event(3, 1), event(1, 3, all_day=True), event(0, 1440, all_day=1),
                    event(1, 3, busy=1), event(1, 3, attendee="Unknown"), event(1, 3, " ")]:
            with self.subTest(row=row), self.assertRaises(Refused):
                run("resolve", events=[row])
        with self.assertRaises(Refused):
            run("resolve", events=[event(1, 3)], weights=[1, 2])
        with self.assertRaises(Refused):
            run("freebusy_ics", events=[event(1, 3, busy=False)])

    def test_calendar_pack_receipt_and_safe_spreadsheet(self):
        from local_delivery import run_local_task
        from pocket_executor import Executor

        executor = Executor(http=lambda *a, **k: self.fail("Unexpected network call"))
        text = lab_agenda._ICS.replace("Studio review", "=2+2")

        def checked(goal):
            request = dict(goal=goal, format="ics", text=text)
            plan = run_local_task(executor, request)
            self.assertEqual(plan["status"], "TASK_PLANNED")
            self.assertFalse(plan["attempted"])
            result = run_local_task(executor, dict(request, mode="execute",
                                    review=plan.get("review_sha256", plan["workflow_sha256"])))
            self.assertEqual(result["status"], "TASK_EXECUTED")
            self.assertTrue(all(r["hash_verified"] for r in result["receipts"]))
            export = result["artifact"]["file"]
            raw = base64.b64decode(export["file"]["base64"], validate=True)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), export["sha256"])
            return raw

        with zipfile.ZipFile(io.BytesIO(checked("Make a calendar pack"))) as z:
            self.assertIsNone(z.testzip())
            self.assertIn(b"Overlaps another event", z.read("agenda.html"))
            self.assertEqual(json.loads(z.read("conflicts.json"))["conflicted"], 2)
            self.assertEqual(json.loads(z.read("workload.json"))["busy_seconds"], 7200)
            self.assertEqual(len(json.loads(z.read("selection.json"))["kept"]), 1)
            for entry in json.loads(z.read("manifest.json"))["files"]:
                self.assertEqual(hashlib.sha256(z.read(entry["name"])).hexdigest(), entry["sha256"])
        self.assertIn(b"'=2+2", checked("Make a CSV"))
        with zipfile.ZipFile(io.BytesIO(checked("Make an Excel workbook"))) as z:
            sheet = z.read("xl/worksheets/sheet1.xml")
            self.assertNotIn(b"<f>", sheet)
            self.assertIn(b"=2+2", sheet)
