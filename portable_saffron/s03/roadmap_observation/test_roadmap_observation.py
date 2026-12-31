import unittest
from roadmap_observation import observe
def t(i,days,owner="A",depends=()):
 return {"id":i,"title":i,"owner":owner,"days":days,"depends":list(depends)}
def plan(tasks):return {"start":"2026-12-28","holidays":[],"tasks":tasks}
class Observation(unittest.TestCase):
 def test_partial(self):
  a={"plan":plan([t("a",2),t("b",3),t("c",4,"B"),t("d",5,"B"),t("e",6,"C"),t("f",7,"C")]),"observations":[{"id":"a","reported_days":0},{"id":"b","reported_days":5},{"id":"c","reported_days":None},{"id":"d"},{"id":"e","reported_days":False}]}
  r=observe(a);s=r["summary"];m={x["id"]:x for x in r["tasks"]}
  self.assertEqual([m[i]["state"] for i in "abcdef"],["recorded_zero","recorded_positive","reported_null","missing_value","invalid","not_supplied"])
  self.assertEqual((s["planned_days_all"],s["planned_days_matched"],s["reported_days"],s["variance_days"],s["coverage_fraction"]),(27,5,5,0,"1/3"))
  self.assertEqual(m["a"]["variance_days"],-2);self.assertEqual(m["b"]["variance_days"],2);self.assertIsNone(m["f"]["variance_days"])
  self.assertEqual(r,observe({"plan":dict(a["plan"],tasks=list(reversed(a["plan"]["tasks"]))),"observations":list(reversed(a["observations"]))}))
  self.assertEqual(r["owner_groups"][0]["summary"]["coverage_fraction"],"1")
 def test_max_and_no_observations(self):
  tasks=[t(f"T{i:02}",30,"A" if i%2 else "Ａ") for i in range(40)]
  p=plan(tasks);r=observe({"plan":p,"observations":[]})
  self.assertEqual(r["summary"]["planned_days_all"],1200);self.assertIsNone(r["summary"]["reported_days"]);self.assertIsNone(r["summary"]["variance_days"]);self.assertEqual(r["summary"]["coverage_fraction"],"0");self.assertEqual(len(r["owner_groups"]),1)
  r=observe({"plan":p,"observations":[{"id":x["id"],"reported_days":365} for x in tasks]})
  self.assertEqual(r["summary"]["reported_days"],14600);self.assertEqual(r["summary"]["variance_days"],13400);self.assertEqual(r["summary"]["coverage_fraction"],"1")
 def test_refusals(self):
  p=plan([t("a",1)])
  for a in [None,{"plan":p},{"plan":p,"observations":[{"id":"b","reported_days":1}]},{"plan":p,"observations":[{"id":"a"},{"id":"a"}]},{"plan":p,"observations":[{"id":"a","reported_days":1,"extra":0}]},{"plan":plan([t("a",1,depends=["a"])]),"observations":[]}]:
   with self.assertRaises(ValueError):observe(a)
if __name__=="__main__":unittest.main()
