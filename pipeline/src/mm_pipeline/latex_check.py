from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from .common import PipelineError, atomic_write_text, copy_file, create_issue, dump_yaml, load_yaml, relative_to, write_stage_status
from .pdf_check import run_pdf_check
from .reference_policy import bibtex_policy_errors, extract_citation_keys


PATH_PATTERNS = {
    "input": re.compile(r"\\(?:input|include)\{([^}]+)\}"),
    "graphics": re.compile(r"\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}"),
    "listing": re.compile(r"\\lstinputlisting(?:\[[^]]*\])?\{([^}]+)\}"),
    "bibliography": re.compile(r"\\bibliography\{([^}]+)\}"),
}


def _strip_comments(text: str) -> str:
    lines = []
    for line in text.splitlines():
        match = re.search(r"(?<!\\)%", line)
        lines.append(line[: match.start()] if match else line)
    return "\n".join(lines)


def _brace_errors(text: str, name: str) -> list[str]:
    depth = 0
    escaped = False
    for char in text:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                return [f"{name} 存在多余右花括号"]
    return [] if depth == 0 else [f"{name} 花括号未配对，差值 {depth}"]


def _environment_errors(text: str, name: str) -> list[str]:
    tokens = re.findall(r"\\(begin|end)\{([^}]+)\}", text)
    stack: list[str] = []
    errors: list[str] = []
    for action, environment in tokens:
        if action == "begin":
            stack.append(environment)
        elif not stack or stack.pop() != environment:
            errors.append(f"{name} 环境 {environment} 的 begin/end 顺序错误")
    if stack:
        errors.append(f"{name} 环境未关闭: {', '.join(stack)}")
    return errors


def _resolve_tex_path(project: Path, raw: str, kind: str) -> bool:
    candidate = project / raw
    if kind == "input" and not candidate.suffix:
        candidate = candidate.with_suffix(".tex")
    if kind == "graphics" and not candidate.suffix:
        return any(candidate.with_suffix(suffix).is_file() for suffix in (".pdf", ".png", ".jpg", ".jpeg"))
    if kind == "bibliography":
        return all((project / item.strip()).with_suffix(".bib").is_file() for item in raw.split(","))
    return candidate.is_file()


def _compile_latex(task_root: Path, project: Path, log_path: Path) -> dict[str, Any]:
    latexmk = shutil.which("latexmk")
    xelatex = shutil.which("xelatex")
    tectonic = shutil.which("tectonic")
    if latexmk and xelatex:
        engine = "latexmk_xelatex"
    elif xelatex:
        engine = "xelatex"
    elif tectonic:
        engine = "tectonic"
    else:
        message = "未找到 latexmk+XeLaTeX、XeLaTeX 或 Tectonic，无法执行真实编译检查。"
        atomic_write_text(log_path, message + "\n")
        return {
            "status": "blocked_missing_latex_engine",
            "engine": None,
            "errors": [message],
            "warnings": [],
            "pdf_path": None,
        }
    logs: list[str] = []
    errors: list[str] = []
    warnings: list[str] = []
    final_output = ""
    with tempfile.TemporaryDirectory(prefix="mm-latex-check-") as temp_name:
        temp = Path(temp_name) / "project"
        shutil.copytree(project, temp)
        if engine == "latexmk_xelatex":
            commands = [[latexmk or "latexmk", "-xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]]
        elif engine == "xelatex":
            commands = [[xelatex or "xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]]
            references = project / "references.bib"
            if references.exists() and references.read_text(encoding="utf-8").strip():
                bibtex = shutil.which("bibtex")
                if bibtex:
                    commands.append([bibtex, "main"])
                else:
                    errors.append("项目包含 references.bib，但未找到 BibTeX")
            commands += [[xelatex or "xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]] * 2
        else:
            commands = [[tectonic or "tectonic", "--keep-logs", "--keep-intermediates", "main.tex"]]
        for command in commands:
            if errors:
                break
            try:
                completed = subprocess.run(command, cwd=temp, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180, check=False)
            except subprocess.TimeoutExpired:
                errors.append(f"命令 {' '.join(command)} 超过 180 秒")
                break
            except OSError as exc:
                errors.append(f"无法启动命令 {' '.join(command)}: {exc}")
                break
            combined = completed.stdout + "\n" + completed.stderr
            final_output = combined
            logs.append("$ " + " ".join(command) + "\n" + combined)
            if completed.returncode != 0:
                errors.append(f"命令 {' '.join(command)} 退出码 {completed.returncode}")
                break
        if not errors:
            serious_patterns = (
                r"Undefined control sequence",
                r"LaTeX Error:",
                r"Emergency stop",
                r"Fatal error",
                r"Citation [`']?.*?[`']? undefined",
                r"Reference [`']?.*?[`']? undefined",
            )
            for pattern in serious_patterns:
                if re.search(pattern, final_output, flags=re.IGNORECASE):
                    errors.append(f"最终编译日志仍含阻断问题: {pattern}")
            overfull = [float(item) for item in re.findall(r"Overfull \\hbox .*?([0-9]+(?:\.[0-9]+)?)pt too wide", final_output)]
            if any(item > 6.0 for item in overfull):
                errors.append(f"存在严重横向溢出，最大 {max(overfull):.2f}pt")
            elif overfull:
                warnings.append(f"存在轻微横向溢出，最大 {max(overfull):.2f}pt")
            underfull_count = len(re.findall(r"Underfull \\[hv]box", final_output))
            if underfull_count:
                warnings.append(f"编译日志含 {underfull_count} 处 Underfull box")
            missing_chars = len(re.findall(r"Missing character:", final_output))
            if missing_chars:
                errors.append(f"编译日志含 {missing_chars} 处缺失字符")
        compiled_pdf = temp / "main.pdf"
        preview_pdf: Path | None = None
        if not errors:
            if not compiled_pdf.is_file() or compiled_pdf.stat().st_size == 0:
                errors.append("编译命令结束但没有生成有效 main.pdf")
            else:
                preview_pdf = task_root / "paper_stage" / "pdf_preview" / "main.pdf"
                copy_file(compiled_pdf, preview_pdf)
    atomic_write_text(log_path, "\n\n".join(logs) + "\n")
    return {
        "status": "failed" if errors else "compiled_with_fallback" if engine == "tectonic" else "passed_xelatex",
        "engine": engine,
        "errors": errors,
        "warnings": warnings,
        "pdf_path": preview_pdf,
    }


def _reachable_tex_files(project: Path) -> list[Path]:
    main = project / "main.tex"
    queue = [main]
    seen: set[Path] = set()
    while queue:
        path = queue.pop(0).resolve()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        text = _strip_comments(path.read_text(encoding="utf-8"))
        for raw in PATH_PATTERNS["input"].findall(text):
            candidate = project / raw
            if not candidate.suffix:
                candidate = candidate.with_suffix(".tex")
            if candidate.is_file():
                queue.append(candidate)
    return sorted(seen)


def run_latex_check(task_root: Path, project: Path) -> str:
    task_root = task_root.resolve()
    project = project.resolve()
    tex_files = _reachable_tex_files(project)
    errors: list[str] = []
    labels: list[str] = []
    refs: list[str] = []
    cites: list[str] = []
    path_checks = 0
    special_character_findings: list[str] = []
    for path in tex_files:
        text = _strip_comments(path.read_text(encoding="utf-8"))
        rel = relative_to(path, project)
        errors += _brace_errors(text, rel)
        errors += _environment_errors(text, rel)
        labels += re.findall(r"\\label\{([^}]+)\}", text)
        refs += re.findall(r"\\(?:ref|eqref|pageref)\{([^}]+)\}", text)
        cites += extract_citation_keys(text)
        for kind, pattern in PATH_PATTERNS.items():
            for raw in pattern.findall(text):
                path_checks += 1
                if not _resolve_tex_path(project, raw, kind):
                    errors.append(f"{rel} 引用的{kind}路径不存在: {raw}")
        macro_definition = False
        for line_number, line in enumerate(text.splitlines(), start=1):
            if re.search(r"\\newcommand\s*\{", line):
                macro_definition = True
            hash_pattern = r"(?<!\\)#(?![1-9])" if macro_definition else r"(?<!\\)#"
            if re.search(hash_pattern, line):
                special_character_findings.append(f"{rel}:{line_number} 含未转义 #")
            if "tabular" not in text and re.search(r"(?<!\\)&", line):
                special_character_findings.append(f"{rel}:{line_number} 含未转义 &")
            if macro_definition and line.strip() == "}":
                macro_definition = False
    duplicate_labels = [label for label, count in Counter(labels).items() if count > 1]
    missing_refs = sorted(set(refs) - set(labels))
    if duplicate_labels:
        errors.append("重复 label: " + ", ".join(duplicate_labels))
    if missing_refs:
        errors.append("引用不存在的 label: " + ", ".join(missing_refs))
    bib_text = (project / "references.bib").read_text(encoding="utf-8") if (project / "references.bib").exists() else ""
    bibliography_errors = bibtex_policy_errors(bib_text, cites)
    errors += bibliography_errors
    errors += special_character_findings

    compile_log = task_root / "paper_stage" / "latex_compile.log"
    compile_status = "not_run_due_static_errors"
    compile_engine: str | None = None
    compile_warnings: list[str] = []
    compile_errors: list[str] = []
    pdf_report: dict[str, Any] | None = None
    if not errors:
        compile_result = _compile_latex(task_root, project, compile_log)
        compile_status = compile_result["status"]
        compile_engine = compile_result["engine"]
        compile_errors = compile_result["errors"]
        compile_warnings = compile_result["warnings"]
        errors += compile_errors
        if not compile_errors and compile_result.get("pdf_path"):
            pdf_report = run_pdf_check(task_root, project, compile_result["pdf_path"])
            errors += pdf_report["errors"]
    compile_output = project / "latex_compile_output.txt"
    if compile_status == "not_run_due_static_errors":
        atomic_write_text(compile_output, "真实编译因静态错误未执行。\n")
    elif compile_log.is_file():
        copy_file(compile_log, compile_output)
    else:
        atomic_write_text(compile_output, "真实编译未生成日志。\n")
    report_path = project / "latex_check_report.md"
    report_lines = [
        "# LaTeX 检查报告",
        "",
        f"- 静态语法检查：`{'failed' if errors and compile_status == 'not_run_due_static_errors' else 'passed'}`",
        f"- LaTeX 真实编译检查：`{compile_status}`",
        f"- 实际编译器：`{compile_engine or 'none'}`",
        "- 完整编译输出：`latex_compile_output.txt`",
        f"- 已检查 `.tex` 文件：{len(tex_files)}",
        f"- 已检查相对路径引用：{path_checks}",
        f"- 图/表/公式交叉引用：`{'passed' if not missing_refs and not duplicate_labels else 'failed'}`",
        f"- 文献引用与来源边界：`{'passed' if not bibliography_errors else 'failed'}`",
        f"- 特殊字符：`{'passed' if not special_character_findings else 'failed'}`",
        f"- PDF 客观页面检查：`{pdf_report['status'] if pdf_report else 'not_run'}`",
        "",
        "## 问题",
        "",
    ]
    report_lines += [f"- {item}" for item in errors] or ["- 无。"]
    report_lines += ["", "## 警告", ""]
    all_warnings = compile_warnings + (pdf_report["warnings"] if pdf_report else [])
    report_lines += [f"- {item}" for item in all_warnings] or ["- 无。"]
    atomic_write_text(report_path, "\n".join(report_lines) + "\n")
    manifest_path = project / "project_manifest.yaml"
    manifest = load_yaml(manifest_path)
    manifest["latex_check"] = {
        "static_status": "failed" if errors and compile_status == "not_run_due_static_errors" else "passed",
        "compile_status": compile_status,
        "engine": compile_engine,
        "compile_warnings": compile_warnings,
        "pdf_check_status": pdf_report["status"] if pdf_report else "not_run",
        "pdf_check_report": "pdf_check_report.yaml" if pdf_report else None,
        "compile_output": "latex_compile_output.txt",
        "report": "latex_check_report.md",
    }
    if compile_status == "blocked_missing_latex_engine":
        manifest["status"] = "blocked_missing_latex_engine"
    elif errors and pdf_report:
        manifest["status"] = "visual_review_required"
    elif errors:
        manifest["status"] = "latex_compile_failed"
    else:
        manifest["status"] = "checked"
    dump_yaml(manifest_path, manifest)
    if errors:
        issue = create_issue(
            task_root,
            root_stage="paper",
            issue_type="latex_syntax_reference_or_layout_error",
            affected_files=[relative_to(report_path, task_root), relative_to(compile_log, task_root)],
            return_to="paper_hand",
            rerun_required=["paper_patch", "final_consistency_check", "latex_check"],
            message="；".join(errors),
        )
        write_stage_status(task_root, "latex", "failed", inputs=tex_files, outputs=[report_path, compile_log, issue], errors=errors)
        raise PipelineError("latex", errors, return_to="paper_hand")
    outputs = [report_path, compile_log, compile_output]
    if pdf_report:
        outputs.append(project / "pdf_check_report.yaml")
    write_stage_status(
        task_root,
        "latex",
        "passed",
        inputs=tex_files,
        outputs=outputs,
        details={
            "compile_status": compile_status,
            "engine": compile_engine,
            "pdf_check_status": pdf_report["status"] if pdf_report else "not_run",
            "warnings": all_warnings,
        },
    )
    return compile_status
