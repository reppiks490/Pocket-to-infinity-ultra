import json,unittest
from pathlib import Path
import universe_rest as rest
from pocket_executor import ProviderError
CASES=json.loads(Path(__file__).with_name('p13-rubygems-identity-cases.json').read_text())
class RubyGemsIdentity(unittest.TestCase):
 def test_exact_metadata(self):
  for c in CASES:
   with self.subTest(label=c['label']):
    calls=[];a=rest.validate(c['route'],c['args']);fetch=lambda url,accept:(calls.append(url) or c['payload'])
    if c['ok']:
     r=rest.execute(c['route'],a,fetch);self.assertEqual(r['records']['version'],c['payload']['version'])
    else:
     with self.assertRaises(ProviderError):rest.execute(c['route'],a,fetch)
    self.assertEqual(calls,[rest.url_for(c['route'],a)])
