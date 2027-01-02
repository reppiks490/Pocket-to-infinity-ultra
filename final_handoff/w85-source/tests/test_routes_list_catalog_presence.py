"""Unavailable catalog is not an absent installation for legacy list discovery."""
import contextlib,io,json,os,pathlib,tempfile,types,unittest
from unittest.mock import patch
import pocket
class RouteListPresence(unittest.TestCase):
    def run_list(self,path,kind):
        args=types.SimpleNamespace(cmd='routes-list',kind=kind,invocable=True,limit=10)
        with patch.object(pocket,'DB',path),patch.object(pocket,'parse',return_value=args),patch.object(pocket,'local_rows',return_value=[{'name':'ultra.fixture'}])as local,patch.object(pocket,'route_rows',return_value=[])as rows,patch.object(pocket.core,'node_runtime',return_value='synthetic'),contextlib.redirect_stdout(io.StringIO())as out:
            self.local=local;self.rows=rows
            code=pocket.main();return code,json.loads(out.getvalue())
    def test_nonregular_or_unavailable_never_fallback(self):
        for shape in ('directory','dangling','fifo'):
            with self.subTest(shape=shape),tempfile.TemporaryDirectory()as tmp:
                p=pathlib.Path(tmp)/'catalog.sqlite'
                if shape=='directory':p.mkdir()
                elif shape=='dangling':p.symlink_to(p.parent/'absent')
                else:os.mkfifo(p)
                for kind in (None,'remote','unknown'):
                    with self.subTest(kind=kind),self.assertRaises(pocket.Refusal)as e:self.run_list(p,kind)
                    self.assertEqual(e.exception.code,'CATALOG_UNAVAILABLE');self.local.assert_not_called();self.rows.assert_not_called()
    def test_true_absence_and_explicit_offline_local_preserve(self):
        with tempfile.TemporaryDirectory()as tmp:
            p=pathlib.Path(tmp)/'catalog.sqlite';self.assertEqual(self.run_list(p,None),(0,[{'name':'ultra.fixture'}]));self.rows.assert_not_called()
            p.mkdir();self.assertEqual(self.run_list(p,'local'),(0,[{'name':'ultra.fixture'}]));self.rows.assert_not_called()
