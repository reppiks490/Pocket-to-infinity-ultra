"""Ordinary public NWS metadata quality, inert fixture responses only."""
import unittest
from universe_rest import execute
from pocket_executor import ProviderError
BASE={'id':'KSZ039','name':'Shawnee','type':'forecast','state':'KS','effectiveDate':'2024-01-01T00:00:00+00:00','expirationDate':None,'timeZone':['America/Chicago']}
META={'properties':BASE}
PERIODS=[{'number':1,'name':'Today','detailedForecast':'Partly sunny.'},{'number':2,'name':'Tonight','detailedForecast':'Mostly clear.'}]
FORECAST={'properties':{'periods':PERIODS,'zone':'https://api.weather.gov/zones/forecast/KSZ039'}}
class NWSMetadata(unittest.TestCase):
 def test_metadata_positive(self):
  self.assertEqual(execute('nws.zone_metadata',{'zone':'KSZ039'},lambda *_:META)['records'],BASE)
 def test_forecast_positive(self):
  self.assertEqual(execute('nws.zone_forecast',{'zone':'KSZ039','limit':1},lambda *_:FORECAST)['records'],PERIODS[:1])
  self.assertEqual(execute('nws.zone_forecast',{'zone':'KSZ039','limit':2},lambda *_:{'properties':{'periods':PERIODS}})['records'],PERIODS)
 def test_metadata_negative(self):
  for row in ([{k:v for k,v in BASE.items() if k!=key} for key in ('id','name','type')]+[{**BASE,'id':'KSZ040'},{**BASE,'name':'   '},{**BASE,'type':'county'}]):
   with self.subTest(row=row),self.assertRaises(ProviderError):
    execute('nws.zone_metadata',{'zone':'KSZ039'},lambda *_:{'properties':row})
 def test_forecast_negative(self):
  for periods in ([],[{'number':1,'name':'Today'}],[{**PERIODS[0],'number':True}],[{**PERIODS[0],'number':0}],[{**PERIODS[0],'name':' '}],[{**PERIODS[0],'detailedForecast':None}], [PERIODS[0],{**PERIODS[1],'number':1}]):
   with self.subTest(periods=periods),self.assertRaises(ProviderError):
    execute('nws.zone_forecast',{'zone':'KSZ039','limit':2},lambda *_:{'properties':{'periods':periods}})
  with self.assertRaises(ProviderError):
   execute('nws.zone_forecast',{'zone':'KSZ039','limit':2},lambda *_:{'properties':{'periods':PERIODS,'zone':'https://api.weather.gov/zones/forecast/KSZ040'}})
if __name__=='__main__':unittest.main()
