from __future__ import annotations

import importlib
import sys
import tempfile
import unittest
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg", force=True)


ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_DIR = ROOT / "画图手" / "templates" / "matplotlib"
sys.path.insert(0, str(TEMPLATE_DIR))


class TemplateSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for module_name in (
            "_style", "line_chart", "grouped_bar", "heatmap", "sensitivity_plot",
            "scatter_fit", "residual_plot", "distribution_box", "multi_panel",
            "spatial_result", "3d_surface", "3d_scatter_path", "3d_multi_panel",
            "3d_geometry", "contour_with_surface",
        ):
            sys.modules.pop(module_name, None)
        importlib.invalidate_caches()
        cls.line = importlib.import_module("line_chart")
        cls.bar = importlib.import_module("grouped_bar")
        cls.heatmap = importlib.import_module("heatmap")
        cls.sensitivity = importlib.import_module("sensitivity_plot")
        cls.scatter = importlib.import_module("scatter_fit")
        cls.residual = importlib.import_module("residual_plot")
        cls.distribution = importlib.import_module("distribution_box")
        cls.multi = importlib.import_module("multi_panel")
        cls.spatial = importlib.import_module("spatial_result")
        cls.surface = importlib.import_module("3d_surface")
        cls.path = importlib.import_module("3d_scatter_path")
        cls.multi3d = importlib.import_module("3d_multi_panel")
        cls.geometry = importlib.import_module("3d_geometry")
        cls.contour = importlib.import_module("contour_with_surface")

    def _outputs(self, fig, stem: str):
        directory = Path(self.tempdir.name)
        pdf = directory / f"{stem}.pdf"
        png = directory / f"{stem}.png"
        fig.savefig(pdf, bbox_inches="tight")
        fig.savefig(png, dpi=120, bbox_inches="tight")
        self.assertTrue(pdf.exists() and pdf.stat().st_size > 0)
        self.assertTrue(png.exists() and png.stat().st_size > 0)
        self.assertFalse(any("ignored" in ax.title.get_text() for ax in fig.axes if hasattr(ax, "title")))
        fig.clf()

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory(prefix="画图手-smoke-")

    def tearDown(self):
        self.tempdir.cleanup()

    def test_2d_templates(self):
        x = np.arange(5, dtype=float)
        fig, _ = self.line.plot_line_chart(x, {"主序列": x + 1}, x_label="x", y_label="y", title="ignored")
        self._outputs(fig, "line")
        fig, _ = self.bar.plot_grouped_bar(["A", "B"], {"主序列": [1, 2]}, y_label="指标", title="ignored")
        self._outputs(fig, "bar")
        fig, _ = self.heatmap.plot_heatmap([[1, 2], [3, 4]], ["r1", "r2"], ["c1", "c2"], x_label="列", y_label="行", value_label="值", title="ignored")
        self._outputs(fig, "heatmap")
        fig, _ = self.sensitivity.plot_sensitivity(x, {"响应": x**2}, parameter_label="参数", response_label="响应", title="ignored")
        self._outputs(fig, "sensitivity")
        fig, _ = self.scatter.plot_scatter_fit(x, x + 1, fit_x=x, fit_y=x + 1, x_label="x", y_label="y", title="ignored")
        self._outputs(fig, "scatter")
        fig, _ = self.residual.plot_residual_diagnostics(x, np.array([0.1, -0.1, 0.0, 0.08, -0.05]), title="ignored")
        self._outputs(fig, "residual")
        fig, _ = self.distribution.plot_box_distribution({"A": [1, 2, 3], "B": [2, 3, 4]}, y_label="指标", title="ignored")
        self._outputs(fig, "distribution")
        drawers = [lambda ax: ax.plot(x, x + 1, color="#4C78A8"), lambda ax: ax.plot(x, x**2, color="#86A6C5")]
        fig, _ = self.multi.plot_multi_panel(drawers, nrows=1, ncols=2, title="ignored")
        self._outputs(fig, "multi")
        fig, _ = self.spatial.plot_spatial_result(point_layers=[{"x": x, "y": x**2, "label": "点"}], x_label="x", y_label="y", title="ignored")
        self._outputs(fig, "spatial")

    def test_3d_templates(self):
        x = np.linspace(0, 1, 4)
        y = np.linspace(0, 1, 4)
        z = np.add.outer(y, x)
        fig, _ = self.surface.plot_3d_surface(x, y, z, x_label="x", y_label="y", z_label="z", title="ignored")
        self._outputs(fig, "surface")
        layer = {"x": x, "y": x**2, "z": x + 0.2, "label": "路径"}
        fig, _ = self.path.plot_3d_scatter_path(path_layers=[layer], x_label="x", y_label="y", z_label="z", title="ignored")
        self._outputs(fig, "path")
        fig, _ = self.multi3d.plot_3d_multi_panel(path_layers=[layer], projections=["xy"], x_label="x", y_label="y", z_label="z")
        self._outputs(fig, "multi3d")
        fig, _ = self.geometry.plot_3d_geometry(points=[{"coordinate": (0.0, 0.0, 0.0), "label": "O"}], x_label="x", y_label="y", z_label="z")
        self._outputs(fig, "geometry")
        fig, _, _ = self.contour.plot_contour_with_surface(x, y, z, x_label="x", y_label="y", z_label="z")
        self._outputs(fig, "contour")


if __name__ == "__main__":
    unittest.main()
