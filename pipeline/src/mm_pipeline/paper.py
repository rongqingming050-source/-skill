from __future__ import annotations

import csv
import json
import re
import shutil
from pathlib import Path
from typing import Any

from .common import PipelineError, atomic_write_text, copy_file, copy_tree_contents, dump_yaml, load_yaml, relative_to, sha256_file, write_stage_status


TEX_REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def tex(value: Any) -> str:
    return "".join(TEX_REPLACEMENTS.get(char, char) for char in str(value))


_CHINESE_NUMBERS = "零一二三四五六七八九"


def _question_label(question_id: Any, index: int) -> str:
    """将内部问题编号转换为摘要中面向读者的问题标签。"""
    value = str(question_id).strip()
    if value.startswith("问题"):
        return value
    match = re.fullmatch(r"(?:q|question)[_-]?(\d+)", value, flags=re.IGNORECASE)
    if match:
        number = int(match.group(1))
        if 0 < number < len(_CHINESE_NUMBERS):
            return f"问题{_CHINESE_NUMBERS[number]}"
    return value or f"问题{_CHINESE_NUMBERS[index + 1] if index + 1 < len(_CHINESE_NUMBERS) else index + 1}"


def _strip_sentence_end(value: Any) -> str:
    return str(value).strip().rstrip("。；; ")


def _strip_subject_prefix(value: Any) -> str:
    text = _strip_sentence_end(value)
    for prefix in ("本文", "本研究", "本项目"):
        if text.startswith(prefix):
            return text[len(prefix):].lstrip("：:，, ")
    return text


def _dedupe(items: list[str]) -> list[str]:
    result: list[str] = []
    for item in items:
        if item and item not in result:
            result.append(item)
    return result


def _model_names_for_question(question_id: str, models: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for model in models:
        if question_id not in model.get("question_ids", []):
            continue
        names.append(str(model.get("name") or model["model_id"]))
    return _dedupe(names)


def _method_names_for_question(
    question_id: str,
    models: list[dict[str, Any]],
    algorithms: list[dict[str, Any]],
) -> list[str]:
    model_ids = {
        model["model_id"]
        for model in models
        if question_id in model.get("question_ids", [])
    }
    method_names = [
        str(algorithm.get("name") or algorithm["algorithm_id"])
        for algorithm in algorithms
        if algorithm.get("model_id") in model_ids
    ]
    if method_names:
        return _dedupe(method_names)

    fallback: list[str] = []
    for model in models:
        if question_id not in model.get("question_ids", []):
            continue
        method = _strip_sentence_end(model.get("abstract_method", ""))
        for prefix in ("采用", "使用", "通过"):
            if method.startswith(prefix):
                method = method[len(prefix):].lstrip("：:，, ")
                break
        if method:
            fallback.append(method)
    return _dedupe(fallback)


def _answer_summary(answer: dict[str, Any]) -> str:
    parts = [_strip_sentence_end(answer.get("answer_text", ""))]
    for item in answer.get("key_values", []):
        value = f"{item['label']}为 {item['value']}"
        if item.get("unit"):
            value += f" {item['unit']}"
        parts.append(value)
    return "；".join(part for part in parts if part)


def _build_abstract(
    paper_req: dict[str, Any],
    questions: list[dict[str, Any]],
    models: list[dict[str, Any]],
    algorithms: list[dict[str, Any]],
    answers: dict[str, dict[str, Any]],
) -> str:
    """按“总体路线—逐问交付—关键词”结构生成摘要。"""
    background = _strip_sentence_end(paper_req.get("background_text") or "研究对象相关问题")
    purpose = _strip_subject_prefix(paper_req.get("abstract_purpose") or "完成各子问题求解并验证结果")
    framework_names = _dedupe(
        [str(model.get("name") or model["model_id"]) for model in models]
    )
    framework = "--".join(framework_names) or "各问题对应模型"

    lines = [
        r"\begin{abstract}",
        r"\setlength{\parindent}{2em}",
        r"\setlength{\parskip}{0pt}",
        "",
        f"针对{tex(background)}，本文以{tex(purpose)}为目标，构建{tex(framework)}的综合建模框架。",
        "",
    ]
    for index, question in enumerate(questions):
        question_id = str(question["question_id"])
        model_text = "、".join(_model_names_for_question(question_id, models)) or "相应数学模型"
        method_text = "、".join(_method_names_for_question(question_id, models, algorithms)) or "相应求解方法"
        answer = answers.get(question_id, {})
        lines += [
            r"\problemsummary",
            f"{{{tex(_question_label(question_id, index))}}}",
            f"{{{tex(_strip_sentence_end(question.get('task', '')))}}}",
            f"{{{tex(model_text)}}}",
            f"{{{tex(method_text)}}}",
            f"{{{tex(_answer_summary(answer))}}}",
            "",
        ]
    keywords = "；".join(tex(item) for item in paper_req.get("keywords", []))
    lines += [r"\end{abstract}", "", r"\noindent\textbf{关键词：}" + keywords, ""]
    return "\n".join(lines)


def _write_result_table(csv_path: Path, output_path: Path, output_id: str, title: str) -> None:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        rows = list(reader)
    if len(rows) < 2:
        raise PipelineError("paper", [f"结果表没有数据: {csv_path}"], return_to="code_hand")
    columns = len(rows[0])
    lines = [
        r"\begin{table}[htbp]",
        r"  \centering",
        f"  \\caption{{{tex(title)}}}",
        f"  \\label{{tab:{output_id}}}",
        "  \\begin{tabular}{" + "c" * columns + "}",
        r"    \toprule",
        "    " + " & ".join(tex(item) for item in rows[0]) + r" \\",
        r"    \midrule",
    ]
    lines += ["    " + " & ".join(tex(item) for item in row) + r" \\" for row in rows[1:]]
    lines += [r"    \bottomrule", r"  \end{tabular}", r"\end{table}"]
    atomic_write_text(output_path, "\n".join(lines) + "\n")


def _write_bib(path: Path, references: list[dict[str, Any]]) -> list[str]:
    keys: list[str] = []
    blocks: list[str] = []
    for ref in references:
        key = ref["key"]
        keys.append(key)
        fields = ref.get("fields", {})
        lines = [f"@{ref.get('type', 'article')}{{{key},"]
        for name, value in fields.items():
            safe_value = str(value).replace("{", "").replace("}", "")
            lines.append(f"  {name} = {{{safe_value}}},")
        lines.append("}")
        blocks.append("\n".join(lines))
    atomic_write_text(path, "\n\n".join(blocks) + ("\n" if blocks else ""))
    return keys


def build_paper(task_root: Path) -> Path:
    task_root = task_root.resolve()
    if load_yaml(task_root / "code_stage" / "result_review.yaml").get("status") != "passed":
        raise PipelineError("paper", ["结果审查未通过，禁止撰写事实性论文"], return_to="code_hand")
    figure_manifest = load_yaml(task_root / "figure_stage" / "figure_manifest.yaml")
    if figure_manifest.get("status") != "passed":
        raise PipelineError("paper", ["正式绘图未通过"], return_to="plotting_agent")

    package = task_root / "normalized_package"
    problem = load_yaml(package / "problem_map.yaml")
    models = load_yaml(package / "model_spec.yaml")["models"]
    assumptions = load_yaml(package / "assumptions.yaml")["assumptions"]
    symbols = load_yaml(package / "symbol_table.yaml")["symbols"]
    algorithms = load_yaml(package / "algorithm_spec.yaml")["algorithms"]
    outputs = load_yaml(package / "output_requirements.yaml")["outputs"]
    paper_req = load_yaml(package / "paper_requirements.yaml")
    code_manifest = load_yaml(task_root / "code_stage" / "code_manifest.yaml")
    validation_items = [item for item in code_manifest["diagnostics"] if item.get("diagnostic_type") == "validation"]
    validation = json.loads((task_root / "code_stage" / validation_items[0]["path"]).read_text(encoding="utf-8"))
    answers = {item["question_id"]: item for item in validation["question_answers"]}

    project = task_root / "paper_stage" / "overleaf"
    if project.exists():
        old_manifest = project / "project_manifest.yaml"
        if not old_manifest.exists() or load_yaml(old_manifest).get("package_type") != "overleaf_project":
            raise PipelineError("paper", ["paper_stage/overleaf 已存在且不是流水线生成目录，拒绝覆盖"], return_to="user")
        shutil.rmtree(project)
    for directory in ("sections", "figures", "tables", "source_code", "results"):
        (project / directory).mkdir(parents=True, exist_ok=True)
    copy_tree_contents(task_root / "code_stage" / "src", project / "source_code" / "src")
    copy_file(task_root / "code_stage" / "requirements.txt", project / "source_code" / "requirements.txt")

    result_records: list[dict[str, Any]] = []
    for output in outputs:
        source = task_root / "code_stage" / output["path"]
        target = project / "results" / source.name
        copy_file(source, target)
        table_path = project / "tables" / f"{output['output_id']}.tex"
        if output["format"] == "csv":
            _write_result_table(source, table_path, output["output_id"], output.get("description") or output["output_id"])
        result_records.append(
            {
                "output_id": output["output_id"],
                "question_id": output["question_id"],
                "source_path": relative_to(source, task_root),
                "source_sha256": sha256_file(source),
                "paper_path": relative_to(target, project),
                "paper_sha256": sha256_file(target),
                "table_path": relative_to(table_path, project) if table_path.exists() else None,
            }
        )

    figure_records: list[dict[str, Any]] = []
    for figure in figure_manifest["figures"]:
        copied_files = []
        for item in figure["files"]:
            source = task_root / item["path"]
            target = project / "figures" / source.name
            copy_file(source, target)
            copied_files.append({"path": relative_to(target, project), "sha256": sha256_file(target), "format": item["format"]})
        figure_records.append(
            {
                "figure_id": figure["figure_id"],
                "question_id": figure["question_id"],
                "source_files": figure["files"],
                "copied_files": copied_files,
            }
        )

    background = tex(paper_req.get("background_text", ""))
    citation_keys = paper_req.get("background_citation_keys", [])
    citation = f"~\\cite{{{','.join(citation_keys)}}}" if citation_keys else ""
    atomic_write_text(
        project / "sections" / "introduction.tex",
        "\\section{问题背景}\n" + (background + citation + "\n" if background else "本节仅整理成果包中已确认的研究背景。\n"),
    )

    problem_lines = [
        r"\section{问题分析与任务重述}",
        "本文按问题顺序整理已确认的任务、输入、交付物和章节接口；不在本节重新选择模型。",
    ]
    output_by_id = {output["output_id"]: output for output in outputs}
    for question in problem["questions"]:
        qid = question["question_id"]
        output_ids = question.get("required_output_ids") or [
            output["output_id"] for output in outputs if output["question_id"] == qid
        ]
        deliverables = [
            str(output_by_id[output_id].get("description") or output_id)
            for output_id in output_ids
            if output_id in output_by_id
        ]
        problem_lines += [
            f"\\subsection{{{tex(qid)}：任务与交付物}}",
            tex(question["task"]),
        ]
        if deliverables:
            problem_lines.append(f"本问交付物包括：{tex('、'.join(deliverables))}。")
    atomic_write_text(project / "sections" / "problem.tex", "\n\n".join(problem_lines) + "\n")

    model_lines = [r"\section{模型假设与符号说明}", r"\subsection{模型假设}", r"\begin{enumerate}"]
    model_lines += [f"  \\item {tex(item['statement'])}" for item in assumptions]
    model_lines += [r"\end{enumerate}", r"\subsection{符号说明}", r"\begin{table}[htbp]", r"\centering", r"\caption{主要符号与单位}", r"\label{tab:symbols}", r"\begin{tabular}{ccc}", r"\toprule", "符号 & 含义 & 单位 " + "\\\\", r"\midrule"]
    model_lines += [f"${item['latex']}$ & {tex(item['meaning'])} & {tex(item['unit'])} \\\\" for item in symbols]
    model_lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    for model in models:
        model_lines.append(f"\\subsection{{{tex(model.get('name') or model['model_id'])}}}")
        for objective in model.get("objectives", []):
            model_lines.append(tex(objective["statement"]))
            if objective.get("latex"):
                model_lines += [r"\begin{equation}", objective["latex"], f"\\label{{eq:{objective['objective_id']}}}", r"\end{equation}"]
                model_lines.append(f"目标表达见式~\\eqref{{eq:{objective['objective_id']}}}。")
        for formula in model.get("formulas", []):
            model_lines += [r"\begin{equation}", formula["latex"], f"\\label{{eq:{formula['formula_id']}}}", r"\end{equation}"]
            model_lines.append(f"式~\\eqref{{eq:{formula['formula_id']}}} 与标准化成果包中的已确认公式一致。")
        for constraint in model.get("constraints", []):
            model_lines += [r"\begin{equation}", constraint["latex"], f"\\label{{eq:{constraint['constraint_id']}}}", r"\end{equation}"]
            model_lines.append(f"式~\\eqref{{eq:{constraint['constraint_id']}}} 给出对应的已确认约束。")
    atomic_write_text(project / "sections" / "model.tex", "\n".join(model_lines) + "\n")

    algorithm_lines = [r"\section{算法与求解过程}"]
    for algorithm in algorithms:
        algorithm_lines += [f"\\subsection{{{tex(algorithm.get('name') or algorithm['algorithm_id'])}}}", r"\begin{enumerate}"]
        algorithm_lines += [f"  \\item {tex(step['text'])}" for step in algorithm["steps"]]
        algorithm_lines.append(r"\end{enumerate}")
    atomic_write_text(project / "sections" / "algorithm.tex", "\n".join(algorithm_lines) + "\n")

    result_lines = [r"\section{结果分析与验证}"]
    for question in problem["questions"]:
        qid = question["question_id"]
        answer = answers[qid]
        result_lines += [f"\\subsection{{{tex(qid)}：结果分析}}", tex(answer["answer_text"])]
        for item in answer.get("key_values", []):
            result_lines.append(f"{tex(item['label'])}为 {tex(item['value'])} {tex(item.get('unit', ''))}。")
        for output in outputs:
            if output["question_id"] == qid and output["format"] == "csv":
                result_lines.append(f"表~\\ref{{tab:{output['output_id']}}} 给出程序导出的完整结果。")
                result_lines.append(f"\\input{{tables/{output['output_id']}.tex}}")
        for figure in figure_manifest["figures"]:
            if figure["question_id"] != qid:
                continue
            pdf_file = next(item for item in figure["files"] if item["format"] == "pdf")
            basename = Path(pdf_file["path"]).name
            result_lines += [
                r"\begin{figure}[htbp]",
                r"  \centering",
                f"  \\includegraphics[width=0.75\\textwidth]{{figures/{basename}}}",
                f"  \\caption{{{tex(figure.get('caption') or figure.get('title') or figure['figure_id'])}}}",
                f"  \\label{{fig:{figure['figure_id']}}}",
                r"\end{figure}",
                f"图~\\ref{{fig:{figure['figure_id']}}} 使用审核通过的结果文件绘制。",
            ]
    result_lines += [r"\subsection{验证与边界}"]
    result_lines += [tex(item.get("statement") or f"约束 {item.get('constraint_id')} 已通过。") for item in validation["constraint_checks"]]
    atomic_write_text(project / "sections" / "results.tex", "\n".join(result_lines) + "\n")

    conclusion_lines = [r"\section{结论与模型检验}", r"\subsection{逐问结论回收}"]
    conclusion_lines += [f"\\paragraph{{{tex(qid)}}} {tex(answer['answer_text'])}" for qid, answer in answers.items()]
    limitations = paper_req.get("limitations", [])
    if limitations:
        conclusion_lines += [r"\subsection{适用边界}", r"\begin{itemize}"] + [f"\\item {tex(item)}" for item in limitations] + [r"\end{itemize}"]
    atomic_write_text(project / "sections" / "conclusion.tex", "\n".join(conclusion_lines) + "\n")

    source_files = sorted((project / "source_code" / "src").rglob("*.py"))
    appendix_lines = [r"\appendix", r"\section{核心代码}"]
    for source in source_files:
        appendix_lines.append(f"\\lstinputlisting[language=Python,caption={{{tex(source.name)}}}]{{{relative_to(source, project)}}}")
    atomic_write_text(project / "sections" / "appendix.tex", "\n".join(appendix_lines) + "\n")

    bib_keys = _write_bib(project / "references.bib", paper_req["references"])
    main = r"""\documentclass[UTF8,a4paper,12pt]{ctexart}
\usepackage[margin=2.5cm]{geometry}
\usepackage{amsmath,amssymb,booktabs,caption,graphicx,float,xcolor,listings,hyperref}
\graphicspath{{figures/}}
\hypersetup{hidelinks}
\captionsetup[figure]{skip=4pt}
\renewcommand{\arraystretch}{1.22}
\setlength{\parindent}{2em}
\setlength{\parskip}{0.25em}
\renewcommand{\thesection}{\chinese{section}}
\renewcommand{\thesubsection}{\arabic{section}.\arabic{subsection}}
\renewcommand{\thesubsubsection}{\arabic{section}.\arabic{subsection}.\arabic{subsubsection}}
\renewcommand{\topfraction}{0.9}
\renewcommand{\bottomfraction}{0.8}
\renewcommand{\textfraction}{0.08}
\renewcommand{\floatpagefraction}{0.75}
\setcounter{topnumber}{3}
\setcounter{bottomnumber}{2}
\setcounter{totalnumber}{5}
\renewcommand{\abstractname}{\large\bfseries 摘要}
\newcommand{\problemsummary}[5]{%%
\par\noindent
\textbf{针对#1：}
针对#2，建立#3。采用#4，得到#5。
}
\lstdefinestyle{modelcode}{
  basicstyle=\ttfamily\footnotesize,
  keywordstyle=\color{blue!70!black},
  commentstyle=\color{green!45!black},
  stringstyle=\color{purple},
  numbers=left,
  numberstyle=\tiny,
  numbersep=8pt,
  frame=tb,
  breaklines=true,
  breakatwhitespace=false,
  keepspaces=true,
  showstringspaces=false,
  columns=fullflexible
}
\lstset{style=modelcode}
\title{%s}
\author{%s}
\date{}
\begin{document}
\maketitle
\input{sections/abstract.tex}
\input{sections/introduction.tex}
\input{sections/problem.tex}
\input{sections/model.tex}
\input{sections/algorithm.tex}
\input{sections/results.tex}
\input{sections/conclusion.tex}
%s
\input{sections/appendix.tex}
\end{document}
""" % (
        tex(paper_req["title"]),
        r" \and ".join(tex(item) for item in paper_req["authors"]),
        "\\bibliographystyle{plain}\n\\bibliography{references}" if bib_keys else "",
    )
    atomic_write_text(project / "main.tex", main)

    # 摘要必须在其他章节和真实结果均落盘后最后生成。
    abstract_text = _build_abstract(paper_req, problem["questions"], models, algorithms, answers)
    atomic_write_text(project / "sections" / "abstract.tex", abstract_text)

    project_files = sorted(relative_to(path, project) for path in project.rglob("*") if path.is_file())
    manifest_path = project / "project_manifest.yaml"
    dump_yaml(
        manifest_path,
        {
            "protocol_version": "1.0",
            "package_type": "overleaf_project",
            "latex_class": "ctexart",
            "latex_engine": "xelatex",
            "format": "tex",
            "main_file": "main.tex",
            "primary_document_format": "tex",
            "required_extension": ".tex",
            "tex_only": True,
            "compiled_pdf_is_delivery": False,
            "official_pdf_included": False,
            "abstract_generated_last": True,
            "question_ids": [item["question_id"] for item in problem["questions"]],
            "formula_ids": [formula["formula_id"] for model in models for formula in model["formulas"]],
            "result_records": result_records,
            "figure_records": figure_records,
            "section_files": sorted(relative_to(path, project) for path in (project / "sections").glob("*.tex")),
            "source_manifests": {
                "normalized": "normalized_package/project_manifest.yaml",
                "code": "code_stage/code_manifest.yaml",
                "figures": "figure_stage/figure_manifest.yaml",
            },
            "files": project_files,
            "status": "draft_pending_checks",
        },
    )
    write_stage_status(
        task_root,
        "paper",
        "passed",
        inputs=[package / "paper_requirements.yaml", task_root / "code_stage" / "result_review.yaml", task_root / "figure_stage" / "figure_manifest.yaml"],
        outputs=[project / "main.tex", manifest_path, *project.rglob("*.tex")],
    )
    return project
