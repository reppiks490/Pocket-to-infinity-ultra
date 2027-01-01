import unittest
from score_round import evaluate
def req(e,m,t="90",places=2,mode="half_even"):return {"earned":e,"maximum":m,"threshold_percent":t,"places":places,"mode":mode}
class Tests(unittest.TestCase):
    def test_crossing(self):
        a=evaluate(req(89995,100000))
        self.assertEqual((a["percent_exact"],a["display_percent"],a["meets_exact"],a["meets_display"],a["rounding_changes_threshold"]),("17999/200","90.00",False,True,True))
        a=evaluate(req(1,3,"33.333",2));self.assertEqual((a["display_percent"],a["meets_exact"],a["meets_display"]),("33.33",True,False))
    def test_ties_and_bounds(self):
        for a,e in [(req(885,1000,"89",0,"half_even"),"88"),(req(885,1000,"89",0,"half_up"),"89"),(req(895,1000,"89",0,"half_even"),"90"),(req(0,1,"0",4),"0.0000"),(req(1,1,"100",6),"100.000000")]:
            self.assertEqual(evaluate(a)["display_percent"],e)
    def test_refusals(self):
        for a in (req(1,0),req(-1,3),req(4,3),req(True,3),req(1,3,"101"),req(1,3,"1e1"),req(1,3,"90",7),req(1,3,"90",2,"nearest"),req(1,10**12+1)):
            with self.subTest(a=a),self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
