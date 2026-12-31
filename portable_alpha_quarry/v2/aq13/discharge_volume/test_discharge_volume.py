import unittest,sys,pathlib,json,subprocess,fractions as F,datetime as dt,random
if len(sys.argv)>2 and sys.argv[1].startswith('# AQ13'):
    SOURCE=sys.argv.pop(1);ORACLE=sys.argv.pop(1)
else:
    root=pathlib.Path(__file__).parent;SOURCE=(root/'discharge_volume.py').read_text();ORACLE=(root/'oracle-adapter.py').read_text()
def run(src,p):
    return subprocess.run([sys.executable,'-I','-B','-c',src],input=json.dumps(p),text=True,capture_output=True,timeout=5)
def row(second,value,status='Approved',qual=None,unit='ft3/s'):
    return {'type':'Feature','geometry':None,'properties':{'time_series_id':'SYNTHETIC','monitoring_location_id':'SYNTHETIC-SITE','parameter_code':'00060','statistic_id':'00000','unit_of_measure':unit,'time':(dt.datetime(2024,1,1)+dt.timedelta(seconds=second)).isoformat(timespec='microseconds')+'Z','value':str(value),'approval_status':status,'qualifier':qual}}
def packet(rows,gap=60):
    return {'model':'linear_between_adjacent_accepted_samples','max_gap_seconds':gap,'collection':{'type':'FeatureCollection','features':rows}}
class Tests(unittest.TestCase):
    def output(self,p):
        x=run(SOURCE,p);self.assertEqual(x.returncode,0,x.stdout);self.assertTrue(x.stdout,'missing report');return json.loads(x.stdout)
    def test_linear_and_fractional_time(self):
        r=self.output(packet([row(0,'1'),row(0.5,'2'),row(2,'5')]))
        self.assertEqual(r['included_volume_exact'],'6/1');self.assertEqual(r['included_seconds_exact'],'2/1');self.assertEqual(r['omitted_seconds_exact'],'0/1')
    def test_quality_gap_barriers(self):
        rows=[row(0,1),row(10,2),row(20,8,'Provisional'),row(30,3),row(30,4),row(40,10),row(50,20),row(120,3),row(130,4),row(140,-2)]
        r=self.output(packet(rows,30))
        self.assertEqual(r['included_volume_exact'],'200/1');self.assertEqual(r['included_seconds_exact'],'30/1');self.assertEqual(r['omitted_seconds_exact'],'110/1')
        self.assertEqual(r['interval_reason_counts'],{'included':3,'rejected_endpoint':4,'gap_exceeds_limit':1})
        self.assertEqual(r['row_reason_counts'],{'accepted':6,'not_approved':1,'duplicate_timestamp':2,'negative_discharge':1})
        q=run(ORACLE,packet(rows)['collection']);self.assertEqual(q.returncode,0);a=json.loads(q.stdout)
        self.assertEqual(a['accepted_rows'],7);self.assertEqual(a['rejected_rows'],3)
    def test_polynomial_oracle(self):
        rng=random.Random(13135)
        for i in range(12):
            ts=sorted(rng.sample(range(1,200),8));a=rng.randint(1,10);b=rng.randint(1,5);p=packet([row(t,a+b*t,unit='m3/s') for t in reversed(ts)],200)
            r=self.output(p);expected=a*(ts[-1]-ts[0])+F.Fraction(b,2)*(ts[-1]**2-ts[0]**2)
            self.assertEqual(F.Fraction(r['included_volume_exact']),expected);self.assertEqual(r['volume_unit'],'m3')
    def test_no_intervals_and_zero(self):
        r=self.output(packet([row(0,1)]));self.assertIsNone(r['included_volume_exact'])
        r=self.output(packet([row(0,0),row(15,0)]));self.assertEqual(r['included_volume_exact'],'0/1')
        r=self.output(packet([row(0,1),row(61,2)]));self.assertIsNone(r['included_volume_exact']);self.assertEqual(r['omitted_seconds_exact'],'61/1')
    def test_scope_refusals(self):
        for key,val in [('unit_of_measure','m3/s'),('time_series_id','OTHER'),('statistic_id','00003'),('parameter_code','00065'),('monitoring_location_id','OTHER'),('time','bad')]:
            a=row(0,1);b=row(1,2);b['properties'][key]=val;self.assertEqual(run(SOURCE,packet([a,b])).returncode,2)
        self.assertEqual(run(SOURCE,packet([row(0,1,unit='ft')])).returncode,2)
        for p in [packet([],0),packet([],86401),packet([],True),dict(packet([]),model='hold_last'),packet([row(0,1)]*1001)]:
            self.assertEqual(run(SOURCE,p).returncode,2)
    def test_offset_duplicate_and_qualifier(self):
        a=row(0,1);b=row(0,2);b['properties']['time']='2023-12-31T23:00:00-01:00'
        r=self.output(packet([a,b,row(1,2),row(2,3,qual='E'),row(3,4)]))
        self.assertEqual(r['row_reason_counts'],{'duplicate_timestamp':2,'accepted':2,'qualified_or_unknown':1});self.assertIsNone(r['included_volume_exact'])
    def test_malformed(self):
        for raw in [' '*262145,'{"a":1,"a":1}','{"a":NaN}','{']:
            p=subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=raw,text=True,capture_output=True,timeout=5);self.assertEqual(p.returncode,2)
if __name__=='__main__':unittest.main()
