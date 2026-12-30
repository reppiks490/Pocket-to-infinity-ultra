import unittest,json,itertools
from pathlib import Path
from pocket_executor import Executor
C=json.loads(Path(__file__).with_name('p10w2-cases.json').read_text())
class P10Wave2(unittest.TestCase):
    def test_actual_cases(self):
        e=Executor(lambda *a: self.fail("Unexpected network call"))
        for c in C['positive']:
            with self.subTest(route=c['route'],args=c['args']):
                self.assertEqual(e.run(c['route'],c['args'],'plan')['status'],'READY_TO_TEST')
                r=e.run(c['route'],c['args'],'execute');self.assertEqual(r['status'],'EXECUTED',r);self.assertEqual(r['result'],c['expected'])
                self.assertIsNotNone(e.describe(c['route'])['input_schema'])
        for c in C['negative']:
            with self.subTest(route=c['route']):
                z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'REFUSED',z);self.assertFalse(z['attempted'])
    def test_schema_implication_finite_witness(self):
        e=Executor();values=[None,False,True,0,1,1.5,'s'];tables=[{}]+[{'x':v} for v in values]+[{'y':v} for v in values]+[{'x':v,'y':w} for v in values for w in values]
        opts=[{'type':t,'nullable':n,'required':r} for t in ['number','integer','boolean','string'] for n in [False,True] for r in [False,True]]
        # Finite representative domain distinguishes all scalar types, presence, null and extra policy.
        for writer,reader,wa,ra in itertools.product(opts,opts,[False,True],[False,True]):
            a={'writer':{'x':writer},'reader':{'x':reader},'writer_allow_extra':wa,'reader_allow_extra':ra}
            result=e.run('data.schema_compatibility',a,'execute')['result']['compatible']
            def accepts(schema,allow,row):
                if not allow and 'y' in row:return False
                if 'x' not in row:return not schema['required']
                v=row['x']
                if v is None:return schema['nullable']
                typ='boolean' if type(v) is bool else 'integer' if type(v) is int else 'number' if type(v) is float else 'string'
                return typ==schema['type'] or typ=='integer' and schema['type']=='number'
            want=all(not accepts(writer,wa,row) or accepts(reader,ra,row) for row in tables)
            self.assertEqual(result,want,a)
    def test_roundtrip(self):
        e=Executor()
        for c in C['positive']:
            if c['route']!='data.decolumnarize':continue
            rows=e.run(c['route'],c['args'],'execute')['result']['rows'];names=[d['name'] for d in c['args']['columns']]
            back=e.run('data.columnarize',{'rows':rows,'columns':names},'execute')['result'];self.assertEqual(back,c['args'])
if __name__=='__main__':unittest.main()
