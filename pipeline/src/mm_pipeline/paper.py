from __future__ import annotations

import csv
import json
import re
import shutil
from pathlib import Path
from typing import Any

from .common import PipelineError, atomic_write_text, copy_file, copy_tree_contents, dump_yaml, load_yaml, relative_to, sha256_file, write_stage_status
from .reference_policy import validate_reference_config
from .section_plan import analyze_section_plan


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
_STRONG_CLAIM_PATTERN = re.compile(
    r"全局最优|严格最优|充分证明|完全符合|高度可靠|准确可靠|显著优于|"
    r"具有(?:很高|较强|高度)的?(?:准确率|稳定性|可靠性)|预测准确率很高"
)
_PIPELINE_LANGUAGE = (
    "与成果包中的公式一致",
    "使用审核通过的结果文件绘制",
    "由系统自动生成图表",
    "经过代码计算得到如下结果",
    "根据程序运行结果可知",
)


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


def _section_title(plan: list[dict[str, Any]], kind: str, default: str) -> str:
    for item in plan:
        if item.get("enabled", True) and item.get("kind") == kind:
            return str(item.get("title") or default)
    return default


def _section_of_kind(plan: list[dict[str, Any]], kind: str) -> dict[str, Any] | None:
    return next((item for item in plan if item.get("kind") == kind), None)


def _shared_context_lines(
    assumptions: list[dict[str, Any]], symbols: list[dict[str, Any]]
) -> list[str]:
    lines = [r"\subsection{模型假设与符号说明}", r"\paragraph{模型假设}", r"\begin{enumerate}"]
    lines += [f"  \\item {tex(item['statement'])}" for item in assumptions]
    lines += [
        r"\end{enumerate}",
        r"\paragraph{主要符号}",
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{主要符号与单位}",
        r"\label{tab:symbols}",
        r"\begin{tabular}{ccc}",
        r"\toprule",
        "符号 & 含义 & 单位 " + "\\\\",
        r"\midrule",
    ]
    lines += [
        f"${item['latex']}$ & {tex(item['meaning'])} & {tex(item['unit'])} \\\\"
        for item in symbols
    ]
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return lines


def _model_lines(model: dict[str, Any], *, subsection: bool = True) -> list[str]:
    lines: list[str] = []
    heading = tex(model.get("name") or model["model_id"])
    if subsection:
        lines.append(f"\\subsection{{{heading}}}")
    if model.get("purpose"):
        lines.append(tex(model["purpose"]))
    for objective in model.get("objectives", []):
        lines.append(tex(objective["statement"]))
        if objective.get("latex"):
            lines += [r"\begin{equation}", objective["latex"], f"\\label{{eq:{objective['objective_id']}}}", r"\end{equation}"]
            if objective.get("explanation"):
                lines.append(tex(objective["explanation"]))
    for formula in model.get("formulas", []):
        purpose = formula.get("purpose") or formula.get("definition") or formula.get("derivation_summary")
        if purpose:
            lines.append(tex(purpose))
        lines += [r"\begin{equation}", formula["latex"], f"\\label{{eq:{formula['formula_id']}}}", r"\end{equation}"]
        if formula.get("explanation"):
            lines.append(tex(formula["explanation"]))
        if formula.get("output_interface"):
            lines.append(tex(formula["output_interface"]))
    for constraint in model.get("constraints", []):
        if constraint.get("purpose"):
            lines.append(tex(constraint["purpose"]))
        lines += [r"\begin{equation}", constraint["latex"], f"\\label{{eq:{constraint['constraint_id']}}}", r"\end{equation}"]
        if constraint.get("explanation"):
            lines.append(tex(constraint["explanation"]))
    return lines


def _algorithm_lines(algorithm: dict[str, Any], *, subsection: bool = True) -> list[str]:
    lines: list[str] = []
    if subsection:
        lines.append(f"\\subsection{{{tex(algorithm.get('name') or algorithm['algorithm_id'])}}}")
    if algorithm.get("purpose"):
        lines.append(tex(algorithm["purpose"]))
    if algorithm.get("input"):
        lines.append("输入为：" + tex(algorithm["input"]) + "。")
    lines.append(r"\begin{enumerate}")
    lines += [f"  \\item {tex(step['text'])}" for step in algorithm["steps"]]
    lines.append(r"\end{enumerate}")
    if algorithm.get("stopping_condition"):
        lines.append("停止条件为：" + tex(algorithm["stopping_condition"]) + "。")
    if algorithm.get("output"):
        lines.append("输出为：" + tex(algorithm["output"]) + "。")
    return lines


def _claim_and_content_report(
    paper_req: dict[str, Any],
    answers: dict[str, dict[str, Any]],
    models: list[dict[str, Any]],
    algorithms: list[dict[str, Any]],
    verification: dict[str, Any],
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    checks_by_id = {item["check_id"]: item for item in verification.get("checks", [])}
    statuses = {check_id: item["status"] for check_id, item in checks_by_id.items()}
    strong_strengths = {"global_optimum", "high_reliability", "significant_superiority"}
    required_evidence_types = {
        "global_optimum": "optimality_certificate",
        "high_reliability": "reliability_validation",
        "significant_superiority": "statistical_significance",
    }
    verified_strong_claims: dict[str, list[str]] = {}
    for claim in paper_req.get("claims", []):
        evidence_ids = claim.get("evidence_check_ids", [])
        evidence_statuses = [statuses.get(item, "unverified") for item in evidence_ids]
        fully_verified = bool(evidence_ids) and all(item == "verified" for item in evidence_statuses)
        is_strong = claim.get("strength") in strong_strengths
        required_evidence_type = required_evidence_types.get(str(claim.get("strength")))
        has_required_evidence_type = any(
            checks_by_id.get(check_id, {}).get("evidence_type") == required_evidence_type
            for check_id in evidence_ids
        )
        if _STRONG_CLAIM_PATTERN.search(str(claim.get("text") or "")) and not is_strong:
            errors.append(f"结论 {claim['claim_id']} 的文本属于强声明，但 strength 未按强声明登记")
        if is_strong and not fully_verified:
            errors.append(f"强结论 {claim['claim_id']} 缺少全部独立验证证据")
        elif is_strong and not has_required_evidence_type:
            errors.append(
                f"强结论 {claim['claim_id']} 缺少 {required_evidence_type} 类型的针对性证据"
            )
        elif is_strong:
            verified_strong_claims.setdefault(str(claim.get("question_id")), []).append(
                str(claim.get("text") or "").strip().rstrip("。；; ")
            )
        elif not fully_verified:
            warnings.append(f"结论 {claim['claim_id']} 尚未完全验证，应在正文限定证据范围")
    for question_id, answer in answers.items():
        answer_text = str(answer.get("answer_text") or "")
        if _STRONG_CLAIM_PATTERN.search(answer_text):
            registered = verified_strong_claims.get(str(question_id), [])
            if not any(text and text in answer_text for text in registered):
                errors.append(f"问题 {question_id} 的答案含强结论，但没有逐项登记并验证的强声明")
    for model in models:
        for formula in model.get("formulas", []):
            if not any(formula.get(key) for key in ("purpose", "definition", "derivation_summary")):
                warnings.append(f"公式 {formula['formula_id']} 缺少用途、定义或推导接口")
            if not formula.get("explanation"):
                warnings.append(f"公式 {formula['formula_id']} 缺少数学或现实含义说明")
    for algorithm in algorithms:
        for field in ("purpose", "input", "output"):
            if not algorithm.get(field):
                warnings.append(f"算法 {algorithm['algorithm_id']} 缺少 {field} 写作接口")
    all_text = "\n".join(
        [str(item.get("answer_text") or "") for item in answers.values()]
        + [str(item.get("text") or "") for item in paper_req.get("claims", [])]
    )
    for phrase in _PIPELINE_LANGUAGE:
        if phrase in all_text:
            errors.append(f"论文内容含内部流水线表达：{phrase}")
    return {
        "status": "failed" if errors else "passed_with_warnings" if warnings else "passed",
        "verification_status": verification.get("overall_status"),
        "errors": errors,
        "warnings": warnings,
    }


def _question_solution_lines(
    section: dict[str, Any],
    scope: dict[str, list[str]],
    questions: list[dict[str, Any]],
    models: list[dict[str, Any]],
    algorithms: list[dict[str, Any]],
    answers: dict[str, dict[str, Any]],
    outputs: list[dict[str, Any]],
    figure_manifest: dict[str, Any],
    claims: list[dict[str, Any]],
    assumptions: list[dict[str, Any]],
    symbols: list[dict[str, Any]],
    include_shared_context: bool,
) -> list[str]:
    selected_questions = set(scope.get("question_ids", []))
    remaining_models = set(scope.get("model_ids", []))
    remaining_algorithms = set(scope.get("algorithm_ids", []))
    lines = [f"\\section{{{tex(section['title'])}}}"]
    if include_shared_context:
        lines += _shared_context_lines(assumptions, symbols)
    for question in questions:
        qid = str(question["question_id"])
        if qid not in selected_questions:
            continue
        lines += [f"\\subsection{{{tex(qid)}：任务与结果}}", tex(question["task"])]
        question_models = [
            model
            for model in models
            if qid in model.get("question_ids", [])
            and model["model_id"] in remaining_models
        ]
        for model in question_models:
            lines += _model_lines(model)
            remaining_models.discard(model["model_id"])
        for algorithm in algorithms:
            if (
                algorithm["algorithm_id"] in remaining_algorithms
                and qid
                in next(
                    (
                        model.get("question_ids", [])
                        for model in models
                        if model["model_id"] == algorithm.get("model_id")
                    ),
                    [],
                )
            ):
                lines += _algorithm_lines(algorithm)
                remaining_algorithms.discard(algorithm["algorithm_id"])
        answer = answers[qid]
        lines += [r"\subsection{结果分析}", tex(answer["answer_text"])]
        lines += [
            tex(claim["text"])
            for claim in claims
            if str(claim.get("question_id")) == qid
        ]
        for output in outputs:
            if output["question_id"] == qid and output["format"] == "csv":
                lines += [
                    f"表~\\ref{{tab:{output['output_id']}}} 列出{tex(output.get('description') or '对应结果')}。",
                    f"\\input{{tables/{output['output_id']}.tex}}",
                ]
        for figure in figure_manifest.get("figures", []):
            if figure["question_id"] != qid:
                continue
            pdf_file = next(item for item in figure["files"] if item["format"] == "pdf")
            basename = Path(pdf_file["path"]).name
            lines += [
                r"\begin{figure}[htbp]",
                r"  \centering",
                f"  \\includegraphics[width=0.75\\textwidth]{{figures/{basename}}}",
                f"  \\caption{{{tex(figure.get('caption') or figure.get('title') or figure['figure_id'])}}}",
                f"  \\label{{fig:{figure['figure_id']}}}",
                r"\end{figure}",
            ]
    return lines


def _scan_generated_content(section_files: list[Path], report: dict[str, Any]) -> None:
    text = "\n\n".join(
        path.read_text(encoding="utf-8") for path in sorted(section_files)
    )
    for phrase in _PIPELINE_LANGUAGE:
        if phrase in text and f"论文内容含内部流水线表达：{phrase}" not in report["errors"]:
            report["errors"].append(f"论文内容含内部流水线表达：{phrase}")
    prose_paragraphs: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        cleaned = re.sub(r"\\[A-Za-z]+(?:\[[^]]*\])?(?:\{[^}]*\})?", "", paragraph)
        cleaned = re.sub(r"\s+", "", cleaned)
        if len(cleaned) >= 20:
            prose_paragraphs.append(cleaned)
    prefixes: dict[str, int] = {}
    for paragraph in prose_paragraphs:
        prefix = paragraph[:12]
        prefixes[prefix] = prefixes.get(prefix, 0) + 1
    repeated = sorted(prefix for prefix, count in prefixes.items() if count >= 3)
    if repeated:
        report["warnings"].append("多个正文段落使用相同开头：" + "、".join(repeated[:5]))
    pattern_counts = {
        "针对—建立": len(re.findall(r"针对.{0,60}建立", text)),
        "采用—得到": len(re.findall(r"采用.{0,60}得到", text)),
    }
    for label, count in pattern_counts.items():
        if count >= 3:
            report["warnings"].append(f"疑似模板句式“{label}”重复 {count} 次")
    report["status"] = "failed" if report["errors"] else "passed_with_warnings" if report["warnings"] else "passed"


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
            f"\\noindent\\textbf{{{tex(_question_label(question_id, index))}：}}"
            f"{tex(_strip_sentence_end(question.get('task', '')))}。"
            f"模型表达采用{tex(model_text)}，求解环节使用{tex(method_text)}。"
            f"{tex(_answer_summary(answer))}",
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
        lines.append(f"  sourcekind = {{{ref['source_kind']}}},")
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
    reference_errors = validate_reference_config(paper_req)
    if reference_errors:
        raise PipelineError("paper", reference_errors, return_to="paper_hand")
    code_manifest = load_yaml(task_root / "code_stage" / "code_manifest.yaml")
    validation_items = [item for item in code_manifest["diagnostics"] if item.get("diagnostic_type") == "validation"]
    validation = json.loads((task_root / "code_stage" / validation_items[0]["path"]).read_text(encoding="utf-8"))
    answers = {item["question_id"]: item for item in validation["question_answers"]}
    verification = load_yaml(task_root / "code_stage" / "verification_summary.yaml")
    section_plan = [item for item in paper_req["section_plan"] if item.get("enabled", True)]
    plan_analysis = analyze_section_plan(section_plan, problem["questions"], models, algorithms)
    if plan_analysis["errors"]:
        raise PipelineError("paper", plan_analysis["errors"], return_to="paper_hand")
    section_scopes = plan_analysis["scopes"]
    context_owner = next(
        (
            str(section["section_id"])
            for section in section_plan
            if section.get("kind") in {"model", "question_solution"}
        ),
        None,
    )
    content_report = _claim_and_content_report(paper_req, answers, models, algorithms, verification)
    if content_report["errors"]:
        raise PipelineError("paper", content_report["errors"], return_to="paper_hand")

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
    copy_file(
        task_root / "code_stage" / "verification_summary.yaml",
        project / "results" / "verification_summary.yaml",
    )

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

    output_by_id = {output["output_id"]: output for output in outputs}
    introduction_section = _section_of_kind(section_plan, "introduction")
    if introduction_section:
        background = tex(paper_req.get("background_text", ""))
        citation_keys = paper_req.get("background_citation_keys", [])
        citation = f"~\\cite{{{','.join(citation_keys)}}}" if citation_keys else ""
        atomic_write_text(
            project / "sections" / "introduction.tex",
            f"\\section{{{tex(introduction_section['title'])}}}\n"
            + (background + citation + "\n" if background else ""),
        )

    problem_section = _section_of_kind(section_plan, "problem_analysis")
    if problem_section:
        scope = section_scopes[str(problem_section["section_id"])]
        selected_questions = set(scope["question_ids"])
        problem_lines = [f"\\section{{{tex(problem_section['title'])}}}"]
        for question in problem["questions"]:
            qid = str(question["question_id"])
            if qid not in selected_questions:
                continue
            output_ids = question.get("required_output_ids") or [
                output["output_id"] for output in outputs if output["question_id"] == qid
            ]
            deliverables = [
                str(output_by_id[output_id].get("description") or output_id)
                for output_id in output_ids
                if output_id in output_by_id
            ]
            problem_lines += [f"\\subsection{{{tex(qid)}：任务与交付物}}", tex(question["task"])]
            if deliverables:
                problem_lines.append(f"本问交付物包括：{tex('、'.join(deliverables))}。")
        atomic_write_text(project / "sections" / "problem.tex", "\n\n".join(problem_lines) + "\n")

    model_section = _section_of_kind(section_plan, "model")
    if model_section:
        scope = section_scopes[str(model_section["section_id"])]
        selected_models = set(scope["model_ids"])
        model_lines = [f"\\section{{{tex(model_section['title'])}}}"]
        if str(model_section["section_id"]) == context_owner:
            model_lines += _shared_context_lines(assumptions, symbols)
        for model in models:
            if model["model_id"] in selected_models:
                model_lines += _model_lines(model)
        atomic_write_text(project / "sections" / "model.tex", "\n".join(model_lines) + "\n")

    algorithm_section = _section_of_kind(section_plan, "algorithm")
    if algorithm_section:
        scope = section_scopes[str(algorithm_section["section_id"])]
        selected_algorithms = set(scope["algorithm_ids"])
        algorithm_lines = [f"\\section{{{tex(algorithm_section['title'])}}}"]
        for algorithm in algorithms:
            if algorithm["algorithm_id"] in selected_algorithms:
                algorithm_lines += _algorithm_lines(algorithm)
        atomic_write_text(project / "sections" / "algorithm.tex", "\n".join(algorithm_lines) + "\n")

    results_section = _section_of_kind(section_plan, "results")
    if results_section:
        scope = section_scopes[str(results_section["section_id"])]
        selected_questions = set(scope["question_ids"])
        result_lines = [f"\\section{{{tex(results_section['title'])}}}"]
        for question in problem["questions"]:
            qid = str(question["question_id"])
            if qid not in selected_questions:
                continue
            answer = answers[qid]
            result_lines += [f"\\subsection{{{tex(qid)}：结果分析}}", tex(answer["answer_text"])]
            result_lines += [
                tex(claim["text"])
                for claim in paper_req.get("claims", [])
                if str(claim.get("question_id")) == qid
            ]
            for item in answer.get("key_values", []):
                result_lines.append(f"{tex(item['label'])}为 {tex(item['value'])} {tex(item.get('unit', ''))}。")
            for output in outputs:
                if output["question_id"] == qid and output["format"] == "csv":
                    result_lines += [
                        f"表~\\ref{{tab:{output['output_id']}}} 列出{tex(output.get('description') or '对应结果')}。",
                        f"\\input{{tables/{output['output_id']}.tex}}",
                    ]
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
                ]
        result_lines += [r"\subsection{验证状态与结论边界}"]
        verified_count = len(verification.get("verified_items", []))
        partial_count = len(verification.get("partially_verified_items", []))
        unverified_count = len(verification.get("unverified_items", []))
        result_lines.append(
            f"独立复核共确认 {verified_count} 项；部分验证 {partial_count} 项；尚未验证 {unverified_count} 项。"
        )
        if verification.get("overall_status") != "verified":
            result_lines.append("因此，正文结论仅限于已有结果和已完成验证能够支持的范围。")
        atomic_write_text(project / "sections" / "results.tex", "\n".join(result_lines) + "\n")

    conclusion_section = _section_of_kind(section_plan, "conclusion")
    if conclusion_section:
        scope = section_scopes[str(conclusion_section["section_id"])]
        selected_questions = set(scope["question_ids"])
        conclusion_lines = [f"\\section{{{tex(conclusion_section['title'])}}}", r"\subsection{逐问结论回收}"]
        conclusion_lines += [
            f"\\paragraph{{{tex(qid)}}} {tex(answer['answer_text'])}"
            for qid, answer in answers.items()
            if str(qid) in selected_questions
        ]
        limitations = paper_req.get("limitations", [])
        if limitations:
            conclusion_lines += [r"\subsection{适用边界}", r"\begin{itemize}"]
            conclusion_lines += [f"\\item {tex(item)}" for item in limitations]
            conclusion_lines += [r"\end{itemize}"]
        atomic_write_text(project / "sections" / "conclusion.tex", "\n".join(conclusion_lines) + "\n")

    appendix_section = _section_of_kind(section_plan, "appendix")
    if appendix_section:
        source_files = sorted((project / "source_code" / "src").rglob("*.py"))
        appendix_lines = [r"\appendix", f"\\section{{{tex(appendix_section['title'])}}}"]
        for source in source_files:
            appendix_lines.append(
                f"\\lstinputlisting[language=Python,caption={{{tex(source.name)}}}]{{{relative_to(source, project)}}}"
            )
        atomic_write_text(project / "sections" / "appendix.tex", "\n".join(appendix_lines) + "\n")

    bib_keys = _write_bib(project / "references.bib", paper_req["references"])
    canonical_files = {
        "abstract": "sections/abstract.tex",
        "introduction": "sections/introduction.tex",
        "problem_analysis": "sections/problem.tex",
        "model": "sections/model.tex",
        "algorithm": "sections/algorithm.tex",
        "results": "sections/results.tex",
        "conclusion": "sections/conclusion.tex",
        "appendix": "sections/appendix.tex",
    }
    include_lines: list[str] = []
    included_section_files: list[Path] = []
    for index, section in enumerate(section_plan, start=1):
        kind = section["kind"]
        if kind == "question_solution":
            safe_id = re.sub(r"[^A-Za-z0-9_-]+", "_", str(section["section_id"])).strip("_") or f"question_{index}"
            relative = f"sections/{index:02d}_{safe_id}.tex"
            lines = _question_solution_lines(
                section,
                section_scopes[str(section["section_id"])],
                problem["questions"],
                models,
                algorithms,
                answers,
                outputs,
                figure_manifest,
                paper_req.get("claims", []),
                assumptions,
                symbols,
                str(section["section_id"]) == context_owner,
            )
            atomic_write_text(project / relative, "\n".join(lines) + "\n")
        else:
            relative = canonical_files[kind]
        if kind == "appendix" and bib_keys:
            include_lines += [r"\bibliographystyle{plain}", r"\bibliography{references}"]
        include_lines.append(f"\\input{{{relative}}}")
        included_section_files.append(project / relative)
    body_includes = "\n".join(include_lines)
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
%s
\end{document}
""" % (
        tex(paper_req["title"]),
        r" \and ".join(tex(item) for item in paper_req["authors"]),
        body_includes,
    )
    atomic_write_text(project / "main.tex", main)

    # 摘要必须在其他章节和真实结果均落盘后最后生成。
    abstract_text = _build_abstract(paper_req, problem["questions"], models, algorithms, answers)
    atomic_write_text(project / "sections" / "abstract.tex", abstract_text)
    _scan_generated_content(included_section_files, content_report)
    dump_yaml(project / "content_check_report.yaml", content_report)
    if content_report["errors"]:
        raise PipelineError("paper", content_report["errors"], return_to="paper_hand")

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
            "section_plan": section_plan,
            "section_plan_analysis": {
                "status": plan_analysis["status"],
                "covered_question_ids": plan_analysis["covered_question_ids"],
                "presented_model_ids": plan_analysis["presented_model_ids"],
                "presented_algorithm_ids": plan_analysis["presented_algorithm_ids"],
                "scopes": section_scopes,
            },
            "content_check": {
                "status": content_report["status"],
                "report": "content_check_report.yaml",
            },
            "verification": {
                "status": verification["overall_status"],
                "source": "results/verification_summary.yaml",
            },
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
        outputs=[project / "main.tex", manifest_path, project / "content_check_report.yaml", *project.rglob("*.tex")],
    )
    return project
