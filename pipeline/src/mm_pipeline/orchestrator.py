from __future__ import annotations

import shutil
from pathlib import Path

from .code_stage import prepare_code_stage
from .common import PipelineError, copy_tree_contents, dump_yaml, load_yaml, relative_to, sha256_file, write_stage_status
from .consistency import run_consistency_check
from .executor import execute_code_stage
from .gate import run_input_gate
from .latex_check import run_latex_check
from .normalization import normalize
from .paper import build_paper
from .plotting import run_plotting
from .review import run_result_review


STAGES = ["normalization", "input_gate", "code", "execution", "result_review", "plotting", "paper", "consistency", "latex"]


def publish_final(task_root: Path, project: Path, compile_status: str) -> Path:
    task_root = task_root.resolve()
    project = project.resolve()
    final = task_root / "final_output"
    if final.exists():
        existing_manifest = final / "project_manifest.yaml"
        source_manifest = project / "project_manifest.yaml"
        if not existing_manifest.exists() or load_yaml(existing_manifest).get("package_type") != "overleaf_project":
            raise PipelineError("delivery", ["final_output 已存在且不是本流水线生成的工程，拒绝覆盖"], return_to="user")
        shutil.rmtree(final)
    copy_tree_contents(project, final)
    for pattern in ("*.pdf", "*.aux", "*.log", "*.out", "*.bbl", "*.blg", "*.toc"):
        for generated in final.glob(pattern):
            generated.unlink()
    manifest_path = final / "project_manifest.yaml"
    manifest = load_yaml(manifest_path)
    review = load_yaml(task_root / "code_stage" / "result_review.yaml")
    verification_status = review.get("verification_status", "unverified")
    pdf_check_status = manifest.get("latex_check", {}).get("pdf_check_status", "not_run")
    if verification_status != "verified":
        delivery_status = "verification_incomplete"
    elif compile_status == "compiled_with_fallback":
        delivery_status = "compiled_with_fallback"
    elif compile_status == "passed_xelatex" and pdf_check_status in {"passed", "passed_with_warnings"}:
        delivery_status = "ready_for_overleaf"
    else:
        delivery_status = "visual_review_required"
    manifest["status"] = delivery_status
    manifest["format"] = "tex"
    manifest["main_file"] = "main.tex"
    manifest["primary_document_format"] = "tex"
    manifest["required_extension"] = ".tex"
    manifest["tex_only"] = True
    manifest["compiled_pdf_is_delivery"] = False
    manifest["official_pdf_included"] = False
    manifest["latex_check"]["compile_status"] = compile_status
    manifest["verification_status"] = verification_status
    manifest["files"] = sorted(relative_to(path, final) for path in final.rglob("*") if path.is_file() and path != manifest_path)
    dump_yaml(manifest_path, manifest)
    required = [
        final / "main.tex",
        final / "sections",
        final / "figures",
        final / "tables",
        final / "references.bib",
        final / "source_code",
        final / "results",
        final / "results" / "verification_summary.yaml",
        final / "latex_check_report.md",
        final / "latex_compile_output.txt",
        final / "pdf_check_report.yaml",
        manifest_path,
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise PipelineError("delivery", ["最终工程缺少: " + ", ".join(missing)], return_to="paper_hand")
    if not manifest["main_file"].lower().endswith(".tex"):
        raise PipelineError("delivery", ["最终论文主文件必须是 .tex 文件"], return_to="paper_hand")
    write_stage_status(
        task_root,
        "delivery",
        "passed",
        inputs=[project],
        outputs=[final],
        details={
            "delivery_status": delivery_status,
            "verification_status": verification_status,
            "compile_status": compile_status,
            "pdf_check_status": pdf_check_status,
            "pdf_delivered": False,
        },
    )
    return final


def run_full(input_path: Path, task_root: Path, *, keep_venv: bool = False) -> Path:
    ready = task_root.resolve() / "final_output"
    normalized_manifest = task_root.resolve() / "normalized_package" / "project_manifest.yaml"
    if ready.is_dir() and normalized_manifest.is_file():
        current = load_yaml(normalized_manifest)
        final_manifest = ready / "project_manifest.yaml"
        if (
            final_manifest.is_file()
            and load_yaml(final_manifest).get("status") == "ready_for_overleaf"
            and current.get("source_bundle_sha256") == sha256_file(input_path.resolve())
        ):
            return ready
    normalize(input_path, task_root)
    run_input_gate(task_root)
    prepare_code_stage(task_root)
    execute_code_stage(task_root, cleanup_successful_venv=False)
    run_result_review(task_root)
    run_plotting(task_root)
    project = build_paper(task_root)
    run_consistency_check(task_root, project)
    compile_status = run_latex_check(task_root, project)
    final = publish_final(task_root, project, compile_status)
    venv_dir = task_root.resolve() / ".runtime" / "venv"
    if not keep_venv and venv_dir.exists():
        shutil.rmtree(venv_dir)
        state_path = task_root.resolve() / ".runtime" / "execution_state.yaml"
        state = load_yaml(state_path)
        state["venv_removed_after_pipeline_success"] = True
        dump_yaml(state_path, state)
    return final


def resume_from(task_root: Path, stage: str, *, keep_venv: bool = False) -> Path | None:
    task_root = task_root.resolve()
    if stage not in STAGES:
        raise PipelineError("resume", [f"未知阶段: {stage}"])
    start = STAGES.index(stage)
    input_path = Path(load_yaml(task_root / "normalized_package" / "project_manifest.yaml")["source_bundle"])
    if start <= STAGES.index("normalization"):
        normalize(input_path, task_root)
    if start <= STAGES.index("input_gate"):
        run_input_gate(task_root)
    if start <= STAGES.index("code"):
        prepare_code_stage(task_root)
    if start <= STAGES.index("execution"):
        execute_code_stage(task_root, cleanup_successful_venv=False, force=True)
    if start <= STAGES.index("result_review"):
        run_result_review(task_root)
    if start <= STAGES.index("plotting"):
        run_plotting(task_root)
    project = task_root / "paper_stage" / "overleaf"
    if start <= STAGES.index("paper"):
        project = build_paper(task_root)
    if start <= STAGES.index("consistency"):
        run_consistency_check(task_root, project)
    compile_status = load_yaml(project / "project_manifest.yaml").get("latex_check", {}).get("compile_status", "not_run")
    if start <= STAGES.index("latex"):
        compile_status = run_latex_check(task_root, project)
    final = publish_final(task_root, project, compile_status)
    if not keep_venv:
        venv_dir = task_root / ".runtime" / "venv"
        if venv_dir.exists():
            shutil.rmtree(venv_dir)
    return final
