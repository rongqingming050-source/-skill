from __future__ import annotations

from typing import Any


def analyze_section_plan(
    sections: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    models: list[dict[str, Any]],
    algorithms: list[dict[str, Any]],
) -> dict[str, Any]:
    """Resolve what each enabled section owns and reject missing or duplicated content."""
    errors: list[str] = []
    question_ids = {str(item["question_id"]) for item in questions}
    model_by_id = {str(item["model_id"]): item for item in models}
    algorithm_by_id = {str(item["algorithm_id"]): item for item in algorithms}
    model_ids = set(model_by_id)
    algorithm_ids = set(algorithm_by_id)
    section_ids = {str(item["section_id"]) for item in sections}
    scopes: dict[str, dict[str, list[str]]] = {}
    seen_models: set[str] = set()
    seen_algorithms: set[str] = set()
    covered_questions: set[str] = set()
    question_owners: dict[str, str] = {}

    for section in sections:
        section_id = str(section["section_id"])
        kind = str(section["kind"])
        selected_questions = set(str(item) for item in section.get("question_ids", []))
        if not selected_questions and kind in {
            "problem_analysis",
            "model",
            "algorithm",
            "results",
            "conclusion",
        }:
            selected_questions = set(question_ids)

        explicit_models = set(str(item) for item in section.get("model_ids", []))
        if explicit_models:
            candidate_models = set(explicit_models)
        elif kind in {"model", "algorithm", "question_solution"}:
            candidate_models = {
                model_id
                for model_id, model in model_by_id.items()
                if selected_questions & {str(item) for item in model.get("question_ids", [])}
            }
        else:
            candidate_models = set()
        for model_id in candidate_models:
            model_questions = {str(item) for item in model_by_id.get(model_id, {}).get("question_ids", [])}
            if selected_questions and model_questions and not (selected_questions & model_questions):
                errors.append(f"论文章节 {section_id} 的模型 {model_id} 不属于该节题号")

        candidate_algorithms = {
            algorithm_id
            for algorithm_id, algorithm in algorithm_by_id.items()
            if str(algorithm.get("model_id")) in candidate_models
        }
        reused_models: set[str] = set()
        reused_algorithms: set[str] = set()
        for reference in (str(item) for item in section.get("reuse", [])):
            if reference in model_ids:
                reused_models.add(reference)
            elif reference in algorithm_ids:
                reused_algorithms.add(reference)
            elif reference in scopes:
                reused_models.update(scopes[reference]["model_ids"])
                reused_algorithms.update(scopes[reference]["algorithm_ids"])
            elif reference in section_ids:
                errors.append(f"论文章节 {section_id} 只能复用位于其前面的章节: {reference}")
            else:
                errors.append(f"论文章节 {section_id} 的 reuse 引用未知对象: {reference}")

        for model_id in reused_models & candidate_models:
            if model_id not in seen_models:
                errors.append(f"论文章节 {section_id} 复用的模型尚未在前文呈现: {model_id}")
        for algorithm_id in reused_algorithms & candidate_algorithms:
            if algorithm_id not in seen_algorithms:
                errors.append(f"论文章节 {section_id} 复用的算法尚未在前文呈现: {algorithm_id}")

        rendered_models = (
            candidate_models - reused_models if kind in {"model", "question_solution"} else set()
        )
        rendered_algorithms = (
            candidate_algorithms - reused_algorithms
            if kind in {"algorithm", "question_solution"}
            else set()
        )
        duplicated_models = sorted(rendered_models & seen_models)
        duplicated_algorithms = sorted(rendered_algorithms & seen_algorithms)
        if duplicated_models:
            errors.append(
                f"论文章节 {section_id} 会重复完整介绍模型，请使用 reuse: {', '.join(duplicated_models)}"
            )
        if duplicated_algorithms:
            errors.append(
                f"论文章节 {section_id} 会重复完整介绍算法，请使用 reuse: {', '.join(duplicated_algorithms)}"
            )

        if kind in {"results", "question_solution"}:
            for question_id in selected_questions:
                if question_id in question_owners:
                    errors.append(
                        f"问题 {question_id} 同时由章节 {question_owners[question_id]} 和 {section_id} 承载结果"
                    )
                else:
                    question_owners[question_id] = section_id
            covered_questions.update(selected_questions)
        seen_models.update(rendered_models)
        seen_algorithms.update(rendered_algorithms)
        scopes[section_id] = {
            "question_ids": sorted(selected_questions),
            "model_ids": sorted(rendered_models),
            "algorithm_ids": sorted(rendered_algorithms),
            "reused_model_ids": sorted(reused_models & candidate_models),
            "reused_algorithm_ids": sorted(reused_algorithms & candidate_algorithms),
        }

    missing_questions = sorted(question_ids - covered_questions)
    if missing_questions:
        errors.append("以下问题没有结果承载章节: " + ", ".join(missing_questions))
    missing_models = sorted(model_ids - seen_models)
    if missing_models:
        errors.append("以下模型没有在论文中呈现: " + ", ".join(missing_models))
    missing_algorithms = sorted(algorithm_ids - seen_algorithms)
    if missing_algorithms:
        errors.append("以下算法没有在论文中呈现: " + ", ".join(missing_algorithms))

    return {
        "status": "failed" if errors else "passed",
        "errors": errors,
        "covered_question_ids": sorted(covered_questions),
        "presented_model_ids": sorted(seen_models),
        "presented_algorithm_ids": sorted(seen_algorithms),
        "scopes": scopes,
    }
