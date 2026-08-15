from __future__ import annotations

import csv
import importlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg", force=True)

from .common import (
    PipelineError,
    atomic_write_text,
    copy_tree_contents,
    create_issue,
    dump_yaml,
    load_yaml,
    relative_to,
    sha256_file,
    utc_now,
    write_stage_status,
)


def _load_dispatcher(script_dir: Path):
    """Load the copied template dispatcher from the isolated figure stage."""
    script_dir = script_dir.resolve()
    if str(script_dir) not in sys.path:
        # Keep the isolated stage directory available because dispatcher.py
        # imports the selected template lazily for each chart type.
        sys.path.insert(0, str(script_dir))
    # Avoid reusing a dispatcher/template module from a previous task in the
    # same Python process; every figure stage must point at its copied files.
    for module_name in {
        "dispatcher", "_style", "line_chart", "grouped_bar", "heatmap", "sensitivity_plot",
        "scatter_fit", "residual_plot", "distribution_box", "spatial_result", "3d_surface",
        "3d_scatter_path", "contour_with_surface", "3d_multi_panel", "3d_geometry",
    }:
        sys.modules.pop(module_name, None)
    importlib.invalidate_caches()
    return importlib.import_module("dispatcher")


def _read_payload(path: Path, format_name: str) -> Any:
    if format_name == "csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        if not rows:
            raise PipelineError("plotting", [f"绘图数据为空: {path}"], return_to="code_hand")
        return rows
    if format_name == "json":
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PipelineError("plotting", [f"绘图 JSON 无法解析 {path}: {exc}"], return_to="code_hand") from exc
        if isinstance(payload, dict) and isinstance(payload.get("records"), list):
            return payload["records"]
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            return payload
        raise PipelineError("plotting", [f"绘图 JSON 必须是对象、records 或列表: {path}"], return_to="code_hand")
    raise PipelineError("plotting", [f"不支持的绘图数据格式: {format_name}"], return_to="code_hand")


def _get_path(row: Any, field: str) -> Any:
    current = row
    for part in str(field).split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(field)
        current = current[part]
    return current


def _vector(rows: list[dict[str, Any]], field: str) -> list[float]:
    values: list[float] = []
    for index, row in enumerate(rows, start=1):
        try:
            value = float(_get_path(row, field))
        except (KeyError, TypeError, ValueError) as exc:
            raise PipelineError("plotting", [f"records[{index}].{field} 缺失或不是数值"], return_to="code_hand") from exc
        values.append(value)
    return values


def _field(value: Any, fallback: str | None = None) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return value.get("field") or fallback
    return fallback


def _series_specs(spec: dict[str, Any], *, key: str = "series") -> list[dict[str, Any]]:
    items = spec.get(key)
    if items is None and key == "series":
        items = spec.get("y_variables")
    if not isinstance(items, list) or not items:
        raise PipelineError("plotting", [f"{spec.get('figure_id')} 缺少 {key} 规格"], return_to="plotting_agent")
    normalized = []
    for item in items:
        if isinstance(item, str):
            normalized.append({"field": item, "label": item})
        elif isinstance(item, dict) and item.get("field"):
            normalized.append(item)
    if not normalized:
        raise PipelineError("plotting", [f"{spec.get('figure_id')} 的 {key} 没有可用 field"], return_to="plotting_agent")
    return normalized


def _build_payload(raw: Any, spec: dict[str, Any], canonical: str) -> tuple[dict[str, Any], list[str]]:
    """Map a result file into the explicit payload contract of dispatcher.py."""
    if isinstance(raw, dict):
        if canonical == "heatmap" and "matrix" in raw:
            return {"matrix": raw["matrix"], "row_labels": raw.get("row_labels", []), "column_labels": raw.get("column_labels", [])}, []
        records = raw.get("records")
        if isinstance(records, list):
            raw = records
        else:
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 的 JSON 缺少 records 或 matrix"], return_to="plotting_agent")
    if not isinstance(raw, list) or not raw or not all(isinstance(row, dict) for row in raw):
        raise PipelineError("plotting", [f"{spec.get('figure_id')} 的绘图输入不是非空记录列表"], return_to="plotting_agent")
    used_fields: list[str] = []

    if canonical in {"line", "sensitivity"}:
        x_field = _field(spec.get("x")) or spec.get("x_field")
        if not x_field:
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 缺少 x.field"], return_to="plotting_agent")
        series_specs = _series_specs(spec, key="series" if canonical == "line" else "responses")
        used_fields.append(x_field)
        used_fields.extend(item["field"] for item in series_specs)
        values = {field: _vector(raw, field) for field in used_fields}
        if canonical == "line":
            return {"x": values[x_field], "series": {item.get("label") or item["field"]: values[item["field"]] for item in series_specs}}, used_fields
        return {"x": values[x_field], "responses": {item.get("label") or item["field"]: values[item["field"]] for item in series_specs}}, used_fields

    if canonical == "grouped_bar":
        x_spec = spec.get("x") or spec.get("categories") or {}
        category_field = _field(x_spec)
        series_specs = _series_specs(spec)
        if not category_field:
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 缺少 categories.field 或 x.field"], return_to="plotting_agent")
        used_fields.append(category_field)
        used_fields.extend(item["field"] for item in series_specs)
        categories = [str(_get_path(row, category_field)) for row in raw]
        values = {field: _vector(raw, field) for field in used_fields[1:]}
        return {"categories": categories, "series": {item.get("label") or item["field"]: values[item["field"]] for item in series_specs}}, used_fields

    if canonical == "heatmap":
        row_field = spec.get("row_field")
        column_field = spec.get("column_field")
        value_field = spec.get("value_field")
        if not all((row_field, column_field, value_field)):
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 热力图需要 row_field、column_field、value_field"], return_to="plotting_agent")
        used_fields = [row_field, column_field, value_field]
        rows = [str(_get_path(row, row_field)) for row in raw]
        columns = [str(_get_path(row, column_field)) for row in raw]
        row_labels = list(dict.fromkeys(rows))
        column_labels = list(dict.fromkeys(columns))
        matrix = [[float("nan") for _ in column_labels] for _ in row_labels]
        lookup = {(r, c): float(_get_path(row, value_field)) for row, r, c in zip(raw, rows, columns)}
        for r_index, row_label in enumerate(row_labels):
            for c_index, column_label in enumerate(column_labels):
                if (row_label, column_label) in lookup:
                    matrix[r_index][c_index] = lookup[(row_label, column_label)]
        return {"matrix": matrix, "row_labels": row_labels, "column_labels": column_labels}, used_fields

    if canonical == "scatter_fit":
        x_field = _field(spec.get("x")) or spec.get("x_field")
        y_field = _field(spec.get("y")) or spec.get("y_field")
        if not x_field or not y_field:
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 散点图需要 x.field 和 y.field"], return_to="plotting_agent")
        used_fields = [x_field, y_field]
        payload = {"x": _vector(raw, x_field), "y": _vector(raw, y_field)}
        for name in ("fit_x", "fit_y", "interval_lower", "interval_upper"):
            field = spec.get(name)
            if field:
                used_fields.append(field)
                payload[name] = _vector(raw, field)
        return payload, used_fields

    if canonical == "residual":
        fitted_field = spec.get("fitted_field") or _field(spec.get("x"))
        residual_field = spec.get("residual_field") or _field(spec.get("y"))
        if not fitted_field or not residual_field:
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 误差图需要 fitted_field 和 residual_field"], return_to="plotting_agent")
        return {"fitted": _vector(raw, fitted_field), "residuals": _vector(raw, residual_field)}, [fitted_field, residual_field]

    if canonical == "distribution":
        group_field = spec.get("group_field") or _field(spec.get("x"))
        value_field = spec.get("value_field") or _field(spec.get("y"))
        if not group_field or not value_field:
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 分布图需要 group_field 和 value_field"], return_to="plotting_agent")
        groups: defaultdict[str, list[float]] = defaultdict(list)
        for row in raw:
            try:
                groups[str(_get_path(row, group_field))].append(float(_get_path(row, value_field)))
            except (KeyError, TypeError, ValueError) as exc:
                raise PipelineError("plotting", [f"{spec.get('figure_id')} 分布数据字段无效"], return_to="plotting_agent") from exc
        return {"groups": dict(groups)}, [group_field, value_field]

    if canonical in {"3d_surface", "contour_with_surface"}:
        fields = [spec.get("x_field") or _field(spec.get("x")), spec.get("y_field") or _field(spec.get("y")), spec.get("z_field") or _field(spec.get("z"))]
        if not all(fields):
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 三维曲面图需要 x/y/z 字段"], return_to="plotting_agent")
        return {key: _vector(raw, field) for key, field in zip(("x", "y", "z"), fields)}, fields

    if canonical == "3d_scatter_path":
        fields = [spec.get("x_field") or _field(spec.get("x")), spec.get("y_field") or _field(spec.get("y")), spec.get("z_field") or _field(spec.get("z"))]
        if not all(fields):
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 三维路径图需要 x/y/z 字段"], return_to="plotting_agent")
        layer = {key: _vector(raw, field) for key, field in zip(("x", "y", "z"), fields)}
        return {"path_layers": [layer]}, fields

    if canonical in {"3d_multi_panel", "3d_geometry"}:
        fields = [spec.get("x_field") or _field(spec.get("x")), spec.get("y_field") or _field(spec.get("y")), spec.get("z_field") or _field(spec.get("z"))]
        if not all(fields):
            raise PipelineError("plotting", [f"{spec.get('figure_id')} 三维图需要 x/y/z 字段"], return_to="plotting_agent")
        layer = {key: _vector(raw, field) for key, field in zip(("x", "y", "z"), fields)}
        return ({"path_layers": [layer]} if canonical == "3d_multi_panel" else {"points": [{"coordinate": tuple(values), "label": "关键点"} for values in zip(*[layer[key] for key in ("x", "y", "z")])]}), fields

    raise PipelineError("plotting", [f"{spec.get('figure_id')} 暂不支持从表格自动组装 {canonical} 数据"], return_to="plotting_agent")


def _save_formal_bundle(fig, pdf_path: Path, png_path: Path) -> None:
    """Always write PDF first, followed by a same-layout PNG preview."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.04)
    fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.04)


def run_plotting(task_root: Path) -> None:
    task_root = task_root.resolve()
    review = load_yaml(task_root / "code_stage" / "result_review.yaml")
    if review.get("status") != "passed":
        raise PipelineError("plotting", ["结果审查未通过，禁止生成正式论文图"], return_to="code_hand")
    requirements = load_yaml(task_root / "normalized_package" / "figure_requirements.yaml")["figures"]
    code_manifest = load_yaml(task_root / "code_stage" / "code_manifest.yaml")
    results = {item["output_id"]: item for item in code_manifest["result_files"]}
    stage = task_root / "figure_stage"
    figure_dir = stage / "figures"
    script_dir = stage / "scripts"
    figure_dir.mkdir(parents=True, exist_ok=True)
    script_dir.mkdir(parents=True, exist_ok=True)

    repo_root = Path(__file__).resolve().parents[3]
    template_dir = repo_root / "画图手" / "templates" / "matplotlib"
    copy_tree_contents(template_dir, script_dir)
    dispatcher = _load_dispatcher(script_dir)
    manifest_figures: list[dict[str, Any]] = []

    for spec in requirements:
        figure_id = spec["figure_id"]
        source_id = spec["source_output_id"]
        if source_id not in results:
            raise PipelineError("plotting", [f"图 {figure_id} 引用了未知结果 {source_id}"], return_to="code_hand")
        try:
            canonical = dispatcher.canonical_chart_type(spec.get("chart_type"))
        except ValueError as exc:
            errors = [str(exc)]
            issue = create_issue(
                task_root,
                root_stage="plotting",
                issue_type="unsupported_chart_type",
                affected_files=["normalized_package/figure_requirements.yaml"],
                return_to="plotting_agent",
                rerun_required=["plotting", "paper", "final_consistency_check", "latex_check"],
                message=errors[0],
            )
            write_stage_status(task_root, "plotting", "failed", inputs=[task_root / "normalized_package" / "figure_requirements.yaml"], outputs=[issue], errors=errors)
            raise PipelineError("plotting", errors, return_to="plotting_agent") from exc

        result = results[source_id]
        data_path = task_root / "code_stage" / result["path"]
        raw = _read_payload(data_path, result["format"])
        payload, fields = _build_payload(raw, spec, canonical)
        basename = spec.get("output_basename") or figure_id
        pdf_path = figure_dir / f"{basename}.pdf"
        png_path = figure_dir / f"{basename}.png"
        fig, _ = dispatcher.render_chart(spec.get("chart_type"), payload, spec, output_path=None)
        _save_formal_bundle(fig, pdf_path, png_path)
        import matplotlib.pyplot as plt
        plt.close(fig)

        job_path = script_dir / f"{figure_id}_job.yaml"
        dump_yaml(job_path, spec)
        manifest_figures.append(
            {
                "figure_id": figure_id,
                "question_id": spec["question_id"],
                "chart_type": spec.get("chart_type"),
                "canonical_chart_type": canonical,
                "files": [
                    {"path": relative_to(pdf_path, task_root), "format": "pdf", "sha256": sha256_file(pdf_path)},
                    {"path": relative_to(png_path, task_root), "format": "png", "sha256": sha256_file(png_path)},
                ],
                "plot_script": relative_to(script_dir / "dispatcher.py", task_root),
                "job_spec": relative_to(job_path, task_root),
                "data_sources": [
                    {
                        "result_id": source_id,
                        "path": relative_to(data_path, task_root),
                        "fields": fields,
                        "sha256": sha256_file(data_path),
                    }
                ],
                "question_to_answer": spec.get("question_to_answer"),
                "title": spec.get("title"),
                "caption": spec.get("caption"),
                "axes": {
                    "x": {"label": (spec.get("x") or {}).get("label") if isinstance(spec.get("x"), dict) else spec.get("x_label"), "unit": spec.get("x_unit")},
                    "y": {"label": spec.get("y_label") or (spec.get("y") or {}).get("label") if isinstance(spec.get("y"), dict) else spec.get("y_label"), "unit": spec.get("y_unit")},
                },
                "parameters": {
                    "style_profile": spec.get("style_profile", {"name": "competition-paper-default"}),
                    "size_profile": (spec.get("layout") or {}).get("size_profile", spec.get("size_profile", "single")),
                    "formal_formats": ["pdf", "png"],
                    "pdf_written_first": True,
                },
                "template_version": "visualization-skill-2026-07",
                "generated_at": utc_now(),
                "formal_paper_figure": True,
            }
        )

    manifest_path = stage / "figure_manifest.yaml"
    dump_yaml(
        manifest_path,
        {
            "protocol_version": "1.1",
            "package_type": "formal_figures",
            "source_code_manifest": "code_stage/code_manifest.yaml",
            "source_review": "code_stage/result_review.yaml",
            "template_root": "画图手/templates/matplotlib",
            "style_profile": "competition-paper-default",
            "figures": manifest_figures,
            "temporary_debug_figures_used": False,
            "status": "passed",
        },
    )
    report_path = stage / "plotting_report.md"
    atomic_write_text(
        report_path,
        "# 正式绘图报告\n\n"
        f"- 状态：`passed`\n- 正式图数量：{len(manifest_figures)}\n"
        "- 所有图均由审查通过的 CSV/JSON 重新生成。\n"
        "- 默认风格：低饱和蓝色主色、少量橙色强调、灰色背景数据、无图内标题。\n"
        "- 输出顺序：PDF 矢量图优先，PNG 仅作为预览。\n",
    )
    write_stage_status(
        task_root,
        "plotting",
        "passed",
        inputs=[task_root / "code_stage" / "result_review.yaml", task_root / "normalized_package" / "figure_requirements.yaml"],
        outputs=[manifest_path, report_path, *figure_dir.glob("*")],
    )
