from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.code_stage import prepare_code_stage
from mm_pipeline.executor import execute_code_stage
from mm_pipeline.gate import run_input_gate
from mm_pipeline.normalization import _normalize_section_plan, _validate_paper_requirements, normalize
from mm_pipeline.paper import _claim_and_content_report, build_paper
from mm_pipeline.plotting import run_plotting
from mm_pipeline.review import run_result_review
from mm_pipeline.section_plan import analyze_section_plan


EXAMPLE = ROOT / "pipeline" / "examples" / "minimal"


class DynamicPaperTests(unittest.TestCase):
    def test_question_solution_plan_controls_main_file(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-dynamic-paper-") as temp_name:
            copied = Path(temp_name) / "example"
            shutil.copytree(EXAMPLE, copied, ignore=shutil.ignore_patterns("demo_run", "__pycache__"))
            input_path = copied / "input_bundle.yaml"
            bundle = yaml.safe_load(input_path.read_text(encoding="utf-8"))
            bundle["paper"]["section_plan"] = [
                {"section_id": "abstract", "kind": "abstract", "title": "摘要"},
                {"section_id": "background", "kind": "introduction", "title": "研究背景"},
                {
                    "section_id": "q1_solution",
                    "kind": "question_solution",
                    "title": "问题一的模型、求解与结果",
                    "question_ids": ["q1"],
                },
                {"section_id": "code", "kind": "appendix", "title": "核心计算程序"},
            ]
            bundle["paper"]["claims"] = [
                {
                    "claim_id": "claim_q1_relation",
                    "question_id": "q1",
                    "text": "在给定输入点上，逐点结果满足已确认的线性关系。",
                    "strength": "bounded",
                    "evidence_check_ids": ["verify_formula_q1_linear"],
                    "result_ids": ["result_q1"],
                    "figure_ids": [],
                }
            ]
            input_path.write_text(yaml.safe_dump(bundle, allow_unicode=True, sort_keys=False), encoding="utf-8")
            task = Path(temp_name) / "task"
            normalize(input_path, task)
            run_input_gate(task)
            prepare_code_stage(task)
            execute_code_stage(task)
            run_result_review(task)
            run_plotting(task)
            project = build_paper(task)
            main = (project / "main.tex").read_text(encoding="utf-8")
            self.assertIn("q1_solution.tex", main)
            self.assertNotIn(r"\input{sections/results.tex}", main)
            self.assertFalse((project / "sections" / "model.tex").exists())
            self.assertFalse((project / "sections" / "algorithm.tex").exists())
            self.assertFalse((project / "sections" / "results.tex").exists())
            custom = next((project / "sections").glob("*_q1_solution.tex")).read_text(encoding="utf-8")
            self.assertIn("问题一的模型、求解与结果", custom)
            self.assertIn("在给定输入点上", custom)
            self.assertIn("主要符号与单位", custom)
            self.assertNotIn("与成果包中的公式一致", custom)

    def test_shared_model_must_be_explicitly_reused(self) -> None:
        questions = [{"question_id": "q1"}, {"question_id": "q2"}]
        models = [{"model_id": "shared", "question_ids": ["q1", "q2"]}]
        algorithms = [{"algorithm_id": "solve_shared", "model_id": "shared"}]
        sections = [
            {"section_id": "abstract", "kind": "abstract"},
            {"section_id": "q1", "kind": "question_solution", "question_ids": ["q1"]},
            {"section_id": "q2", "kind": "question_solution", "question_ids": ["q2"]},
            {"section_id": "appendix", "kind": "appendix"},
        ]
        failed = analyze_section_plan(sections, questions, models, algorithms)
        self.assertEqual(failed["status"], "failed")
        self.assertTrue(any("重复完整介绍模型" in item for item in failed["errors"]))
        self.assertTrue(any("重复完整介绍算法" in item for item in failed["errors"]))

        duplicate_results = [
            *sections[:2],
            {"section_id": "all_results", "kind": "results", "question_ids": ["q1", "q2"]},
            sections[-1],
        ]
        duplicate_report = analyze_section_plan(
            duplicate_results, questions, models, algorithms
        )
        self.assertTrue(any("同时由章节" in item for item in duplicate_report["errors"]))

        sections[2]["reuse"] = ["shared", "solve_shared"]
        passed = analyze_section_plan(sections, questions, models, algorithms)
        self.assertEqual(passed["status"], "passed")
        self.assertEqual(passed["covered_question_ids"], ["q1", "q2"])

    def test_section_dependencies_and_canonical_order_are_checked(self) -> None:
        paper = {
            "title": "test",
            "authors": ["author"],
            "references": [],
            "section_plan": _normalize_section_plan(
                [
                    {"section_id": "abstract", "kind": "abstract", "title": "摘要"},
                    {
                        "section_id": "results",
                        "kind": "results",
                        "title": "结果",
                        "depends_on": ["appendix"],
                    },
                    {"section_id": "model", "kind": "model", "title": "模型"},
                    {"section_id": "algorithm", "kind": "algorithm", "title": "算法"},
                    {"section_id": "appendix", "kind": "appendix", "title": "附录"},
                ]
            ),
            "claims": [],
        }
        errors = _validate_paper_requirements(paper)
        self.assertTrue(any("依赖 appendix 必须位于其前面" in item for item in errors))
        self.assertTrue(any("model 必须位于 results 之前" in item for item in errors))

    def test_strong_answer_requires_itemized_verified_claim(self) -> None:
        verification = {
            "overall_status": "verified",
            "checks": [
                {
                    "check_id": "optimality",
                    "status": "verified",
                    "evidence_type": "optimality_certificate",
                }
            ],
        }
        answers = {"q1": {"answer_text": "该方案是全局最优方案。"}}
        report = _claim_and_content_report({}, answers, [], [], verification)
        self.assertTrue(any("没有逐项登记" in item for item in report["errors"]))

        paper = {
            "claims": [
                {
                    "claim_id": "optimality",
                    "question_id": "q1",
                    "text": "该方案是全局最优方案。",
                    "strength": "global_optimum",
                    "evidence_check_ids": ["optimality"],
                }
            ]
        }
        report = _claim_and_content_report(paper, answers, [], [], verification)
        self.assertFalse(report["errors"])


if __name__ == "__main__":
    unittest.main()
