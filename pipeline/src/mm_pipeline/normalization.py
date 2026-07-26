from __future__ import annotations

import re
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

from .common import (
    PipelineError,
    atomic_write_text,
    dump_yaml,
    load_yaml,
    require_fields,
    sha256_file,
    validate_list_items,
    write_stage_status,
)


CORE_FILES = ["problem_map.yaml", "model_spec.yaml", "assumptions.yaml", "symbol_table.yaml"]
DERIVED_FILES = [
    "algorithm_spec.yaml",
    "output_requirements.yaml",
    "figure_requirements.yaml",
    "paper_requirements.yaml",
    "source_trace.yaml",
    "project_manifest.yaml",
    "normalization_report.md",
]


def _latex(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("公式必须提供非空 latex 字段")
    result = value.strip()
    wrappers = [("$$", "$$"), ("\\[", "\\]"), ("\\(", "\\)"), ("$", "$")]
    for left, right in wrappers:
        if result.startswith(left) and result.endswith(right) and len(result) > len(left) + len(right):
            result = result[len(left) : -len(right)].strip()
            break
    if not result:
        raise ValueError("LaTeX 公式去除定界符后为空")
    return result


def _base(bundle: dict[str, Any]) -> dict[str, Any]:
    return {"protocol_version": "1.0", "task_id": bundle["task_id"]}


def _problem_map(bundle: dict[str, Any]) -> dict[str, Any]:
    return {
        **_base(bundle),
        "project_title": bundle["project_title"],
        "sources": deepcopy(bundle["sources"]),
        "questions": deepcopy(bundle["questions"]),
        "supplementary_requirements": deepcopy(bundle.get("supplementary_requirements", [])),
        "conflicts": deepcopy(bundle.get("conflicts", [])),
        "unsupported_inferences": deepcopy(bundle.get("unsupported_inferences", [])),
    }


def _model_spec(bundle: dict[str, Any]) -> dict[str, Any]:
    models = deepcopy(bundle["models"])
    for model in models:
        for formula in model.get("formulas", []):
            formula["latex"] = _latex(formula.get("latex"))
        for objective in model.get("objectives", []):
            if "latex" in objective:
                objective["latex"] = _latex(objective.get("latex"))
        for constraint in model.get("constraints", []):
            constraint["latex"] = _latex(constraint.get("latex"))
    return {**_base(bundle), "models": models}


def _assumptions(bundle: dict[str, Any]) -> dict[str, Any]:
    return {**_base(bundle), "assumptions": deepcopy(bundle["assumptions"])}


def _symbols(bundle: dict[str, Any]) -> dict[str, Any]:
    return {**_base(bundle), "symbols": deepcopy(bundle["symbols"])}


def _algorithms(bundle: dict[str, Any]) -> dict[str, Any]:
    return {**_base(bundle), "algorithms": deepcopy(bundle["algorithms"])}


def _outputs(bundle: dict[str, Any]) -> dict[str, Any]:
    return {**_base(bundle), "outputs": deepcopy(bundle["outputs"]), "diagnostics": deepcopy(bundle["diagnostics"])}


def _figures(bundle: dict[str, Any]) -> dict[str, Any]:
    return {**_base(bundle), "figures": deepcopy(bundle["figures"])}


def _paper(bundle: dict[str, Any]) -> dict[str, Any]:
    return {**_base(bundle), **deepcopy(bundle["paper"])}


def _source_trace(bundle: dict[str, Any]) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    collections = {
        "question": ("questions", "question_id"),
        "assumption": ("assumptions", "assumption_id"),
        "symbol": ("symbols", "symbol_id"),
        "algorithm": ("algorithms", "algorithm_id"),
        "output": ("outputs", "output_id"),
        "figure": ("figures", "figure_id"),
    }
    for artifact_type, (key, id_key) in collections.items():
        for item in bundle.get(key, []):
            entries.append({"artifact_type": artifact_type, "artifact_id": item[id_key], "source_refs": item["source_refs"]})
    for model in bundle.get("models", []):
        entries.append({"artifact_type": "model", "artifact_id": model["model_id"], "source_refs": model["source_refs"]})
        for key, id_key, artifact_type in (
            ("formulas", "formula_id", "formula"),
            ("objectives", "objective_id", "objective"),
            ("constraints", "constraint_id", "constraint"),
            ("parameters", "parameter_id", "parameter"),
        ):
            for item in model.get(key, []):
                entries.append({"artifact_type": artifact_type, "artifact_id": item[id_key], "source_refs": item["source_refs"]})
    return {**_base(bundle), "sources": deepcopy(bundle["sources"]), "trace_entries": entries}


def _manifest(bundle: dict[str, Any], input_path: Path) -> dict[str, Any]:
    return {
        **_base(bundle),
        "source_bundle": input_path.as_posix(),
        "source_bundle_sha256": sha256_file(input_path),
        "normalization_mode": "incremental_file_by_file",
        "core_files": CORE_FILES,
        "derived_files": DERIVED_FILES,
        "boundary": {
            "modeling_performed": False,
            "algorithms_replaced": False,
            "missing_content_inferred": False,
        },
    }


BUILDERS: list[tuple[str, Callable[..., dict[str, Any]]]] = [
    ("problem_map.yaml", _problem_map),
    ("model_spec.yaml", _model_spec),
    ("assumptions.yaml", _assumptions),
    ("symbol_table.yaml", _symbols),
    ("algorithm_spec.yaml", _algorithms),
    ("output_requirements.yaml", _outputs),
    ("figure_requirements.yaml", _figures),
    ("paper_requirements.yaml", _paper),
    ("source_trace.yaml", _source_trace),
]


def validate_input_bundle(bundle: dict[str, Any]) -> list[str]:
    errors = require_fields(bundle, ["task_id", "project_title"], "input_bundle")
    errors += validate_list_items(bundle, "sources", ["source_id", "type", "path"])
    errors += validate_list_items(bundle, "questions", ["question_id", "task", "source_refs", "required_output_ids"])
    errors += validate_list_items(bundle, "assumptions", ["assumption_id", "statement", "source_refs"], allow_empty=True)
    errors += validate_list_items(bundle, "symbols", ["symbol_id", "latex", "meaning", "unit", "source_refs"])
    errors += validate_list_items(bundle, "models", ["model_id", "question_ids", "source_refs"])
    errors += validate_list_items(bundle, "algorithms", ["algorithm_id", "model_id", "steps", "executable", "source_refs"])
    errors += validate_list_items(bundle, "outputs", ["output_id", "question_id", "path", "format", "fields", "source_refs"])
    errors += validate_list_items(bundle, "diagnostics", ["diagnostic_id", "path", "format", "purpose"], allow_empty=True)
    errors += validate_list_items(bundle, "figures", ["figure_id", "question_id", "chart_type", "source_output_id", "source_refs"], allow_empty=True)
    if not isinstance(bundle.get("paper"), dict):
        errors.append("paper 必须是映射")
    if not isinstance(bundle.get("conflicts", []), list) or not isinstance(bundle.get("unsupported_inferences", []), list):
        errors.append("conflicts 和 unsupported_inferences 必须是列表")
    for model_index, model in enumerate(bundle.get("models", [])):
        errors += validate_list_items(model, "formulas", ["formula_id", "latex", "source_refs"])
        errors += validate_list_items(model, "objectives", ["objective_id", "statement", "source_refs"])
        errors += validate_list_items(model, "constraints", ["constraint_id", "latex", "source_refs"])
        errors += validate_list_items(model, "parameters", ["parameter_id", "value", "unit", "source_refs"], allow_empty=True)
        if not model.get("question_ids"):
            errors.append(f"models[{model_index}].question_ids 不能为空")
    return errors


VALIDATORS: dict[str, Callable[[dict[str, Any]], list[str]]] = {
    "problem_map.yaml": lambda d: require_fields(d, ["protocol_version", "task_id", "project_title"], "problem_map")
    + validate_list_items(d, "sources", ["source_id", "type", "path"])
    + validate_list_items(d, "questions", ["question_id", "task", "source_refs", "required_output_ids"]),
    "model_spec.yaml": lambda d: require_fields(d, ["protocol_version", "task_id"], "model_spec")
    + validate_list_items(d, "models", ["model_id", "question_ids", "formulas", "objectives", "constraints", "source_refs"]),
    "assumptions.yaml": lambda d: require_fields(d, ["protocol_version", "task_id"], "assumptions")
    + validate_list_items(d, "assumptions", ["assumption_id", "statement", "source_refs"], allow_empty=True),
    "symbol_table.yaml": lambda d: require_fields(d, ["protocol_version", "task_id"], "symbol_table")
    + validate_list_items(d, "symbols", ["symbol_id", "latex", "meaning", "unit", "source_refs"]),
    "algorithm_spec.yaml": lambda d: validate_list_items(d, "algorithms", ["algorithm_id", "model_id", "steps", "executable", "source_refs"]),
    "output_requirements.yaml": lambda d: validate_list_items(d, "outputs", ["output_id", "question_id", "path", "format", "fields", "source_refs"]),
    "figure_requirements.yaml": lambda d: validate_list_items(d, "figures", ["figure_id", "question_id", "chart_type", "source_output_id", "source_refs"], allow_empty=True),
    "paper_requirements.yaml": lambda d: require_fields(d, ["title", "authors", "section_plan", "references"], "paper_requirements"),
    "source_trace.yaml": lambda d: validate_list_items(d, "sources", ["source_id", "type", "path"])
    + validate_list_items(d, "trace_entries", ["artifact_type", "artifact_id", "source_refs"]),
    "project_manifest.yaml": lambda d: require_fields(d, ["task_id", "source_bundle_sha256", "core_files", "derived_files", "boundary"], "project_manifest"),
}


def _write_report(path: Path, status: str, messages: list[str], generated: list[str], skipped: list[str]) -> None:
    lines = [
        "# 标准化报告",
        "",
        f"- 状态：`{status}`",
        "- 模型变更：未执行",
        "- 缺失内容推断：未执行",
        "- 生成方式：核心文件通过后，再逐个生成派生文件",
        "",
        "## 本次生成",
        "",
    ]
    lines += [f"- `{item}`" for item in generated] or ["- 无"]
    lines += ["", "## 已通过且未重写", ""]
    lines += [f"- `{item}`" for item in skipped] or ["- 无"]
    lines += ["", "## 待用户补充或修复", ""]
    lines += [f"- {item}" for item in messages] or ["- 无；等待输入检查门复核。"]
    atomic_write_text(path, "\n".join(lines) + "\n")


def normalize(input_path: Path, task_root: Path, *, retry_file: str | None = None) -> list[Path]:
    input_path = input_path.resolve()
    task_root = task_root.resolve()
    package_dir = task_root / "normalized_package"
    package_dir.mkdir(parents=True, exist_ok=True)
    bundle = load_yaml(input_path)
    input_errors = validate_input_bundle(bundle)
    generated: list[str] = []
    skipped: list[str] = []
    report_path = package_dir / "normalization_report.md"
    if input_errors:
        _write_report(report_path, "failed_input_bundle", input_errors, generated, skipped)
        write_stage_status(task_root, "normalization", "failed", inputs=[input_path], outputs=[report_path], errors=input_errors)
        raise PipelineError("normalization", input_errors, return_to="controller")

    existing_manifest = package_dir / "project_manifest.yaml"
    if existing_manifest.exists():
        old = load_yaml(existing_manifest)
        old_hash = old.get("source_bundle_sha256")
        new_hash = sha256_file(input_path)
        if old_hash and old_hash != new_hash:
            message = "输入成果包在完整标准化后发生变化；为避免混用旧成功文件，请使用新的任务目录"
            _write_report(report_path, "failed_source_changed", [message], generated, skipped)
            write_stage_status(task_root, "normalization", "failed", inputs=[input_path], outputs=[report_path], errors=[message])
            raise PipelineError("normalization", [message], return_to="controller")

    for index, (name, builder) in enumerate(BUILDERS):
        target = package_dir / name
        if target.exists() and retry_file != name:
            try:
                errors = VALIDATORS[name](load_yaml(target))
            except PipelineError as exc:
                errors = exc.messages
            if errors:
                _write_report(report_path, "failed_existing_file", errors, generated, skipped)
                write_stage_status(task_root, "normalization", "failed", inputs=[input_path], outputs=[target, report_path], errors=errors)
                raise PipelineError("normalization", errors, return_to="controller")
            skipped.append(name)
            continue
        try:
            payload = builder(bundle)
            errors = VALIDATORS[name](payload)
            if errors:
                raise PipelineError("normalization", errors, return_to="controller")
            dump_yaml(target, payload)
            parsed = load_yaml(target)
            errors = VALIDATORS[name](parsed)
            if errors:
                raise PipelineError("normalization", errors, return_to="controller")
            generated.append(name)
        except (PipelineError, ValueError) as exc:
            messages = exc.messages if isinstance(exc, PipelineError) else [f"{name}: {exc}"]
            _write_report(report_path, "failed_file", messages, generated, skipped)
            write_stage_status(task_root, "normalization", "failed", inputs=[input_path], outputs=[package_dir / item for item in generated] + [report_path], errors=messages, details={"failed_file": name})
            raise PipelineError("normalization", messages, return_to="controller") from exc
        if index == len(CORE_FILES) - 1:
            for core_name in CORE_FILES:
                core_errors = VALIDATORS[core_name](load_yaml(package_dir / core_name))
                if core_errors:
                    _write_report(report_path, "failed_core_gate", core_errors, generated, skipped)
                    write_stage_status(task_root, "normalization", "failed", inputs=[input_path], outputs=[package_dir / item for item in generated] + [report_path], errors=core_errors)
                    raise PipelineError("normalization", core_errors, return_to="controller")

    manifest_path = package_dir / "project_manifest.yaml"
    if manifest_path.exists() and retry_file != "project_manifest.yaml":
        manifest_errors = VALIDATORS["project_manifest.yaml"](load_yaml(manifest_path))
        if manifest_errors:
            raise PipelineError("normalization", manifest_errors, return_to="controller")
        skipped.append("project_manifest.yaml")
    else:
        dump_yaml(manifest_path, _manifest(bundle, input_path))
        manifest_errors = VALIDATORS["project_manifest.yaml"](load_yaml(manifest_path))
        if manifest_errors:
            raise PipelineError("normalization", manifest_errors, return_to="controller")
        generated.append("project_manifest.yaml")

    _write_report(report_path, "normalized_pending_input_gate", [], generated, skipped)
    generated.append("normalization_report.md")
    output_paths = [package_dir / item for item in CORE_FILES + DERIVED_FILES]
    write_stage_status(
        task_root,
        "normalization",
        "passed",
        inputs=[input_path],
        outputs=output_paths,
        details={"generated": generated, "skipped_without_rewrite": skipped, "retry_file": retry_file},
    )
    return output_paths
