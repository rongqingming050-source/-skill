from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.common import dump_yaml
from mm_pipeline.verification import VerificationExpressionError, evaluate_expression, run_verification


class VerificationTests(unittest.TestCase):
    def _task(self, temp_name: str, *, wrong_formula: bool = False, include_constraint: bool = True) -> Path:
        task = Path(temp_name) / "task"
        (task / "normalized_package").mkdir(parents=True)
        (task / "code_stage" / "results").mkdir(parents=True)
        dump_yaml(
            task / "normalized_package" / "model_spec.yaml",
            {
                "models": [
                    {
                        "model_id": "m1",
                        "evidence_profiles": [],
                        "formulas": [{"formula_id": "f1"}],
                        "constraints": [{"constraint_id": "c1"}],
                    }
                ]
            },
        )
        checks = [
            {
                "check_id": "formula",
                "model_id": "m1",
                "check_type": "row_relation",
                "severity": "blocking",
                "output_id": "r1",
                "left_expression": "y",
                "operator": "==",
                "right_expression": "2*x+1",
                "tolerance": {"absolute": 1e-9},
                "covers": ["f1"],
            }
        ]
        if include_constraint:
            checks.append(
                {
                    "check_id": "constraint",
                    "model_id": "m1",
                    "check_type": "row_relation",
                    "severity": "blocking",
                    "output_id": "r1",
                    "left_expression": "x",
                    "operator": ">=",
                    "right_expression": "0",
                    "tolerance": {"absolute": 0},
                    "covers": ["c1"],
                }
            )
        dump_yaml(task / "normalized_package" / "verification_spec.yaml", {"checks": checks})
        dump_yaml(
            task / "code_stage" / "code_manifest.yaml",
            {"result_files": [{"output_id": "r1", "path": "results/r.csv", "format": "csv"}]},
        )
        with (task / "code_stage" / "results" / "r.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["x", "y"])
            writer.writeheader()
            writer.writerow({"x": 2, "y": 6 if wrong_formula else 5})
        return task

    def test_independent_recalculation_passes_and_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            self.assertEqual(run_verification(self._task(temp_name))["overall_status"], "verified")
        with tempfile.TemporaryDirectory() as temp_name:
            result = run_verification(self._task(temp_name, wrong_formula=True))
            self.assertEqual(result["overall_status"], "failed")
            self.assertIn("formula", result["failed_items"])

    def test_missing_core_artifact_check_is_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            result = run_verification(self._task(temp_name, include_constraint=False))
            self.assertEqual(result["overall_status"], "unverified")
            self.assertIn("missing_verification_c1", result["unverified_items"])

    def test_expression_evaluator_rejects_code_execution(self) -> None:
        self.assertEqual(evaluate_expression("2*x+1", {"x": 3}), 7)
        with self.assertRaises(VerificationExpressionError):
            evaluate_expression("__import__('os').system('echo unsafe')", {"x": 3})

    def test_evidence_profile_missing_required_evidence_is_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            task = self._task(temp_name)
            model_path = task / "normalized_package" / "model_spec.yaml"
            model_spec = yaml.safe_load(model_path.read_text(encoding="utf-8"))
            model_spec["models"][0]["evidence_profiles"] = ["stochastic"]
            dump_yaml(model_path, model_spec)
            result = run_verification(task)
            self.assertEqual(result["overall_status"], "unverified")
            self.assertIn("missing_m1_random_seed", result["unverified_items"])

    def test_not_applicable_cannot_bypass_core_constraint_recalculation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            task = self._task(temp_name, include_constraint=False)
            spec_path = task / "normalized_package" / "verification_spec.yaml"
            spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
            spec["checks"].append(
                {
                    "check_id": "skip_constraint",
                    "model_id": "m1",
                    "check_type": "not_applicable",
                    "evidence_type": "constraint_feasibility",
                    "severity": "blocking",
                    "reason": "invalid attempt to skip a declared core constraint",
                    "covers": ["c1"],
                }
            )
            dump_yaml(spec_path, spec)
            result = run_verification(task)
            self.assertEqual(result["overall_status"], "unverified")
            self.assertIn("missing_verification_c1", result["unverified_items"])


if __name__ == "__main__":
    unittest.main()
