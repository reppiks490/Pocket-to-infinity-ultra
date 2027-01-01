import unittest,csv,io,json
from rational_csv import export,read_rows
class Tests(unittest.TestCase):
    def test_fixture(self):
        data={"items":[{"id":"a","value":"1/3"},{"id":"b"},{"id":"c","value":None},{"id":"d","value":'"é,\r\n' }],"max_denominator":2,"tolerance":"0"}
        rows=read_rows(export(data));self.assertEqual(len(rows),17)
        a,b,c,d=rows[-4:]
        self.assertEqual((a["nearest"],a["status"]),("1/2","infeasible"))
        self.assertEqual(b["state"],"absent");self.assertEqual(c["state"],"null")
        self.assertEqual(d["raw_json"],'"é,\r\n')
    def test_max(self):
        d={"items":[{"id":str(i),"value":"-1/4097"} for i in range(64)],"max_denominator":7,"tolerance":"0"}
        rows=read_rows(export(d));self.assertEqual(len(rows),77)
        self.assertEqual(rows[-1]["lower"],"-1/7")
        self.assertEqual(rows[-1]["nearest"],"0")
    def test_refuse(self):
        with self.assertRaises(ValueError):export({"items":[{"id":"a","value":float("nan")}],"max_denominator":2,"tolerance":"0"})
        with self.assertRaises(ValueError):read_rows("kind,id\r\n1,2\r\n")
    def test_cell_bound(self):
        d={"items":[{"id":"x","value":"a"*4094}],"max_denominator":1,"tolerance":"0"}
        self.assertEqual(len(read_rows(export(d))[-1]["raw_json"]),4094)
        d["items"][0]["value"]+="a"
        with self.assertRaises(ValueError):export(d)
    def test_canonical(self):
        data={"items":[{"id":"a","value":False}],"max_denominator":1,"tolerance":"0"}
        a=export(data);self.assertEqual(a,export(data));self.assertTrue(a.endswith("\r\n"))
        self.assertIs(read_rows(a)[-1]["raw_json"],False)
if __name__=="__main__":unittest.main()
