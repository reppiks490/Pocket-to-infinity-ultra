"""Reference results from independently installed node-semver 7.8.6."""
import json, pathlib, unittest
from pocket_executor import Executor
class NpmRange(unittest.TestCase):
    def test_reference_and_refusals(self):
        data=json.loads((pathlib.Path(__file__).resolve().parents[1]/'p09w5-reference.json').read_text())
        e=Executor();r='dev.npm_range_select'
        for a,want in data['matrix']:
            with self.subTest(range=a['range']):
                x=e.run(r,a,'execute');self.assertEqual(x['status'],'EXECUTED');self.assertEqual(x['result'],want)
        for a in data['negative']:
            with self.subTest(a=a): self.assertEqual(e.run(r,a,'execute')['status'],'REFUSED')
    def test_big_integer_and_deterministic_build_tie(self):
        e=Executor();r='dev.npm_range_select'
        a={'versions':['9007199254740993.0.0+z','9007199254740993.0.0+a','9007199254740994.0.0'],'range':'^9007199254740993.0.0'}
        self.assertEqual(e.run(r,a,'execute')['result'],{'selected':'9007199254740993.0.0+a','matching':a['versions'][1::-1]})
if __name__=='__main__':unittest.main()
