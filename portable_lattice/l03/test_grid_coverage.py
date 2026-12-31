import json
import subprocess
import sys
import unittest
from pathlib import Path

from grid_coverage import InputError, coverage, decode, MAX_EXPECTED, MAX_OBSERVATIONS, MAX_BYTES, MAX_STEP

CLI=Path(__file__).with_name("grid_coverage.py")
START="2026-01-01T00:00:00Z"
END="2026-01-01T00:00:10Z"


def ts(seconds):
    return f"2026-01-01T00:00:{seconds:02d}Z"


class GridTests(unittest.TestCase):
    def ledger(self, observations, start=START, end=END, step=2):
        return coverage(start,end,step,observations)

    def test_complete_grid(self):
        r=self.ledger([ts(i) for i in range(0,10,2)])
        self.assertEqual((r["expected_buckets"], r["observed_buckets"], r["missing_buckets"]),(5,5,0))
        self.assertEqual(r["observed_fraction"], {"numerator":5,"denominator":5})
        self.assertEqual(r["gap_ranges"],[])
        self.assertTrue(r["observation_only"])

    def test_clipped_last_gap(self):
        r=self.ledger([ts(0),ts(6)],end=ts(9),step=2)
        self.assertEqual(r["gap_ranges"], [
            {"start":ts(2), "end":ts(6), "buckets":2},
            {"start":ts(8), "end":ts(9), "buckets":1},
        ])
        self.assertEqual(r["expected_buckets"],5)
        self.assertEqual(r["missing_buckets"],3)

    def test_duplicate_off_grid_and_outside_conservation(self):
        before="2025-12-31T23:59:59Z"
        data=[ts(0),ts(0),ts(2),ts(3),ts(3),before,ts(10),ts(12)]
        r=self.ledger(data)
        self.assertEqual((r["observed_buckets"],r["duplicate_on_grid_observations"],r["off_grid_observations"],r["out_of_window_observations"]),(2,1,2,3))
        self.assertEqual(r["observed_points"], [{"timestamp":ts(0),"count":2},{"timestamp":ts(2),"count":1}])
        self.assertEqual(r["off_grid_points"], [{"timestamp":ts(3),"count":2}])
        self.assertEqual(r["out_of_window_points"], [{"timestamp":before,"count":1,"side":"before_start"},{"timestamp":ts(10),"count":1,"side":"at_or_after_end"},{"timestamp":ts(12),"count":1,"side":"at_or_after_end"}])
        self.assertEqual(r["total_observations"],sum(r[k] for k in ("observed_buckets","duplicate_on_grid_observations","off_grid_observations","out_of_window_observations")))

    def test_end_is_outside_and_start_is_inside(self):
        r=self.ledger([START,END],step=10)
        self.assertEqual(r["observed_buckets"],1)
        self.assertEqual(r["out_of_window_observations"],1)

    def test_leap_day_and_year_boundary(self):
        r=self.ledger(["2000-02-29T00:00:00Z","2000-03-01T00:00:00Z"],
                      start="2000-02-28T00:00:00Z",end="2000-03-02T00:00:00Z",step=86400)
        self.assertEqual(r["gap_ranges"],[{"start":"2000-02-28T00:00:00Z","end":"2000-02-29T00:00:00Z","buckets":1}])
        r=self.ledger(["1970-01-01T00:00:00Z"],start="1969-12-31T23:59:59Z",end="1970-01-01T00:00:01Z",step=1)
        self.assertEqual(r["expected_buckets"],2)
        self.assertEqual(r["missing_buckets"],1)

    def test_extreme_calendar_dates_and_clipped_overflow(self):
        r=self.ledger([],start="0001-01-01T00:00:00Z",end="0001-01-01T00:00:01Z",step=MAX_STEP)
        self.assertEqual(r["gap_ranges"],[{"start":"0001-01-01T00:00:00Z","end":"0001-01-01T00:00:01Z","buckets":1}])
        r=self.ledger([],start="9999-12-31T23:59:58Z",end="9999-12-31T23:59:59Z",step=MAX_STEP)
        self.assertEqual(r["gap_ranges"],[{"start":"9999-12-31T23:59:58Z","end":"9999-12-31T23:59:59Z","buckets":1}])

    def test_strict_utc_format(self):
        for bad in ("2026-01-01T00:00:00+00:00","2026-01-01T00:00:00z","2026-01-01 00:00:00Z",
                    "2026-01-01T00:00:00.1Z","2026-01-01T00:00:60Z","2026-02-29T00:00:00Z",
                    "0000-01-01T00:00:00Z","2026-1-01T00:00:00Z","2026-01-01T24:00:00Z"," 2026-01-01T00:00:00Z",None,1):
            with self.subTest(bad=bad),self.assertRaises(InputError): self.ledger([bad])
        with self.assertRaises(InputError): self.ledger([],start="2026-01-01")

    def test_reverse_window_and_step_refusal(self):
        with self.assertRaises(InputError): self.ledger([],start=END,end=START)
        for s in (0,-1,True,1.0,"2",MAX_STEP+1):
            with self.subTest(step=s),self.assertRaises(InputError): self.ledger([],step=s)

    def test_empty_observation_full_gap(self):
        r=self.ledger([])
        self.assertEqual(r["gap_ranges"],[{"start":START,"end":END,"buckets":5}])
        self.assertEqual(r["observed_buckets"],0)
        self.assertEqual(r["missing_buckets"],5)

    def test_zero_width_has_no_expected_fraction(self):
        r=self.ledger([START],start=START,end=START)
        self.assertEqual(r["expected_buckets"],0)
        self.assertIsNone(r["observed_fraction"])
        self.assertEqual(r["gap_ranges"],[])
        self.assertEqual(r["out_of_window_observations"],1)

    def test_step_larger_than_window(self):
        r=self.ledger([],step=100)
        self.assertEqual(r["gap_ranges"],[{"start":START,"end":END,"buckets":1}])

    def test_bounds_exact_and_overage(self):
        self.assertEqual(self.ledger([],end="2026-01-01T02:46:40Z",step=1)["expected_buckets"],MAX_EXPECTED)
        with self.assertRaises(InputError): self.ledger([],end="2026-01-01T02:46:41Z",step=1)
        r=self.ledger([START]*MAX_OBSERVATIONS)
        self.assertEqual(r["duplicate_on_grid_observations"],MAX_OBSERVATIONS-1)
        with self.assertRaises(InputError): self.ledger([START]*(MAX_OBSERVATIONS+1))
        with self.assertRaises(InputError): self.ledger({"observation":START})
        with self.assertRaises(InputError): decode(b" "*(MAX_BYTES+1))

    def test_permutation_is_deterministic(self):
        obs=[ts(4),ts(1),ts(0),ts(10),ts(4)]
        self.assertEqual(self.ledger(obs),self.ledger(list(reversed(obs))))

    def test_all_small_occupancy_patterns(self):
        for mask in range(32):
            data=[ts(i*2) for i in range(5) if mask>>i&1]
            r=self.ledger(data)
            expanded=[]
            for gap in r["gap_ranges"]:
                lo=int(gap["start"][17:19]); hi=int(gap["end"][17:19])
                expanded.extend(range(lo,hi,2))
                self.assertEqual((hi-lo)//2,gap["buckets"])
            self.assertEqual(expanded,[i*2 for i in range(5) if not mask>>i&1])
            self.assertEqual(r["observed_buckets"]+r["missing_buckets"],r["expected_buckets"])

    def test_cli_transport_and_static_error(self):
        good={"start":START,"end":END,"step_seconds":2,"observations":[START,END]}
        p=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=json.dumps(good).encode(),capture_output=True,timeout=10,check=True)
        self.assertEqual(json.loads(p.stdout),self.ledger([START,END]))
        self.assertEqual(p.stderr,b"")
        bad=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=json.dumps(dict(good,observations=["PRIVATE"])).encode(),capture_output=True,timeout=10)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""))
        self.assertNotIn(b"PRIVATE",bad.stderr)

    def test_malformed_and_duplicate_envelope(self):
        for raw in (b'{"start":"x","start":"y","end":"z","step_seconds":1,"observations":[]}',
                    b'{"start":"x","end":"z","step_seconds":NaN,"observations":[]}',
                    b'{"start":"x","end":"z","step_seconds":1,"observations":[],"extra":1}',b'{',b'\xff'):
            with self.subTest(raw=raw),self.assertRaises(InputError): decode(raw)


if __name__=="__main__":
    unittest.main()
