from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import matplotlib
import yaml

matplotlib.use("Agg", force=True)


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.code_stage import prepare_code_stage
from mm_pipeline.common import load_yaml
from mm_pipeline.executor import execute_code_stage
from mm_pipeline.normalization import normalize
from mm_pipeline.plotting import run_plotting
from mm_pipeline.review import run_result_review


EXAMPLE = ROOT / "pipeline" / "examples" / "minimal"


class PlottingDispatchTests(unittest.TestCase):
    def test_grouped_bar_is_routed_and_manifest_is_complete(self):
        with tempfile.TemporaryDirectory(prefix="mm-plot-dispatch-") as temp_name:
            task = Path(temp_name) / "task"
            normalize(EXAMPLE / "input_bundle.yaml", task)
            from mm_pipeline.gate import run_input_gate
            run_input_gate(task)
            prepare_code_stage(task)
            execute_code_stage(task)
            run_result_review(task)
            spec_path = task / "normalized_package" / "figure_requirements.yaml"
            payload = load_yaml(spec_path)
            payload["figures"][0]["chart_type"] = "grouped_bar"
            payload["figures"][0]["x"]["label"] = "类别"
            payload["figures"][0]["y_label"] = "指标"
            spec_path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
            run_plotting(task)
            manifest = load_yaml(task / "figure_stage" / "figure_manifest.yaml")
            figure = manifest["figures"][0]
            self.assertEqual(figure["canonical_chart_type"], "grouped_bar")
            self.assertTrue(figure["parameters"]["pdf_written_first"])
            self.assertTrue((task / "figure_stage" / "figures" / "fig_q1_trend.pdf").exists())
            self.assertTrue((task / "figure_stage" / "figures" / "fig_q1_trend.png").exists())


if __name__ == "__main__":
    unittest.main()
