from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from .common import PipelineError, atomic_write_text, create_issue, dump_yaml, load_yaml, relative_to, write_stage_status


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


def _run_latex(project: Path, log_path: Path) -> tuple[str, list[str]]:
    xelatex = shutil.which("xelatex")
    if not xelatex:
        atomic_write_text(log_path, "未找到 XeLaTeX；编译检查未执行。\n")
        return "skipped_missing_xelatex", []
    logs: list[str] = []
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="mm-latex-check-") as temp_name:
        temp = Path(temp_name) / "project"
        shutil.copytree(project, temp)
        commands = [[xelatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"]]
        if (project / "references.bib").read_text(encoding="utf-8").strip() and shutil.which("bibtex"):
            commands += [[shutil.which("bibtex") or "bibtex", "main"]]
        commands += [[xelatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"]] * 2
        for command in commands:
            completed = subprocess.run(command, cwd=temp, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180, check=False)
            combined = completed.stdout + "\n" + completed.stderr
            logs.append("$ " + " ".join(command) + "\n" + combined)
            if completed.returncode != 0:
                errors.append(f"命令 {' '.join(command)} 退出码 {completed.returncode}")
                break
            serious = re.findall(r"(?:Undefined control sequence|LaTeX Error:|Citation .* undefined|Reference .* undefined)", combined)
            if serious:
                errors += [f"严重编译警告: {item}" for item in serious]
    atomic_write_text(log_path, "\n\n".join(logs) + "\n")
    return ("failed" if errors else "passed"), errors


def run_latex_check(task_root: Path, project: Path) -> str:
    task_root = task_root.resolve()
    project = project.resolve()
    tex_files = sorted(project.rglob("*.tex"))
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
        for raw in re.findall(r"\\cite\{([^}]+)\}", text):
            cites += [item.strip() for item in raw.split(",")]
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
    bib_keys = set(re.findall(r"@\w+\{\s*([^,]+),", bib_text))
    missing_cites = sorted(set(cites) - bib_keys)
    if missing_cites:
        errors.append("文献引用键不存在: " + ", ".join(missing_cites))
    errors += special_character_findings

    compile_log = task_root / "paper_stage" / "latex_compile.log"
    compile_status = "not_run_due_static_errors"
    compile_errors: list[str] = []
    if not errors:
        compile_status, compile_errors = _run_latex(project, compile_log)
        errors += compile_errors
    report_path = project / "latex_check_report.md"
    report_lines = [
        "# LaTeX 检查报告",
        "",
        f"- 静态语法检查：`{'failed' if errors and compile_status == 'not_run_due_static_errors' else 'passed'}`",
        f"- XeLaTeX 编译检查：`{compile_status}`",
        f"- 已检查 `.tex` 文件：{len(tex_files)}",
        f"- 已检查相对路径引用：{path_checks}",
        f"- 图/表/公式交叉引用：`{'passed' if not missing_refs and not duplicate_labels else 'failed'}`",
        f"- 文献引用：`{'passed' if not missing_cites else 'failed'}`",
        f"- 特殊字符：`{'passed' if not special_character_findings else 'failed'}`",
        "",
        "## 问题",
        "",
    ]
    report_lines += [f"- {item}" for item in errors] or (["- 未找到 XeLaTeX，本机未执行编译；请上传 Overleaf 后用 XeLaTeX 编译。"] if compile_status == "skipped_missing_xelatex" else ["- 无。"])
    atomic_write_text(report_path, "\n".join(report_lines) + "\n")
    manifest_path = project / "project_manifest.yaml"
    manifest = load_yaml(manifest_path)
    manifest["latex_check"] = {
        "static_status": "failed" if errors and compile_status == "not_run_due_static_errors" else "passed",
        "compile_status": compile_status,
        "report": "latex_check_report.md",
    }
    manifest["status"] = "failed" if errors else "checked"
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
    write_stage_status(task_root, "latex", "passed", inputs=tex_files, outputs=[report_path, compile_log], details={"compile_status": compile_status})
    return compile_status
