"""Subprocess tests operate on a clean extracted component, with no database."""
from base64 import b64decode
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SAMPLE = json.loads((HERE/'example.json').read_bytes())


class Interface(unittest.TestCase):
    def setUp(self):
        self.assertTrue((HERE/'study.py').exists(), "Missing fresh-session entrypoint")
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = {'PATH':os.defpath, 'HOME':self.temp.name, 'TMPDIR':self.temp.name, 'LANG':'C.UTF-8'}

    def invoke(self, *args, stdin=b'', code=0, lite=False, top=False):
        target = [ROOT/'pocket.py', 'study'] if top else [HERE/'study.py']
        proc = subprocess.run([sys.executable,'-I','-B',*(['-S'] if lite else []),*target,*args],
                              input=stdin, capture_output=True, env=self.env, cwd=self.temp.name,timeout=30)
        self.assertEqual(proc.returncode, code, proc.stdout[:280]+proc.stderr[:280])
        self.assertFalse(proc.stderr, proc.stderr[:280])
        return json.loads(proc.stdout) if args[0]!='mcp' else [json.loads(l) for l in proc.stdout.splitlines()]

    def test_pocket_subcommand_and_direct_cli_agree(self):
        self.assertEqual(self.invoke('example',top=True),SAMPLE)
        self.assertEqual(self.invoke('example',lite=True),SAMPLE)
        spec = json.dumps(SAMPLE).encode()
        a=self.invoke('analyze', stdin=spec, top=True)
        self.assertEqual(a,self.invoke('analyze',stdin=spec,lite=True))
        self.assertEqual(a['decision']['exceptions'],['fuzzy'])
        self.assertEqual(self.invoke('check',stdin=spec,code=2),a)
        acceptable = dict(SAMPLE,objective=dict(better='lower',min_gain=8,max_regression=15))
        self.assertFalse(self.invoke('check',stdin=json.dumps(acceptable).encode())['needs_review'])

    def test_new_zip_only_and_drift_detection(self):
        report = self.invoke('demo','--out','test.zip')
        archive = Path(self.temp.name)/'test.zip'
        raw = archive.read_bytes()
        self.assertEqual(report['sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.invoke('verify',stdin=raw)['status'],'INTACT')
        self.invoke('demo','--out','test.zip',code=3)
        self.assertEqual(archive.read_bytes(),raw)
        buf=BytesIO()
        with ZipFile(BytesIO(raw)) as z, ZipFile(buf,'w') as z2:
            for name in z.namelist():
                z2.writestr(name,z.read(name)+(b'!' if name=='study.json' else b''))
        for bad in (buf.getvalue(),b'bad',raw[:-12]):
            self.assertEqual(self.invoke('verify',stdin=bad,code=3)['status'],'REFUSED')

    def test_missing_office_support_is_explicit_and_lite_is_useful(self):
        self.assertFalse(self.invoke('doctor',lite=True)['office_available'])
        args=['build','--out','build.zip']
        data = json.dumps(SAMPLE).encode()
        self.assertEqual(self.invoke(*args, stdin=data,lite=True,code=4)['status'],'UNAVAILABLE')
        archive=Path(self.temp.name)/'build.zip'
        self.assertFalse(archive.exists())
        self.invoke(*args,'--lite',stdin=data,lite=True)
        with ZipFile(archive) as z:
            self.assertIn('report.html',z.namelist())
            self.assertNotIn('study.xlsx',z.namelist())

    def test_invalid_json_numbers_and_duplicates_refuse(self):
        for data in (b'[]',b'{"x":1,"x":2}', b'{"a":NaN}',b'{"title":1e900}',b'\xff',b'{'*2000,
                     b' '*1_048_577, b'{"x":0.00000000000000000000001e-999}'):
            with self.subTest(data=data[:24]):
                self.assertEqual(self.invoke('analyze',stdin=data,code=3)['status'],'REFUSED')

    def test_persistent_mcp_has_typed_tools_and_recovers(self):
        def msg(i,method,**params):
            return dict(jsonrpc='2.0',id=i,method=method,params=params)
        def call(i,name,args):
            return msg(i,'tools/call',name=name,arguments=args)
        stream=[msg(1,'initialize',protocolVersion='2025-06-18',capabilities={},clientInfo={'name':'reader','version':'1'}),
                dict(jsonrpc='2.0',method='notifications/initialized'), msg(2,'tools/list'),
                call(3,'study_bundle',dict(spec=SAMPLE,out='/tmp/other.zip')),
                call(4,'study_assess',SAMPLE),call(5,'study_bundle',dict(spec=SAMPLE,office=True)),
                call(6,'run',{}),call(7,'study_plan',SAMPLE['plan']),
                call(8,'study_evidence',dict(sources=SAMPLE['sources'],claims=SAMPLE['claims'])),
                msg(9,'ping')]
        wire = b'{bad-json\n'+b''.join(json.dumps(x).encode()+b'\n' for x in stream)
        replies=self.invoke('mcp',stdin=wire)
        self.assertEqual(replies[0]['error']['code'],-32700)
        self.assertEqual([m['id'] for m in replies[1:]],list(range(1,10)))
        self.assertEqual(replies[1]['result']['protocolVersion'],'2025-06-18')
        desc={x['name']:x for x in replies[2]['result']['tools']}
        self.assertEqual(set(desc),{'study_assess','study_bundle','study_plan','study_evidence'})
        self.assertIn('rows',desc['study_assess']['inputSchema']['properties'])
        self.assertTrue(replies[3]['result']['isError'])
        self.assertEqual(replies[4]['result']['structuredContent']['decision']['verdict'],'regression')
        resource = replies[5]['result']['content'][1]['resource']
        data=b64decode(resource['blob'],validate=True)
        self.assertEqual(hashlib.sha256(data).hexdigest(),replies[5]['result']['structuredContent']['sha256'])
        self.assertIsNone(ZipFile(BytesIO(data)).testzip())
        self.assertEqual(replies[6]['error']['code'],-32602)
        self.assertEqual(replies[7]['result']['structuredContent']['finish'],'2026-05-13')
        self.assertEqual(len(replies[8]['result']['structuredContent']['evidence']),2)
        self.assertEqual(replies[9]['result'],{})
        self.assertFalse(list(Path(self.temp.name).iterdir()))
