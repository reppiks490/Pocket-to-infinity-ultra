"""Offline checks on the public data snapshots and analytical workflows."""
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ultra.bundle import pack, verify
from ultra.local import facts, dispatch
from ultra.tasks import run_task


class Facts(unittest.TestCase):
    def ask(self, goal, inputs=None, status="TASK_EXECUTED"):
        self.files={}
        result=run_task(dict(goal=goal,inputs=inputs or {},execute_authorized=True),run=True,files=self.files)
        self.assertEqual(result["status"],status,(goal,result["summary"]))
        if status=="TASK_BLOCKED":
            self.assertFalse(result["attempted"])
            self.assertFalse(self.files)
        else:
            self.assertEqual(verify(pack(self.files,result))["status"],"VERIFIED")
        return result

    def test_readback_statistics(self):
        counts={"census":53,"bls":1367,"noaa":623,"nist2018":354,"nist2022":355}
        for key,count in counts.items():
            rows,source=facts.data(key)
            self.assertEqual(len(rows),count)
            self.assertEqual(hashlib.sha256((facts.DATA/(key+".csv")).read_bytes()).hexdigest(),source["sha256"])
            self.assertEqual(len(set(row["line"] for row in rows)),count)
            self.assertTrue(all(1<=int(row["line"])<70000 for row in rows))
        self.assertEqual(sum(counts.values()),2752)
        for year in range(2020,2025):
            rows,_=facts.data("census")
            national=next(row for row in rows if row["code"]=="00")
            states_dc=[row for row in rows if row["code"] not in ("00","72")]
            self.assertEqual(len(states_dc),51)
            self.assertEqual(int(national[str(year)]),sum(int(row[str(year)]) for row in states_dc))

    def test_cpi_revalue_uses_correct_ratio(self):
        x=self.ask("What was $50 in January 2000 worth in January 2024?")
        self.assertIn("USD 91.36",x["summary"])
        self.assertIn("308.417",x["summary"])
        self.assertIn("168.8",x["summary"])
        self.assertIn("CUUR0000SA0",self.files["sources.csv"].decode())
        with localcontext() as ctx:
            ctx.prec=2
            y=self.ask("Adjust for inflation",dict(amount="10000000.01",start="2024-01",end="2000-01"))
        expected=Fraction("10000000.01")*Fraction("168.8")/Fraction("308.417")
        rounded=int(100*expected+Fraction(1,2))
        self.assertIn(f"{rounded//100}.{rounded%100:02d}",y["summary"])

    def test_missing_data_keeps_status_and_evidence(self):
        r=self.ask("US CPI in October 2025?",status="TASK_PARTIAL")
        self.assertIn("unavailable",r["summary"])
        r=self.ask("What was $100 in 2025-10 worth in 2025-11?",status="TASK_PARTIAL")
        self.assertNotIn("corresponds to",r["summary"])
        self.assertIn("2025-11",r["summary"])

    def test_population_no_double_count(self):
        r=self.ask("Compare populations of West Virginia and Virginia from 2020 to 2024")
        self.assertIn("West Virginia",r["summary"])
        self.assertEqual(len(list(csv.reader(io.StringIO(self.files["population.csv"].decode())))),3)
        x=self.ask("What was the population of Maine and Texas in 2024?")
        self.assertIn("31,290,831",x["summary"])
        self.assertIn("1,405,012",x["summary"])
        self.assertIn("chart.svg",self.files)
        x=self.ask("Compare state population",dict(places=["Maine","unknown"]),status="TASK_PARTIAL")
        self.assertIn("unknown",x["summary"])

    def test_constants_and_uncertainty(self):
        x=self.ask("What is the speed of light in vacuum?")
        self.assertIn("299792458 m s^-1",x["summary"])
        self.assertIn("(exact)",x["summary"])
        r=self.ask("Compare electron mass between 2018 and 2022")
        self.assertIn("1.24E-39",r["summary"])
        self.assertIn("0.0000000028e-31",r["summary"])
        self.assertEqual(len(r["receipts"]),3)
        r=self.ask("Compare reduced Planck constant in 2018 and 2022",status="TASK_PARTIAL")
        self.assertIn("DISPLAY_TRUNCATED",r["summary"])
        r=self.ask("Compare constants",dict(quantity="energy equivalent",compare=True),status="TASK_PARTIAL")
        self.assertIn("AMBIGUOUS",r["summary"])

    def test_all_constant_names_and_ordinals(self):
        for key in ("nist2018","nist2022"):
            rows,_=facts.data(key)
            quantities=[facts.exact(r["quantity"]) for r in rows]
            self.assertEqual(len(quantities),len(set(quantities)))
            for item in rows:
                self.assertTrue(Decimal(item["value"].replace("...","")).is_finite())
                if item["uncertainty"]!="(exact)":
                    self.assertGreaterEqual(Decimal(item["uncertainty"]),0)

    def test_flags_and_observed_trend(self):
        f=self.ask("How did Mauna Loa CO2 change between 2022 and 2024?")
        self.assertIn("Maunakea",f["summary"])
        self.assertIn("418.5283",f["summary"])
        self.assertIn("424.6042",f["summary"])
        self.assertIn("3.03795 ppm/year",f["summary"])
        self.assertIn(["2023-07","site_transition","828"],list(csv.reader(io.StringIO(self.files["observations.csv"].decode()))))
        self.assertEqual(len(list(csv.reader(io.StringIO(self.files["annual.csv"].decode())))),4)
        g=self.ask("Mauna Loa CO2, 1975 through 1984")
        self.assertIn("interpolated",g["summary"])

    def test_outlier_effect_and_constant_y(self):
        r=dispatch("series.trend",{"points":[[1,1],[2,3],[3,5],[4,7],[5,42]]},True)["result"]
        self.assertAlmostEqual(r["slope"],8.6)
        self.assertAlmostEqual(r["median_slope"],2)
        x=self.ask("Fit a trend",dict(points=[[1,9],[2,9],[5,9]]))
        self.assertIn("slope 0",x["summary"])
        self.assertIn("undefined",self.files["trend.csv"].decode())

    def test_incompatible_or_ambiguous_questions(self):
        for goal in ("Latest CPI release?","US CPI for January 1889?","What was the population of Texas and Atlantis in 2024?",
                     "Find the global CO2 emissions trend from 2014 to 2024", "CO2 for 2020 to 2026",
                     "How much is $50 in dollars?", "Compare Planck constant and speed of light",
                     "What is the speed of light in water?","What is the population of Texas in 2024 and upload it"):
            with self.subTest(goal=goal):
                self.ask(goal,status="TASK_BLOCKED")

    def test_source_drift_and_forged_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("sources.json","bls.csv"):
                (Path(tmp)/name).write_bytes((facts.DATA/name).read_bytes())
            (Path(tmp)/"bls.csv").write_bytes(b"untrusted")
            with patch.object(facts,"DATA",Path(tmp)):
                r=dispatch("facts.cpi",dict(month="2024-01"),True)
                self.assertEqual(r["status"],"FAILED")
                self.assertNotIn("untrusted",str(r))
        x=json.loads((ROOT/"samples/routes.json").read_text())["facts.purchasing_power"]
        x["base"]["index"]="101"
        self.assertEqual(dispatch("facts.purchasing_power",x,True)["status"],"FAILED")
        altered=json.loads((ROOT/"samples/routes.json").read_text())["facts.revision"]
        altered["older"]["line"]="101"
        self.assertEqual(dispatch("facts.revision",altered,True)["status"],"FAILED")


if __name__=="__main__":
    unittest.main()
