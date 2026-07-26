from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from .common import PipelineError, atomic_write_text, create_issue, dump_yaml, load_yaml, relative_to, sha256_file, write_stage_status


def _find_nonfinite(value: Any, location: str = "root") -> list[str]:
    errors: list[str] = []
    if isinstance(value, float) and not math.isfinite(value):
        errors.append(f"{location} 含 NaN 或无穷值")
    elif isinstance(value, dict):
        for key, child in value.items():
            errors += _find_nonfinite(child, f"{location}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors += _find_nonfinite(child, f"{location}[{index}]")
    return errors


def _inspect_file(path: Path, format_name: str) -> list[str]:
    errors: list[str] = []
    if format_name == "json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"JSON 无法解析 {path}: {exc}"]
        return _find_nonfinite(data, path.name)
    if format_name == "csv":
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        except (OSError, csv.Error) as exc:
            return [f"CSV 无法解析 {path}: {exc}"]
        if not rows:
            return [f"CSV 没有数据行: {path}"]
        for row_index, row in enumerate(rows, start=2):
            for field, raw in row.items():
                if raw is None or raw.strip() == "":
                    errors.append(f"{path.name}:{row_index}:{field} 为空")
                    continue
                try:
                    numeric = float(raw)
                except ValueError:
                    continue
                if not math.isfinite(numeric):
                    errors.append(f"{path.name}:{row_index}:{field} 含 NaN 或无穷值")
        return errors
    return [f"不支持的审查格式: {format_name}"]


def run_result_review(task_root: Path) -> None:
    task_root = task_root.resolve()
    stage = task_root / "code_stage"
    manifest_path = stage / "code_manifest.yaml"
    manifest = load_yaml(manifest_path)
    execution_state = load_yaml(task_root / ".runtime" / "execution_state.yaml")
    errors: list[str] = []
    if execution_state.get("status") != "passed":
        errors.append("程序没有成功运行")

    for item in [*manifest["result_files"], *manifest.get("diagnostics", [])]:
        path = stage / item["path"]
        if not path.is_file():
            errors.append(f"输出文件缺失: {item['path']}")
            continue
        current_hash = sha256_file(path)
        if item.get("sha256") and item["sha256"] != current_hash:
            errors.append(f"输出文件在执行后被修改: {item['path']}")
        errors += _inspect_file(path, item["format"])

    model_spec = load_yaml(task_root / "normalized_package" / "model_spec.yaml")
    expected_formulas = {
        formula["formula_id"]
        for model in model_spec["models"]
        for formula in model.get("formulas", [])
    }
    implemented = set(manifest.get("implemented_formula_ids", []))
    if not expected_formulas.issubset(implemented):
        errors.append("代码清单未覆盖公式: " + ", ".join(sorted(expected_formulas - implemented)))

    validation_items = [item for item in manifest.get("diagnostics", []) if item.get("diagnostic_type") == "validation"]
    if not validation_items:
        errors.append("缺少 diagnostic_type=validation 的结构化验证文件")
        validation: dict[str, Any] = {}
    else:
        validation_path = stage / validation_items[0]["path"]
        try:
            validation = json.loads(validation_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            validation = {}
        checks = validation.get("constraint_checks", [])
        if not checks or any(item.get("status") != "passed" for item in checks):
            errors.append("约束检查缺失或未全部通过")
        convergence = validation.get("convergence", {})
        if convergence.get("required") and convergence.get("status") != "converged":
            errors.append("优化算法未收敛")
        question_ids = {item["question_id"] for item in load_yaml(task_root / "normalized_package" / "problem_map.yaml")["questions"]}
        answer_ids = {item.get("question_id") for item in validation.get("question_answers", [])}
        if question_ids - answer_ids:
            errors.append("结果不能回答问题: " + ", ".join(sorted(question_ids - answer_ids)))

    review_path = stage / "result_review.yaml"
    review_payload = {
        "status": "failed" if errors else "passed",
        "execution_succeeded": execution_state.get("status") == "passed",
        "output_files_complete": not any("缺失" in item for item in errors),
        "finite_values": not any("NaN" in item or "无穷" in item for item in errors),
        "constraints_satisfied": not any("约束" in item for item in errors),
        "convergence_accepted": not any("收敛" in item for item in errors),
        "answers_all_questions": not any("不能回答" in item for item in errors),
        "implementation_matches_model": not any("覆盖公式" in item for item in errors),
        "errors": errors,
    }
    dump_yaml(review_path, review_payload)
    report_path = stage / "code_report.md"
    atomic_write_text(
        report_path,
        "# 代码阶段报告\n\n"
        f"- 状态：`{'review_failed' if errors else 'review_passed'}`\n"
        "- 模型、目标、约束和核心假设：未修改\n"
        "- 正式论文图：未生成\n\n"
        "## 审查问题\n\n" + ("\n".join(f"- {item}" for item in errors) if errors else "- 无。") + "\n",
    )
    if errors:
        issue = create_issue(
            task_root,
            root_stage="result_review",
            issue_type="implementation_or_result_error",
            affected_files=["code_stage/code_manifest.yaml", "code_stage/result_review.yaml"],
            return_to="code_hand",
            rerun_required=["execution", "result_review", "plotting", "paper", "final_consistency_check", "latex_check"],
            message="；".join(errors),
        )
        write_stage_status(task_root, "result_review", "failed", inputs=[manifest_path], outputs=[review_path, issue], errors=errors)
        raise PipelineError("result_review", errors, return_to="code_hand")
    write_stage_status(task_root, "result_review", "passed", inputs=[manifest_path], outputs=[review_path])

