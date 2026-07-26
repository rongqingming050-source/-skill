from __future__ import annotations

import re
from pathlib import Path

from .common import (
    PipelineError,
    atomic_write_text,
    copy_file,
    copy_tree_contents,
    dump_yaml,
    load_yaml,
    relative_to,
    resolve_from,
    sha256_file,
    write_stage_status,
)


COMMERCIAL_PACKAGES = {"gurobipy", "cplex", "docplex", "xpress"}


def _requirement_names(path: Path) -> set[str]:
    names: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        match = re.match(r"([A-Za-z0-9_.-]+)", line)
        if match:
            names.add(match.group(1).lower())
    return names


def prepare_code_stage(task_root: Path) -> None:
    task_root = task_root.resolve()
    package = task_root / "normalized_package"
    algorithms = load_yaml(package / "algorithm_spec.yaml")["algorithms"]
    output_spec = load_yaml(package / "output_requirements.yaml")
    problem = load_yaml(package / "problem_map.yaml")
    project_manifest = load_yaml(package / "project_manifest.yaml")
    input_base = Path(project_manifest["source_bundle"]).parent
    stage = task_root / "code_stage"
    for directory in ("src", "tests", "results", "diagnostics"):
        (stage / directory).mkdir(parents=True, exist_ok=True)

    source_dirs = {resolve_from(input_base, item["executable"]["source_dir"]) for item in algorithms}
    if len(source_dirs) != 1:
        errors = ["最小流水线要求所有已确认算法共用一个 code_seed 源目录"]
        write_stage_status(task_root, "code", "failed", inputs=[package / "algorithm_spec.yaml"], errors=errors)
        raise PipelineError("code", errors, return_to="code_hand")
    source_dir = source_dirs.pop()
    copy_tree_contents(source_dir, stage)

    requirements = stage / "requirements.txt"
    if not requirements.exists():
        atomic_write_text(requirements, "# 本任务没有第三方运行依赖。\n")
    commercial = _requirement_names(requirements) & COMMERCIAL_PACKAGES
    alternatives = {
        str(item).lower()
        for algorithm in algorithms
        for item in algorithm.get("executable", {}).get("open_source_alternatives", [])
    }
    if commercial and not alternatives:
        errors = [f"商业依赖 {', '.join(sorted(commercial))} 未提供可运行的开源替代方案"]
        write_stage_status(task_root, "code", "failed", inputs=[requirements], errors=errors)
        raise PipelineError("code", errors, return_to="code_hand")

    input_records: list[dict[str, str]] = []
    for source in problem["sources"]:
        if not source.get("used_by_code", False):
            continue
        source_path = resolve_from(input_base, source["path"])
        target_name = source.get("target_name") or source_path.name
        target = task_root / "inputs" / target_name
        copy_file(source_path, target)
        input_records.append(
            {
                "source_id": source["source_id"],
                "source_path": source["path"],
                "staged_path": relative_to(target, task_root),
                "sha256": sha256_file(target),
            }
        )

    entrypoints = []
    formula_ids: list[str] = []
    max_attempts = 1
    timeout_seconds = 300
    for algorithm in algorithms:
        executable = algorithm["executable"]
        entrypoints.append(
            {
                "algorithm_id": algorithm["algorithm_id"],
                "entrypoint": executable["entrypoint"],
                "test_entrypoint": executable.get("test_entrypoint"),
                "run_args": executable.get("run_args", []),
            }
        )
        formula_ids.extend(executable.get("implemented_formula_ids", []))
        max_attempts = max(max_attempts, int(executable.get("max_debug_attempts", 2)))
        timeout_seconds = max(timeout_seconds, int(executable.get("timeout_seconds", 300)))

    result_files = []
    for item in output_spec["outputs"]:
        result_files.append(
            {
                **item,
                "sha256": None,
            }
        )
    diagnostics = [{**item, "sha256": None} for item in output_spec.get("diagnostics", [])]
    manifest_path = stage / "code_manifest.yaml"
    dump_yaml(
        manifest_path,
        {
            "protocol_version": "1.0",
            "package_type": "code_results",
            "task_id": problem["task_id"],
            "source_package": "normalized_package/project_manifest.yaml",
            "responsibility_boundary": {
                "model_changed": False,
                "objective_changed": False,
                "constraints_changed": False,
                "core_assumptions_changed": False,
                "formal_figures_generated": False,
            },
            "input_files": input_records,
            "entrypoints": entrypoints,
            "implemented_formula_ids": sorted(set(formula_ids)),
            "result_files": result_files,
            "diagnostics": diagnostics,
            "execution_policy": {
                "isolated_venv": ".runtime/venv",
                "timeout_seconds": timeout_seconds,
                "max_debug_attempts": max_attempts,
                "reuse_environment_on_retry": True,
            },
            "dependencies": {
                "requirements_file": "code_stage/requirements.txt",
                "commercial_packages": sorted(commercial),
                "open_source_alternatives": sorted(alternatives),
            },
            "status": "prepared",
        },
    )
    environment_path = stage / "environment_report.yaml"
    dump_yaml(
        environment_path,
        {
            "status": "planned",
            "environment_type": "per_task_virtualenv",
            "global_python_modified": False,
            "venv_path": ".runtime/venv",
            "requirements_file": "code_stage/requirements.txt",
            "install_log": "code_stage/diagnostics/install.log",
        },
    )
    report_path = stage / "code_report.md"
    atomic_write_text(
        report_path,
        "# 代码阶段报告\n\n"
        "- 状态：`prepared`\n"
        "- 模型、目标、约束和核心假设：未修改\n"
        "- 正式论文图：未生成\n"
        "- 下一步：在任务隔离环境中安装依赖并执行测试与入口程序。\n",
    )
    outputs = [manifest_path, environment_path, report_path, requirements]
    write_stage_status(
        task_root,
        "code",
        "passed",
        inputs=[package / "algorithm_spec.yaml", package / "output_requirements.yaml"],
        outputs=outputs,
    )

