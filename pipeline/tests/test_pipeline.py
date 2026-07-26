from __future__ import annotations

import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
PIPELINE_SRC = REPO_ROOT / "pipeline" / "src"
sys.path.insert(0, str(PIPELINE_SRC))

from mm_pipeline.code_stage import prepare_code_stage
from mm_pipeline.common import PipelineError, load_yaml
from mm_pipeline.consistency import run_consistency_check
from mm_pipeline.executor import execute_code_stage
from mm_pipeline.gate import run_input_gate
from mm_pipeline.normalization import normalize
from mm_pipeline.orchestrator import run_full


EXAMPLE = REPO_ROOT / "pipeline" / "examples" / "minimal"


class PipelineTests(unittest.TestCase):
    def test_incremental_normalization_does_not_rewrite_successes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-normalize-test-") as temp_name:
            task = Path(temp_name) / "task"
            input_path = EXAMPLE / "input_bundle.yaml"
            normalize(input_path, task)
            watched = [
                task / "normalized_package" / "model_spec.yaml",
                task / "normalized_package" / "algorithm_spec.yaml",
                task / "normalized_package" / "project_manifest.yaml",
            ]
            before = {path: path.stat().st_mtime_ns for path in watched}
            time.sleep(0.02)
            normalize(input_path, task)
            after = {path: path.stat().st_mtime_ns for path in watched}
            self.assertEqual(before, after)
            run_input_gate(task)
            status = load_yaml(task / "stage_status" / "normalization.yaml")
            self.assertIn("model_spec.yaml", status["details"]["skipped_without_rewrite"])

    def test_input_gate_stops_on_unresolved_conflict(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-gate-test-") as temp_name:
            copied = Path(temp_name) / "example"
            shutil.copytree(EXAMPLE, copied, ignore=shutil.ignore_patterns("demo_run", "__pycache__"))
            input_path = copied / "input_bundle.yaml"
            bundle = yaml.safe_load(input_path.read_text(encoding="utf-8"))
            bundle["conflicts"] = ["参数 a 同时记录为 2 和 3，尚未确认"]
            input_path.write_text(yaml.safe_dump(bundle, allow_unicode=True, sort_keys=False), encoding="utf-8")
            task = Path(temp_name) / "task"
            normalize(input_path, task)
            with self.assertRaises(PipelineError) as caught:
                run_input_gate(task)
            self.assertEqual(caught.exception.return_to, "user")
            report = (task / "normalized_package" / "normalization_report.md").read_text(encoding="utf-8")
            self.assertIn("参数 a 同时记录为 2 和 3", report)

    def test_execution_failure_routes_to_code_and_reuses_environment(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-exec-test-") as temp_name:
            task = Path(temp_name) / "task"
            normalize(EXAMPLE / "input_bundle.yaml", task)
            run_input_gate(task)
            prepare_code_stage(task)
            copied_main = task / "code_stage" / "src" / "main.py"
            good_source = copied_main.read_text(encoding="utf-8")
            copied_main.write_text("raise RuntimeError('forced rollback test')\n", encoding="utf-8")
            with self.assertRaises(PipelineError) as caught:
                execute_code_stage(task)
            self.assertEqual(caught.exception.return_to, "code_hand")
            issue = load_yaml(next((task / "issues").glob("*.yaml")))
            self.assertEqual(issue["return_to"], "code_hand")
            self.assertIn("execution", issue["rerun_required"])
            copied_main.write_text(good_source, encoding="utf-8")
            pycache = copied_main.parent / "__pycache__"
            if pycache.exists():
                shutil.rmtree(pycache)
            execute_code_stage(task)
            state = load_yaml(task / ".runtime" / "execution_state.yaml")
            self.assertEqual(state["status"], "passed")
            self.assertEqual(state["attempt_count"], 2)
            self.assertTrue(state["attempts"][1]["started_in_existing_environment"])

    def test_end_to_end_and_stale_result_route(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-e2e-test-") as temp_name:
            task = Path(temp_name) / "task"
            final = run_full(EXAMPLE / "input_bundle.yaml", task)
            for relative in (
                "main.tex", "sections", "figures", "tables", "references.bib",
                "source_code", "results", "latex_check_report.md", "project_manifest.yaml",
            ):
                self.assertTrue((final / relative).exists(), relative)
            self.assertFalse((final / "main.pdf").exists())
            self.assertFalse(any(final.rglob("*.pyc")))
            manifest = load_yaml(final / "project_manifest.yaml")
            self.assertEqual(manifest["status"], "ready_for_overleaf")
            self.assertEqual(manifest["format"], "tex")
            self.assertEqual(manifest["main_file"], "main.tex")
            self.assertEqual(manifest["primary_document_format"], "tex")
            self.assertEqual(manifest["required_extension"], ".tex")
            self.assertTrue(manifest["tex_only"])
            self.assertFalse(manifest["compiled_pdf_is_delivery"])
            self.assertIn(manifest["latex_check"]["compile_status"], {"passed", "skipped_missing_xelatex"})

            result = task / "code_stage" / "results" / "q1_results.csv"
            result.write_text(result.read_text(encoding="utf-8") + "5,11\n", encoding="utf-8")
            with self.assertRaises(PipelineError) as caught:
                run_consistency_check(task, task / "paper_stage" / "overleaf")
            self.assertEqual(caught.exception.return_to, "code_hand")
            issues = sorted((task / "issues").glob("*.yaml"))
            self.assertEqual(load_yaml(issues[-1])["issue_type"], "stale_or_changed_result")


if __name__ == "__main__":
    unittest.main()
