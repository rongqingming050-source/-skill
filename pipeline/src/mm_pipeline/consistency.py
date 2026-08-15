from __future__ import annotations

from pathlib import Path
from typing import Any

from .common import PipelineError, create_issue, dump_yaml, load_yaml, relative_to, sha256_file, write_stage_status


def _record(errors: list[dict[str, Any]], stage: str, issue_type: str, message: str, files: list[str], return_to: str, rerun: list[str]) -> None:
    errors.append(
        {
            "root_stage": stage,
            "issue_type": issue_type,
            "message": message,
            "affected_files": files,
            "return_to": return_to,
            "rerun_required": rerun,
        }
    )


def run_consistency_check(task_root: Path, project: Path) -> None:
    task_root = task_root.resolve()
    project = project.resolve()
    problem = load_yaml(task_root / "normalized_package" / "problem_map.yaml")
    models = load_yaml(task_root / "normalized_package" / "model_spec.yaml")["models"]
    outputs = load_yaml(task_root / "normalized_package" / "output_requirements.yaml")["outputs"]
    required_figures = load_yaml(task_root / "normalized_package" / "figure_requirements.yaml")["figures"]
    code = load_yaml(task_root / "code_stage" / "code_manifest.yaml")
    review = load_yaml(task_root / "code_stage" / "result_review.yaml")
    verification = load_yaml(task_root / "code_stage" / "verification_summary.yaml")
    figures = load_yaml(task_root / "figure_stage" / "figure_manifest.yaml")
    paper = load_yaml(project / "project_manifest.yaml")
    errors: list[dict[str, Any]] = []

    question_ids = {item["question_id"] for item in problem["questions"]}
    model_questions = {qid for model in models for qid in model["question_ids"]}
    output_questions = {item["question_id"] for item in outputs}
    figure_questions = {item["question_id"] for item in figures["figures"]}
    paper_questions = set(paper["question_ids"])
    for label, values, stage, return_to in (
        ("标准化模型", model_questions, "normalization", "controller"),
        ("代码输出", output_questions, "code", "code_hand"),
        ("论文", paper_questions, "paper", "paper_hand"),
    ):
        if values != question_ids:
            _record(errors, stage, "question_mapping_mismatch", f"{label}题号映射与原题不一致", ["normalized_package/problem_map.yaml"], return_to, [stage, "final_consistency_check", "latex_check"])
    required_figure_questions = {item["question_id"] for item in required_figures}
    if figure_questions != required_figure_questions or not figure_questions.issubset(question_ids):
        _record(errors, "plotting", "question_mapping_mismatch", "正式图表题号与 figure_requirements 不一致", ["normalized_package/figure_requirements.yaml", "figure_stage/figure_manifest.yaml"], "plotting_agent", ["plotting", "paper", "final_consistency_check", "latex_check"])

    formula_ids = {formula["formula_id"] for model in models for formula in model["formulas"]}
    if not formula_ids.issubset(set(code.get("implemented_formula_ids", []))):
        _record(errors, "code", "formula_implementation_mismatch", "代码未覆盖全部标准化公式", ["code_stage/code_manifest.yaml"], "code_hand", ["execution", "result_review", "plotting", "paper", "final_consistency_check", "latex_check"])
    if set(paper.get("formula_ids", [])) != formula_ids:
        _record(errors, "paper", "formula_paper_mismatch", "论文公式清单与标准化模型不一致", [relative_to(project / "project_manifest.yaml", task_root)], "paper_hand", ["paper", "final_consistency_check", "latex_check"])
    if review.get("status") != "passed":
        _record(errors, "code", "review_not_passed", "结果审查未通过", ["code_stage/result_review.yaml"], "code_hand", ["execution", "result_review", "plotting", "paper", "final_consistency_check", "latex_check"])
    if verification.get("overall_status") == "failed":
        _record(errors, "code", "mathematical_verification_failed", "独立数学复核失败", ["code_stage/verification_summary.yaml"], "code_hand", ["execution", "result_review", "plotting", "paper", "final_consistency_check", "latex_check"])
    if paper.get("verification", {}).get("status") != verification.get("overall_status"):
        _record(errors, "paper", "verification_claim_mismatch", "论文记录的验证状态与独立复核不一致", ["code_stage/verification_summary.yaml", relative_to(project / "project_manifest.yaml", task_root)], "paper_hand", ["paper", "final_consistency_check", "latex_check"])
    copied_verification = project / str(
        paper.get("verification", {}).get("source", "results/verification_summary.yaml")
    )
    source_verification = task_root / "code_stage" / "verification_summary.yaml"
    if (
        not copied_verification.is_file()
        or sha256_file(copied_verification) != sha256_file(source_verification)
    ):
        _record(
            errors,
            "paper",
            "verification_evidence_mismatch",
            "论文工程中的独立验证摘要缺失或已变化",
            [
                "code_stage/verification_summary.yaml",
                relative_to(copied_verification, task_root),
            ],
            "paper_hand",
            ["paper", "final_consistency_check", "latex_check"],
        )

    code_results = {item["output_id"]: item for item in code["result_files"]}
    for result_id, item in code_results.items():
        current_path = task_root / "code_stage" / item["path"]
        if not current_path.is_file() or item.get("sha256") != sha256_file(current_path):
            _record(errors, "code", "stale_or_changed_result", f"代码结果 {result_id} 在审查后变化或缺失", [item["path"]], "code_hand", ["result_review", "plotting", "paper", "final_consistency_check", "latex_check"])

    for figure in figures["figures"]:
        for source in figure["data_sources"]:
            result = code_results.get(source["result_id"])
            data_path = task_root / "code_stage" / result["path"] if result else Path("missing")
            if not result or not data_path.is_file() or source.get("sha256") != sha256_file(data_path):
                _record(errors, "plotting", "figure_data_source_stale", f"图 {figure['figure_id']} 的数据源已变化", ["figure_stage/figure_manifest.yaml", str(data_path)], "plotting_agent", ["plotting", "paper", "final_consistency_check", "latex_check"])
        for file_info in figure["files"]:
            figure_path = task_root / file_info["path"]
            if not figure_path.is_file() or file_info.get("sha256") != sha256_file(figure_path):
                _record(errors, "plotting", "figure_file_changed", f"正式图 {figure['figure_id']} 缺失或被修改", [file_info["path"]], "plotting_agent", ["plotting", "paper", "final_consistency_check", "latex_check"])

    for record in paper["result_records"]:
        source = task_root / record["source_path"]
        copied = project / record["paper_path"]
        if not source.is_file() or not copied.is_file() or sha256_file(source) != sha256_file(copied):
            _record(errors, "paper", "paper_result_value_mismatch", f"论文结果副本与代码结果 {record['output_id']} 不一致", [record["source_path"], relative_to(copied, task_root)], "paper_hand", ["paper", "final_consistency_check", "latex_check"])
    for record in paper["figure_records"]:
        source_map = {Path(item["path"]).suffix.lower(): item for item in record["source_files"]}
        for copied_info in record["copied_files"]:
            copied = project / copied_info["path"]
            source_info = source_map.get(Path(copied_info["path"]).suffix.lower())
            source = task_root / source_info["path"] if source_info else Path("missing")
            if not source.is_file() or not copied.is_file() or sha256_file(source) != sha256_file(copied):
                _record(errors, "paper", "paper_figure_mismatch", f"论文中的图 {record['figure_id']} 不是最新正式图", [str(source), relative_to(copied, task_root)], "paper_hand", ["paper", "final_consistency_check", "latex_check"])

    report_path = task_root / "paper_stage" / "consistency_report.yaml"
    dump_yaml(
        report_path,
        {
            "status": "failed" if errors else "passed",
            "chain": ["original_problem", "normalized_model", "code", "results", "formal_figures", "paper"],
            "question_ids": sorted(question_ids),
            "errors": errors,
        },
    )
    if errors:
        first = errors[0]
        issue = create_issue(task_root, **first)
        write_stage_status(task_root, "consistency", "failed", inputs=[project / "project_manifest.yaml"], outputs=[report_path, issue], errors=[item["message"] for item in errors])
        raise PipelineError("consistency", [item["message"] for item in errors], return_to=first["return_to"])
    write_stage_status(task_root, "consistency", "passed", inputs=[project / "project_manifest.yaml"], outputs=[report_path])
