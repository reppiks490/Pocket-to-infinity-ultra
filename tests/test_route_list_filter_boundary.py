"""Explicit route-list filters never degrade into broader inventory reads."""
import contextlib,io,json,types,unittest
from unittest.mock import patch
import pocket
import test_route_contracts as fixture
class RouteListFilterBoundary(unittest.TestCase):
    setUp=fixture.RouteContracts.setUp
    def fail(self,kind=None,invocable=True,limit=10,missing=False):
        args=types.SimpleNamespace(cmd="routes-list",kind=kind,invocable=invocable,limit=limit)
        db=self.db.with_name("absent.sqlite") if missing else self.db
        with patch.object(pocket,"parse",return_value=args),patch.object(pocket,"DB",db),patch.object(pocket,"route_rows",return_value=[])as rows,patch.object(pocket,"local_rows",return_value=[])as local,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal)as err:pocket.main()
            self.assertIn(err.exception.code,("INPUT_INVALID","INVALID_LIMIT"))
            rows.assert_not_called();local.assert_not_called()
    def test_explicit_blank_malformed_or_overlength_filters_never_read(self):
        for missing in (False,True):
            for kind in ("","  ","bad\x00name","bad\nname","é"*2049,False):
                with self.subTest(kind=str(kind)[:20],missing=missing):self.fail(kind=kind,missing=missing)
    def test_typed_mode_and_limit_rejected_before_read(self):
        for x in (None,1,"false"):
            with self.subTest(invocable=x):self.fail(invocable=x)
        for n in (True,0,501,"3"):
            with self.subTest(limit=n):self.fail(limit=n)
    def test_ordinary_filter_and_explicit_absence_retained(self):
        for kind in ("remote",None,"unknown"):
            args=types.SimpleNamespace(cmd="routes-list",kind=kind,invocable=True,limit=10)
            with patch.object(pocket,"parse",return_value=args),patch.object(pocket,"DB",self.db),patch.object(pocket,"route_rows",return_value=[])as rows,contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(pocket.main(),0);self.assertEqual(json.loads(out.getvalue()),[])
                sql,values=rows.call_args.args
                self.assertEqual("AND i.kind COLLATE BINARY=?" in sql,kind is not None)
                if kind is not None:self.assertEqual(values[-2],kind)
