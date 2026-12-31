import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import calculations


HERE = Path(__file__).resolve().parent
EXAMPLES = json.loads((HERE/'examples.json').read_bytes())


def run(args, raw=b""):
    return subprocess.run([sys.executable,'-I','-B','-S',HERE/'models.py',*args], input=raw,
                          capture_output=True,env={'PATH':os.defpath,'LANG':'C.UTF-8'},timeout=5)


class Bridge(unittest.TestCase):
    def test_cli_examples_have_named_schemas(self):
        proc = run(['list'])
        self.assertEqual(proc.returncode,0,proc.stderr)
        tools = json.loads(proc.stdout)
        self.assertEqual({t['name'] for t in tools}, EXAMPLES.keys())
        self.assertEqual(len(tools),8)
        for t in tools:
            route = t['name']
            self.assertEqual(set(t['inputSchema']['required']),EXAMPLES[route].keys())
            call = run(['call',route],json.dumps(EXAMPLES[route]).encode())
            self.assertEqual(call.returncode,0,call.stderr)
            self.assertIn("assumption",json.loads(call.stdout))

    def test_mcp_errors_then_regains_service(self):
        def message(i,method,**params):
            return dict(jsonrpc='2.0',id=i,method=method,params=params)
        cases = [message(0,'initialize',protocolVersion="2025-06-18",capabilities={}),
                 dict(jsonrpc='2.0',method='notifications/initialized'),
                 message(1,'tools/list'),message(2,'tools/call',name='unknown',arguments={})]
        for i,(route,args) in enumerate(EXAMPLES.items()):
            cases += [message(2*i+3,'tools/call',name=route,arguments=dict(args,extra=0)),
                      message(2*i+4,'tools/call',name=route,arguments=args)]
        cases.append(message(19,'ping'))
        wire=b'{"jsonrpc":"2.0","id":1,"id":2,"method":"ping"}\n'
        wire+=b'\n'.join(json.dumps(m).encode() for m in cases)+b'\n'
        proc=run(['mcp'],wire)
        self.assertEqual(proc.returncode,0,proc.stderr)
        replies=list(map(json.loads,proc.stdout.splitlines()))
        self.assertEqual(replies.pop(0)['error']['code'],-32700)
        self.assertEqual([r['id'] for r in replies],list(range(20)))
        self.assertEqual(replies[0]['result']['protocolVersion'],'2025-06-18')
        self.assertEqual(len(replies[1]['result']['tools']),8)
        self.assertEqual(replies[2]['error']['code'],-32602)
        for i,(route,args) in enumerate(EXAMPLES.items()):
            self.assertTrue(replies[2*i+3]['result']['isError'])
            self.assertEqual(replies[2*i+4]['result']['structuredContent'],calculations.compute(route,args))
        self.assertEqual(replies[19]['result'],{})

    def test_input_refusals(self):
        for raw in (b'{}', b'{"constructor":1}', b'[]',b'{"test":NaN}',b'['*2000,b'\xff',b' '*131073):
            proc=run(['call','physics.beam_profile'],raw)
            self.assertEqual(proc.returncode,3)
            self.assertEqual(json.loads(proc.stdout)['status'],'REFUSED')
            self.assertFalse(proc.stderr)
