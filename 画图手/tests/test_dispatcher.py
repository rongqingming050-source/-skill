from __future__ import annotations

import importlib
import sys
import unittest
from pathlib import Path

import matplotlib
import numpy as np
import yaml

matplotlib.use("Agg", force=True)


ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_DIR = ROOT / "画图手" / "templates" / "matplotlib"
sys.path.insert(0, str(TEMPLATE_DIR))
dispatcher = importlib.import_module("dispatcher")


class DispatcherTests(unittest.TestCase):
    def test_aliases_and_supported_types(self):
        self.assertEqual(dispatcher.canonical_chart_type("折线图"), "line")
        self.assertEqual(dispatcher.canonical_chart_type("柱状图"), "grouped_bar")
        self.assertEqual(dispatcher.canonical_chart_type("三维曲面图 + 二维切片"), "contour_with_surface")
        self.assertIn("heatmap", dispatcher.supported_chart_types())
        registry = yaml.safe_load((TEMPLATE_DIR.parent / "chart_type_registry.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(registry["types"]), len(set(registry["types"])))

    def test_dispatches_line_bar_heatmap_and_surface(self):
        x = np.arange(4, dtype=float)
        cases = [
            ("line", {"x": x, "series": {"主序列": x + 1}}, {"x": {"label": "x"}, "y_label": "y"}),
            ("grouped_bar", {"categories": ["A", "B"], "series": {"指标": [1, 2]}}, {"x": {"label": "类别"}, "y_label": "指标"}),
            ("heatmap", {"matrix": [[1, 2], [3, 4]], "row_labels": ["r1", "r2"], "column_labels": ["c1", "c2"]}, {"x": {"label": "列"}, "y_label": "行", "value_label": "值"}),
        ]
        for chart_type, payload, spec in cases:
            fig, _ = dispatcher.render_chart(chart_type, payload, spec)
            self.assertFalse(any("标题" in getattr(ax, "title", None).get_text() for ax in fig.axes if hasattr(ax, "title")))
            fig.clf()

        grid = np.add.outer(np.linspace(0, 1, 3), np.linspace(0, 1, 3))
        fig, _ = dispatcher.render_chart(
            "三维曲面图",
            {"x": np.linspace(0, 1, 3), "y": np.linspace(0, 1, 3), "z": grid},
            {"x": {"label": "x"}, "y_label": "y", "z_label": "z"},
        )
        self.assertTrue(fig.axes)
        fig.clf()


if __name__ == "__main__":
    unittest.main()
