from __future__ import annotations

from pathlib import Path
from typing import Any

from .common import PipelineError, atomic_write_text, load_yaml, resolve_from, write_stage_status
from .reference_policy import validate_reference_config
from .section_plan import analyze_section_plan
from .verification import PROFILE_REQUIREMENTS


def _balanced_latex(value: str) -> bool:
    stack: list[str] = []
    pairs = {"}": "{", "]": "[", ")": "("}
    escaped = False
    for char in value:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char in "{[(":
            stack.append(char)
        elif char in "}])":
            if not stack or stack.pop() != pairs[char]:
                return False
    return not stack and "$$" not in value and "\\[" not in value and "\\(" not in value


def _source_ref_errors(items: list[dict[str, Any]], known: set[str]) -> list[str]:
    errors: list[str] = []
    for item in items:
        refs = item.get("source_refs")
        artifact = f"{item.get('artifact_type')}:{item.get('artifact_id')}"
        if not isinstance(refs, list) or not refs:
            errors.append(f"{artifact} 没有来源记录")
            continue
        unknown = sorted(set(refs) - known)
        if unknown:
            errors.append(f"{artifact} 引用了未知来源: {', '.join(unknown)}")
    return errors


def _update_report(report: Path, errors: list[str]) -> None:
    old = report.read_text(encoding="utf-8") if report.exists() else "# 标准化报告\n"
    marker = "\n## 输入检查门\n"
    if marker in old:
        old = old.split(marker, 1)[0].rstrip() + "\n"
    lines = ["", "## 输入检查门", "", f"- 状态：`{'failed' if errors else 'passed'}`", "", "### 待用户补充项", ""]
    lines += [f"- {item}" for item in errors] or ["- 无。"]
    atomic_write_text(report, old.rstrip() + "\n" + "\n".join(lines) + "\n")


def run_input_gate(task_root: Path) -> None:
    task_root = task_root.resolve()
    package = task_root / "normalized_package"
    required = [
        "problem_map.yaml",
        "model_spec.yaml",
        "assumptions.yaml",
        "symbol_table.yaml",
        "algorithm_spec.yaml",
        "output_requirements.yaml",
        "verification_spec.yaml",
        "figure_requirements.yaml",
        "paper_requirements.yaml",
        "source_trace.yaml",
        "project_manifest.yaml",
    ]
    missing = [name for name in required if not (package / name).is_file()]
    if missing:
        errors = [f"标准化文件缺失: {name}" for name in missing]
        _update_report(package / "normalization_report.md", errors)
        write_stage_status(task_root, "input_gate", "failed", inputs=[package], errors=errors)
        raise PipelineError("input_gate", errors, return_to="controller")

    problem = load_yaml(package / "problem_map.yaml")
    models = load_yaml(package / "model_spec.yaml")["models"]
    symbols = load_yaml(package / "symbol_table.yaml")["symbols"]
    algorithms = load_yaml(package / "algorithm_spec.yaml")["algorithms"]
    output_spec = load_yaml(package / "output_requirements.yaml")
    outputs = output_spec["outputs"]
    verification = load_yaml(package / "verification_spec.yaml")
    figure_requirements = load_yaml(package / "figure_requirements.yaml")
    paper_requirements = load_yaml(package / "paper_requirements.yaml")
    trace = load_yaml(package / "source_trace.yaml")
    manifest = load_yaml(package / "project_manifest.yaml")
    input_path = Path(manifest["source_bundle"])
    input_base = input_path.parent
    errors: list[str] = []
    errors += validate_reference_config(paper_requirements)

    source_ids = {item["source_id"] for item in problem["sources"]}
    for source in problem["sources"]:
        source_path = resolve_from(input_base, source["path"])
        if not source_path.exists():
            errors.append(f"数据或来源文件不存在: {source['source_id']} -> {source['path']}")
    errors += _source_ref_errors(trace["trace_entries"], source_ids)

    question_ids = {item["question_id"] for item in problem["questions"]}
    output_ids = {item["output_id"] for item in outputs}
    figure_ids = {item["figure_id"] for item in figure_requirements.get("figures", [])}
    covered_by_model: set[str] = set()
    for model in models:
        model_qids = set(model.get("question_ids", []))
        covered_by_model |= model_qids
        unknown_questions = model_qids - question_ids
        if unknown_questions:
            errors.append(f"模型 {model['model_id']} 对应未知题号: {', '.join(sorted(unknown_questions))}")
        if not model.get("objectives"):
            errors.append(f"模型 {model['model_id']} 缺少目标")
        if not model.get("formulas"):
            errors.append(f"模型 {model['model_id']} 缺少公式")
        if not model.get("constraints"):
            errors.append(f"模型 {model['model_id']} 缺少约束")
        for kind in ("formulas", "objectives", "constraints", "parameters"):
            for item in model.get(kind, []):
                if not item.get("source_refs"):
                    errors.append(f"{kind}:{next((v for k, v in item.items() if k.endswith('_id')), '?')} 缺少来源")
        for formula in model.get("formulas", []):
            if not _balanced_latex(str(formula.get("latex", ""))):
                errors.append(f"公式 {formula.get('formula_id')} 的 LaTeX 定界符或括号不可解析")
        for objective in model.get("objectives", []):
            if objective.get("latex") and not _balanced_latex(str(objective["latex"])):
                errors.append(f"目标 {objective.get('objective_id')} 的 LaTeX 不可解析")
        for constraint in model.get("constraints", []):
            if not _balanced_latex(str(constraint.get("latex", ""))):
                errors.append(f"约束 {constraint.get('constraint_id')} 的 LaTeX 不可解析")
    if covered_by_model != question_ids:
        missing_questions = sorted(question_ids - covered_by_model)
        if missing_questions:
            errors.append(f"以下问题没有标准化模型对应: {', '.join(missing_questions)}")

    for symbol in symbols:
        if symbol.get("unit") is None or str(symbol.get("unit", "")).strip() == "":
            errors.append(f"变量 {symbol['symbol_id']} 缺少单位；无量纲请明确写 1")
        if not symbol.get("source_refs"):
            errors.append(f"变量 {symbol['symbol_id']} 缺少来源")

    model_ids = {item["model_id"] for item in models}
    artifact_owners: dict[str, str] = {}
    for model in models:
        for key, id_key in (
            ("formulas", "formula_id"),
            ("constraints", "constraint_id"),
            ("objectives", "objective_id"),
        ):
            for item in model.get(key, []):
                artifact_id = str(item[id_key])
                if artifact_id in artifact_owners:
                    errors.append(f"公式/目标/约束 ID 重复: {artifact_id}")
                else:
                    artifact_owners[artifact_id] = str(model["model_id"])
    artifact_ids = set(artifact_owners)
    for model in models:
        if model.get("model_selection_locked") is not True:
            errors.append(f"模型 {model['model_id']} 未锁定，论文流水线禁止参与模型选择")
        unknown_profiles = sorted(set(model.get("evidence_profiles", [])) - set(PROFILE_REQUIREMENTS))
        if unknown_profiles:
            errors.append(
                f"模型 {model['model_id']} 使用未知 evidence_profiles: {', '.join(unknown_profiles)}"
            )
    for algorithm in algorithms:
        if algorithm.get("model_id") not in model_ids:
            errors.append(f"算法 {algorithm['algorithm_id']} 对应未知模型 {algorithm.get('model_id')}")
        steps = algorithm.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"算法 {algorithm['algorithm_id']} 缺少可执行步骤")
        else:
            for index, step in enumerate(steps):
                if not isinstance(step, dict) or not step.get("text") or not step.get("source_refs"):
                    errors.append(f"算法 {algorithm['algorithm_id']} 的步骤 {index + 1} 缺少说明或来源")
        executable = algorithm.get("executable")
        if not isinstance(executable, dict):
            errors.append(f"算法 {algorithm['algorithm_id']} 缺少 executable 配置")
            continue
        for field in ("source_dir", "entrypoint", "implemented_formula_ids"):
            if not executable.get(field):
                errors.append(f"算法 {algorithm['algorithm_id']} 的 executable 缺少 {field}")
        source_dir = executable.get("source_dir")
        entrypoint = executable.get("entrypoint")
        if source_dir:
            code_dir = resolve_from(input_base, str(source_dir))
            if not code_dir.is_dir():
                errors.append(f"算法源码目录不存在: {source_dir}")
            elif entrypoint and not (code_dir / str(entrypoint)).is_file():
                errors.append(f"算法入口不存在: {source_dir}/{entrypoint}")

    for question in problem["questions"]:
        expected = set(question.get("required_output_ids", []))
        if not expected:
            errors.append(f"问题 {question['question_id']} 没有明确输出")
        unknown_outputs = expected - output_ids
        if unknown_outputs:
            errors.append(f"问题 {question['question_id']} 引用未知输出: {', '.join(sorted(unknown_outputs))}")
        mapped = {item["output_id"] for item in outputs if item.get("question_id") == question["question_id"]}
        if not expected.issubset(mapped):
            errors.append(f"问题 {question['question_id']} 的输出映射与 output_requirements 不一致")
    for output in outputs:
        if output.get("format") not in {"csv", "json"}:
            errors.append(f"输出 {output['output_id']} 格式必须为 csv 或 json")
        if not output.get("fields"):
            errors.append(f"输出 {output['output_id']} 缺少字段定义")

    verification_ids: set[str] = set()
    for check in verification.get("checks", []):
        check_id = str(check.get("check_id"))
        if check_id in verification_ids:
            errors.append(f"验证项重复: {check_id}")
        verification_ids.add(check_id)
        if check.get("model_id") and check.get("model_id") not in model_ids:
            errors.append(f"验证项 {check_id} 对应未知模型 {check.get('model_id')}")
        if check.get("output_id") and check.get("output_id") not in output_ids:
            errors.append(f"验证项 {check_id} 对应未知输出 {check.get('output_id')}")
        unknown_artifacts = sorted(set(check.get("covers", [])) - artifact_ids)
        if unknown_artifacts:
            errors.append(f"验证项 {check_id} 覆盖未知公式/约束/目标: {', '.join(unknown_artifacts)}")
        covered = set(check.get("covers", [])) & artifact_ids
        if covered and not check.get("model_id"):
            errors.append(f"验证项 {check_id} 覆盖模型对象时必须提供 model_id")
        elif check.get("model_id"):
            wrong_owner = sorted(
                artifact_id
                for artifact_id in covered
                if artifact_owners[artifact_id] != str(check.get("model_id"))
            )
            if wrong_owner:
                errors.append(
                    f"验证项 {check_id} 覆盖了其他模型的对象: {', '.join(wrong_owner)}"
                )

    for section in paper_requirements.get("section_plan", []):
        section_id = section.get("section_id")
        unknown_questions = sorted(set(section.get("question_ids", [])) - question_ids)
        unknown_models = sorted(set(section.get("model_ids", [])) - model_ids)
        if unknown_questions:
            errors.append(f"论文章节 {section_id} 引用未知题号: {', '.join(unknown_questions)}")
        if unknown_models:
            errors.append(f"论文章节 {section_id} 引用未知模型: {', '.join(unknown_models)}")
    enabled_sections = [
        section
        for section in paper_requirements.get("section_plan", [])
        if section.get("enabled", True)
    ]
    plan_analysis = analyze_section_plan(enabled_sections, problem["questions"], models, algorithms)
    errors += plan_analysis["errors"]
    for claim in paper_requirements.get("claims", []):
        if claim.get("question_id") not in question_ids:
            errors.append(f"论文结论 {claim.get('claim_id')} 引用未知题号 {claim.get('question_id')}")
        unknown_evidence = sorted(set(claim.get("evidence_check_ids", [])) - verification_ids)
        if unknown_evidence:
            errors.append(
                f"论文结论 {claim.get('claim_id')} 引用未知验证项: {', '.join(unknown_evidence)}"
            )
        unknown_results = sorted(set(claim.get("result_ids", [])) - output_ids)
        unknown_figures = sorted(
            set(claim.get("figure_ids", [])) - figure_ids
        )
        if unknown_results:
            errors.append(
                f"论文结论 {claim.get('claim_id')} 引用未知结果: {', '.join(unknown_results)}"
            )
        if unknown_figures:
            errors.append(
                f"论文结论 {claim.get('claim_id')} 引用未知图表: {', '.join(unknown_figures)}"
            )
        if not any(
            claim.get(field) for field in ("evidence_check_ids", "result_ids", "figure_ids")
        ):
            errors.append(f"论文结论 {claim.get('claim_id')} 没有证据引用")

    if problem.get("conflicts"):
        errors += [f"未解决冲突: {item}" for item in problem["conflicts"]]
    if problem.get("unsupported_inferences"):
        errors += [f"无来源推断: {item}" for item in problem["unsupported_inferences"]]

    report = package / "normalization_report.md"
    _update_report(report, errors)
    input_files = [package / name for name in required]
    if errors:
        write_stage_status(task_root, "input_gate", "failed", inputs=input_files, outputs=[report], errors=errors)
        raise PipelineError("input_gate", errors, return_to="user")
    write_stage_status(task_root, "input_gate", "passed", inputs=input_files, outputs=[report])
