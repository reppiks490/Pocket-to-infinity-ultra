import json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
def cli(obj=None,raw=None):
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"bibliography.py")],
        input=raw if raw is not None else json.dumps(obj).encode(),
        capture_output=True,timeout=5)
    return p.returncode,json.loads(p.stdout)
class TestBibliography(unittest.TestCase):
    def test_fixture(self):
        rows=json.loads((HERE/"cases.json").read_text())
        expected={"bibliography":[
          {"id":"b","text":"Anonymous fixture (2020-07)."},
          {"id":"c","text":"Example Collective (n.d.). No date <script>&."},
          {"id":"d","text":"Smith (2020). Year only."},
          {"id":"a","text":"Smith, J.; Example Lab (2024-02-29). Synthetic observation. Fixture Journal."}]}
        self.assertEqual(cli(rows),(0,expected))
        self.assertEqual(cli(rows[::-1]),(0,expected))
    def test_no_author_no_date_unicode(self):
        self.assertEqual(cli([{"id":"z","title":"Élan"}]),(0,{"bibliography":[{"id":"z","text":"Élan (n.d.)."}]}))
    def test_date_controls(self):
        for date in ([2023,2,29],[2024,13],[0],[2024,1,32],[True],[2024,1,1,1],[],[2024,"2"]):
            with self.subTest(date=date):
                self.assertEqual(cli([{"id":"a","title":"T","issued":{"date-parts":[date]}}]),(2,{"error":"invalid_request"}))
    def test_refusals(self):
        for obj in (None,{},[{"id":"a","title":"T","template":"x"}],
             [{"id":"a","title":"T"},{"id":"a","title":"U"}],
             [{"id":"a","title":"T\nX"}],[{"id":"a","title":"T","author":[{"literal":"L","family":"F"}]}],
             [{"id":"a","title":"T","author":None}],[{"id":"a","title":"T","issued":{"date-parts":[[2020],[2021]]}}]):
            with self.subTest(obj=obj):self.assertEqual(cli(obj),(2,{"error":"invalid_request"}))
    def test_raw_and_bounds(self):
        for raw in (b'[{"id":"a","id":"b","title":"T"}]',b'NaN',b'\xff',b' '*524289):
            self.assertEqual(cli(raw=raw),(2,{"error":"invalid_request"}))
        self.assertEqual(cli([]),(0,{"bibliography":[]}))
        rows=[{"id":str(i),"title":"x"} for i in range(200)]
        self.assertEqual(len(cli(rows)[1]["bibliography"]),200)
        self.assertEqual(cli(rows+[{"id":"200","title":"x"}]),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
