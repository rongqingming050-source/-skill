from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.common import LatexString, dump_yaml, dump_yaml_string, load_yaml, sha256_file
from mm_pipeline.cli import main as pipeline_main
from mm_pipeline.preprocessor import (
    MERGED_FILES,
    MERGED_YAML_FILES,
    QUESTION_FILES,
    QUESTION_YAML_FILES,
    _build_merge_index,
    _link_algorithm_formulas,
    merge_preprocessed,
    preprocess_question,
)
from mm_pipeline.preprocessor_state import audit_formula_round_trip, compression_metrics
from mm_pipeline import validator as V


SOURCE = Path(r"D:\QQdownload\第一问_最终建模与推荐图表画图建议.md")


class PreprocessorBlockedStatusTests(unittest.TestCase):
    def test_missing_source_writes_blocked_status_and_returns_exit_3(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-preprocessor-blocked-") as temp_name:
            output_root = Path(temp_name) / "output"
            missing_source = Path(temp_name) / "missing.md"
            exit_code = pipeline_main(
                [
                    "preprocess-question",
                    "--source",
                    str(missing_source),
                    "--question-id",
                    "q1",
                    "--output-root",
                    str(output_root),
                ]
            )
            self.assertEqual(exit_code, 3)
            status = load_yaml(output_root / "stage_status" / "preprocessing_q1.yaml")
            self.assertEqual(status["execution_status"], "blocked")
            self.assertEqual(status["overall_status"], "blocked")
            self.assertEqual(status["execution"]["exit_codes"], [3])
            self.assertEqual(status["retry_targets"][0]["failed_checks"], ["input_source"])
            self.assertEqual(V.validate_structure("stage_status", status), [])

    def test_missing_question_directory_blocks_merge_and_returns_exit_3(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mm-merge-blocked-") as temp_name:
            output_root = Path(temp_name) / "output"
            exit_code = pipeline_main(
                ["merge-preprocessed", "--output-root", str(output_root)]
            )
            self.assertEqual(exit_code, 3)
            status = load_yaml(output_root / "stage_status" / "preprocessing_merge.yaml")
            self.assertEqual(status["execution_status"], "blocked")
            self.assertEqual(status["overall_status"], "blocked")
            self.assertEqual(status["execution"]["exit_codes"], [3])
            self.assertEqual(V.validate_structure("stage_status", status), [])


@unittest.skipUnless(SOURCE.is_file(), "the SPRT handoff draft is not available")
class PreprocessorIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="mm-preprocessor-")
        self.output_root = Path(self.temp_dir.name)
        preprocess_question(SOURCE, "q1", self.output_root, force=True)
        merge_preprocessed(self.output_root, force=True)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    @staticmethod
    def _wrap_formula_values(value):
        if isinstance(value, dict):
            return {key: LatexString(item) if key == "formula_latex" and isinstance(item, str) else PreprocessorIntegrationTests._wrap_formula_values(item) for key, item in value.items()}
        if isinstance(value, list):
            return [PreprocessorIntegrationTests._wrap_formula_values(item) for item in value]
        return value

    def _make_two_question_fixture(self) -> None:
        preprocess_question(SOURCE, "q2", self.output_root, force=True)
        q1 = self.output_root / "questions" / "q1"
        q2 = self.output_root / "questions" / "q2"

        q1_core = load_yaml(q1 / "question_core.yaml")
        q2_core = load_yaml(q2 / "question_core.yaml")
        q1_core["dependencies"] = [{
            "stable_id": "dependency_q1_on_q2",
            "depends_on": "2",
            "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "1-1"}],
        }]
        q2_core["dependencies"] = [{
            "stable_id": "dependency_q2_on_q1",
            "depends_on": "1",
            "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "1-1"}],
        }]
        q1_core["interfaces"] = [
            {"stable_id": "interface_q1_simulation_output", "direction": "output", "field_name": "simulation_path", "data_type": "list", "unit": "件", "nullable": False, "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "2-2"}]},
            {"stable_id": "interface_q1_stop_output", "direction": "output", "field_name": "stopping_point", "data_type": "object", "unit": "dimensionless", "nullable": False, "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "3-3"}]},
        ]
        q2_core["interfaces"] = [
            {"stable_id": "interface_q2_simulation_input", "direction": "input", "field_name": "simulation_path", "data_type": "list", "unit": "件", "nullable": False, "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "2-2"}]},
            {"stable_id": "interface_q2_stop_input", "direction": "input", "field_name": "stopping_point", "data_type": "string", "unit": "件", "nullable": False, "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "3-3"}]},
        ]
        dump_yaml(q1 / "question_core.yaml", q1_core)
        dump_yaml(q2 / "question_core.yaml", q2_core)

        q1_model = load_yaml(q1 / "model_core.yaml")
        q2_model = load_yaml(q2 / "model_core.yaml")
        p0_q2 = next(item for item in q2_model["model"]["parameters"] if item["stable_id"] == "parameter_p0")
        p0_q2["raw_value"] = "0.20"
        p0_q2["raw_text"] = p0_q2.get("raw_text", "") + " [fixture value 0.20]"
        q1_p0 = next(item for item in q1_model["model"]["parameters"] if item["stable_id"] == "parameter_p0")
        q1_p0_meaning = next(item for item in load_yaml(q1 / "symbols.yaml")["symbols"] if item["stable_id"] == "symbol_acceptable_quality_level")["meaning"]
        q2_symbols = load_yaml(q2 / "symbols.yaml")
        q2_p0 = next(item for item in q2_symbols["symbols"] if item["stable_id"] == "symbol_acceptable_quality_level")
        q2_p0["meaning"] = "不可接收质量水平（fixture 冲突）"
        q2_p0["unit"] = "件"
        q2_symbols["symbols"].append({
            "stable_id": "symbol_alias_p0",
            "symbol": "p_accept",
            "meaning": q1_p0_meaning,
            "unit": "not_applicable",
            "scope": "question_specific",
            "aliases": [],
            "source_refs": [{"file": SOURCE.name, "section": "fixture", "lines": "4-4"}],
        })
        q2_assumptions = load_yaml(q2 / "assumptions.yaml")
        stable_assumption = next(item for item in q2_assumptions["assumptions"] if item["stable_id"] == "assumption_stable_defect_rate")
        stable_assumption["content"] = "同一批零配件的真实次品率随抽样阶段变化，不应视为稳定（fixture 冲突）。"
        q2_results = load_yaml(q2 / "result_requirements.yaml")
        boundary = next(item for item in q2_results["result_requirements"] if item["stable_id"] == "boundary_parameters")
        boundary["data_type"] = "string"
        boundary["unit"] = "件"
        dump_yaml(q2 / "model_core.yaml", self._wrap_formula_values(q2_model))
        dump_yaml(q2 / "symbols.yaml", q2_symbols)
        dump_yaml(q2 / "assumptions.yaml", q2_assumptions)
        dump_yaml(q2 / "result_requirements.yaml", q2_results)

    def test_true_two_question_merge_conflicts_and_interfaces(self) -> None:
        self._make_two_question_fixture()
        merge_preprocessed(self.output_root, force=True)
        merged = self.output_root / "merged"
        index = load_yaml(merged / "merge_index.yaml")
        self.assertEqual([item["question_id"] for item in index["questions"]], ["q1", "q2"])

        shared_assumptions = load_yaml(merged / "shared_assumptions.yaml")
        self.assertTrue(shared_assumptions["shared_assumptions"])
        self.assertTrue(shared_assumptions["question_specific_assumptions"])
        shared_background = load_yaml(merged / "shared_background.yaml")["shared_background"]
        self.assertEqual(shared_background["value_status"], "extracted")
        self.assertTrue(shared_background["value"])

        unified = load_yaml(merged / "unified_symbols.yaml")["symbols"]
        shared_p0 = [item for item in unified if item["stable_id"] == "symbol_acceptable_quality_level"]
        self.assertEqual(shared_p0[0]["question_ids"], ["q1"])
        self.assertTrue(any(item["aliases"] for item in unified if item["stable_id"] == "symbol_alias_p0"))
        self.assertFalse(any("rename" in str(item).lower() for item in unified))

        conflict = load_yaml(merged / "conflict_report.yaml")
        self.assertEqual(conflict["status"], "requires_user_confirmation")
        conflict_types = {item["type"] for item in conflict["conflicts"]}
        self.assertTrue({
            "symbol_meaning_conflict",
            "parameter_value_conflict",
            "assumption_conflict",
            "dependency_semantic_conflict",
            "unit_conflict",
            "field_definition_conflict",
        } <= conflict_types, conflict_types)
        self.assertNotIn("not_applicable_single_question", {conflict["status"]})

        registry = load_yaml(merged / "figure_table_registry.yaml")
        registry_ids = {item["registry_id"] for item in registry["figures"] + registry["tables"]}
        self.assertIn("q1_fig_1", registry_ids)
        self.assertIn("q2_fig_1", registry_ids)
        self.assertNotEqual(registry_ids & {"q1_fig_1"}, registry_ids & {"q2_fig_1"})

    def test_formula_mutation_is_detected_by_original_value_audit(self) -> None:
        model_path = self.output_root / "questions" / "q1" / "model_core.yaml"
        original = load_yaml(model_path)
        mutated = load_yaml(model_path)
        formula = mutated["model"]["formulas"][0]["formula_latex"]
        mutated["model"]["formulas"][0]["formula_latex"] = LatexString(formula + "\\text{mutated}")
        dump_yaml(model_path, mutated)
        audit = audit_formula_round_trip(
            {"model_core.yaml": original},
            self.output_root,
            question_id="q1",
            project_root=ROOT,
            audit_path=self.output_root / "audits" / "q1_mutation_audit.yaml",
        )
        self.assertTrue(audit["errors"])
        self.assertGreater(audit["summary"]["failed_matches"], 0)

    def test_algorithm_uses_formula_ref_for_canonical_duplicate(self) -> None:
        model_core = {
            "model": {
                "formulas": [{
                    "stable_id": "formula_canonical_boundary",
                    "formula_latex": LatexString("A=\\frac{1-\\beta}{\\alpha}"),
                }]
            }
        }
        algorithm = {
            "steps": [{
                "stable_id": "compute_boundary",
                "formula_latex": LatexString("A=\\frac{1-\\beta}{\\alpha}"),
            }]
        }
        _link_algorithm_formulas(model_core, algorithm)
        self.assertEqual(algorithm["steps"][0]["formula_ref"], "formula_canonical_boundary")
        self.assertNotIn("formula_latex", algorithm["steps"][0])

    def test_ratio_above_threshold_without_audit_requires_revision(self) -> None:
        index = load_yaml(self.output_root / "merged" / "merge_index.yaml")
        source_chars = len(SOURCE.read_text(encoding="utf-8-sig"))
        compression = compression_metrics(
            self.output_root,
            project_root=ROOT,
            source_records=[{"path": "external_inputs/source.md", "characters": source_chars, "sha256": "0" * 64}],
            merge_index_data=index,
        )
        self.assertGreater(compression["ratio"], 0.75)
        self.assertEqual(compression["status"], "needs_revision")
        self.assertFalse(compression["audit_completed"])

    def test_default_read_audit_counts_actual_three_file_text(self) -> None:
        audit = load_yaml(self.output_root / "audits" / "q1_default_read_audit.yaml")
        self.assertEqual(len(audit["default_read_files"]), 3)
        for item in audit["default_read_files"]:
            path = self.output_root / "questions" / "q1" / Path(item["path"]).name
            self.assertEqual(item["characters"], len(path.read_text(encoding="utf-8")))
        self.assertGreater(audit["semantic_comparison"]["formula_values_compared"], 0)
        self.assertGreater(audit["semantic_comparison"]["parameter_definitions_compared"], 0)
        self.assertGreater(audit["semantic_comparison"]["source_trace_entries_compared"], 0)
        self.assertEqual(audit["removable_redundancy_detected"], False)

    def test_question_files_pass_structure_and_semantics(self) -> None:
        question_dir = self.output_root / "questions" / "q1"
        semantic_profiles = {
            "model_core.yaml": "sprt_acceptance_sampling",
            "algorithm.yaml": "sprt_acceptance_sampling",
            "result_requirements.yaml": "sprt_acceptance_sampling",
        }
        for name in QUESTION_YAML_FILES:
            path = question_dir / name
            self.assertTrue(path.is_file(), name)
            data = load_yaml(path)
            schema_name = data["schema_name"]
            structure_errors = V.validate_structure(schema_name, data)
            self.assertEqual(structure_errors, [], msg=f"{name}: {structure_errors}")
            profile = semantic_profiles.get(name)
            if profile:
                semantic_errors = V.validate_semantic(schema_name, data, profile)
                self.assertEqual(semantic_errors, [], msg=f"{name}: {semantic_errors}")

    def test_sprt_formula_parameter_and_branch_coverage(self) -> None:
        question_dir = self.output_root / "questions" / "q1"
        model = load_yaml(question_dir / "model_core.yaml")["model"]
        required_formula_ids = {
            "formula_likelihood_ratio",
            "formula_wald_upper_boundary",
            "formula_wald_lower_boundary",
            "formula_log_likelihood_ratio",
            "formula_reject_count_boundary",
            "formula_accept_count_boundary",
            "formula_asn_at_p0",
            "formula_asn_at_p1",
        }
        formula_ids = {item["stable_id"] for item in model["formulas"]}
        self.assertTrue(required_formula_ids <= formula_ids, formula_ids)
        parameter_ids = {item["stable_id"] for item in model["parameters"]}
        self.assertTrue({"parameter_p0", "parameter_p1", "parameter_alpha", "parameter_beta"} <= parameter_ids)

        algorithm = load_yaml(question_dir / "algorithm.yaml")
        step_types = {
            item["step_type"]
            for key in ("input_requirements", "steps", "stopping_rules")
            for item in algorithm[key]
        }
        self.assertTrue({"reject_branch", "accept_branch", "continue_branch"} <= step_types)
        self.assertIn("stop_and_output", step_types)

        results = load_yaml(question_dir / "result_requirements.yaml")["result_requirements"]
        self.assertEqual(
            {item["stable_id"] for item in results},
            {
                "boundary_parameters",
                "typical_stopping_rules",
                "expected_sample_numbers",
                "simulation_path",
                "stopping_point",
                "p1_sensitivity_data",
                "three_figure_interfaces",
                "two_table_interfaces",
            },
        )
        plan = load_yaml(question_dir / "figure_table_plan.yaml")
        self.assertEqual(len(plan["figures"]), 3)
        self.assertEqual(len(plan["tables"]), 2)
        self.assertEqual([item["stable_id"] for item in plan["figures"]], ["q1_fig_1", "q1_fig_2", "q1_fig_3"])
        self.assertEqual([item["stable_id"] for item in plan["tables"]], ["q1_tab_1", "q1_tab_2"])

    def test_merged_files_and_formula_round_trip(self) -> None:
        question_dir = self.output_root / "questions" / "q1"
        model_path = question_dir / "model_core.yaml"
        model = load_yaml(model_path)
        dumped = dump_yaml_string(model)
        reloaded = yaml.safe_load(dumped)
        before = [str(item["formula_latex"]) for item in model["model"]["formulas"]]
        after = [str(item["formula_latex"]) for item in reloaded["model"]["formulas"]]
        self.assertEqual(before, after)
        self.assertFalse(any("\\\\" in formula for formula in after))
        formula_audit = load_yaml(self.output_root / "audits" / "q1_formula_round_trip_audit.yaml")
        self.assertGreater(formula_audit["summary"]["total_formulas"], 0)
        self.assertEqual(
            formula_audit["summary"]["exact_matches"],
            formula_audit["summary"]["total_formulas"],
        )
        self.assertTrue(
            all(
                item["exact_match"]
                for file_record in formula_audit["files"]
                for item in file_record["formulas"]
            )
        )

        merged_dir = self.output_root / "merged"
        for name in MERGED_YAML_FILES:
            path = merged_dir / name
            self.assertTrue(path.is_file(), name)
            data = load_yaml(path)
            errors = V.validate_structure(data["schema_name"], data)
            self.assertEqual(errors, [], msg=f"{name}: {errors}")

    def test_force_then_cache_status_and_compression(self) -> None:
        status_dir = self.output_root / "stage_status"
        forced_question = load_yaml(status_dir / "preprocessing_q1.yaml")
        forced_merge = load_yaml(status_dir / "preprocessing_merge.yaml")
        for status, generated_count in ((forced_question, 10), (forced_merge, 9)):
            self.assertEqual(V.validate_structure("stage_status", status), [])
            self.assertEqual(status["execution_status"], "executed")
            self.assertEqual(status["file_counts"]["generated"], generated_count)
            self.assertEqual(status["file_counts"]["reused"], 0)
            self.assertEqual(status["overall_status"], "passed_with_compression_warning")
            self.assertTrue(status["compression"]["audit_completed"])
            self.assertTrue(status["compression"]["audit_file"])
            self.assertEqual(status["validation"]["semantic_items"], "passed")
            self.assertEqual(status["validation"]["formula_round_trip"], "passed")
            self.assertEqual(status["retry_targets"], [])
            self.assertTrue(status["execution"]["log_paths"])

        before_hashes = {
            path.relative_to(self.output_root).as_posix(): sha256_file(path)
            for path in self.output_root.rglob("*")
            if path.is_file() and "stage_status" not in path.parts and "logs" not in path.parts
        }
        preprocess_question(SOURCE, "q1", self.output_root)
        merge_preprocessed(self.output_root)
        cached_question = load_yaml(status_dir / "preprocessing_q1.yaml")
        cached_merge = load_yaml(status_dir / "preprocessing_merge.yaml")
        self.assertEqual(cached_question["execution_status"], "up_to_date")
        self.assertEqual(cached_question["file_counts"], {"generated": 0, "reused": 10, "failed": 0, "blocked": 0})
        self.assertEqual(cached_merge["execution_status"], "up_to_date")
        self.assertEqual(cached_merge["file_counts"], {"generated": 0, "reused": 9, "failed": 0, "blocked": 0})
        self.assertEqual(cached_question["overall_status"], "passed_with_compression_warning")
        self.assertEqual(cached_merge["overall_status"], "passed_with_compression_warning")
        self.assertTrue((status_dir / "history" / "preprocessing_q1_force.yaml").is_file())
        self.assertTrue((status_dir / "history" / "preprocessing_q1_cache.yaml").is_file())
        self.assertTrue((status_dir / "history" / "preprocessing_merge_force.yaml").is_file())
        self.assertTrue((status_dir / "history" / "preprocessing_merge_cache.yaml").is_file())

        after_hashes = {
            path.relative_to(self.output_root).as_posix(): sha256_file(path)
            for path in self.output_root.rglob("*")
            if path.is_file() and "stage_status" not in path.parts and "logs" not in path.parts
        }
        self.assertEqual(before_hashes, after_hashes)

        index = load_yaml(self.output_root / "merged" / "merge_index.yaml")
        numerator_paths = []
        for question in index["questions"]:
            for key in index["per_question_default_read"]:
                numerator_paths.append(self.output_root / question["core_files"][key])
        expected_numerator = sum(len(path.read_text(encoding="utf-8")) for path in numerator_paths)
        expected_denominator = len(SOURCE.read_text(encoding="utf-8-sig"))
        compression = cached_merge["compression"]
        self.assertEqual(compression["default_read_characters"], expected_numerator)
        self.assertEqual(compression["original_characters"], expected_denominator)
        self.assertAlmostEqual(compression["ratio"], expected_numerator / expected_denominator, places=6)
        self.assertEqual(
            compression["numerator_files"],
            [
                "external_inputs/model_core.yaml",
                "external_inputs/algorithm.yaml",
                "external_inputs/result_requirements.yaml",
            ],
        )
        self.assertNotIn("preprocessing_report.md", "\n".join(compression["numerator_files"]))

    def test_hash_change_rebuilds_only_file_and_dependents(self) -> None:
        question_dir = self.output_root / "questions" / "q1"
        model_path = question_dir / "model_core.yaml"
        model_path.write_text(model_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")

        preprocess_question(SOURCE, "q1", self.output_root)
        question_status = load_yaml(self.output_root / "stage_status" / "preprocessing_q1.yaml")
        self.assertEqual(question_status["execution_status"], "executed")
        self.assertEqual(question_status["file_counts"], {"generated": 2, "reused": 8, "failed": 0, "blocked": 0})
        self.assertTrue(
            any(path.endswith("model_core.yaml") for path in question_status["artifact_cache"])
        )
        self.assertEqual(question_status["retry_targets"], [])

        merge_preprocessed(self.output_root)
        merge_status = load_yaml(self.output_root / "stage_status" / "preprocessing_merge.yaml")
        self.assertEqual(merge_status["execution_status"], "executed")
        self.assertEqual(merge_status["file_counts"], {"generated": 2, "reused": 7, "failed": 0, "blocked": 0})

    def test_explicit_retry_rebuilds_target_and_dependency_chain(self) -> None:
        preprocess_question(
            SOURCE,
            "q1",
            self.output_root,
            retry_file="figure_table_plan.yaml",
        )
        question_status = load_yaml(self.output_root / "stage_status" / "preprocessing_q1.yaml")
        self.assertEqual(question_status["file_counts"], {"generated": 2, "reused": 8, "failed": 0, "blocked": 0})

        merge_preprocessed(self.output_root)
        merge_status = load_yaml(self.output_root / "stage_status" / "preprocessing_merge.yaml")
        self.assertEqual(merge_status["file_counts"], {"generated": 3, "reused": 6, "failed": 0, "blocked": 0})
        self.assertEqual(merge_status["retry_targets"], [])

    def test_final_acceptance_contract(self) -> None:
        question_dir = self.output_root / "questions" / "q1"
        merged_dir = self.output_root / "merged"
        question_core = load_yaml(question_dir / "question_core.yaml")
        self.assertIsInstance(question_core["background"], dict)
        self.assertEqual(question_core["background"]["value_status"], "extracted")
        self.assertTrue(question_core["background"]["value"])
        self.assertTrue(question_core["tasks"])
        self.assertGreater(len((question_dir / "derivation_archive.md").read_text(encoding="utf-8")), 100)

        model_path = question_dir / "model_core.yaml"
        model_text = model_path.read_text(encoding="utf-8")
        model = load_yaml(model_path)
        formula_count = len(model["model"]["formulas"])
        self.assertEqual(model_text.count("formula_latex: |-"), formula_count)
        profile = V.load_profile("sprt_acceptance_sampling")
        hit_rate = V._auxiliary_hit_rate(model, profile["auxiliary_signatures"])
        self.assertGreaterEqual(hit_rate, 0.90)

        index = load_yaml(merged_dir / "merge_index.yaml")
        self.assertEqual([item["question_id"] for item in index["questions"]], ["q1"])
        self.assertNotIn("preprocessing_report.md", index["merged_default_read"])
        self.assertEqual([item["question_id"] for item in _build_merge_index(["q2"])["questions"]], ["q2"])

        background = load_yaml(merged_dir / "shared_background.yaml")
        self.assertEqual(background["shared_background"]["value"], None)
        self.assertEqual(background["shared_background"]["value_status"], "not_present_in_source")
        self.assertEqual(
            [item["statement"] for item in background["question_local_background"]],
            [item["statement"] for item in question_core["background"]["value"]],
        )
        registry = load_yaml(merged_dir / "figure_table_registry.yaml")
        self.assertEqual((len(registry["figures"]), len(registry["tables"])), (3, 2))
        conflict = load_yaml(merged_dir / "conflict_report.yaml")
        self.assertEqual(conflict["status"], "not_applicable_single_question")
        self.assertEqual(conflict["conflicts"], [])

        for status_name in ("preprocessing_q1.yaml", "preprocessing_merge.yaml"):
            status = load_yaml(self.output_root / "stage_status" / status_name)
            all_paths = [
                status["project_relative_path"],
                *status["input_files"],
                *status["input_hashes"],
                *status["dependency_files"],
                *status["dependency_hashes"],
                *status["output_files"],
                *status["output_hashes"],
                *status["schema_versions"],
                *status["compression"]["numerator_files"],
                *status["compression"]["denominator_files"],
                *status["execution"]["log_paths"],
            ]
            for target in status["retry_targets"]:
                all_paths.append(target["path"])
                all_paths.extend(target["dependent_files_to_rebuild"])
            for cache_path, cache_entry in status["artifact_cache"].items():
                all_paths.append(cache_path)
                all_paths.extend(cache_entry["input_hashes"])
                all_paths.extend(cache_entry["dependency_hashes"])
            self.assertFalse(any(Path(path).is_absolute() for path in all_paths), all_paths)
            self.assertEqual(status["warnings"], ["formula_dense_content_required_for_correctness_with_audit_evidence"])
            self.assertEqual(status["content_counts"]["figures"], 3)
            self.assertEqual(status["content_counts"]["tables"], 2)


if __name__ == "__main__":
    unittest.main()
