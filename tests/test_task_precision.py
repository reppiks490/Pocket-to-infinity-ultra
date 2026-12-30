"""Regression checks on returned SVG bytes and decimal bin membership."""
from decimal import localcontext
from fractions import Fraction
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ultra.bundle import validate_chart
from ultra.local import dispatch


class ChartPrecision(unittest.TestCase):
    def render(self, route, **kwargs):
        response = dispatch("viz." + route, kwargs, run=True)
        self.assertEqual(response["status"], "EXECUTED", response.get("reason"))
        result = response["result"]
        root = ET.fromstring(validate_chart(result))
        self.labels = [node.text for node in root.findall(".//{*}text")]
        return result["summary"]

    def test_millionths_have_distinct_bar_ticks(self):
        self.render("bar_chart", labels=["bath L", "bath R"], values=[0.000004, 0.000007])
        ticks = list(map(float, self.labels[1:6]))
        self.assertEqual(len(set(ticks)), 5)
        self.assertGreaterEqual(max(ticks), 0.000007)
        self.assertLessEqual(min(ticks), 0)

    def test_scatter_uses_independent_scales(self):
        self.render("scatter_plot", points=[[1e-10, 1000.000001], [3e-10, 1000.000003]])
        y = list(map(float, self.labels[1:6]))
        x = list(map(float, self.labels[6:]))
        self.assertEqual(len(set(y)), 5)
        self.assertEqual(len(set(x)), 5)
        self.assertGreater(min(x), 0)
        self.assertGreater(min(y), 1000)

    def test_heatmap_preserves_signed_values(self):
        self.render("heatmap", matrix=[[0.000003, -0.000005, 0]])
        values = list(map(float, self.labels[-5:]))
        self.assertEqual(values, [0.000003, -0.000005, 0, -0.000005, 0.000003])

    def test_fine_advanced_grid(self):
        self.render("violin", rows=[{"key":"l", "v":v} for v in [1.111104, 1.111108, 1.111106]],
                    group="key", value="v")
        ticks = list(map(float, self.labels[1:6]))
        self.assertEqual(len(set(ticks)), 5)
        self.assertLessEqual(min(ticks), 1.111104)
        self.assertGreaterEqual(max(ticks), 1.111108)

    def test_histogram_decimal_boundaries(self):
        with localcontext() as ctx:
            ctx.prec = 2
            summary = self.render("histogram", values=[0.1, 0.2, 0.3, 0.4], bins=3)
        self.assertEqual(summary["counts"], [1, 1, 2])
        self.assertEqual(summary["bin_edges"], [0.1, 0.2, 0.3, 0.4])

    def test_histogram_repeating_edges_and_close_neighbors(self):
        data = [0, 0.3333333333333333, 0.33333333333333337, 0.6666666666666666,
                0.6666666666666667, 1]
        summary = self.render("histogram", values=data, bins=3)
        self.assertEqual(summary["counts"], [2, 2, 2])
        self.assertEqual([Fraction(v) for v in summary["exact_bin_edges"]],
                         [Fraction(i, 3) for i in range(4)])

    def test_histogram_signed_grid_invariant(self):
        for n in (2, 3, 8, 25, 60):
            # Every exact grid boundary occurs once. The top belongs to the final bin.
            data = [(i - 21)/1_000_000 for i in range(n+1)]
            summary = self.render("histogram", values=data, bins=n)
            self.assertEqual(summary["counts"], [1] * (n-1) + [2])
            self.assertEqual(summary["bin_edges"], data)

    def test_histogram_constant_on_middle_boundary(self):
        summary = self.render("histogram", values=[-0.1] * 3, bins=4)
        self.assertEqual(summary["counts"], [0, 0, 3, 0])
        self.assertEqual(summary["bin_edges"][2], -0.1)


if __name__ == "__main__":
    unittest.main()
