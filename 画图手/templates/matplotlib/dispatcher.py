"""Unified chart-type dispatcher for formal mathematical-modeling figures.

The dispatcher deliberately accepts already validated, real data.  It only
chooses a template and maps a normalized chart specification to that
template; it never estimates a model or fills missing values.
"""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any


CHART_TYPE_ALIASES = {
    "line": "line",
    "折线图": "line",
    "sensitivity": "sensitivity",
    "sensitivity_line": "sensitivity",
    "敏感性分析图": "sensitivity",
    "grouped_bar": "grouped_bar",
    "bar": "grouped_bar",
    "柱状图": "grouped_bar",
    "结果对比图": "grouped_bar",
    "heatmap": "heatmap",
    "热力图": "heatmap",
    "scatter_fit": "scatter_fit",
    "scatter": "scatter_fit",
    "散点图": "scatter_fit",
    "residual": "residual",
    "residual_plot": "residual",
    "误差图": "residual",
    "distribution": "distribution",
    "分布图": "distribution",
    "箱线图": "distribution",
    "spatial": "spatial",
    "spatial_result": "spatial",
    "空间分布图": "spatial",
    "3d_surface": "3d_surface",
    "surface_3d": "3d_surface",
    "三维曲面图": "3d_surface",
    "3d_scatter_path": "3d_scatter_path",
    "三维散点路径图": "3d_scatter_path",
    "contour_with_surface": "contour_with_surface",
    "三维曲面图 + 二维切片": "contour_with_surface",
    "三维结果图 + 二维空间对照": "contour_with_surface",
    "3d_multi_panel": "3d_multi_panel",
    "三维多面板图": "3d_multi_panel",
    "3d_geometry": "3d_geometry",
    "三维几何示意图": "3d_geometry",
}

TEMPLATE_MODULES = {
    "line": "line_chart",
    "sensitivity": "sensitivity_plot",
    "grouped_bar": "grouped_bar",
    "heatmap": "heatmap",
    "scatter_fit": "scatter_fit",
    "residual": "residual_plot",
    "distribution": "distribution_box",
    "spatial": "spatial_result",
    "3d_surface": "3d_surface",
    "3d_scatter_path": "3d_scatter_path",
    "contour_with_surface": "contour_with_surface",
    "3d_multi_panel": "3d_multi_panel",
    "3d_geometry": "3d_geometry",
}


def canonical_chart_type(chart_type: str) -> str:
    """Return the canonical dispatcher key or raise a useful error."""
    key = str(chart_type or "").strip()
    canonical = CHART_TYPE_ALIASES.get(key, key.lower())
    if canonical not in TEMPLATE_MODULES:
        supported = ", ".join(sorted(TEMPLATE_MODULES))
        raise ValueError(f"unsupported chart_type {chart_type!r}; supported matplotlib types: {supported}")
    return canonical


def supported_chart_types() -> tuple[str, ...]:
    return tuple(sorted(TEMPLATE_MODULES))


def _module(canonical: str):
    return importlib.import_module(TEMPLATE_MODULES[canonical])


def _axis(spec: Mapping[str, Any], key: str, fallback: str) -> tuple[str, str | None]:
    value = spec.get(key) or {}
    if isinstance(value, str):
        return value, None
    return str(value.get("label") or value.get("name") or value.get("field") or fallback), value.get("unit")


def _common(spec: Mapping[str, Any]) -> dict[str, Any]:
    x_label, x_unit = _axis(spec.get("x", {}), "x", "x")
    y_label, y_unit = _axis(spec.get("y", {}), "y", str(spec.get("y_label") or "value"))
    if "x" not in spec and spec.get("x_label"):
        x_label, x_unit = str(spec["x_label"]), spec.get("x_unit")
    return {
        "x_label": x_label,
        "y_label": y_label,
        "x_unit": spec.get("x_unit", x_unit),
        "y_unit": spec.get("y_unit", y_unit),
        "size_profile": spec.get("layout", {}).get("size_profile", spec.get("size_profile", "single")),
    }


def render_chart(
    chart_type: str,
    payload: Mapping[str, Any],
    spec: Mapping[str, Any],
    *,
    output_path: str | Path | None = None,
):
    """Dispatch a validated payload to its formal figure template.

    Payload conventions are intentionally small and explicit: line-like
    charts use ``x`` and ``series``; heatmaps use ``matrix``/labels; spatial
    and 3D charts use the layer structures documented by their templates.
    """
    canonical = canonical_chart_type(chart_type)
    common = _common(spec)
    title = spec.get("title")  # retained as manifest metadata; templates do not draw it

    if canonical == "line":
        return _module(canonical).plot_line_chart(
            payload["x"], payload["series"],
            x_label=common["x_label"], y_label=common["y_label"],
            x_unit=common["x_unit"], y_unit=common["y_unit"],
            bands=payload.get("bands"), reference_lines=payload.get("reference_lines"),
            annotations=payload.get("annotations"), title=title,
            y_scale=spec.get("y_scale", "linear"), size_profile=common["size_profile"],
            legend_location=spec.get("legend_location", "best"), output_path=output_path,
        )

    if canonical == "sensitivity":
        return _module(canonical).plot_sensitivity(
            payload["x"], payload["responses"],
            parameter_label=common["x_label"], response_label=common["y_label"],
            parameter_unit=common["x_unit"], response_unit=common["y_unit"],
            uncertainty=payload.get("uncertainty"), baseline_x=spec.get("baseline_x"),
            baseline_y=spec.get("baseline_y"), selected_points=payload.get("selected_points"),
            y_scale=spec.get("y_scale", "linear"), curve_kind=spec.get("curve_kind", "sensitivity"),
            title=title, size_profile=common["size_profile"], output_path=output_path,
        )

    if canonical == "grouped_bar":
        return _module(canonical).plot_grouped_bar(
            payload["categories"], payload["series"],
            y_label=common["y_label"], y_unit=common["y_unit"], errors=payload.get("errors"),
            error_definition=spec.get("error_definition"), value_labels=bool(spec.get("value_labels", False)),
            baseline=spec.get("baseline"), title=title, size_profile=common["size_profile"],
            legend_location=spec.get("legend_location", "best"),
            grayscale_safe=bool(spec.get("grayscale_safe", False)), output_path=output_path,
        )

    if canonical == "heatmap":
        return _module(canonical).plot_heatmap(
            payload["matrix"], payload["row_labels"], payload["column_labels"],
            x_label=common["x_label"], y_label=common["y_label"],
            value_label=str(spec.get("value_label") or common["y_label"]),
            x_unit=common["x_unit"], y_unit=common["y_unit"], scale=spec.get("scale", "sequential"),
            vmin=spec.get("vmin"), vmax=spec.get("vmax"), annotate=bool(spec.get("annotate", False)),
            number_format=spec.get("number_format", ".2g"), title=title,
            size_profile=common["size_profile"], output_path=output_path,
        )

    if canonical == "scatter_fit":
        return _module(canonical).plot_scatter_fit(
            payload["x"], payload["y"], x_label=common["x_label"], y_label=common["y_label"],
            x_unit=common["x_unit"], y_unit=common["y_unit"], fit_x=payload.get("fit_x"),
            fit_y=payload.get("fit_y"), interval_lower=payload.get("interval_lower"),
            interval_upper=payload.get("interval_upper"), interval_label=payload.get("interval_label"),
            point_label=spec.get("point_label", "观测值"), fit_label=spec.get("fit_label", "模型拟合"),
            annotations=payload.get("annotations"), title=title, size_profile=common["size_profile"],
            output_path=output_path,
        )

    if canonical == "residual":
        return _module(canonical).plot_residual_diagnostics(
            payload["fitted"], payload["residuals"], fitted_label=common["x_label"],
            residual_label=common["y_label"], fitted_unit=common["x_unit"], residual_unit=common["y_unit"],
            smooth_x=payload.get("smooth_x"), smooth_y=payload.get("smooth_y"),
            theoretical_quantiles=payload.get("theoretical_quantiles"),
            observed_quantiles=payload.get("observed_quantiles"), threshold=spec.get("threshold"),
            title=title, output_path=output_path,
        )

    if canonical == "distribution":
        return _module(canonical).plot_box_distribution(
            payload["groups"], y_label=common["y_label"], y_unit=common["y_unit"],
            show_points=bool(spec.get("show_points", True)), title=title,
            size_profile=common["size_profile"], output_path=output_path,
        )

    if canonical == "spatial":
        return _module(canonical).plot_spatial_result(
            point_layers=payload.get("point_layers"), line_layers=payload.get("line_layers"),
            polygon_layers=payload.get("polygon_layers"), annotations=payload.get("annotations"),
            x_label=common["x_label"], y_label=common["y_label"], x_unit=common["x_unit"],
            y_unit=common["y_unit"], equal_aspect=bool(spec.get("equal_aspect", True)), title=title,
            size_profile=common["size_profile"], output_path=output_path,
        )

    if canonical == "3d_surface":
        view = spec.get("view_3d", {})
        return _module(canonical).plot_3d_surface(
            payload["x"], payload["y"], payload["z"], x_label=common["x_label"],
            y_label=str(spec.get("y_label") or "y"), z_label=str(spec.get("z_label") or "z"),
            x_unit=common["x_unit"], y_unit=spec.get("y_unit"), z_unit=spec.get("z_unit"),
            colorbar_label=spec.get("colorbar_label"), cmap=spec.get("cmap", "PuBu"),
            color_limits=spec.get("color_limits"), highlights=payload.get("highlights"),
            elev=float(view.get("elevation_deg", 28.0)), azim=float(view.get("azimuth_deg", -135.0)),
            title=title, size_profile=common["size_profile"], output_path=output_path,
        )

    if canonical == "3d_scatter_path":
        view = spec.get("view_3d", {})
        return _module(canonical).plot_3d_scatter_path(
            point_layers=payload.get("point_layers"), path_layers=payload.get("path_layers"),
            annotations=payload.get("annotations"), x_label=common["x_label"],
            y_label=str(spec.get("y_label") or "y"), z_label=str(spec.get("z_label") or "z"),
            x_unit=common["x_unit"], y_unit=spec.get("y_unit"), z_unit=spec.get("z_unit"),
            elev=float(view.get("elevation_deg", 24.0)), azim=float(view.get("azimuth_deg", -60.0)),
            title=title, size_profile=common["size_profile"], output_path=output_path,
        )

    if canonical == "3d_multi_panel":
        view = spec.get("view_3d", {})
        return _module(canonical).plot_3d_multi_panel(
            point_layers=payload.get("point_layers"), path_layers=payload.get("path_layers"),
            x_label=common["x_label"], y_label=str(spec.get("y_label") or "y"),
            z_label=str(spec.get("z_label") or "z"), x_unit=common["x_unit"],
            y_unit=spec.get("y_unit"), z_unit=spec.get("z_unit"),
            projections=spec.get("projections", ["xy"]),
            elev=float(view.get("elevation_deg", 24.0)), azim=float(view.get("azimuth_deg", -60.0)),
            output_path=output_path,
        )

    if canonical == "3d_geometry":
        view = spec.get("view_3d", {})
        return _module(canonical).plot_3d_geometry(
            planes=payload.get("planes"), vectors=payload.get("vectors"), rays=payload.get("rays"),
            points=payload.get("points"), intersections=payload.get("intersections"),
            x_label=common["x_label"], y_label=str(spec.get("y_label") or "y"),
            z_label=str(spec.get("z_label") or "z"), x_unit=common["x_unit"],
            y_unit=spec.get("y_unit"), z_unit=spec.get("z_unit"),
            projections=spec.get("projections"), projection_mode=spec.get("projection_mode", "auto"),
            elev=float(view.get("elevation_deg", 24.0)), azim=float(view.get("azimuth_deg", -60.0)),
            output_path=output_path,
        )

    # The contour+surface template is kept separate because it returns two
    # axes and a shared color domain.
    view = spec.get("view_3d", {})
    return _module(canonical).plot_contour_with_surface(
        payload["x"], payload["y"], payload["z"], x_label=common["x_label"],
        y_label=str(spec.get("y_label") or "y"), z_label=str(spec.get("z_label") or "z"),
        x_unit=common["x_unit"], y_unit=spec.get("y_unit"), z_unit=spec.get("z_unit"),
        levels=spec.get("contour_levels", 12), highlights=payload.get("highlights"),
        cmap=spec.get("cmap", "PuBu"), color_limits=spec.get("color_limits"),
        elev=float(view.get("elevation_deg", 28.0)), azim=float(view.get("azimuth_deg", -135.0)),
        output_path=output_path,
    )
