from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .common import copy_file
from .latex_check import _compile_latex
from .pdf_check import run_pdf_check
from .reference_policy import thebibliography_policy_errors


@dataclass
class RevisionCheckResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    compile_status: str = "not_requested"
    compile_engine: str | None = None
    pdf_check_status: str = "not_requested"
    delivery_readiness: str = "static_only"

    @property
    def passed(self) -> bool:
        return not self.errors


def _strip_comments(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        match = re.search(r"(?<!\\)%", line)
        lines.append(line[: match.start()] if match else line)
    return "\n".join(lines)


def _mask_listing_bodies(text: str) -> str:
    return re.sub(
        r"(\\begin\{lstlisting\}(?:\[[^]]*\])?).*?(\\end\{lstlisting\})",
        r"\1\n\2",
        text,
        flags=re.DOTALL,
    )


def _brace_errors(text: str) -> list[str]:
    errors: list[str] = []
    depth = 0
    escaped = False
    for index, char in enumerate(text):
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
                errors.append(f"第 {index + 1} 个字符附近存在多余右花括号")
                depth = 0
    if depth:
        errors.append(f"花括号未配对，尚有 {depth} 个左花括号未闭合")
    return errors


def _environment_errors(text: str) -> list[str]:
    stack: list[str] = []
    errors: list[str] = []
    for match in re.finditer(r"\\(begin|end)\{([^}]+)\}", text):
        action, environment = match.groups()
        if action == "begin":
            stack.append(environment)
            continue
        if not stack:
            errors.append(f"环境 {environment} 缺少对应的 \\begin")
            continue
        expected = stack.pop()
        if expected != environment:
            errors.append(
                f"环境闭合顺序错误：应先结束 {expected}，实际结束 {environment}"
            )
    if stack:
        errors.append("以下环境未闭合：" + "、".join(stack))
    return errors


def _extract_environment(text: str, environment: str) -> str | None:
    pattern = re.compile(
        rf"\\begin\{{{re.escape(environment)}\}}(.*?)"
        rf"\\end\{{{re.escape(environment)}\}}",
        flags=re.DOTALL,
    )
    match = pattern.search(text)
    return match.group(1) if match else None


def _has_command(text: str, command: str) -> bool:
    return re.search(rf"\\{re.escape(command)}\b", text) is not None


def _check_preamble(
    text: str, raw_text: str, result: RevisionCheckResult
) -> None:
    if not re.search(r"\\documentclass(?:\[[^]]*\])?\{ctexart\}", text):
        result.errors.append("文档类必须使用 ctexart")
    if not re.search(
        r"%\s*!TeX\s+program\s*=\s*xelatex", raw_text, flags=re.IGNORECASE
    ):
        result.warnings.append("未声明 XeLaTeX 编译指令注释")

    required_numbering = {
        "一级标题中文编号": (
            r"\\renewcommand\s*\{\\thesection\}\s*"
            r"\{\\chinese\s*\{section\}\}"
        ),
        "二级标题阿拉伯编号": (
            r"\\renewcommand\s*\{\\thesubsection\}\s*"
            r"\{\\arabic\s*\{section\}\s*\.\s*\\arabic\s*\{subsection\}\}"
        ),
    }
    for description, pattern in required_numbering.items():
        if not re.search(pattern, text):
            result.errors.append(f"缺少或写错{description}设置")

    forbidden_patterns = {
        r"\\input\s*\{": "禁止使用 \\input",
        r"\\include\s*\{": "禁止使用 \\include",
        r"\\includegraphics(?:\[[^]]*\])?\s*\{": "单文件模式禁止外部图片",
        r"\\lstinputlisting(?:\[[^]]*\])?\s*\{": "附录代码必须内嵌，禁止 \\lstinputlisting",
        r"\\bibliography\s*\{": "参考文献必须内嵌，禁止独立 .bib",
        r"\\usepackage(?:\[[^]]*\])?\{minted\}": "禁止使用 minted",
        r"\\begin\{minted\}": "禁止使用 minted 环境",
    }
    for pattern, message in forbidden_patterns.items():
        if re.search(pattern, text):
            result.errors.append(message)

    font_pattern = re.compile(
        r"\\(?:setCJKmainfont|setCJKsansfont|setCJKmonofont|setmainfont|setsansfont)"
        r"\s*\{(?:SimSun|SimHei|Microsoft YaHei|微软雅黑|宋体|黑体)\}",
        flags=re.IGNORECASE,
    )
    if font_pattern.search(text):
        result.errors.append("检测到 Windows 专属字体设置，请使用 ctexart 的跨平台字体方案")

    if re.search(r"(?<!\\)\b(?:quad|qquad)\b", text):
        result.errors.append("检测到裸露的 quad 或 qquad")


def _check_abstract(text: str, result: RevisionCheckResult) -> None:
    abstract = _extract_environment(text, "abstract")
    if abstract is None:
        result.errors.append("缺少 abstract 环境")
        return

    if not re.search(
        r"\\setlength\s*\{\\parindent\}\s*\{2em\}", abstract
    ):
        result.errors.append("摘要环境内部必须设置首行缩进 2em")
    if not re.search(
        r"\\setlength\s*\{\\parskip\}\s*\{0pt\}", abstract
    ):
        result.errors.append("摘要环境内部必须设置段间距 0pt")
    if _has_command(abstract, "noindent"):
        result.errors.append("摘要正文不得使用 \\noindent 抵消首行缩进")
    if re.search(r"(?<!\\)\\\\(?![A-Za-z])", abstract):
        result.errors.append("摘要应自然分段，不得使用 \\\\ 强制换行")

    abstract_style = re.search(
        r"\\renewenvironment\s*\{abstract\}.*?"
        r"(?:\\large.*?\\bfseries|\\bfseries.*?\\large).*?摘要",
        text,
        flags=re.DOTALL,
    ) or re.search(
        r"\\renewcommand\s*\{\\abstractname\}\s*\{"
        r"(?:\\large.*?\\bfseries|\\bfseries.*?\\large).*?摘要",
        text,
        flags=re.DOTALL,
    )
    if abstract_style is None:
        result.warnings.append("未确认摘要标题同时居中、加粗且字号大于正文")


def _check_sections(text: str, result: RevisionCheckResult) -> None:
    section_titles = re.findall(r"\\section\*?\{([^{}]*)\}", text)
    if any(title.strip() == "结论" for title in section_titles):
        result.errors.append("单文件标准默认不设独立“结论”章节")
    for title in section_titles:
        if re.fullmatch(r"问题[一二三四五六七八九十]+", title.strip()):
            result.warnings.append(f"一级标题“{title}”未写出具体模型或研究内容")


def _check_appendix(text: str, result: RevisionCheckResult) -> None:
    appendix_match = re.search(r"\\appendix\b", text)
    if appendix_match is None:
        result.errors.append("缺少附录核心计算程序")
        return

    appendix = text[appendix_match.end() :]
    if not re.search(r"\\section\*?\{核心计算程序\}", appendix):
        result.errors.append("附录章节必须命名为“核心计算程序”")
    if "\\begin{lstlisting}" not in appendix:
        result.errors.append("附录必须用内嵌 lstlisting 放置完整 Python 程序")
    if not re.search(r"language\s*=\s*Python", text, flags=re.IGNORECASE):
        result.errors.append("附录 listings 必须声明 language=Python")
    if not re.search(r"breaklines\s*=\s*true", text, flags=re.IGNORECASE):
        result.errors.append("listings 必须开启 breaklines=true")
    if not re.search(r"numbers\s*=\s*left", text, flags=re.IGNORECASE):
        result.errors.append("listings 必须显示左侧行号")

    forbidden_after_appendix = {
        r"\\begin\{figure\}": "附录不得包含图形",
        r"\\begin\{table\}": "附录不得包含表格",
        r"\\begin\{equation\}": "附录不得包含补充公式",
        r"\\begin\{align\}": "附录不得包含补充公式",
        r"\\begin\{thebibliography\}": "参考文献不得放在附录代码之后",
    }
    for pattern, message in forbidden_after_appendix.items():
        if re.search(pattern, appendix):
            result.errors.append(message)

    for phrase in ("代码略", "其余类似", "此处省略"):
        if phrase in appendix:
            result.errors.append(f"附录不得出现“{phrase}”")


def _check_float_layout(text: str, result: RevisionCheckResult) -> None:
    forced_figures = len(
        re.findall(r"\\begin\{figure\}\s*\[\s*H\s*\]", text)
    )
    if forced_figures:
        result.warnings.append(
            f"发现 {forced_figures} 个 [H] 图形；默认应使用 [!htbp]，仅保留确有必要者"
        )

    disruptive_commands = {
        "clearpage": r"\\clearpage\b",
        "newpage": r"\\newpage\b",
        "pagebreak": r"\\pagebreak\b",
        "Needspace": r"\\Needspace\b",
        "负 vspace": r"\\vspace\*?\s*\{\s*-",
    }
    for label, pattern in disruptive_commands.items():
        count = len(re.findall(pattern, text))
        if count:
            result.warnings.append(f"发现 {count} 处{label}，请确认不是用于硬调页面")

    section_matches = list(
        re.finditer(r"\\section\*?\{([^{}]*)\}", text)
    )
    previous_boundary = 0
    float_pattern = re.compile(
        r"\\begin\{(?:table|figure)\*?\}"
    )
    barrier_pattern = re.compile(r"\\FloatBarrier\b")
    problem_title_pattern = re.compile(
        r"问题\s*(?:[一二三四五六七八九十百]+|\d+)"
    )
    for section_match in section_matches:
        title = section_match.group(1).strip()
        if problem_title_pattern.match(title):
            preceding_section = text[previous_boundary : section_match.start()]
            float_matches = list(float_pattern.finditer(preceding_section))
            barrier_matches = list(barrier_pattern.finditer(preceding_section))
            last_float = float_matches[-1].start() if float_matches else -1
            last_barrier = barrier_matches[-1].start() if barrier_matches else -1
            if last_float > last_barrier:
                result.errors.append(
                    f"问题章节“{title}”前存在尚未由 \\FloatBarrier 阻断的 "
                    "table/figure 浮动体；上一节图表不得进入下一问题章节"
                )
        previous_boundary = section_match.end()


def _compile_single_file(tex_path: Path, result: RevisionCheckResult) -> None:
    with tempfile.TemporaryDirectory(prefix="mm-single-file-check-") as temp_name:
        task_root = Path(temp_name) / "task"
        project = task_root / "paper_stage" / "single_file"
        project.mkdir(parents=True)
        copy_file(tex_path, project / "main.tex")
        compile_result = _compile_latex(
            task_root, project, task_root / "paper_stage" / "latex_compile.log"
        )
        result.compile_status = str(compile_result["status"])
        result.compile_engine = compile_result.get("engine")
        result.warnings += [str(item) for item in compile_result.get("warnings", [])]
        if compile_result.get("errors"):
            result.errors += [str(item) for item in compile_result["errors"]]
            result.delivery_readiness = str(compile_result["status"])
            return
        pdf_path = compile_result.get("pdf_path")
        if not pdf_path:
            result.errors.append("真实编译未返回可检查的 PDF")
            result.delivery_readiness = "visual_review_required"
            return
        pdf_report = run_pdf_check(task_root, project, pdf_path)
        result.pdf_check_status = str(pdf_report["status"])
        result.errors += [str(item) for item in pdf_report.get("errors", [])]
        result.warnings += [str(item) for item in pdf_report.get("warnings", [])]
        if result.compile_status == "compiled_with_fallback":
            result.delivery_readiness = "compiled_with_fallback"
        else:
            result.delivery_readiness = "visual_review_required"


def check_single_file_revision(
    tex_path: Path, *, compile_pdf: bool = False
) -> RevisionCheckResult:
    result = RevisionCheckResult()
    tex_path = tex_path.resolve()
    if not tex_path.is_file():
        result.errors.append(f"文件不存在：{tex_path}")
        return result
    if tex_path.suffix.lower() != ".tex":
        result.errors.append("待检查文件必须是 .tex 主文件")
        return result

    raw_text = tex_path.read_text(encoding="utf-8")
    text = _strip_comments(raw_text)
    result.errors.extend(_brace_errors(_mask_listing_bodies(text)))
    result.errors.extend(_environment_errors(text))
    _check_preamble(text, raw_text, result)
    _check_abstract(text, result)
    _check_sections(text, result)
    result.errors.extend(thebibliography_policy_errors(text))
    _check_appendix(text, result)
    _check_float_layout(text, result)
    if compile_pdf:
        if result.errors:
            result.compile_status = "not_run_due_static_errors"
            result.pdf_check_status = "not_run"
            result.delivery_readiness = "latex_compile_failed"
        else:
            _compile_single_file(tex_path, result)
    return result


def format_revision_check(tex_path: Path, result: RevisionCheckResult) -> str:
    status = "通过" if result.passed else "未通过"
    lines = [
        f"单文件论文检查：{status}",
        f"文件：{tex_path.resolve()}",
        f"错误：{len(result.errors)}，警告：{len(result.warnings)}",
        f"真实编译：{result.compile_status}",
        f"PDF 客观检查：{result.pdf_check_status}",
        f"交付就绪度：{result.delivery_readiness}",
    ]
    if result.errors:
        lines.append("错误项：")
        lines.extend(f"- {message}" for message in result.errors)
    if result.warnings:
        lines.append("警告项：")
        lines.extend(f"- {message}" for message in result.warnings)
    return "\n".join(lines)
