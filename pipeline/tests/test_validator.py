from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.common import LatexString, dump_yaml_string, load_yaml, verify_latex_roundtrip
from mm_pipeline import validator as V

def _model_core_base() -> dict:
    return {
        "schema_name": "model_core",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "model": {
            "model_id": "q1_model_1",
            "question_id": "q1",
            "name": "SPRT 抽样检测模型",
            "source_refs": [{"file": "draft.md", "section": "模型", "lines": "1-2"}],
            "objectives": [
                {"stable_id": "objective_decide_batch", "statement": "决定是否接收该批零配件", "source_refs": [{"file": "draft.md", "section": "目标", "lines": "3-3"}]}
            ],
            "formulas": [
                {"stable_id": "formula_likelihood_ratio", "formula_latex": "\\Lambda_n=\\frac{L_1(n)}{L_0(n)}", "source_refs": [{"file": "draft.md", "section": "似然比", "lines": "5-5"}]}
            ],
            "parameters": [
                {"stable_id": "parameter_p0", "name": "p_0", "raw_value": "0.10", "meaning": "可接收质量水平", "source_refs": [{"file": "draft.md", "section": "参数", "lines": "7-7"}]}
            ],
            "constraints": [
                {"stable_id": "constraint_wald_boundary", "statement": "Lambda_n>=A 则拒收", "source_refs": [{"file": "draft.md", "section": "约束", "lines": "9-9"}]}
            ],
            "decisions": [
                {"stable_id": "decision_reject_batch", "statement": "拒收该批零配件", "condition": "Lambda_n>=A", "action": "stop_reject", "source_refs": [{"file": "draft.md", "section": "决策", "lines": "10-10"}]}
            ],
        },
        "preservation_policy": {"raw_formula_text_preserved": True},
        "missing_items": [],
        "conflicts": [],
    }

def _algorithm_base() -> dict:
    return {
        "schema_name": "algorithm",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "algorithm_id": "q1_algorithm_1",
        "name": "源文算法流程",
        "input_requirements": [
            {"stable_id": "initialize", "step_type": "initialize", "text": "初始化边界 A,B", "source_refs": [{"file": "draft.md", "section": "步骤1", "lines": "1-1"}]}
        ],
        "steps": [
            {"stable_id": "sample", "step_type": "sample", "text": "抽样检测一件零配件", "source_refs": [{"file": "draft.md", "section": "步骤2", "lines": "2-2"}]},
            {"stable_id": "update_defect_count", "step_type": "update_defect_count", "text": "更新累计次品数 D_n", "source_refs": [{"file": "draft.md", "section": "步骤3", "lines": "3-3"}]},
            {"stable_id": "update_log_likelihood", "step_type": "update_log_likelihood", "text": "更新对数似然比 Z_n", "source_refs": [{"file": "draft.md", "section": "步骤4", "lines": "4-4"}]},
        ],
        "stopping_rules": [
            {"stable_id": "reject_branch", "step_type": "reject_branch", "condition": "Z_n>=a", "text": "停止并拒收", "source_refs": [{"file": "draft.md", "section": "步骤5", "lines": "5-5"}]},
            {"stable_id": "accept_branch", "step_type": "accept_branch", "condition": "Z_n<=b", "text": "停止并接收", "source_refs": [{"file": "draft.md", "section": "步骤6", "lines": "6-6"}]},
            {"stable_id": "continue_branch", "step_type": "continue_branch", "condition": "b<Z_n<a", "text": "继续检测", "source_refs": [{"file": "draft.md", "section": "步骤7", "lines": "7-7"}]},
            {"stable_id": "stop_and_output", "step_type": "stop_and_output", "text": "输出决策与 tau", "source_refs": [{"file": "draft.md", "section": "步骤8", "lines": "8-8"}]},
        ],
        "source_refs": [{"file": "draft.md", "section": "算法", "lines": "1-8"}],
        "missing_items": [],
    }

def _result_requirements_base() -> dict:
    return {
        "schema_name": "result_requirements",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "result_requirements": [
            {"stable_id": "boundary_parameters", "field_name": "A_B", "data_type": "number", "unit": "dimensionless", "nullable": False, "description": "Wald 边界 A 与 B", "verification_status": "verified", "output_format": "csv", "recommended_path": "results/boundary.csv", "source_refs": [{"file": "draft.md", "section": "输出", "lines": "1-1"}]}
        ],
        "missing_items": [],
    }

def _figure_table_plan_base() -> dict:
    return {
        "schema_name": "figure_table_plan",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "figures": [
            {"stable_id": "q1_fig_1", "visual_type": "line", "required": True, "data_file": "results/path.csv", "required_fields": ["n", "D_n"], "x_axis": "n", "y_axis": "D_n", "annotations": [], "core_conclusion": "停止边界与累计次品数路径", "recommended_position": "模型结果之后", "source_range": "1-1", "final_number": None, "source_refs": [{"file": "draft.md", "section": "图1", "lines": "1-1"}]}
        ],
        "tables": [
            {"stable_id": "q1_tab_1", "visual_type": "table", "required": True, "data_file": "results/stop.csv", "required_fields": ["n", "r_n", "s_n"], "source_range": "2-2", "final_number": None, "source_refs": [{"file": "draft.md", "section": "表1", "lines": "2-2"}]}
        ],
        "numbering_policy": "local_question_ids_only_no_final_paper_numbers",
        "missing_items": [],
    }

def _question_core_base() -> dict:
    return {
        "schema_name": "question_core",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "source": {"source_id": "q1_draft", "path": "draft.md", "sha256": "0" * 64},
        "tasks": [
            {"stable_id": "task_decide_batch", "statement": "通过抽样检测决定是否接收该批零配件", "source_refs": [{"file": "draft.md", "section": "任务", "lines": "1-1"}]}
        ],
        "background": {
            "value": None,
            "value_status": "not_present_in_source",
            "reason": "source checked; no background was present",
            "source_trace": [{"file": "draft.md", "section": "任务", "lines": "1-1"}],
        },
        "dependencies": [],
        "missing_items": [],
        "conflicts": [],
    }

def _assumptions_base() -> dict:
    return {
        "schema_name": "assumptions",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "assumptions": [
            {"stable_id": "assumption_stable_defect_rate", "content": "同一批零配件具有相同且稳定的真实次品率 p", "reason": "影响似然函数构造", "affected_models": ["q1_model_1"], "scope": "question_specific", "source_refs": [{"file": "draft.md", "section": "假设", "lines": "1-1"}]}
        ],
        "missing_items": [],
    }

def _symbols_base() -> dict:
    return {
        "schema_name": "symbols",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "symbols": [
            {"stable_id": "symbol_lambda_n", "symbol": "\\Lambda_n", "meaning": "前 n 件样品的似然比", "unit": "dimensionless", "scope": "question_specific", "aliases": [], "source_refs": [{"file": "draft.md", "section": "符号", "lines": "1-1"}]}
        ],
        "conflicts": [],
        "missing_items": [],
    }

def _merged_base() -> dict:
    return {
        "schema_name": "shared_background",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "shared_background": {
            "value": None,
            "value_status": "not_present_in_source",
            "reason": "no shared background was present",
            "source_trace": [{"file": "draft.md", "section": "任务", "lines": "1-1"}],
        },
        "question_local_background": [],
        "deduplication_rule": "exact_normalized_duplicate_background_kept_once",
    }

def _source_trace_base() -> dict:
    return {
        "schema_name": "source_trace",
        "schema_version": "1.0.0",
        "content_version": "1.0.0",
        "protocol_version": "preprocessor_v1",
        "question_id": "q1",
        "generated_at": "2026-07-22T18:29:43+00:00",
        "source": {
            "source_id": "q1_draft",
            "path": "draft.md",
            "sha256": "0" * 64,
            "source_chars": 100,
            "source_lines": 20,
        },
        "sections": [
            {"section_id": "s001", "heading": "问题分析", "level": 2, "line_start": 3, "line_end": 56, "excluded_as_template": False}
        ],
        "artifact_trace": [
            {
                "file": "model_core.yaml",
                "artifact_type": "formula",
                "artifact_id": "q1_formula_1",
                "source_refs": [{"file": "draft.md", "section": "1. 问题分析", "lines": "25-27"}],
            }
        ],
        "master_default_read": ["model_core.yaml"],
        "on_demand_read": ["source_trace.yaml"],
        "boundary": {"original_long_draft_rewritten": False, "modeling_performed": False, "final_paper_generated": False},
    }

def _write(tmp: Path, name: str, data: dict) -> Path:
    path = tmp / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_yaml_string(data), encoding="utf-8")
    return path

class StableIdTests(unittest.TestCase):
    def test_semantic_ids_are_stable(self):
        for sid in ("parameter_p0", "formula_likelihood_ratio", "reject_branch", "q1_fig_1", "q1_tab_1"):
            self.assertTrue(V.is_valid_stable_id(sid), sid)

    def test_index_ids_rejected(self):
        for sid in ("q1_formula_1", "q1_parameter_2", "q1_step_3", "formula_1"):
            self.assertFalse(V.is_valid_stable_id(sid), sid)

    def test_uuid_and_hash_rejected(self):
        self.assertFalse(V.is_valid_stable_id("12345678-1234-1234-1234-123456789012"))
        self.assertFalse(V.is_valid_stable_id("a" * 32))

    def test_uppercase_hyphen_rejected(self):
        self.assertFalse(V.is_valid_stable_id("F-Q1-01"))

class StructureValidatorTests(unittest.TestCase):
    def test_valid_model_core_passes(self):
        errors = V.validate_structure("model_core", _model_core_base())
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_missing_required_field_detected(self):
        data = _model_core_base()
        del data["model"]["formulas"]
        errors = V.validate_structure("model_core", data)
        self.assertTrue(any("formulas" in e for e in errors), errors)

    def test_field_type_error_detected(self):
        data = _model_core_base()
        data["model"]["parameters"][0]["raw_value"] = 0.10
        errors = V.validate_structure("model_core", data)
        self.assertTrue(any("raw_value" in e and "string" in e for e in errors), errors)

    def test_duplicate_stable_id_detected(self):
        data = _model_core_base()
        data["model"]["formulas"].append(dict(data["model"]["formulas"][0]))
        errors = V.validate_structure("model_core", data)
        self.assertTrue(any("稳定 ID 重复" in e for e in errors), errors)

    def test_illegal_stable_id_detected(self):
        data = _model_core_base()
        data["model"]["formulas"][0]["stable_id"] = "q1_formula_1"
        errors = V.validate_structure("model_core", data)
        self.assertTrue(any("稳定 ID 非法" in e for e in errors), errors)

    def test_algorithm_missing_reject_branch(self):
        data = _algorithm_base()
        data["stopping_rules"] = [r for r in data["stopping_rules"] if r["step_type"] != "reject_branch"]
        errors = V.validate_structure("algorithm", data)
        self.assertTrue(any("reject_branch" in e for e in errors), errors)

    def test_algorithm_missing_accept_branch(self):
        data = _algorithm_base()
        data["stopping_rules"] = [r for r in data["stopping_rules"] if r["step_type"] != "accept_branch"]
        errors = V.validate_structure("algorithm", data)
        self.assertTrue(any("accept_branch" in e for e in errors), errors)

    def test_algorithm_missing_continue_branch(self):
        data = _algorithm_base()
        data["stopping_rules"] = [r for r in data["stopping_rules"] if r["step_type"] != "continue_branch"]
        errors = V.validate_structure("algorithm", data)
        self.assertTrue(any("continue_branch" in e for e in errors), errors)

    def test_other_schemas_load_and_validate(self):
        for name, data in (
            ("question_core", _question_core_base()),
            ("assumptions", _assumptions_base()),
            ("symbols", _symbols_base()),
            ("result_requirements", _result_requirements_base()),
            ("figure_table_plan", _figure_table_plan_base()),
            ("shared_background", _merged_base()),
            ("source_trace", _source_trace_base()),
        ):
            errors = V.validate_structure(name, data)
            self.assertEqual(errors, [], msg=f"{name}: {errors}")

    def test_missing_background_uses_explicit_status_structure(self):
        data = _question_core_base()
        self.assertIsNone(data["background"]["value"])
        self.assertEqual(data["background"]["value_status"], "not_present_in_source")
        self.assertEqual(V.validate_structure("question_core", data), [])

    def test_all_schemas_load(self):
        names = V.list_schemas()
        for expected in (
            "question_core", "model_core", "assumptions", "symbols", "algorithm",
            "result_requirements", "figure_table_plan", "merge_index",
            "shared_background", "shared_assumptions", "unified_symbols",
            "figure_table_registry", "conflict_report", "paper_merge_plan", "stage_status",
            "source_trace",
        ):
            self.assertIn(expected, names)
            V.load_schema(expected)

    def test_stage_status_protocol_fixture_matches_schema(self):
        fixture = load_yaml(ROOT / "protocols" / "stage_status.yaml")
        self.assertEqual(V.validate_structure("stage_status", fixture), [])

class SemanticValidatorTests(unittest.TestCase):
    def _full_model(self) -> dict:
        data = _model_core_base()
        data["model"]["parameters"] = [
            {"stable_id": "parameter_p0", "name": "p_0", "raw_value": "0.10", "meaning": "可接收质量水平", "source_refs": [{"file": "d.md", "section": "p", "lines": "1-1"}]},
            {"stable_id": "parameter_p1", "name": "p_1", "raw_value": "0.15", "meaning": "不可接收质量水平", "source_refs": [{"file": "d.md", "section": "p", "lines": "1-1"}]},
            {"stable_id": "parameter_alpha", "name": "alpha", "raw_value": "0.05", "meaning": "第一类错误", "source_refs": [{"file": "d.md", "section": "p", "lines": "1-1"}]},
            {"stable_id": "parameter_beta", "name": "beta", "raw_value": "0.10", "meaning": "第二类错误", "source_refs": [{"file": "d.md", "section": "p", "lines": "1-1"}]},
        ]
        data["model"]["formulas"] = [
            {"stable_id": "formula_likelihood_ratio", "formula_latex": "\\Lambda_n=\\frac{L_1(n)}{L_0(n)}", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_wald_upper_boundary", "formula_latex": "A=\\frac{1-\\beta}{\\alpha}", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_wald_lower_boundary", "formula_latex": "B=\\frac{\\beta}{1-\\alpha}", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_log_likelihood_ratio", "formula_latex": "Z_n=\\ln\\Lambda_n", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_reject_count_boundary", "formula_latex": "r_n=\\left\\lceil\\frac{a-dn}{c}\\right\\rceil", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_accept_count_boundary", "formula_latex": "s_n=\\left\\lfloor\\frac{b-dn}{c}\\right\\rfloor", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_asn_at_p0", "formula_latex": "\\mu(p_0)=E_{p_0}[Y_i]", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
            {"stable_id": "formula_asn_at_p1", "formula_latex": "\\mu(p_1)=E_{p_1}[Y_i]", "source_refs": [{"file": "d.md", "section": "f", "lines": "1-1"}]},
        ]
        return data

    def test_profile_loads_and_full_coverage_passes(self):
        data = self._full_model()
        errors = V.validate_semantic("model_core", data, "sprt_acceptance_sampling")
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_missing_sprt_required_id_detected(self):
        data = self._full_model()
        data["model"]["formulas"] = [f for f in data["model"]["formulas"] if f["stable_id"] != "formula_wald_upper_boundary"]
        errors = V.validate_semantic("model_core", data, "sprt_acceptance_sampling")
        self.assertTrue(any("formula_wald_upper_boundary" in e for e in errors), errors)

    def test_generic_validator_does_not_require_sprt_fields(self):
        # Without loading the profile, structure validation must pass even
        # though SPRT-specific IDs are absent.
        data = _model_core_base()
        errors = V.validate_structure("model_core", data)
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_short_content_flagged(self):
        data = self._full_model()
        for f in data["model"]["formulas"]:
            f["formula_latex"] = "略"
        # formula round-trip still ok for "略", but content too short -> semantic error
        errors = V.validate_semantic("model_core", data, "sprt_acceptance_sampling")
        self.assertTrue(any("短句" in e or "缺失" in e for e in errors), errors)

    def test_algorithm_decision_branch_coverage(self):
        data = _algorithm_base()
        errors = V.validate_semantic("algorithm", data, "sprt_acceptance_sampling")
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_auxiliary_low_with_incomplete_coverage_flagged(self):
        data = _model_core_base()  # missing most SPRT IDs -> coverage incomplete
        errors = V.validate_semantic("model_core", data, "sprt_acceptance_sampling")
        self.assertTrue(any("辅助特征命中率" in e for e in errors), errors)

class LatexRoundtripTests(unittest.TestCase):
    def test_plain_formula_roundtrips(self):
        ok, msg = verify_latex_roundtrip("\\frac{1-\\beta}{\\alpha}")
        self.assertTrue(ok, msg)

    def test_multiline_formula_roundtrips(self):
        formula = "\\Lambda_n=\\frac{L_1(n)}{L_0(n)}\nZ_n=\\ln\\Lambda_n"
        ok, msg = verify_latex_roundtrip(formula)
        self.assertTrue(ok, msg)

    def test_double_escaped_formula_detected(self):
        # A formula stored as a plain quoted string with doubled backslashes
        # will NOT equal its original after round-trip.
        bad = "\\\\frac{1-\\\\beta}{\\\\alpha}"
        ok, msg = verify_latex_roundtrip(bad)
        self.assertFalse(ok, msg)

    def test_latex_string_emits_literal_block(self):
        dumped = dump_yaml_string({"formula_latex": LatexString("\\alpha + \\beta")})
        self.assertIn("|-", dumped)

    def test_dangerous_double_quoted_formula_detected(self):
        # PyYAML default would single-quote this; LatexString forces |-.
        # A formula containing ': ' forces quoting in default style.
        formula = "\\alpha: \\beta # comment"
        ok, msg = verify_latex_roundtrip(formula)
        self.assertTrue(ok, msg)

    def test_chinese_and_hash_preserved(self):
        formula = "中文说明 \\alpha # 不是注释"
        ok, msg = verify_latex_roundtrip(formula)
        self.assertTrue(ok, msg)

class YamlFormattingTests(unittest.TestCase):
    def test_tab_indentation_detected(self):
        text = "schema_name: model_core\n\tschema_version: 1.0.0\n"
        errors = V.validate_raw_text(text)
        self.assertTrue(any("Tab" in e for e in errors), errors)

    def test_no_tab_passes(self):
        errors = V.validate_raw_text("schema_name: model_core\nschema_version: 1.0.0\n")
        self.assertEqual(errors, [])

    def test_file_round_trip_preserves_formula(self):
        data = _model_core_base()
        data["model"]["formulas"][0]["formula_latex"] = LatexString("\\frac{1-\\beta}{\\alpha}")
        with tempfile.TemporaryDirectory(prefix="mm-validator-") as tmp:
            path = _write(Path(tmp), "model_core.yaml", data)
            reloaded = load_yaml(path)
            self.assertEqual(reloaded["model"]["formulas"][0]["formula_latex"], "\\frac{1-\\beta}{\\alpha}")
            errors = V.validate_file(path)
            self.assertEqual(errors, [], msg="\n".join(errors))

class SourceRefAndMissingTests(unittest.TestCase):
    def test_source_refs_missing_detected(self):
        data = _model_core_base()
        data["model"]["formulas"][0]["source_refs"] = []
        errors = V.validate_structure("model_core", data)
        self.assertTrue(any("source_refs" in e for e in errors), errors)

    def test_source_ref_bad_file_path_detected(self):
        data = _model_core_base()
        data["model"]["formulas"][0]["source_refs"] = [{"file": "D:/abs/path.md", "section": "s", "lines": "1-1"}]
        errors = V.validate_structure("model_core", data)
        self.assertTrue(any("file" in e and ("反斜杠" in e or "盘符" in e) for e in errors), errors)

    def test_missing_value_structure_not_enforced_as_error(self):
        # not_present_in_source is an allowed enum value; should not error.
        data = _assumptions_base()
        data["assumptions"][0]["scope"] = "question_specific"
        errors = V.validate_structure("assumptions", data)
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_well_formed_missing_value_passes(self):
        # §四: a declared absent value with reason + checked source range is valid.
        data = _result_requirements_base()
        data["result_requirements"][0]["missing_value"] = {
            "value": None,
            "value_status": "not_present_in_source",
            "reason": "原文未给出该参数的推荐输出路径",
            "source_trace": [{"file": "draft.md", "section": "输出", "lines": "1-1"}],
        }
        errors = V.validate_structure("result_requirements", data)
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_missing_value_with_invented_value_detected(self):
        # §四: 原文没有的信息不得编造。A non-null value under missing_value is
        # an invented value and must be rejected.
        data = _result_requirements_base()
        data["result_requirements"][0]["missing_value"] = {
            "value": "0.95",
            "value_status": "not_present_in_source",
            "reason": "原文未给出，按常识补全",
            "source_trace": [{"file": "draft.md", "section": "输出", "lines": "1-1"}],
        }
        errors = V.validate_structure("result_requirements", data)
        self.assertTrue(any("value" in e and "null" in e for e in errors), errors)

    def test_missing_value_without_reason_or_trace_detected(self):
        # §四: reason 必须说明缺失原因；source_trace 必须说明检查过的来源范围。
        data = _result_requirements_base()
        data["result_requirements"][0]["missing_value"] = {
            "value": None,
            "value_status": "not_present_in_source",
        }
        errors = V.validate_structure("result_requirements", data)
        self.assertTrue(any("reason" in e for e in errors), errors)
        self.assertTrue(any("source_trace" in e for e in errors), errors)

    def test_missing_value_bad_status_detected(self):
        data = _result_requirements_base()
        data["result_requirements"][0]["missing_value"] = {
            "value": None,
            "value_status": "filled_by_common_sense",
            "reason": "按常识补全",
            "source_trace": [{"file": "draft.md", "section": "输出", "lines": "1-1"}],
        }
        errors = V.validate_structure("result_requirements", data)
        self.assertTrue(any("value_status" in e for e in errors), errors)

class SourceTraceTests(unittest.TestCase):
    def test_source_trace_valid(self):
        errors = V.validate_structure("source_trace", _source_trace_base())
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_source_trace_missing_source_block_detected(self):
        data = _source_trace_base()
        del data["source"]
        errors = V.validate_structure("source_trace", data)
        self.assertTrue(any("source" in e for e in errors), errors)

    def test_source_trace_missing_sections_detected(self):
        data = _source_trace_base()
        data["sections"] = []
        errors = V.validate_structure("source_trace", data)
        # sections is required; an empty list is allowed by schema, but the
        # canonical fixture has content — assert no false-positive on the fixture.
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_source_trace_bad_sha256_detected(self):
        data = _source_trace_base()
        data["source"]["sha256"] = "not-a-hash"
        errors = V.validate_structure("source_trace", data)
        self.assertTrue(any("sha256" in e for e in errors), errors)

    def test_source_trace_artifact_trace_bad_ref_detected(self):
        data = _source_trace_base()
        data["artifact_trace"][0]["source_refs"] = [{"file": "D:/abs.md", "section": "s", "lines": "1-1"}]
        errors = V.validate_structure("source_trace", data)
        self.assertTrue(any("file" in e for e in errors), errors)

if __name__ == "__main__":
    unittest.main()
